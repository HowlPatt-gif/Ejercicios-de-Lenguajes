"""Funciones de apoyo: validación y guardado de imágenes."""
import os
import uuid
from flask import current_app
from wtforms import ValidationError


def comprobar_img(max_size_MB=2):
    """Validador de WTForms: rechaza imágenes más pesadas que max_size_MB."""
    max_bytes = max_size_MB * 1024 * 1024

    def data_img_check(formulario, campo):
        archivo = campo.data
        if archivo and hasattr(archivo, "seek"):
            archivo.seek(0, os.SEEK_END)
            size = archivo.tell()          # antes decía tall()
            archivo.seek(0)
            if size > max_bytes:
                raise ValidationError(f"El archivo no debe superar los {max_size_MB} MB.")

    return data_img_check


def guardar_imagen(archivo, subcarpeta, prefijo):
    """
    Guarda la imagen con un nombre único (prefijo + uuid) dentro de
    static/img/<subcarpeta>/ y regresa el nombre del archivo.
    """
    _, extension = os.path.splitext(archivo.filename)
    extension = extension.lower().lstrip(".")
    nuevo_nombre = f"{prefijo}_{uuid.uuid4().hex[:10]}.{extension}"

    carpeta = os.path.join(current_app.config["CARPETA_IMAGENES"], subcarpeta)
    os.makedirs(carpeta, exist_ok=True)
    archivo.save(os.path.join(carpeta, nuevo_nombre))
    return nuevo_nombre


def eliminar_imagen(subcarpeta, nombre):
    """Borra una imagen anterior; si no existe, no pasa nada."""
    if not nombre:
        return
    ruta = os.path.join(current_app.config["CARPETA_IMAGENES"], subcarpeta, nombre)
    try:
        if os.path.isfile(ruta):
            os.remove(ruta)
    except OSError as e:
        current_app.logger.warning(f"No se pudo borrar {ruta}: {e}")
