"""
Capa de acceso a datos.
- Todas las consultas son PARAMETRIZADAS (%s) para evitar SQL Injection.
- Las escrituras usan commit/rollback para respetar ACID.
- Los errores se convierten en excepciones propias que las rutas atrapan
  (programación defensiva: el servidor nunca se cae por un error de BD).
"""
from flask import current_app
from flask_mysqldb import MySQL
import MySQLdb

database = MySQL()


class ErrorBD(Exception):
    """Error genérico de base de datos (conexión, sintaxis, etc.)."""


class ErrorIntegridad(ErrorBD):
    """Violación de UNIQUE o de llave foránea (ej. correo repetido)."""


def consultar(sql, params=(), uno=False):
    """Ejecuta un SELECT y regresa una fila (uno=True) o una lista de filas."""
    try:
        cursor = database.connection.cursor()
        cursor.execute(sql, tuple(params))
        resultado = cursor.fetchone() if uno else list(cursor.fetchall())
        cursor.close()
        return resultado
    except MySQLdb.Error as e:
        current_app.logger.error(f"Error al consultar: {e}")
        raise ErrorBD("No se pudo leer la información de la base de datos.") from e


def ejecutar(sql, params=()):
    """Ejecuta un INSERT/UPDATE/DELETE en una transacción. Regresa el id insertado."""
    return transaccion([(sql, params)])


def transaccion(operaciones):
    """
    Ejecuta varias sentencias como UNA sola transacción (todo o nada).
    operaciones: lista de tuplas (sql, params).
    Si alguna falla se hace rollback y no queda nada a medias (Atomicidad).
    """
    conexion = database.connection
    cursor = conexion.cursor()
    try:
        ultimo_id = None
        for sql, params in operaciones:
            cursor.execute(sql, tuple(params))
            ultimo_id = cursor.lastrowid or ultimo_id
        conexion.commit()
        return ultimo_id
    except MySQLdb.IntegrityError as e:
        conexion.rollback()
        current_app.logger.warning(f"Error de integridad: {e}")
        raise ErrorIntegridad("El registro ya existe o está relacionado con otros datos.") from e
    except MySQLdb.Error as e:
        conexion.rollback()
        current_app.logger.error(f"Error al escribir: {e}")
        raise ErrorBD("No se pudo guardar la información.") from e
    finally:
        cursor.close()
