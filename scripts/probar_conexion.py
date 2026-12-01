"""
Valida el .env, hace ping a Atlas, lista colecciones con conteos y revisa que
los documentos tengan la estructura esperada del modelo de 7 colecciones.
Uso (desde la raíz del proyecto):  python scripts\\probar_conexion.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pymongo.errors import PyMongoError

from app import config, db

# Conteos esperados (solo informativo; los demás se muestran sin comparar)
ESPERADOS = {config.COL_PRODUCTOS: 50, config.COL_CLIENTES: 100,
             config.COL_TIENDAS: 10, config.COL_EMPLEADOS: 30}

# Campos de primer nivel que debe tener cada colección
ESTRUCTURA = {
    config.COL_PRODUCTOS: ["sku", "nombre", "categoria", "precio", "activo"],
    config.COL_CLIENTES: ["nombre_completo", "correo", "cuenta", "activo"],
    config.COL_TIENDAS: ["nombre", "ubicacion", "gerente", "en_linea", "inventario"],
    config.COL_EMPLEADOS: ["nombre_completo", "correo", "tienda_asignada", "puesto", "cuenta"],
    config.COL_VENTAS: ["fecha", "canal", "estatus", "forma_pago", "cliente", "tienda",
                        "comprobante", "productos", "subtotal", "monto_total"],
    config.COL_MOVIMIENTOS: ["tienda", "producto", "tipo_movimiento", "cantidad", "fecha"],
}


def main() -> int:
    print("== Validando configuración (.env) ==")
    for nombre in ("MONGODB_URI", "DB_NAME", "SECRET_KEY"):
        valor = getattr(config, nombre)
        print(f"  {nombre:12}: {'OK' if valor else 'FALTA'}")
    if not config.MONGODB_URI:
        print("\nCrea el archivo .env a partir de .env.example y vuelve a intentar.")
        return 1

    print("\n== Ping a Atlas ==")
    try:
        db.verificar_conexion()
    except (PyMongoError, db.BaseDeDatosNoDisponible) as exc:
        print(f"  ERROR: {exc}")
        print("  Revisa usuario/contraseña y Network Access en Atlas (agrega tu IP).")
        return 1
    print("  Conexión exitosa.")

    base = db.get_db()
    existentes = set(base.list_collection_names())

    print(f"\n== Colecciones de {config.DB_NAME} ==")
    for nombre in sorted(existentes):
        total = base[nombre].count_documents({})
        esperado = ESPERADOS.get(nombre)
        marca = ""
        if esperado is not None:
            marca = "  (OK)" if esperado == total else f"  (esperado {esperado})"
        print(f"  {nombre:26} {total:>7}{marca}")

    faltantes = [c for c in config.COLECCIONES_MODELO if c not in existentes]
    if faltantes:
        print(f"\n  ATENCIÓN: faltan colecciones del modelo: {faltantes}")
        print("  Si tienen otro nombre en Atlas, ajusta los COL_* en app/config.py")
    else:
        print("\n  Las 7 colecciones del modelo están presentes.")

    print("\n== Estructura de los documentos ==")
    for coleccion, campos in ESTRUCTURA.items():
        doc = base[coleccion].find_one({}) if coleccion in existentes else None
        if doc is None:
            print(f"  {coleccion:26} sin documentos / no existe")
            continue
        faltan = [c for c in campos if c not in doc]
        print(f"  {coleccion:26} {'OK' if not faltan else 'faltan campos: ' + str(faltan)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())