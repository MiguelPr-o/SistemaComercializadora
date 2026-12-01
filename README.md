# Comercializadora InteliPro: Tienda en línea y Dashboard

Proyecto de "Base de Datos en la Nube", Unidad 3 (Flask + MongoDB Atlas, 7 colecciones).

## Puesta en marcha (Windows / PowerShell)
1. `python -m venv .venv` y activar el entorno.
2. `pip install -r requirements.txt`
3. Copiar `.env.example` a `.env` y llenar MONGODB_URI, DB_NAME y SECRET_KEY.
4. Correr en orden los scripts de `scripts/`.
5. `flask --app wsgi run --debug`

La cadena de conexión vive solo en `.env` (excluido de Git).