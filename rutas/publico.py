"""
Rutas de consulta. Cualquier usuario con sesión puede VER esta información;
solo el admin la modifica (ver rutas/admin.py).
"""
from flask import Blueprint, render_template, request, abort, session

from db import consultar
from decoradores import login_requerido

bp = Blueprint("publico", __name__)


def listar_heroes(busqueda=None, clase=None, limite=60):
    """Consulta héroes con filtros opcionales (consulta parametrizada)."""
    sql = ("SELECT h.id_heroe, h.nombre, h.slug, h.subrol, h.vida, h.dificultad, h.imagen, "
           "c.nombre AS clase, c.icono FROM heroes h JOIN clases c ON c.id_clase = h.id_clase WHERE 1=1")
    params = []

    if busqueda:
        sql += " AND h.nombre LIKE %s"          # faltaba el espacio antes de AND
        params.append(f"%{busqueda}%")
    if clase:
        sql += " AND c.nombre = %s"
        params.append(clase)

    sql += " ORDER BY c.id_clase, h.nombre LIMIT %s"
    params.append(limite)
    return consultar(sql, params)


# rutas
@bp.route("/")  # ruta principal
def index():
    destacados, parche = [], None
    if session.get("idUser"):
        destacados = consultar(
            "SELECT id_novedad, titulo, categoria, contenido, fecha FROM novedades "
            "WHERE destacado = 1 ORDER BY fecha DESC LIMIT 3")
        parche = consultar("SELECT * FROM parches ORDER BY fecha DESC LIMIT 1", uno=True)
    return render_template("index.html", destacados=destacados, parche=parche)


@bp.route("/heroes")
@login_requerido
def heroes():
    busqueda = request.args.get("q", "").strip()[:40]
    clase = request.args.get("clase", "")
    if clase not in ("", "Tanque", "Daño", "Apoyo"):
        clase = ""
    lista = listar_heroes(busqueda or None, clase or None)
    return render_template("heroes.html", heroes=lista, busqueda=busqueda, clase=clase)


@bp.route("/heroes/<slug>")
@login_requerido
def heroe_detalle(slug):
    heroe = consultar(
        "SELECT h.*, c.nombre AS clase, c.icono FROM heroes h "
        "JOIN clases c ON c.id_clase = h.id_clase WHERE h.slug = %s", (slug,), uno=True)
    if not heroe:
        abort(404)
    habilidades = consultar(
        "SELECT * FROM habilidades WHERE id_heroe = %s "
        "ORDER BY FIELD(tipo,'Arma','Habilidad','Pasiva','Definitiva','Perk menor','Perk mayor'), nombre",
        (heroe["id_heroe"],))
    composiciones = consultar(
        "SELECT co.id_composicion, co.nombre, a.nombre AS arquetipo FROM composicion_heroe ch "
        "JOIN composiciones co ON co.id_composicion = ch.id_composicion "
        "JOIN arquetipos a ON a.id_arquetipo = co.id_arquetipo WHERE ch.id_heroe = %s",
        (heroe["id_heroe"],))
    mapas = consultar(
        "SELECT m.id_mapa, m.nombre, m.modo, p.efectividad, p.zona, p.explicacion FROM posicionamientos p "
        "JOIN mapas m ON m.id_mapa = p.id_mapa WHERE p.id_heroe = %s ORDER BY p.efectividad DESC",
        (heroe["id_heroe"],))
    cambios = consultar(
        "SELECT cp.habilidad, cp.detalle, cp.tipo, pa.titulo, pa.fecha FROM cambios_parche cp "
        "JOIN parches pa ON pa.id_parche = cp.id_parche WHERE cp.id_heroe = %s ORDER BY pa.fecha DESC",
        (heroe["id_heroe"],))
    return render_template("heroe_detalle.html", heroe=heroe, habilidades=habilidades,
                           composiciones=composiciones, mapas=mapas, cambios=cambios)


@bp.route("/composiciones")
@login_requerido
def composiciones():
    arquetipos = consultar(
        "SELECT a.*, g.nombre AS gana_a FROM arquetipos a "
        "LEFT JOIN arquetipos g ON g.id_arquetipo = a.id_gana_a ORDER BY a.id_arquetipo")
    variantes = consultar(
        "SELECT co.*, a.nombre AS arquetipo FROM composiciones co "
        "JOIN arquetipos a ON a.id_arquetipo = co.id_arquetipo ORDER BY a.id_arquetipo, co.nombre")
    integrantes = consultar(
        "SELECT ch.id_composicion, h.nombre, h.slug, h.imagen, c.nombre AS clase FROM composicion_heroe ch "
        "JOIN heroes h ON h.id_heroe = ch.id_heroe JOIN clases c ON c.id_clase = h.id_clase "
        "ORDER BY c.id_clase, h.nombre")
    # Agrupamos los héroes por composición para la plantilla
    por_comp = {}
    for fila in integrantes:
        por_comp.setdefault(fila["id_composicion"], []).append(fila)
    return render_template("composiciones.html", arquetipos=arquetipos,
                           variantes=variantes, por_comp=por_comp)


@bp.route("/posicionamiento")
@login_requerido
def mapas():
    modo = request.args.get("modo", "")
    if modo:
        lista = consultar("SELECT * FROM mapas WHERE modo = %s ORDER BY nombre", (modo,))
    else:
        lista = consultar("SELECT * FROM mapas ORDER BY modo, nombre")
    guias = consultar("SELECT * FROM guias ORDER BY orden, titulo")
    return render_template("mapas.html", mapas=lista, guias=guias, modo=modo)


@bp.route("/posicionamiento/<int:id_mapa>")
@login_requerido
def mapa_detalle(id_mapa):
    mapa = consultar("SELECT * FROM mapas WHERE id_mapa = %s", (id_mapa,), uno=True)
    if not mapa:
        abort(404)
    posiciones = consultar(
        "SELECT p.*, h.nombre, h.slug, h.imagen, c.nombre AS clase FROM posicionamientos p "
        "JOIN heroes h ON h.id_heroe = p.id_heroe JOIN clases c ON c.id_clase = h.id_clase "
        "WHERE p.id_mapa = %s ORDER BY p.efectividad DESC, h.nombre", (id_mapa,))
    return render_template("mapa_detalle.html", mapa=mapa, posiciones=posiciones)


@bp.route("/novedades")
@login_requerido
def novedades():
    lista = consultar(
        "SELECT n.*, h.nombre AS heroe, h.slug FROM novedades n "
        "LEFT JOIN heroes h ON h.id_heroe = n.id_heroe ORDER BY n.destacado DESC, n.fecha DESC")
    parches = consultar("SELECT * FROM parches ORDER BY fecha DESC")
    cambios = consultar(
        "SELECT cp.*, h.nombre AS heroe, h.slug FROM cambios_parche cp "
        "LEFT JOIN heroes h ON h.id_heroe = cp.id_heroe ORDER BY h.nombre")
    por_parche = {}
    for c in cambios:
        por_parche.setdefault(c["id_parche"], []).append(c)
    return render_template("novedades.html", novedades=lista, parches=parches, por_parche=por_parche)


@bp.route("/acercade")
def acercade():
    return render_template("acercade.html")


@bp.route("/contacto")
def contacto():
    return render_template("contacto.html")
