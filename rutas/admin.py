"""
Panel de administración (CRUD completo). Todas las rutas usan @admin_requerido:
un usuario con rol 'usuario' recibe un error 403 aunque escriba la URL a mano.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, abort, session, request
from werkzeug.datastructures import FileStorage

from db import consultar, ejecutar, transaccion, ErrorBD, ErrorIntegridad
from decoradores import admin_requerido
from formularios import (HeroeForm, HabilidadForm, ArquetipoForm, ComposicionForm, MapaForm,
                         PosicionamientoForm, ParcheForm, CambioForm, NovedadForm, GuiaForm,
                         RolUsuarioForm)
from utilidades import guardar_imagen, eliminar_imagen

bp = Blueprint("admin", __name__, url_prefix="/admin")


# ----------------------------- auxiliares -----------------------------
def datos_form(fila):
    """Prepara una fila de la BD para rellenar un formulario (sin el campo imagen)."""
    if not fila:
        return None
    return {k: v for k, v in fila.items() if k != "imagen"}


def opciones_heroes(con_ninguno=False):
    filas = consultar("SELECT id_heroe, nombre FROM heroes ORDER BY nombre")
    opciones = [(f["id_heroe"], f["nombre"]) for f in filas]
    return ([(0, "— Ninguno —")] + opciones) if con_ninguno else opciones


def imagen_subida(campo):
    return isinstance(campo.data, FileStorage) and campo.data.filename


def procesar_imagen(form, fila, subcarpeta, prefijo):
    """Regresa (nombre_final, nombre_nuevo). nombre_nuevo es None si no se subió archivo."""
    actual = fila["imagen"] if fila else None
    if imagen_subida(form.imagen):
        nueva = guardar_imagen(form.imagen.data, subcarpeta, prefijo)
        return nueva, nueva
    return actual, None


def guardar(operaciones, mensaje, nueva_img=None, anterior_img=None, subcarpeta=None):
    """Ejecuta la transacción y limpia imágenes. Regresa True si se guardó."""
    try:
        transaccion(operaciones)
        if nueva_img and anterior_img and anterior_img != nueva_img:
            eliminar_imagen(subcarpeta, anterior_img)
        flash(mensaje, "success")
        return True
    except ErrorIntegridad:
        flash("Ya existe un registro con ese nombre o la relación no es válida.", "danger")
    except ErrorBD as e:
        flash(str(e), "danger")
    if nueva_img:                       # si falló, no dejamos archivos huérfanos
        eliminar_imagen(subcarpeta, nueva_img)
    return False


def eliminar(sql, id_, mensaje):
    try:
        ejecutar(sql, (id_,))
        flash(mensaje, "success")
    except ErrorIntegridad:
        flash("No se puede eliminar: hay otros datos que dependen de este registro.", "danger")
    except ErrorBD as e:
        flash(str(e), "danger")


def obtener(sql, id_):
    fila = consultar(sql, (id_,), uno=True)
    if not fila:
        abort(404)
    return fila


def formulario(form, titulo, volver, multipart=True):
    return render_template("admin/form.html", form=form, titulo=titulo, volver=volver, multipart=multipart)


# ----------------------------- panel -----------------------------
@bp.route("/")
@admin_requerido
def panel():
    conteos = consultar(
        "SELECT (SELECT COUNT(*) FROM heroes) AS heroes, (SELECT COUNT(*) FROM habilidades) AS habilidades, "
        "(SELECT COUNT(*) FROM composiciones) AS composiciones, (SELECT COUNT(*) FROM mapas) AS mapas, "
        "(SELECT COUNT(*) FROM posicionamientos) AS posicionamientos, (SELECT COUNT(*) FROM parches) AS parches, "
        "(SELECT COUNT(*) FROM novedades) AS novedades, (SELECT COUNT(*) FROM guias) AS guias, "
        "(SELECT COUNT(*) FROM usuarios) AS usuarios, "
        "(SELECT COUNT(*) FROM heroes WHERE stats_verificadas = 0) AS stats_pendientes", uno=True)
    pendientes = consultar(
        "SELECT h.nombre, h.id_heroe FROM heroes h LEFT JOIN habilidades hb ON hb.id_heroe = h.id_heroe "
        "GROUP BY h.id_heroe, h.nombre HAVING COUNT(hb.id_habilidad) = 0 ORDER BY h.nombre")
    return render_template("admin/panel.html", conteos=conteos, pendientes=pendientes)


# =============================== HÉROES ===============================
@bp.route("/heroes")
@admin_requerido
def heroes():
    filas = consultar(
        "SELECT h.id_heroe AS id, h.nombre, c.nombre AS clase, h.subrol, h.vida, "
        "IF(h.stats_verificadas, 'Completas', 'Pendientes') AS verificado FROM heroes h "
        "JOIN clases c ON c.id_clase = h.id_clase ORDER BY c.id_clase, h.nombre")
    return render_template(
        "admin/tabla.html", titulo="Héroes", filas=filas,
        columnas=[("Nombre", "nombre"), ("Rol", "clase"), ("Subrol", "subrol"), ("Vida", "vida"),
                  ("Estadísticas", "verificado")],
        url_nuevo=url_for("admin.heroe_nuevo"), editar="admin.heroe_editar", borrar="admin.heroe_eliminar",
        extras=[("Habilidades", "admin.habilidades", "fa-wand-sparkles")])


@bp.route("/heroes/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def heroe_editar(id=None):
    fila = obtener("SELECT * FROM heroes WHERE id_heroe = %s", id) if id else None
    form = HeroeForm(data=datos_form(fila))
    form.id_clase.choices = [(c["id_clase"], c["nombre"]) for c in consultar("SELECT * FROM clases")]

    if form.validate_on_submit():
        imagen, nueva = procesar_imagen(form, fila, "heroes", form.slug.data)
        valores = (form.nombre.data.strip(), form.slug.data.strip(), form.id_clase.data, form.subrol.data or None,
                   form.vida.data, form.armadura.data, form.escudo.data, form.dificultad.data,
                   form.temporada_lanzamiento.data or None, form.descripcion.data,
                   int(form.stats_verificadas.data), imagen)
        if fila:
            sql = ("UPDATE heroes SET nombre=%s, slug=%s, id_clase=%s, subrol=%s, vida=%s, armadura=%s, "
                   "escudo=%s, dificultad=%s, temporada_lanzamiento=%s, descripcion=%s, "
                   "stats_verificadas=%s, imagen=%s WHERE id_heroe=%s")
            valores += (id,)
        else:
            sql = ("INSERT INTO heroes (nombre, slug, id_clase, subrol, vida, armadura, escudo, dificultad, "
                   "temporada_lanzamiento, descripcion, stats_verificadas, imagen) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)")
        if guardar([(sql, valores)], "Héroe guardado.", nueva, fila and fila["imagen"], "heroes"):
            return redirect(url_for("admin.heroes"))

    return formulario(form, f"Editar {fila['nombre']}" if fila else "Nuevo héroe", url_for("admin.heroes"))


# La misma función atiende "crear" (sin id) y "editar" (con id).
# add_url_rule le da a la ruta de crear su propio nombre: url_for("admin.heroe_nuevo")
bp.add_url_rule("/heroes/nuevo", "heroe_nuevo", heroe_editar, methods=["GET", "POST"])


@bp.route("/heroes/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def heroe_eliminar(id):
    fila = obtener("SELECT nombre, imagen FROM heroes WHERE id_heroe = %s", id)
    eliminar("DELETE FROM heroes WHERE id_heroe = %s", id, f"{fila['nombre']} eliminado.")
    return redirect(url_for("admin.heroes"))


# ----------------------------- estadísticas -----------------------------
CAMPOS_STATS = ("vida", "armadura", "escudo")


@bp.route("/estadisticas", methods=["GET", "POST"])
@admin_requerido
def estadisticas():
    """
    Editor rápido: permite ir llenando vida, armadura y escudo de muchos héroes
    a la vez conforme se consiguen los datos. Lo que se deja vacío queda pendiente (NULL).
    Todo se guarda en UNA transacción: si un dato es inválido no se guarda nada.
    """
    ver = request.args.get("ver", "pendientes")
    if ver not in ("pendientes", "completas", "todas"):
        ver = "pendientes"
    enviado = None

    if request.method == "POST":
        heroes_bd = consultar("SELECT id_heroe, nombre FROM heroes")
        operaciones, errores = [], []
        for h in heroes_bd:
            prefijo = f"h{h['id_heroe']}_"
            if prefijo + "vida" not in request.form:      # ese héroe no estaba en la tabla
                continue
            valores = []
            for campo in CAMPOS_STATS:
                texto = request.form.get(prefijo + campo, "").strip()
                if texto == "":
                    valores.append(None)
                elif texto.isdigit() and int(texto) <= 2000:
                    valores.append(int(texto))
                else:
                    errores.append(f"{h['nombre']}: «{campo}» debe ser un número entero entre 0 y 2000.")
                    valores.append(None)
            completa = 1 if request.form.get(prefijo + "completa") else 0
            if completa and valores[0] is None:
                errores.append(f"{h['nombre']}: no se puede marcar como completo sin la vida.")
            operaciones.append(("UPDATE heroes SET vida=%s, armadura=%s, escudo=%s, stats_verificadas=%s "
                                "WHERE id_heroe=%s", (*valores, completa, h["id_heroe"])))

        if errores:
            for e in errores:
                flash(e, "danger")
            flash("No se guardó ningún cambio. Corrige los datos marcados.", "warning")
            enviado = request.form          # para no perder lo que se escribió
        elif not operaciones:
            flash("No había héroes para actualizar.", "info")
        elif guardar(operaciones, f"Estadísticas guardadas ({len(operaciones)} héroe(s) revisados)."):
            return redirect(url_for("admin.estadisticas", ver=ver))

    # El filtro sale de un diccionario fijo, nunca del texto del usuario (no hay riesgo de inyección)
    condicion = {"pendientes": "WHERE h.stats_verificadas = 0",
                 "completas": "WHERE h.stats_verificadas = 1", "todas": ""}[ver]
    heroes = consultar(
        "SELECT h.id_heroe, h.nombre, h.vida, h.armadura, h.escudo, h.stats_verificadas, c.nombre AS clase, "
        "(SELECT COUNT(*) FROM habilidades hb WHERE hb.id_heroe = h.id_heroe) AS habilidades "
        f"FROM heroes h JOIN clases c ON c.id_clase = h.id_clase {condicion} ORDER BY c.id_clase, h.nombre")
    progreso = consultar("SELECT COUNT(*) AS total, COALESCE(SUM(stats_verificadas), 0) AS completas FROM heroes",
                         uno=True)
    return render_template("admin/estadisticas.html", heroes=heroes, progreso=progreso, ver=ver, enviado=enviado)


# ----------------------------- habilidades -----------------------------
@bp.route("/heroes/<int:id>/habilidades")
@admin_requerido
def habilidades(id):
    heroe = obtener("SELECT id_heroe, nombre FROM heroes WHERE id_heroe = %s", id)
    filas = consultar("SELECT id_habilidad AS id, nombre, tipo, danio, sanacion, enfriamiento "
                      "FROM habilidades WHERE id_heroe = %s ORDER BY tipo, nombre", (id,))
    return render_template(
        "admin/tabla.html", titulo=f"Habilidades de {heroe['nombre']}", filas=filas,
        columnas=[("Nombre", "nombre"), ("Tipo", "tipo"), ("Daño", "danio"), ("Sanación", "sanacion"),
                  ("Cooldown", "enfriamiento")],
        url_nuevo=url_for("admin.habilidad_nueva", id_heroe=id), editar="admin.habilidad_editar",
        borrar="admin.habilidad_eliminar", volver=url_for("admin.heroes"))


@bp.route("/habilidades/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def habilidad_editar(id=None, id_heroe=None):
    fila = obtener("SELECT * FROM habilidades WHERE id_habilidad = %s", id) if id else None
    id_heroe = fila["id_heroe"] if fila else id_heroe
    heroe = obtener("SELECT nombre FROM heroes WHERE id_heroe = %s", id_heroe)
    form = HabilidadForm(data=fila)

    if form.validate_on_submit():
        valores = (form.nombre.data.strip(), form.tipo.data, form.descripcion.data or None,
                   form.danio.data or None, form.sanacion.data or None,
                   form.enfriamiento.data or None, form.consejo.data or None)
        if fila:
            sql = ("UPDATE habilidades SET nombre=%s, tipo=%s, descripcion=%s, danio=%s, sanacion=%s, "
                   "enfriamiento=%s, consejo=%s WHERE id_habilidad=%s")
            valores += (id,)
        else:
            sql = ("INSERT INTO habilidades (nombre, tipo, descripcion, danio, sanacion, enfriamiento, consejo, "
                   "id_heroe) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)")
            valores += (id_heroe,)
        if guardar([(sql, valores)], "Habilidad guardada."):
            return redirect(url_for("admin.habilidades", id=id_heroe))

    return formulario(form, f"Habilidad de {heroe['nombre']}", url_for("admin.habilidades", id=id_heroe), False)


bp.add_url_rule("/heroes/<int:id_heroe>/habilidades/nueva", "habilidad_nueva", habilidad_editar,
                methods=["GET", "POST"])


@bp.route("/habilidades/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def habilidad_eliminar(id):
    fila = obtener("SELECT id_heroe FROM habilidades WHERE id_habilidad = %s", id)
    eliminar("DELETE FROM habilidades WHERE id_habilidad = %s", id, "Habilidad eliminada.")
    return redirect(url_for("admin.habilidades", id=fila["id_heroe"]))


# =============================== COMPOSICIONES ===============================
@bp.route("/arquetipos")
@admin_requerido
def arquetipos():
    filas = consultar("SELECT a.id_arquetipo AS id, a.nombre, g.nombre AS gana_a FROM arquetipos a "
                      "LEFT JOIN arquetipos g ON g.id_arquetipo = a.id_gana_a ORDER BY a.id_arquetipo")
    return render_template("admin/tabla.html", titulo="Arquetipos (Brawl / Dive / Poke)", filas=filas,
                           columnas=[("Arquetipo", "nombre"), ("Le gana a", "gana_a")],
                           editar="admin.arquetipo_editar")


@bp.route("/arquetipos/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def arquetipo_editar(id):
    fila = obtener("SELECT * FROM arquetipos WHERE id_arquetipo = %s", id)
    form = ArquetipoForm(data=datos_form(fila))
    form.id_gana_a.choices = [(0, "— Ninguno —")] + [
        (a["id_arquetipo"], a["nombre"]) for a in consultar("SELECT * FROM arquetipos WHERE id_arquetipo <> %s", (id,))]
    if not form.is_submitted() and fila["id_gana_a"] is None:
        form.id_gana_a.data = 0

    if form.validate_on_submit():
        imagen, nueva = procesar_imagen(form, fila, "composiciones", fila["nombre"].lower())
        sql = ("UPDATE arquetipos SET descripcion=%s, fortalezas=%s, debilidades=%s, id_gana_a=%s, imagen=%s "
               "WHERE id_arquetipo=%s")
        valores = (form.descripcion.data, form.fortalezas.data or None, form.debilidades.data or None,
                   form.id_gana_a.data or None, imagen, id)
        if guardar([(sql, valores)], "Arquetipo actualizado.", nueva, fila["imagen"], "composiciones"):
            return redirect(url_for("admin.arquetipos"))
    return formulario(form, f"Arquetipo {fila['nombre']}", url_for("admin.arquetipos"))


@bp.route("/composiciones")
@admin_requerido
def composiciones():
    filas = consultar(
        "SELECT co.id_composicion AS id, co.nombre, a.nombre AS arquetipo, "
        "GROUP_CONCAT(h.nombre ORDER BY h.nombre SEPARATOR ', ') AS heroes FROM composiciones co "
        "JOIN arquetipos a ON a.id_arquetipo = co.id_arquetipo "
        "LEFT JOIN composicion_heroe ch ON ch.id_composicion = co.id_composicion "
        "LEFT JOIN heroes h ON h.id_heroe = ch.id_heroe "
        "GROUP BY co.id_composicion, co.nombre, a.nombre ORDER BY a.nombre, co.nombre")
    return render_template(
        "admin/tabla.html", titulo="Variantes de composición", filas=filas,
        columnas=[("Variante", "nombre"), ("Arquetipo", "arquetipo"), ("Héroes", "heroes")],
        url_nuevo=url_for("admin.composicion_nueva"), editar="admin.composicion_editar",
        borrar="admin.composicion_eliminar")


@bp.route("/composiciones/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def composicion_editar(id=None):
    fila = obtener("SELECT * FROM composiciones WHERE id_composicion = %s", id) if id else None
    datos = datos_form(fila)
    if fila:
        datos["heroes"] = [h["id_heroe"] for h in consultar(
            "SELECT id_heroe FROM composicion_heroe WHERE id_composicion = %s", (id,))]
    form = ComposicionForm(data=datos)
    form.id_arquetipo.choices = [(a["id_arquetipo"], a["nombre"]) for a in consultar("SELECT * FROM arquetipos")]
    form.heroes.choices = opciones_heroes()

    if form.validate_on_submit():
        if len(form.heroes.data) > 5:
            form.heroes.errors.append("Una composición 5v5 tiene máximo 5 héroes.")
        else:
            imagen, nueva = procesar_imagen(form, fila, "composiciones", "comp")
            valores = (form.nombre.data.strip(), form.id_arquetipo.data, form.descripcion.data,
                       form.como_jugar.data or None, imagen)
            # Transacción: la composición y sus héroes se guardan juntos o no se guarda nada
            if fila:
                operaciones = [
                    ("UPDATE composiciones SET nombre=%s, id_arquetipo=%s, descripcion=%s, como_jugar=%s, "
                     "imagen=%s WHERE id_composicion=%s", valores + (id,)),
                    ("DELETE FROM composicion_heroe WHERE id_composicion = %s", (id,)),
                ] + [("INSERT INTO composicion_heroe (id_composicion, id_heroe) VALUES (%s, %s)", (id, h))
                     for h in form.heroes.data]
            else:
                operaciones = [
                    ("INSERT INTO composiciones (nombre, id_arquetipo, descripcion, como_jugar, imagen) "
                     "VALUES (%s,%s,%s,%s,%s)", valores),
                ] + [("INSERT INTO composicion_heroe (id_composicion, id_heroe) VALUES (LAST_INSERT_ID(), %s)", (h,))
                     for h in form.heroes.data]
            if guardar(operaciones, "Composición guardada.", nueva, fila and fila["imagen"], "composiciones"):
                return redirect(url_for("admin.composiciones"))

    return formulario(form, "Editar composición" if fila else "Nueva composición", url_for("admin.composiciones"))


bp.add_url_rule("/composiciones/nueva", "composicion_nueva", composicion_editar, methods=["GET", "POST"])


@bp.route("/composiciones/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def composicion_eliminar(id):
    eliminar("DELETE FROM composiciones WHERE id_composicion = %s", id, "Composición eliminada.")
    return redirect(url_for("admin.composiciones"))


# =============================== MAPAS ===============================
@bp.route("/mapas")
@admin_requerido
def mapas():
    filas = consultar("SELECT m.id_mapa AS id, m.nombre, m.modo, COUNT(p.id_posicionamiento) AS posiciones "
                      "FROM mapas m LEFT JOIN posicionamientos p ON p.id_mapa = m.id_mapa "
                      "GROUP BY m.id_mapa, m.nombre, m.modo ORDER BY m.modo, m.nombre")
    return render_template(
        "admin/tabla.html", titulo="Mapas", filas=filas,
        columnas=[("Mapa", "nombre"), ("Modo", "modo"), ("Héroes posicionados", "posiciones")],
        url_nuevo=url_for("admin.mapa_nuevo"), editar="admin.mapa_editar", borrar="admin.mapa_eliminar",
        extras=[("Posicionamiento", "admin.posicionamientos", "fa-location-crosshairs")])


@bp.route("/mapas/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def mapa_editar(id=None):
    fila = obtener("SELECT * FROM mapas WHERE id_mapa = %s", id) if id else None
    form = MapaForm(data=datos_form(fila))
    if form.validate_on_submit():
        imagen, nueva = procesar_imagen(form, fila, "mapas", "mapa")
        valores = (form.nombre.data.strip(), form.modo.data, form.descripcion.data or None, imagen)
        if fila:
            sql, valores = ("UPDATE mapas SET nombre=%s, modo=%s, descripcion=%s, imagen=%s WHERE id_mapa=%s",
                            valores + (id,))
        else:
            sql = "INSERT INTO mapas (nombre, modo, descripcion, imagen) VALUES (%s,%s,%s,%s)"
        if guardar([(sql, valores)], "Mapa guardado.", nueva, fila and fila["imagen"], "mapas"):
            return redirect(url_for("admin.mapas"))
    return formulario(form, "Editar mapa" if fila else "Nuevo mapa", url_for("admin.mapas"))


bp.add_url_rule("/mapas/nuevo", "mapa_nuevo", mapa_editar, methods=["GET", "POST"])


@bp.route("/mapas/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def mapa_eliminar(id):
    eliminar("DELETE FROM mapas WHERE id_mapa = %s", id, "Mapa eliminado.")
    return redirect(url_for("admin.mapas"))


@bp.route("/mapas/<int:id>/posicionamiento")
@admin_requerido
def posicionamientos(id):
    mapa = obtener("SELECT id_mapa, nombre FROM mapas WHERE id_mapa = %s", id)
    filas = consultar("SELECT p.id_posicionamiento AS id, h.nombre, p.efectividad, p.zona FROM posicionamientos p "
                      "JOIN heroes h ON h.id_heroe = p.id_heroe WHERE p.id_mapa = %s "
                      "ORDER BY p.efectividad DESC, h.nombre", (id,))
    return render_template(
        "admin/tabla.html", titulo=f"Posicionamiento en {mapa['nombre']}", filas=filas,
        columnas=[("Héroe", "nombre"), ("Efectividad", "efectividad"), ("Zona", "zona")],
        url_nuevo=url_for("admin.posicionamiento_nuevo", id_mapa=id), editar="admin.posicionamiento_editar",
        borrar="admin.posicionamiento_eliminar", volver=url_for("admin.mapas"))


@bp.route("/posicionamiento/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def posicionamiento_editar(id=None, id_mapa=None):
    fila = obtener("SELECT * FROM posicionamientos WHERE id_posicionamiento = %s", id) if id else None
    id_mapa = fila["id_mapa"] if fila else id_mapa
    mapa = obtener("SELECT nombre FROM mapas WHERE id_mapa = %s", id_mapa)
    form = PosicionamientoForm(data=fila)
    form.id_heroe.choices = opciones_heroes()
    if form.validate_on_submit():
        valores = (form.id_heroe.data, form.efectividad.data, form.zona.data.strip(), form.explicacion.data)
        if fila:
            sql, valores = ("UPDATE posicionamientos SET id_heroe=%s, efectividad=%s, zona=%s, explicacion=%s "
                            "WHERE id_posicionamiento=%s", valores + (id,))
        else:
            sql, valores = ("INSERT INTO posicionamientos (id_heroe, efectividad, zona, explicacion, id_mapa) "
                            "VALUES (%s,%s,%s,%s,%s)", valores + (id_mapa,))
        if guardar([(sql, valores)], "Posicionamiento guardado."):
            return redirect(url_for("admin.posicionamientos", id=id_mapa))
    return formulario(form, f"Posicionamiento en {mapa['nombre']}",
                      url_for("admin.posicionamientos", id=id_mapa), False)


bp.add_url_rule("/mapas/<int:id_mapa>/posicionamiento/nuevo", "posicionamiento_nuevo", posicionamiento_editar,
                methods=["GET", "POST"])


@bp.route("/posicionamiento/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def posicionamiento_eliminar(id):
    fila = obtener("SELECT id_mapa FROM posicionamientos WHERE id_posicionamiento = %s", id)
    eliminar("DELETE FROM posicionamientos WHERE id_posicionamiento = %s", id, "Posicionamiento eliminado.")
    return redirect(url_for("admin.posicionamientos", id=fila["id_mapa"]))


# =============================== PARCHES ===============================
@bp.route("/parches")
@admin_requerido
def parches():
    filas = consultar("SELECT p.id_parche AS id, p.temporada, p.titulo, p.tipo, p.fecha, COUNT(c.id_cambio) AS cambios "
                      "FROM parches p LEFT JOIN cambios_parche c ON c.id_parche = p.id_parche "
                      "GROUP BY p.id_parche, p.temporada, p.titulo, p.tipo, p.fecha ORDER BY p.fecha DESC")
    return render_template(
        "admin/tabla.html", titulo="Parches de balance", filas=filas,
        columnas=[("Temp.", "temporada"), ("Título", "titulo"), ("Tipo", "tipo"), ("Fecha", "fecha"),
                  ("Cambios", "cambios")],
        url_nuevo=url_for("admin.parche_nuevo"), editar="admin.parche_editar", borrar="admin.parche_eliminar",
        extras=[("Cambios", "admin.cambios", "fa-scale-balanced")])


@bp.route("/parches/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def parche_editar(id=None):
    fila = obtener("SELECT * FROM parches WHERE id_parche = %s", id) if id else None
    form = ParcheForm(data=fila)
    if form.validate_on_submit():
        valores = (form.temporada.data, form.titulo.data.strip(), form.tipo.data, form.fecha.data,
                   form.resumen_meta.data or None)
        if fila:
            sql, valores = ("UPDATE parches SET temporada=%s, titulo=%s, tipo=%s, fecha=%s, resumen_meta=%s "
                            "WHERE id_parche=%s", valores + (id,))
        else:
            sql = "INSERT INTO parches (temporada, titulo, tipo, fecha, resumen_meta) VALUES (%s,%s,%s,%s,%s)"
        if guardar([(sql, valores)], "Parche guardado."):
            return redirect(url_for("admin.parches"))
    return formulario(form, "Editar parche" if fila else "Nuevo parche", url_for("admin.parches"), False)


bp.add_url_rule("/parches/nuevo", "parche_nuevo", parche_editar, methods=["GET", "POST"])


@bp.route("/parches/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def parche_eliminar(id):
    eliminar("DELETE FROM parches WHERE id_parche = %s", id, "Parche eliminado junto con sus cambios.")
    return redirect(url_for("admin.parches"))


@bp.route("/parches/<int:id>/cambios")
@admin_requerido
def cambios(id):
    parche = obtener("SELECT id_parche, titulo FROM parches WHERE id_parche = %s", id)
    filas = consultar("SELECT c.id_cambio AS id, h.nombre AS heroe, c.habilidad, c.detalle, c.tipo "
                      "FROM cambios_parche c LEFT JOIN heroes h ON h.id_heroe = c.id_heroe "
                      "WHERE c.id_parche = %s ORDER BY h.nombre", (id,))
    return render_template(
        "admin/tabla.html", titulo=parche["titulo"], filas=filas,
        columnas=[("Héroe", "heroe"), ("Habilidad", "habilidad"), ("Cambio", "detalle"), ("Tipo", "tipo")],
        url_nuevo=url_for("admin.cambio_nuevo", id_parche=id), editar="admin.cambio_editar",
        borrar="admin.cambio_eliminar", volver=url_for("admin.parches"))


@bp.route("/cambios/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def cambio_editar(id=None, id_parche=None):
    fila = obtener("SELECT * FROM cambios_parche WHERE id_cambio = %s", id) if id else None
    id_parche = fila["id_parche"] if fila else id_parche
    obtener("SELECT id_parche FROM parches WHERE id_parche = %s", id_parche)
    form = CambioForm(data=fila)
    form.id_heroe.choices = opciones_heroes(con_ninguno=True)
    if fila and fila["id_heroe"] is None and not form.is_submitted():
        form.id_heroe.data = 0
    if form.validate_on_submit():
        valores = (form.id_heroe.data or None, form.habilidad.data or None, form.detalle.data.strip(), form.tipo.data)
        if fila:
            sql, valores = ("UPDATE cambios_parche SET id_heroe=%s, habilidad=%s, detalle=%s, tipo=%s "
                            "WHERE id_cambio=%s", valores + (id,))
        else:
            sql, valores = ("INSERT INTO cambios_parche (id_heroe, habilidad, detalle, tipo, id_parche) "
                            "VALUES (%s,%s,%s,%s,%s)", valores + (id_parche,))
        if guardar([(sql, valores)], "Cambio guardado."):
            return redirect(url_for("admin.cambios", id=id_parche))
    return formulario(form, "Cambio de balance", url_for("admin.cambios", id=id_parche), False)


bp.add_url_rule("/parches/<int:id_parche>/cambios/nuevo", "cambio_nuevo", cambio_editar, methods=["GET", "POST"])


@bp.route("/cambios/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def cambio_eliminar(id):
    fila = obtener("SELECT id_parche FROM cambios_parche WHERE id_cambio = %s", id)
    eliminar("DELETE FROM cambios_parche WHERE id_cambio = %s", id, "Cambio eliminado.")
    return redirect(url_for("admin.cambios", id=fila["id_parche"]))


# =============================== NOVEDADES ===============================
@bp.route("/novedades")
@admin_requerido
def novedades():
    filas = consultar("SELECT id_novedad AS id, temporada, categoria, titulo, fecha, "
                      "IF(destacado, 'Sí', 'No') AS destacado FROM novedades ORDER BY fecha DESC")
    return render_template(
        "admin/tabla.html", titulo="Novedades de temporada", filas=filas,
        columnas=[("Temp.", "temporada"), ("Categoría", "categoria"), ("Título", "titulo"),
                  ("Fecha", "fecha"), ("Destacada", "destacado")],
        url_nuevo=url_for("admin.novedad_nueva"), editar="admin.novedad_editar", borrar="admin.novedad_eliminar")


@bp.route("/novedades/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def novedad_editar(id=None):
    fila = obtener("SELECT * FROM novedades WHERE id_novedad = %s", id) if id else None
    form = NovedadForm(data=datos_form(fila))
    form.id_heroe.choices = opciones_heroes(con_ninguno=True)
    if fila and fila["id_heroe"] is None and not form.is_submitted():
        form.id_heroe.data = 0
    if form.validate_on_submit():
        imagen, nueva = procesar_imagen(form, fila, "novedades", "nov")
        valores = (form.temporada.data, form.categoria.data, form.titulo.data.strip(), form.contenido.data,
                   form.id_heroe.data or None, imagen, form.fecha.data, int(form.destacado.data))
        if fila:
            sql, valores = ("UPDATE novedades SET temporada=%s, categoria=%s, titulo=%s, contenido=%s, id_heroe=%s, "
                            "imagen=%s, fecha=%s, destacado=%s WHERE id_novedad=%s", valores + (id,))
        else:
            sql = ("INSERT INTO novedades (temporada, categoria, titulo, contenido, id_heroe, imagen, fecha, destacado) "
                   "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)")
        if guardar([(sql, valores)], "Novedad guardada.", nueva, fila and fila["imagen"], "novedades"):
            return redirect(url_for("admin.novedades"))
    return formulario(form, "Editar novedad" if fila else "Nueva novedad", url_for("admin.novedades"))


bp.add_url_rule("/novedades/nueva", "novedad_nueva", novedad_editar, methods=["GET", "POST"])


@bp.route("/novedades/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def novedad_eliminar(id):
    eliminar("DELETE FROM novedades WHERE id_novedad = %s", id, "Novedad eliminada.")
    return redirect(url_for("admin.novedades"))


# =============================== GUÍAS ===============================
@bp.route("/guias")
@admin_requerido
def guias():
    filas = consultar("SELECT id_guia AS id, titulo, categoria, nivel, orden FROM guias ORDER BY orden")
    return render_template(
        "admin/tabla.html", titulo="Guías de macro game", filas=filas,
        columnas=[("Título", "titulo"), ("Categoría", "categoria"), ("Nivel", "nivel"), ("Orden", "orden")],
        url_nuevo=url_for("admin.guia_nueva"), editar="admin.guia_editar", borrar="admin.guia_eliminar")


@bp.route("/guias/<int:id>/editar", methods=["GET", "POST"])
@admin_requerido
def guia_editar(id=None):
    fila = obtener("SELECT * FROM guias WHERE id_guia = %s", id) if id else None
    form = GuiaForm(data=fila)
    if form.validate_on_submit():
        valores = (form.titulo.data.strip(), form.categoria.data, form.nivel.data, form.contenido.data,
                   form.orden.data or 0)
        if fila:
            sql, valores = ("UPDATE guias SET titulo=%s, categoria=%s, nivel=%s, contenido=%s, orden=%s "
                            "WHERE id_guia=%s", valores + (id,))
        else:
            sql = "INSERT INTO guias (titulo, categoria, nivel, contenido, orden) VALUES (%s,%s,%s,%s,%s)"
        if guardar([(sql, valores)], "Guía guardada."):
            return redirect(url_for("admin.guias"))
    return formulario(form, "Editar guía" if fila else "Nueva guía", url_for("admin.guias"), False)


bp.add_url_rule("/guias/nueva", "guia_nueva", guia_editar, methods=["GET", "POST"])


@bp.route("/guias/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def guia_eliminar(id):
    eliminar("DELETE FROM guias WHERE id_guia = %s", id, "Guía eliminada.")
    return redirect(url_for("admin.guias"))


# =============================== USUARIOS ===============================
@bp.route("/usuarios")
@admin_requerido
def usuarios():
    filas = consultar("SELECT u.id_usuario AS id, u.battletag, CONCAT(u.nombre, ' ', u.apellidos) AS nombre, "
                      "u.correo, r.nombre AS rol, DATE(u.fecha_registro) AS registro FROM usuarios u "
                      "JOIN roles r ON r.id_rol = u.id_rol ORDER BY u.fecha_registro DESC")
    # La contraseña NUNCA se muestra, ni siquiera el hash
    return render_template(
        "admin/tabla.html", titulo="Usuarios", filas=filas,
        columnas=[("Battletag", "battletag"), ("Nombre", "nombre"), ("Correo", "correo"), ("Rol", "rol"),
                  ("Registro", "registro")],
        editar="admin.usuario_rol", borrar="admin.usuario_eliminar")


@bp.route("/usuarios/<int:id>/rol", methods=["GET", "POST"])
@admin_requerido
def usuario_rol(id):
    fila = obtener("SELECT id_usuario, battletag, id_rol FROM usuarios WHERE id_usuario = %s", id)
    form = RolUsuarioForm(data=fila)
    form.id_rol.choices = [(r["id_rol"], r["nombre"]) for r in consultar("SELECT * FROM roles")]
    if form.validate_on_submit():
        if id == session["idUser"]:
            flash("No puedes cambiar tu propio rol.", "warning")
        elif guardar([("UPDATE usuarios SET id_rol = %s WHERE id_usuario = %s", (form.id_rol.data, id))],
                     "Rol actualizado."):
            return redirect(url_for("admin.usuarios"))
    return formulario(form, f"Rol de {fila['battletag']}", url_for("admin.usuarios"), False)


@bp.route("/usuarios/<int:id>/eliminar", methods=["POST"])
@admin_requerido
def usuario_eliminar(id):
    if id == session["idUser"]:
        flash("No puedes eliminar tu propia cuenta desde aquí.", "warning")
    else:
        eliminar("DELETE FROM usuarios WHERE id_usuario = %s", id, "Usuario eliminado.")
    return redirect(url_for("admin.usuarios"))
