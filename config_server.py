"""
Configuración central de Overwatch Protocol.
Los datos sensibles (contraseña de la BD, SECRET_KEY) se leen de variables de
entorno o de un archivo .env que NO se sube a GitHub (ver .gitignore).
"""
import os
from datetime import timedelta

try:
    # python-dotenv carga el archivo .env si existe
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Seguridad de sesiones y tokens CSRF de Flask-WTF
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-el-archivo-env")
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
    SESSION_COOKIE_HTTPONLY = True

    # Conexión a MariaDB / MySQL (flask_mysqldb)
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "overwatch_protocol")
    MYSQL_CHARSET = "utf8mb4"
    MYSQL_CURSORCLASS = "DictCursor"   # filas como diccionarios: fila["nombre"]

    # Subida de imágenes
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024          # límite duro de Flask: 4 MB
    CARPETA_IMAGENES = os.path.join(BASE_DIR, "static", "img")
    EXTENSIONES_IMAGEN = ["jpg", "jpeg", "png", "webp"]

    TEMPORADA_ACTUAL = 5
