import os
import secrets

clave = secrets.token_hex(64)

api_key = secrets.token_urlsafe(32)

print("Clave HEX 64:", clave)

print("Clave URLSAFE 64 bits:", api_key)