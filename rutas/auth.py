"""Rutas de autenticación: registro, login, logout y perfil."""
from flask import Blueprint, render_template, redirect, url_for, flash, session, request
from werkzeug.security import generate_password_hash, check_password_hash

from db import consultar, ejecutar, ErrorBD, ErrorIntegridad
from decoradores import login_requerido
from formularios import Registro, Login

bp = Blueprint("auth", __name__)


@bp.route("/formulario", methods=["GET", "POST"])  # ruta de registro
def registro():
    formR = Registro()

    if formR.validate_on_submit():
        # La contraseña se guarda como hash, nunca en texto plano
        password = generate_password_hash(formR.rPass.data)
        try:
            ejecutar(
                "INSERT INTO usuarios (battletag, nombre, apellidos, correo, pass_hash, id_rol) "
                "VALUES (%s, %s, %s, %s, %s, (SELECT id_rol FROM roles WHERE nombre = 'usuario'))",
                (formR.rBattletag.data.strip(), formR.rNombre.data.strip(),
                 formR.rApellidos.data.strip(), formR.rCorreo.data.strip().lower(), password))
            flash("Cuenta creada. ¡Bienvenido, Héroe! Ya puedes iniciar sesión.", "success")
            return redirect(url_for("auth.login"))
        except ErrorIntegridad:
            formR.rCorreo.errors.append("Este correo ya está registrado.")
        except ErrorBD as e:
            flash(str(e), "danger")
    elif request.method == "POST":
        flash("Revisa los campos marcados en rojo.", "warning")

    return render_template("formulario.html", form=formR)


# ruta login
@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("idUser"):
        return redirect(url_for("auth.perfil"))

    formL = Login()
    if formL.validate_on_submit():
        logUser = formL.lUser.data.strip().lower()
        logPass = formL.lPass.data
        try:
            # Consulta parametrizada: antes se concatenaba {logUser} y era vulnerable a SQL Injection
            resLogin = consultar(
                "SELECT u.id_usuario, u.nombre, u.battletag, u.correo, u.pass_hash, u.activo, r.nombre AS rol "
                "FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.correo = %s",
                (logUser,), uno=True)
        except ErrorBD as e:
            flash(str(e), "danger")
            return render_template("login.html", form=formL)

        if resLogin and resLogin["activo"] and check_password_hash(resLogin["pass_hash"], logPass):
            session.clear()
            session.permanent = True
            session["idUser"] = resLogin["id_usuario"]
            session["nameUser"] = resLogin["nombre"]
            session["battletag"] = resLogin["battletag"]
            session["emailUser"] = resLogin["correo"]
            session["rolUser"] = resLogin["rol"]
            flash(f"Bienvenido, {resLogin['battletag']}", "success")
            destino = request.args.get("next")
            # solo se permiten redirecciones internas
            if destino and destino.startswith("/") and not destino.startswith("//"):
                return redirect(destino)
            return redirect(url_for("publico.index"))
        # Mismo mensaje para correo o contraseña incorrectos (no revela cuál falló)
        flash("Correo o contraseña incorrectos.", "danger")

    return render_template("login.html", form=formL)


@bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada. ¡Nos vemos en la próxima partida!", "info")
    return redirect(url_for("auth.login"))


# ruta para perfil
@bp.route("/perfil")
@login_requerido
def perfil():
    usuario = consultar(
        "SELECT u.battletag, u.nombre, u.apellidos, u.correo, u.fecha_registro, r.nombre AS rol "
        "FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.id_usuario = %s",
        (session["idUser"],), uno=True)
    if not usuario:            # el usuario fue eliminado mientras tenía sesión
        session.clear()
        return redirect(url_for("auth.login"))
    return render_template("perfil.html", usuario=usuario)
