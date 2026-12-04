"""
Control de acceso basado en roles (RBAC).
- login_requerido: cualquier usuario con sesión (rol 'usuario' o 'admin').
- admin_requerido: solo el rol 'admin' puede crear, editar o eliminar.
"""
from functools import wraps
from flask import session, flash, redirect, url_for, request, abort


def login_requerido(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not session.get("idUser"):
            flash("El mundo está a la espera de más Héroes: inicia sesión para continuar.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return vista(*args, **kwargs)
    return envoltura


def admin_requerido(vista):
    @wraps(vista)
    @login_requerido
    def envoltura(*args, **kwargs):
        if session.get("rolUser") != "admin":
            abort(403)   # el usuario normal solo puede visualizar
        return vista(*args, **kwargs)
    return envoltura


# Nombre que se usaba en la primera versión del proyecto
validarSession = login_requerido
