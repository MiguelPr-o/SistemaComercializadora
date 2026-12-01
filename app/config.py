"""
Configuración central de la aplicación.
Todo lo que dependa de los datos reales de Atlas (nombres de colecciones,
códigos de canal, estatus, roles, series) vive aquí para ajustarlo en un solo lugar.
"""
import os
from dotenv import load_dotenv

# Carga las variables del archivo .env (la cadena de conexión solo vive ahí)
load_dotenv()

# ----------------------------------------------------------------------------
# Conexión y seguridad (valores tomados de .env)
# ----------------------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("DB_NAME", "ComercializadoraInteliPro_v2")
SECRET_KEY = os.getenv("SECRET_KEY")
TIMEOUT_MS = 5000                  # serverSelectionTimeoutMS: evita que la app se cuelgue
MINUTOS_SESION = 60

# ----------------------------------------------------------------------------
# Nombres de las colecciones (si en Atlas difieren, cámbialos aquí)
# ----------------------------------------------------------------------------
COL_PRODUCTOS = "productos"
COL_CLIENTES = "clientes"
COL_TIENDAS = "tiendas"
COL_EMPLEADOS = "empleados"
COL_VENTAS = "ventas"
COL_EVALUACIONES = "evaluaciones"                  # la app NO la usa
COL_MOVIMIENTOS = "movimientos_inventario"
COL_CONTADORES = "contadores"                      # la agrega la app (folios)
COL_ESTADISTICAS = "estadisticas"                  # la agrega la app (snapshots)

COLECCIONES_MODELO = (COL_PRODUCTOS, COL_CLIENTES, COL_TIENDAS, COL_EMPLEADOS,
                      COL_VENTAS, COL_EVALUACIONES, COL_MOVIMIENTOS)

# ----------------------------------------------------------------------------
# Reglas de negocio
# ----------------------------------------------------------------------------
CANAL_FISICO = "F"                 # confirmado en los datos
CANAL_LINEA = "L"                  # SUPUESTO: verificar con scripts/diagnostico.py
ESTATUS_VENTA_VALIDA = "Completada"   # SUPUESTO: verificar con diagnostico.py
TASA_IMPUESTO = 0.043              # 4.3 %
TIPO_MOV_SALIDA_VENTA = "Salida"   # SUPUESTO: verificar con diagnostico.py
FORMA_PAGO_TARJETA = "Tarjeta de Crédito"   # SUPUESTO: verificar con diagnostico.py

# Tienda que atiende las compras en línea (por NOMBRE).
# None = usar la primera con en_linea = true.
TIENDA_LINEA = "InteliPro Online"

# Serie del comprobante por tienda, ej. {"InteliPro CDMX": "F4"}.
# Para la tienda en línea define aquí su serie (ej. {"InteliPro Online": "L1"}).
SERIE_POR_TIENDA = {"InteliPro Online": "L10"}

# ----------------------------------------------------------------------------
# Roles (se comparan por TEXTO de cuenta.rol, sin acentos ni mayúsculas)
# ----------------------------------------------------------------------------
ROL_CLIENTE = "Clientes"
ROL_GERENTE = "Gerente de tienda"
ROL_ADMIN = "Personal administrativo"

# ----------------------------------------------------------------------------
# Login
# ----------------------------------------------------------------------------
HASH_RELLENO = "hash_seguro_123"   # relleno de la migración: NO es un hash real
MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 15

# ----------------------------------------------------------------------------
# Transacciones
# ----------------------------------------------------------------------------
# True  -> pymongo start_session + with_transaction (Atlas M0 sí las soporta)
# False -> escrituras secuenciales con compensación manual
USAR_TRANSACCIONES = True

# ----------------------------------------------------------------------------
# Catálogo
# ----------------------------------------------------------------------------
PRODUCTOS_POR_PAGINA = 12
UMBRAL_ULTIMAS_PIEZAS = 5          # existencia <= umbral => "Últimas piezas"

# Módulos de app/routes que se registran automáticamente si existen
MODULOS_RUTAS = ("auth_rutas", "tienda", "carrito", "dashboard")