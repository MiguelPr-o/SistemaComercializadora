"""
Imprime los valores reales que necesita config.py para confirmarlos.
Copia TODA la salida y pégala en la sección 14 del prompt.
Uso:  python scripts\\diagnostico.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config, db


def titulo(texto):
    print(f"\n=== {texto} ===")


def distintos(base, coleccion, campo):
    """Valores distintos de un campo (admite rutas como 'cuenta.rol') con su frecuencia."""
    pipeline = [{"$group": {"_id": f"${campo}", "n": {"$sum": 1}}}, {"$sort": {"_id": 1}}]
    return list(base[coleccion].aggregate(pipeline))


def mostrar_distintos(base, coleccion, campo, unidad="documentos"):
    titulo(f"{coleccion}.{campo}")
    for fila in distintos(base, coleccion, campo):
        print(f"  {fila['_id']!r}: {fila['n']} {unidad}")


def main():
    base = db.get_db()

    mostrar_distintos(base, config.COL_VENTAS, "canal", "ventas")
    mostrar_distintos(base, config.COL_VENTAS, "estatus", "ventas")
    mostrar_distintos(base, config.COL_VENTAS, "forma_pago", "ventas")
    mostrar_distintos(base, config.COL_MOVIMIENTOS, "tipo_movimiento", "movimientos")
    mostrar_distintos(base, config.COL_CLIENTES, "cuenta.rol", "clientes")
    mostrar_distintos(base, config.COL_EMPLEADOS, "cuenta.rol", "empleados")
    mostrar_distintos(base, config.COL_EMPLEADOS, "puesto.nombre", "empleados")
    mostrar_distintos(base, config.COL_PRODUCTOS, "categoria", "productos")

    titulo("Tiendas con en_linea = true")
    en_linea = list(base[config.COL_TIENDAS].find({"en_linea": True}, {"_id": 0, "inventario": 0}))
    print(f"  Total: {len(en_linea)}")
    for t in en_linea:
        print(f"  {t}")

    titulo("Tiendas: zona, comisión, gerente y tamaño del inventario")
    for t in base[config.COL_TIENDAS].find({}, {"_id": 0}).sort("nombre", 1):
        print(f"  {t.get('nombre')!r:28} zona={t.get('ubicacion', {}).get('zona')!r:10} "
              f"comision={t.get('ubicacion', {}).get('comision_pct')!r:5} "
              f"gerente={t.get('gerente', {}).get('correo')!r} "
              f"en_linea={t.get('en_linea')!r} activa={t.get('activa')!r} "
              f"inventario={len(t.get('inventario', []))} productos")

    titulo("¿tiendas.nombre es único? (duplicados)")
    dups = list(base[config.COL_TIENDAS].aggregate([
        {"$group": {"_id": "$nombre", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}]))
    print("  Sí, es único." if not dups else f"  NO es único: {dups}")

    titulo("Serie de comprobante por tienda y canal (repr para ver espacios)")
    filas = base[config.COL_VENTAS].aggregate([
        {"$group": {"_id": {"tienda": "$tienda.nombre", "canal": "$canal",
                            "serie": "$comprobante.serie"},
                    "ventas": {"$sum": 1}, "max_folio": {"$max": "$comprobante.folio"}}},
        {"$sort": {"_id.tienda": 1, "_id.canal": 1}}])
    for f in filas:
        i = f["_id"]
        print(f"  tienda={i['tienda']!r} canal={i['canal']!r} serie={i['serie']!r} "
              f"ventas={f['ventas']} max_folio={f['max_folio']!r}")

    titulo("Máximo folio por serie (para sembrar 'contadores')")
    for f in base[config.COL_VENTAS].aggregate([
            {"$group": {"_id": "$comprobante.serie", "max": {"$max": "$comprobante.folio"}}},
            {"$sort": {"_id": 1}}]):
        print(f"  serie {f['_id']!r}: {f['max']!r}")

    titulo("Cuentas con contraseña de relleno (el login las rechazará)")
    for coleccion in (config.COL_CLIENTES, config.COL_EMPLEADOS):
        relleno = base[coleccion].count_documents({"cuenta.password_hash": config.HASH_RELLENO})
        total = base[coleccion].count_documents({})
        print(f"  {coleccion}: {relleno} de {total}")

    titulo("Ejemplo de venta (sin _id), para confirmar tipos de dato")
    ej = base[config.COL_VENTAS].find_one({}, {"_id": 0})
    print(f"  {ej}")


if __name__ == "__main__":
    main()