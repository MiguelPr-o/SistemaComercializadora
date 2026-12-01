"""
Crea los índices útiles y siembra la colección 'contadores' con el máximo folio
de cada serie (para generar folios consecutivos sin huecos).
Antes de crear un índice ÚNICO revisa que no existan duplicados.
Es idempotente: $max nunca baja un contador ya avanzado.
Uso:  python scripts\\crear_indices.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pymongo import ASCENDING, DESCENDING
from pymongo.collation import Collation
from pymongo.errors import PyMongoError

from app import config, db

# Collation sin distinción de mayúsculas: el login buscará el correo así (etapa 2)
SIN_MAYUSCULAS = Collation(locale="es", strength=2)

# (colección, claves, nombre, único, collation)
INDICES = [
    (config.COL_CLIENTES, [("cuenta.username", ASCENDING)], "ux_clientes_username", True, SIN_MAYUSCULAS),
    (config.COL_EMPLEADOS, [("cuenta.username", ASCENDING)], "ux_empleados_username", True, SIN_MAYUSCULAS),
    (config.COL_PRODUCTOS, [("sku", ASCENDING)], "ux_productos_sku", True, None),
    (config.COL_TIENDAS, [("nombre", ASCENDING)], "ux_tiendas_nombre", True, None),
    (config.COL_VENTAS, [("tienda.nombre", ASCENDING), ("fecha", DESCENDING)], "ix_ventas_tienda_fecha", False, None),
    (config.COL_VENTAS, [("cliente.correo", ASCENDING), ("fecha", DESCENDING)], "ix_ventas_cliente_fecha", False, None),
    (config.COL_VENTAS, [("comprobante.serie", ASCENDING), ("comprobante.folio", ASCENDING)],
     "ux_ventas_serie_folio", True, None),
    (config.COL_MOVIMIENTOS, [("tienda", ASCENDING), ("fecha", DESCENDING)], "ix_mov_tienda_fecha", False, None),
]


def hay_duplicados(base, coleccion, claves, sin_mayusculas):
    """Devuelve una lista (máx. 5) de valores duplicados para las claves dadas."""
    campos = [c for c, _ in claves]
    if len(campos) == 1:
        expr = {"$toLower": f"${campos[0]}"} if sin_mayusculas else f"${campos[0]}"
    else:
        expr = {c.replace(".", "_"): f"${c}" for c in campos}
    pipeline = [{"$group": {"_id": expr, "n": {"$sum": 1}}},
                {"$match": {"n": {"$gt": 1}}}, {"$limit": 5}]
    return list(base[coleccion].aggregate(pipeline))


def main():
    base = db.get_db()

    print("== Índices ==")
    for coleccion, claves, nombre, unico, collation in INDICES:
        opciones = {"name": nombre}
        if collation is not None:
            opciones["collation"] = collation
        if unico:
            dups = hay_duplicados(base, coleccion, claves, collation is not None)
            if dups:
                print(f"  OMITIDO {coleccion}.{nombre}: hay duplicados {dups}. "
                      "Corrígelos y vuelve a correr el script.")
                continue
            opciones["unique"] = True
        try:
            base[coleccion].create_index(claves, **opciones)
            print(f"  OK  {coleccion}.{nombre}{' (único)' if unico else ''}")
        except PyMongoError as exc:
            print(f"  ERROR {coleccion}.{nombre}: {exc}")

    print("\n== Contadores de folio (sembrados con el máximo actual por serie) ==")
    maximos = {}
    for fila in base[config.COL_VENTAS].aggregate(
            [{"$group": {"_id": "$comprobante.serie", "max": {"$max": "$comprobante.folio"}}}]):
        if fila["_id"] is not None:
            maximos[fila["_id"]] = int(fila["max"] or 0)
    # Las series configuradas que aún no tienen ventas empiezan en 0
    for serie in config.SERIE_POR_TIENDA.values():
        maximos.setdefault(serie, 0)

    for serie, maximo in sorted(maximos.items()):
        base[config.COL_CONTADORES].update_one(
            {"_id": f"folio:{serie}"}, {"$max": {"valor": maximo}}, upsert=True)
        actual = base[config.COL_CONTADORES].find_one({"_id": f"folio:{serie}"})["valor"]
        print(f"  serie {serie!r:8} máximo en ventas = {maximo:>6} | contador = {actual}")

    if not config.SERIE_POR_TIENDA:
        print("\n  Nota: SERIE_POR_TIENDA está vacío. Define la serie de la tienda en línea "
              "en app/config.py y vuelve a correr este script.")


if __name__ == "__main__":
    main()