"""
Acceso a MongoDB Atlas.
Se crea UN solo MongoClient por proceso y se reutiliza (pymongo ya maneja
internamente su pool de conexiones). El navegador nunca toca la base.
"""
import re
import unicodedata

import certifi
from pymongo import MongoClient
from pymongo.errors import ConfigurationError

from app import config


class BaseDeDatosNoDisponible(Exception):
    """Se lanza cuando falta configuración o Atlas no responde."""


_cliente = None  # instancia única de MongoClient


# [REPORTE: conexión]
def get_cliente() -> MongoClient:
    """Devuelve el MongoClient único, creándolo la primera vez."""
    global _cliente
    if _cliente is None:
        if not config.MONGODB_URI:
            raise BaseDeDatosNoDisponible("Falta MONGODB_URI en el archivo .env")
        try:
            _cliente = MongoClient(
                config.MONGODB_URI,                      # cadena mongodb+srv desde .env
                serverSelectionTimeoutMS=config.TIMEOUT_MS,
                connectTimeoutMS=config.TIMEOUT_MS,
                tlsCAFile=certifi.where(),               # certificados confiables en Windows
                appname="InteliPro-Web",
            )
        except (ConfigurationError, ValueError) as exc:
            raise BaseDeDatosNoDisponible(f"Cadena de conexión inválida: {exc}") from exc
    return _cliente


def get_db():
    """Devuelve la base de datos ComercializadoraInteliPro."""
    return get_cliente()[config.DB_NAME]


def verificar_conexion() -> None:
    """Hace ping a Atlas; lanza excepción de pymongo si no responde."""
    get_cliente().admin.command("ping")


# ----------------------------------------------------------------------------
# Utilidades comunes
# ----------------------------------------------------------------------------
def normalizar(texto) -> str:
    """Minúsculas y sin acentos, para comparar roles, nombres, etc."""
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in texto if not unicodedata.combining(c)).strip().lower()


def slug(texto) -> str:
    """Convierte un texto en nombre de archivo seguro: 'Smartphones' -> 'smartphones'."""
    limpio = re.sub(r"[^a-z0-9]+", "_", normalizar(texto)).strip("_")
    return limpio or "generico"


def es_rol(valor, nombre_rol) -> bool:
    """Compara un rol guardado en la base contra el nombre configurado."""
    return normalizar(valor) == normalizar(nombre_rol)