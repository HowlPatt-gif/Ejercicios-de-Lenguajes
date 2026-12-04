"""
OVERWATCH PROTOCOL - Servidor Flask
Punto de entrada: crea la app, conecta la BD, registra las rutas (blueprints)
y los manejadores de error.

Ejecutar:  python server.py   ->  http://0.0.0.0:8088
"""
from flask import Flask, render_template, session, flash, redirect, url_for, request
from flask_wtf.csrf import CSRFProtect, CSRFError
from markupsafe import Markup, escape
from werkzeug.security import generate_password_hash

from config_server import Config
from db import database, ErrorBD, ejecutar

# variables globales
app = Flask(__name__)
app.config.from_object(Config)

database.init_app(app)
csrf = CSRFProtect(app)

# Categorías del menú principal: (texto, endpoint, icono FontAwesome)
CATEGORIAS = [
    ("Héroes", "publico.heroes", "fa-user-ninja"),
    ("Composiciones", "publico.composiciones", "fa-people-group"),
    ("Posicionamiento", "publico.mapas", "fa-map-location-dot"),
    ("Novedades T5", "publico.novedades", "fa-bolt"),
]


# Con esto aseguramos que las categorías y la sesión estén en cada página
@app.context_processor
def datos_globales():
    return {
        "categorias_menu": CATEGORIAS,
        "es_admin": session.get("rolUser") == "admin",
        "temporada_actual": app.config["TEMPORADA_ACTUAL"],
    }


@app.template_filter("nl2br")
def nl2br(texto):
    """Convierte saltos de línea en <br> escapando el HTML (evita XSS)."""
    if not texto:
        return ""
    return Markup("<br>".join(escape(linea) for linea in str(texto).splitlines()))


# ---------------- Blueprints (rutas separadas por módulo) ----------------
from rutas.auth import bp as auth_bp          # noqa: E402
from rutas.publico import bp as publico_bp    # noqa: E402
from rutas.admin import bp as admin_bp        # noqa: E402

app.register_blueprint(auth_bp)
app.register_blueprint(publico_bp)
app.register_blueprint(admin_bp)


# ---------------- Manejo de errores (programación defensiva) ----------------
@app.errorhandler(ErrorBD)
def error_bd(e):
    flash(str(e) + " Revisa la conexión con MariaDB.", "danger")
    return render_template("errores/error.html", codigo=500,
                           mensaje="Tuvimos un problema con la base de datos."), 500


@app.errorhandler(CSRFError)
def error_csrf(e):
    flash("El formulario expiró, vuelve a intentarlo.", "warning")
    return redirect(request.referrer or url_for("publico.index"))


@app.errorhandler(403)
def prohibido(e):
    return render_template("errores/error.html", codigo=403,
                           mensaje="Solo los administradores pueden hacer esto."), 403


@app.errorhandler(404)
def no_encontrado(e):
    return render_template("errores/error.html", codigo=404,
                           mensaje="Esta zona del mapa no existe."), 404


@app.errorhandler(413)
def archivo_grande(e):
    flash("La imagen es demasiado grande (máximo 4 MB).", "danger")
    return redirect(request.referrer or url_for("publico.index"))


@app.errorhandler(500)
def error_interno(e):
    return render_template("errores/error.html", codigo=500,
                           mensaje="Algo salió mal en el servidor."), 500


# ---------------- Comando para crear un administrador ----------------
@app.cli.command("crear-admin")
def crear_admin():
    """Uso: flask --app server crear-admin"""
    import getpass
    correo = input("Correo: ").strip()
    battletag = input("Battletag (Nombre#1234): ").strip()
    contrasena = getpass.getpass("Contraseña (mín. 8): ")
    if len(contrasena) < 8:
        print("La contraseña es muy corta.")
        return
    try:
        ejecutar("INSERT INTO usuarios (battletag, nombre, apellidos, correo, pass_hash, id_rol) "
                 "VALUES (%s, %s, %s, %s, %s, (SELECT id_rol FROM roles WHERE nombre = 'admin'))",
                 (battletag, "Admin", "Overwatch Protocol", correo, generate_password_hash(contrasena)))
        print("Administrador creado.")
    except ErrorBD as e:
        print(f"Error: {e}")


if "__main__" == __name__:
    app.run(host="0.0.0.0", port=8088, debug=True)
