"""
Genera datos de demostración para el modelo de 7 colecciones.
Crea: productos, tiendas (con inventario embebido), empleados, clientes,
ventas (con comprobante y productos embebidos), movimientos_inventario,
evaluaciones y contadores de folio.

Uso (desde la raíz del proyecto):
    python scripts/generar_datos.py                      # solo si las colecciones están vacías
    python scripts/generar_datos.py --reiniciar          # BORRA los documentos y regenera
    python scripts/generar_datos.py --reiniciar --ventas 5000 --semilla 7
"""
import argparse
import os
import random
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bson import ObjectId

from app import config, db

FECHA_INI = datetime(2025, 1, 1)
FECHA_FIN = datetime(2026, 11, 25)
AHORA = datetime.now(timezone.utc).replace(tzinfo=None)   # datetime UTC sin zona

# ---------------------------------------------------------------------------
# Catálogos de datos de ejemplo
# ---------------------------------------------------------------------------
NOMBRES = ["Salvador", "Leonardo", "Francisco", "María", "José", "Ana", "Luis", "Carmen",
           "Jorge", "Laura", "Miguel", "Patricia", "Carlos", "Sofía", "Fernando", "Daniela",
           "Ricardo", "Gabriela", "Alejandro", "Valeria", "Eduardo", "Mariana", "Héctor",
           "Paola", "Raúl", "Andrea", "Óscar", "Lucía", "Iván", "Fernanda"]
APELLIDOS = ["Bernal", "Rascón", "Solorio", "Hernández", "García", "Martínez", "López",
             "González", "Pérez", "Sánchez", "Ramírez", "Torres", "Flores", "Rivera",
             "Gómez", "Díaz", "Cruz", "Morales", "Reyes", "Ortiz", "Vargas", "Castillo",
             "Jiménez", "Ruiz", "Mendoza", "Aguilar", "Ybarra", "Cazares", "Nájera", "Salazar"]
DOMINIOS = ["gmail.com", "outlook.com", "yahoo.com", "corpfolder.com", "correo.mx"]

# (ciudad, estado, clave_estado, zona)
UBICACIONES = {
    "InteliPro CDMX": ("Ciudad de México - Centro", "Ciudad de México", "CMX", "Centro"),
    "InteliPro Monterrey": ("Monterrey - San Pedro", "Nuevo León", "NLE", "Norte"),
    "InteliPro Tijuana": ("Tijuana - Zona Río", "Baja California", "BCN", "Norte"),
    "InteliPro Guadalajara": ("Guadalajara - Providencia", "Jalisco", "JAL", "Centro"),
    "InteliPro Puebla": ("Puebla - Angelópolis", "Puebla", "PUE", "Centro"),
    "InteliPro Querétaro": ("Querétaro - Juriquilla", "Querétaro", "QUE", "Centro"),
    "InteliPro Mérida": ("Mérida - Norte", "Yucatán", "YUC", "Sur"),
    "InteliPro Cancún": ("Cancún - Zona Hotelera", "Quintana Roo", "ROO", "Sur"),
    "InteliPro León": ("León - Centro", "Guanajuato", "GUA", "Centro"),
    "InteliPro Online": ("Ciudad de México - Corporativo", "Ciudad de México", "CMX", "Centro"),
}
DIRECCIONES = ["Av. Juárez 15", "Blvd. Díaz Ordaz 230", "Av. Revolución 1020", "Av. Vallarta 4500",
               "Blvd. Atlixcáyotl 2301", "Av. Universidad 88", "Calle 60 #412", "Av. Tulum 105",
               "Blvd. López Mateos 710", "Torre Corporativa Piso 8"]
COMISION_POR_ZONA = {"Norte": 6.0, "Centro": 4.5, "Sur": 5.0}
TIENDA_EN_LINEA = "InteliPro Online"

PROVEEDORES = [
    ("Global Tech Importaciones S.A.", "Carlos Méndez", "5512345678", "ventas@globaltech.com"),
    ("Distribuidora Digital del Norte", "Rosa Treviño", "8187654321", "contacto@digitalnorte.mx"),
    ("Mayorista Electrónica Occidente", "Pedro Navarro", "3312349876", "pedidos@meoccidente.mx"),
    ("Importadora Pacífico S. de R.L.", "Lucía Ferrer", "6641239876", "info@impacifico.mx"),
    ("Tecno Abastos del Sureste", "Mario Canché", "9992345678", "ventas@tecnoabastos.mx"),
    ("Componentes y Accesorios MX", "Elena Ibarra", "4421238765", "hola@componentesmx.com"),
]
CAMPANIAS = [
    ("Hot Sale 2025", "Redes Sociales", datetime(2025, 5, 26), datetime(2025, 6, 3)),
    ("Buen Fin 2025", "Televisión", datetime(2025, 11, 14), datetime(2025, 11, 17)),
    ("Black Friday 2025", "Correo electrónico", datetime(2025, 11, 24), datetime(2025, 11, 30)),
    ("Regreso a Clases 2026", "Radio", datetime(2026, 8, 1), datetime(2026, 8, 31)),
    ("Hot Sale 2026", "Redes Sociales", datetime(2026, 5, 25), datetime(2026, 6, 2)),
]

# (categoría, nombre, precio)
PRODUCTOS = [
    ("Smartphones", "iPhone 15 Pro 256GB", 28000), ("Smartphones", "Samsung Galaxy S24 Ultra", 31999),
    ("Smartphones", "Google Pixel 8 Pro", 22999), ("Smartphones", "Xiaomi 14", 17999),
    ("Smartphones", "Motorola Edge 50 Pro", 12999), ("Smartphones", "OnePlus 12", 16999),
    ("Smartphones", "iPhone 14 128GB", 19999), ("Smartphones", "Samsung Galaxy A55", 8999),
    ("Smartphones", "Motorola Moto G84", 4999), ("Smartphones", "Xiaomi Redmi Note 13", 4299),
    ("Smartphones", "Honor Magic6 Lite", 5999), ("Smartphones", "Realme 12 Pro", 7499),
    ("Smartphones", "Nothing Phone (2)", 11999), ("Smartphones", "Samsung Galaxy Z Flip5", 21999),
    ("Laptops", "MacBook Air M2 13\"", 21999), ("Laptops", "MacBook Pro 14\" M3", 42999),
    ("Laptops", "Dell XPS 13", 29999), ("Laptops", "HP Pavilion 15", 13999),
    ("Laptops", "Lenovo ThinkPad E14", 15999), ("Laptops", "ASUS ROG Strix G16", 32999),
    ("Laptops", "Acer Aspire 5", 11999), ("Laptops", "Lenovo IdeaPad 3", 8999),
    ("Laptops", "HP Victus 16", 17999), ("Laptops", "MSI Modern 14", 14999),
    ("Laptops", "Dell Inspiron 15", 10999), ("Laptops", "ASUS Vivobook 15", 9999),
    ("Tablets", "iPad 10a Generación", 8999), ("Tablets", "iPad Air M1", 14999),
    ("Tablets", "iPad Pro 11\" M4", 26999), ("Tablets", "Samsung Galaxy Tab S9", 19999),
    ("Tablets", "Samsung Galaxy Tab A9", 5999), ("Tablets", "Lenovo Tab P12", 9999),
    ("Tablets", "Xiaomi Pad 6", 6499), ("Tablets", "Amazon Fire HD 10", 3499),
    ("Tablets", "Huawei MatePad 11", 5499), ("Tablets", "Microsoft Surface Go 4", 7999),
    ("Accesorios", "AirPods Pro 2", 5499), ("Accesorios", "Sony WH-1000XM5", 7499),
    ("Accesorios", "Apple Watch SE", 5299), ("Accesorios", "Cargador USB-C 65W", 899),
    ("Accesorios", "Power Bank 20000 mAh", 799), ("Accesorios", "Funda para laptop 15\"", 499),
    ("Accesorios", "Mouse Logitech MX Master 3S", 1999), ("Accesorios", "Teclado mecánico Redragon", 1299),
    ("Accesorios", "Monitor LG 24\"", 3299), ("Accesorios", "Webcam Logitech C920", 1099),
    ("Accesorios", "Memoria USB 128GB", 299), ("Accesorios", "Bocina JBL Flip 6", 2799),
    ("Accesorios", "SSD Externo 1TB", 2199), ("Accesorios", "Hub USB-C 7 en 1", 749),
]
COMENTARIOS = ["Excelente servicio y entrega rápida.", "Muy buena atención del vendedor.",
               "El producto llegó en perfecto estado.", "Podrían mejorar los tiempos de espera.",
               "Buen precio y garantía clara.", "Todo correcto, volvería a comprar.",
               "La tienda estaba limpia y ordenada.", "El proceso de pago fue sencillo."]
INDICADORES = [("Precio", "L", 10.0), ("Calidad", "T", 15.0), ("Atención", "L", 20.0),
               ("Tiempo de entrega", "T", 15.0)]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def sin_acentos(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def dinero(valor: float) -> float:
    return round(float(valor) + 0.0, 2)


def insertar_por_lotes(coleccion, documentos, tamano=1000):
    for i in range(0, len(documentos), tamano):
        coleccion.insert_many(documentos[i:i + tamano], ordered=False)


def nombre_completo(rng):
    return {"nombre": rng.choice(NOMBRES), "apellido_paterno": rng.choice(APELLIDOS),
            "apellido_materno": rng.choice(APELLIDOS)}


def texto_nombre(nc):
    return f"{nc['nombre']} {nc['apellido_paterno']} {nc['apellido_materno']}"


class GeneradorCorreos:
    """Correos únicos: nombre.apellido + consecutivo."""
    def __init__(self, rng):
        self.rng, self.n = rng, 0

    def nuevo(self, nc):
        self.n += 1
        base = f"{sin_acentos(nc['nombre']).lower()}.{sin_acentos(nc['apellido_paterno']).lower()}"
        return f"{base}{self.n}@{self.rng.choice(DOMINIOS)}"


def cuenta(correo, rol):
    return {"username": correo, "password_hash": config.HASH_RELLENO, "rol": rol,
            "intentos_fallidos": 0, "ultimo_acceso": None}


def telefono(rng):
    return rng.choice(["55", "81", "33", "664", "999"]) + "".join(str(rng.randint(0, 9)) for _ in range(8))[:8]


def rfc(rng):
    letras = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return ("".join(rng.choice(letras) for _ in range(4))
            + f"{rng.randint(60, 99)}{rng.randint(1, 12):02d}{rng.randint(1, 28):02d}"
            + "".join(rng.choice(letras + "0123456789") for _ in range(3)))


def fecha_al_azar(rng, inicio, fin):
    return inicio + timedelta(days=rng.randint(0, (fin - inicio).days))


# ---------------------------------------------------------------------------
# Generadores por colección
# ---------------------------------------------------------------------------
def generar_productos(rng):
    docs = []
    for i, (categoria, nombre, precio) in enumerate(PRODUCTOS, start=1):
        prov = rng.choice(PROVEEDORES)
        campanias = []
        if rng.random() < 0.4:
            c = rng.choice(CAMPANIAS)
            campanias.append({"nombre": c[0], "medio": c[1], "fecha_inicio": c[2], "fecha_fin": c[3]})
        sufijo = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(4))
        docs.append({
            "sku": f"SKU-PRO-{i}-{sufijo}",
            "nombre": nombre,
            "descripcion": f"{nombre}: producto de la categoría {categoria} con garantía de "
                           f"fabricante y soporte en tienda.",
            "categoria": categoria,
            "proveedor": {"razon_social": prov[0], "contacto": prov[1],
                          "telefono": prov[2], "correo": prov[3]},
            "unidad_medida": "Pieza",
            "costo": dinero(precio * rng.uniform(0.68, 0.78)),
            "precio": dinero(precio),
            "stock_minimo_def": 10,
            "activo": True,
            "campanias": campanias,
            "created_at": AHORA,
        })
    return docs


def generar_empleados(rng, correos, nombres_tiendas):
    """10 gerentes + 19 vendedores + 1 administrativo = 30 empleados."""
    empleados, gerentes, vendedores = [], {}, {}

    def crear(tienda, puesto, es_vendedor, rol):
        nc = nombre_completo(rng)
        correo = correos.nuevo(nc)
        emp = {"nombre_completo": nc, "correo": correo, "tienda_asignada": tienda,
               "puesto": {"nombre": puesto, "es_vendedor": es_vendedor},
               "cuenta": cuenta(correo, rol),
               "fecha_contratacion": fecha_al_azar(rng, datetime(2022, 1, 1), datetime(2024, 12, 31)),
               "activo": True, "created_at": AHORA}
        empleados.append(emp)
        return emp

    for idx, tienda in enumerate(nombres_tiendas):
        g = crear(tienda, "Gerente de tienda", False, config.ROL_GERENTE)
        gerentes[tienda] = {"nombre": texto_nombre(g["nombre_completo"]), "correo": g["correo"]}
        vendedores[tienda] = []
        if tienda != TIENDA_EN_LINEA:
            for _ in range(3 if idx == 0 else 2):
                v = crear(tienda, "Vendedor", True, "Vendedor")
                vendedores[tienda].append(texto_nombre(v["nombre_completo"]))
    crear(nombres_tiendas[0], "Personal administrativo", False, config.ROL_ADMIN)
    return empleados, gerentes, vendedores


def generar_clientes(rng, correos, n=100):
    ubicaciones = list(UBICACIONES.values())
    docs = []
    for _ in range(n):
        nc = nombre_completo(rng)
        correo = correos.nuevo(nc)
        ciudad, estado, clave, zona = rng.choice(ubicaciones)
        docs.append({
            "nombre_completo": nc, "correo": correo, "telefono": telefono(rng), "rfc": rfc(rng),
            "ubicacion": {"ciudad": ciudad, "estado": estado, "clave_estado": clave, "zona": zona},
            "cuenta": cuenta(correo, config.ROL_CLIENTE),
            "fecha_registro": fecha_al_azar(rng, datetime(2024, 1, 1), datetime(2025, 6, 30)),
            "activo": rng.random() > 0.03, "created_at": AHORA,
        })
    return docs


def generar_tiendas(rng, gerentes):
    docs = []
    for i, (nombre, (ciudad, estado, clave, zona)) in enumerate(UBICACIONES.items()):
        en_linea = nombre == TIENDA_EN_LINEA
        docs.append({
            "nombre": nombre, "direccion": DIRECCIONES[i], "telefono": telefono(rng),
            "ubicacion": {"ciudad": ciudad, "estado": estado, "clave_estado": clave, "zona": zona,
                          "comision_pct": 0.0 if en_linea else COMISION_POR_ZONA[zona]},
            "gerente": gerentes[nombre], "en_linea": en_linea, "activa": True,
            "fecha_apertura": fecha_al_azar(rng, datetime(2012, 1, 1), datetime(2020, 12, 31)),
            "inventario": [],           # se llena después de simular las ventas
            "created_at": AHORA,
        })
    return docs


def simular_ventas(rng, cantidad, productos, clientes, tiendas, vendedores):
    """Devuelve (ventas, movimientos_de_salida, vendido, ultima_fecha, evaluaciones)."""
    numero_tienda = {t["nombre"]: i for i, t in enumerate(tiendas, start=1)}
    pesos_tienda = [0.15 if t["en_linea"] else rng.uniform(0.6, 1.4) for t in tiendas]
    pesos_producto = [rng.uniform(0.2, 3.0) for _ in productos]
    dias = (FECHA_FIN - FECHA_INI).days

    borradores = []
    for _ in range(cantidad):
        borradores.append((FECHA_INI + timedelta(days=rng.randint(0, dias)),
                           rng.choices(tiendas, weights=pesos_tienda)[0]))
    borradores.sort(key=lambda b: b[0])          # folios consecutivos en orden cronológico

    folios, ventas, movimientos, evaluaciones = {}, [], [], []
    vendido, ultima_fecha = {}, {}

    for fecha, tienda in borradores:
        en_linea = tienda["en_linea"]
        canal = config.CANAL_LINEA if en_linea else config.CANAL_FISICO
        serie = f"{canal}{numero_tienda[tienda['nombre']]}"
        folios[serie] = folios.get(serie, 0) + 1
        cliente = rng.choice(clientes)

        # Entre 1 y 4 productos distintos
        elegidos = []
        while len(elegidos) < rng.choice([1, 1, 2, 2, 3, 4]):
            p = rng.choices(productos, weights=pesos_producto)[0]
            if p not in elegidos:
                elegidos.append(p)
        lineas = []
        for p in elegidos:
            cant = rng.choice([1, 1, 1, 2, 2, 3])
            lineas.append({"sku": p["sku"], "nombre": p["nombre"], "categoria": p["categoria"],
                           "cantidad": cant, "precio_unitario": p["precio"],
                           "subtotal": dinero(cant * p["precio"])})

        subtotal = dinero(sum(l["subtotal"] for l in lineas))
        impuesto = dinero(subtotal * config.TASA_IMPUESTO)
        vendedor = None if en_linea else rng.choice(vendedores[tienda["nombre"]])
        comision_pct = 0.0 if en_linea else tienda["ubicacion"]["comision_pct"]
        completada = rng.random() > 0.07
        forma = (rng.choice([config.FORMA_PAGO_TARJETA, "Tarjeta de Débito"]) if en_linea else
                 rng.choices(["Efectivo", config.FORMA_PAGO_TARJETA, "Tarjeta de Débito", "Transferencia"],
                             weights=[30, 35, 25, 10])[0])
        id_venta = ObjectId()

        ventas.append({
            "_id": id_venta, "fecha": fecha, "canal": canal,
            "estatus": config.ESTATUS_VENTA_VALIDA if completada else "Cancelada",
            "forma_pago": forma,
            "cliente": {"nombre": texto_nombre(cliente["nombre_completo"]),
                        "rfc": cliente["rfc"], "correo": cliente["correo"]},
            "tienda": {"nombre": tienda["nombre"], "zona": tienda["ubicacion"]["zona"]},
            "vendedor": vendedor,
            "comprobante": {"serie": serie, "folio": folios[serie], "fecha_emision": fecha},
            "productos": lineas, "subtotal": subtotal, "tasa_impuesto": config.TASA_IMPUESTO,
            "impuesto": impuesto, "comision_pct": comision_pct,
            "comision_monto": dinero(subtotal * comision_pct / 100),
            "monto_total": dinero(subtotal + impuesto), "created_at": AHORA,
        })

        if completada:
            for l in lineas:
                clave = (tienda["nombre"], l["sku"])
                vendido[clave] = vendido.get(clave, 0) + l["cantidad"]
                ultima_fecha[clave] = max(ultima_fecha.get(clave, fecha), fecha)
                movimientos.append({
                    "tienda": tienda["nombre"], "producto": {"sku": l["sku"], "nombre": l["nombre"]},
                    "tipo_movimiento": config.TIPO_MOV_SALIDA_VENTA, "cantidad": l["cantidad"],
                    "fecha": fecha, "created_at": AHORA, "folio_comprobante": f"{serie}-{folios[serie]}"})
            if rng.random() < 0.12:
                evaluaciones.append({
                    "venta_id": id_venta, "folio_comprobante": f"{serie}-{folios[serie]}",
                    "tienda": tienda["nombre"], "fecha": fecha + timedelta(days=rng.randint(1, 10)),
                    "comentario": rng.choice(COMENTARIOS),
                    "resultados": [{"indicador": i, "ambito": a, "ponderacion": p,
                                    "calificacion": rng.randint(1, 5)} for i, a, p in INDICADORES],
                    "created_at": AHORA})
    return ventas, movimientos, vendido, ultima_fecha, evaluaciones, folios


def llenar_inventarios(rng, tiendas, productos, vendido, ultima_fecha):
    """Llena tiendas.inventario y crea las entradas iniciales coherentes con las ventas."""
    entradas = []
    for t in tiendas:
        for p in productos:
            clave = (t["nombre"], p["sku"])
            ya_vendido = vendido.get(clave, 0)
            azar = rng.random()
            final = 0 if azar < 0.06 else rng.randint(1, 8) if azar < 0.16 else rng.randint(12, 200)
            if ya_vendido + final == 0:
                final = rng.randint(20, 100)
            t["inventario"].append({
                "sku": p["sku"], "producto": p["nombre"], "existencia": final,
                "stock_minimo": p["stock_minimo_def"],
                "fecha_actualiza": ultima_fecha.get(clave, FECHA_INI)})
            entradas.append({
                "tienda": t["nombre"], "producto": {"sku": p["sku"], "nombre": p["nombre"]},
                "tipo_movimiento": "Entrada", "cantidad": ya_vendido + final,
                "fecha": FECHA_INI, "created_at": AHORA})
    return entradas


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Genera datos de demostración.")
    parser.add_argument("--ventas", type=int, default=3000, help="número de ventas (def. 3000)")
    parser.add_argument("--semilla", type=int, default=2026, help="semilla aleatoria")
    parser.add_argument("--reiniciar", action="store_true", help="borra los documentos existentes")
    parser.add_argument("--si", action="store_true", help="omite la confirmación interactiva")
    args = parser.parse_args()

    base = db.get_db()
    colecciones = [config.COL_PRODUCTOS, config.COL_CLIENTES, config.COL_TIENDAS, config.COL_EMPLEADOS,
                   config.COL_VENTAS, config.COL_EVALUACIONES, config.COL_MOVIMIENTOS,
                   config.COL_CONTADORES, config.COL_ESTADISTICAS]

    print(f"Base de datos destino: {config.DB_NAME}")
    existentes = {c: base[c].count_documents({}) for c in colecciones}
    for c, n in existentes.items():
        print(f"  {c:26} {n:>7} documentos actuales")

    if any(existentes.values()):
        if not args.reiniciar:
            print("\nHay datos en la base. Si quieres BORRARLOS y regenerar usa --reiniciar.")
            return 1
        if not args.si:
            if input(f"\nSe borrarán TODOS los documentos de esas colecciones.\n"
                     f"Escribe el nombre de la base ({config.DB_NAME}) para confirmar: ").strip() != config.DB_NAME:
                print("Cancelado: no se borró nada.")
                return 1
        for c in colecciones:
            base[c].delete_many({})          # conserva los índices ya creados
        print("Documentos anteriores eliminados.")

    rng = random.Random(args.semilla)
    correos = GeneradorCorreos(rng)
    nombres_tiendas = list(UBICACIONES.keys())

    print("\nGenerando datos...")
    productos = generar_productos(rng)
    empleados, gerentes, vendedores = generar_empleados(rng, correos, nombres_tiendas)
    clientes = generar_clientes(rng, correos)
    tiendas = generar_tiendas(rng, gerentes)
    ventas, salidas, vendido, ultima, evaluaciones, folios = simular_ventas(
        rng, args.ventas, productos, clientes, tiendas, vendedores)
    entradas = llenar_inventarios(rng, tiendas, productos, vendido, ultima)

    print("Insertando en Atlas (puede tardar unos segundos)...")
    insertar_por_lotes(base[config.COL_PRODUCTOS], productos)
    insertar_por_lotes(base[config.COL_EMPLEADOS], empleados)
    insertar_por_lotes(base[config.COL_CLIENTES], clientes)
    insertar_por_lotes(base[config.COL_TIENDAS], tiendas)
    insertar_por_lotes(base[config.COL_VENTAS], ventas)
    insertar_por_lotes(base[config.COL_MOVIMIENTOS], entradas + salidas)
    if evaluaciones:
        insertar_por_lotes(base[config.COL_EVALUACIONES], evaluaciones)
    for serie, maximo in folios.items():       # contadores de folio por serie
        base[config.COL_CONTADORES].update_one(
            {"_id": f"folio:{serie}"}, {"$max": {"valor": maximo}}, upsert=True)

    print("\n== Resultado ==")
    for c in colecciones:
        print(f"  {c:26} {base[c].count_documents({}):>7}")

    serie_linea = next(s for s in folios if s.startswith(config.CANAL_LINEA))
    print("\n== Copia esto en app/config.py ==")
    print(f'TIENDA_LINEA = "{TIENDA_EN_LINEA}"')
    print(f'SERIE_POR_TIENDA = {{"{TIENDA_EN_LINEA}": "{serie_linea}"}}')
    print("\nSiguiente: python scripts/crear_usuarios_demo.py y luego agregar_imagenes.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())