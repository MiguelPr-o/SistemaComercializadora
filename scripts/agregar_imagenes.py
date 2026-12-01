"""
Agrega productos.imagen_url = /static/img/productos/{sku}.jpg a todos los
productos y genera un placeholder SVG por categoría en
app/static/img/placeholders/{categoria}.svg. Es idempotente.
Uso:  python scripts\\agregar_imagenes.py
"""
import os
import sys
from xml.sax.saxutils import escape

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from pymongo import UpdateOne

from app import config, db

CARPETA_IMG = os.path.join(RAIZ, "app", "static", "img")
CARPETA_PRODUCTOS = os.path.join(CARPETA_IMG, "productos")
CARPETA_PLACEHOLDERS = os.path.join(CARPETA_IMG, "placeholders")
COLORES = ["#0d6efd", "#198754", "#fd7e14", "#6f42c1", "#dc3545", "#20c997"]


def crear_svg(titulo: str, color: str) -> str:
    """Genera un SVG sencillo (fondo de color + nombre de la categoría)."""
    titulo = escape(titulo)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="450" viewBox="0 0 600 450">
  <rect width="600" height="450" fill="{color}"/>
  <circle cx="300" cy="170" r="70" fill="rgba(255,255,255,0.25)"/>
  <rect x="255" y="135" width="90" height="70" rx="8" fill="rgba(255,255,255,0.85)"/>
  <text x="300" y="300" font-family="Arial, sans-serif" font-size="34" font-weight="bold"
        fill="#ffffff" text-anchor="middle">{titulo}</text>
  <text x="300" y="345" font-family="Arial, sans-serif" font-size="20"
        fill="rgba(255,255,255,0.85)" text-anchor="middle">Imagen no disponible</text>
</svg>
"""


def escribir(ruta, contenido):
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)


def main():
    base = db.get_db()
    os.makedirs(CARPETA_PRODUCTOS, exist_ok=True)
    os.makedirs(CARPETA_PLACEHOLDERS, exist_ok=True)

    # 1) Placeholder por cada categoría distinta de productos.categoria + uno genérico
    categorias = sorted(c for c in base[config.COL_PRODUCTOS].distinct("categoria") if c)
    for i, categoria in enumerate(categorias):
        ruta = os.path.join(CARPETA_PLACEHOLDERS, f"{db.slug(categoria)}.svg")
        escribir(ruta, crear_svg(categoria, COLORES[i % len(COLORES)]))
    escribir(os.path.join(CARPETA_PLACEHOLDERS, "generico.svg"), crear_svg("Producto", "#6c757d"))
    print(f"Placeholders generados: {len(categorias) + 1} ({', '.join(categorias)})")

    # 2) Agrega el campo imagen_url a cada producto (no se toca nada más)
    operaciones, con_foto, sin_sku = [], 0, 0
    for prod in base[config.COL_PRODUCTOS].find({}, {"sku": 1}):
        sku = prod.get("sku")
        if not sku:
            sin_sku += 1
            continue
        archivo = f"{db.slug(sku)}.jpg"
        # El nombre del archivo es el sku en minúsculas con guiones bajos
        operaciones.append(UpdateOne({"_id": prod["_id"]},
                                     {"$set": {"imagen_url": f"/static/img/productos/{archivo}"}}))
        if os.path.exists(os.path.join(CARPETA_PRODUCTOS, archivo)):
            con_foto += 1

    if operaciones:
        resultado = base[config.COL_PRODUCTOS].bulk_write(operaciones)
        print(f"Productos con imagen_url: {resultado.matched_count}")
    if sin_sku:
        print(f"AVISO: {sin_sku} productos no tienen sku y se omitieron.")
    print(f"Productos que ya tienen foto real .jpg: {con_foto}")
    print("Los demás mostrarán el placeholder SVG de su categoría.")

    print("\nPara usar fotos reales: guarda cada imagen en app\\static\\img\\productos\\ "
          "con el nombre del SKU en minúsculas y guiones bajos.")
    print("Ejemplo: SKU-PRO-1-5HOH  ->  sku_pro_1_5hoh.jpg  (ideal 600x450 px). "
          "Recarga con Ctrl+F5.")


if __name__ == "__main__":
    main()