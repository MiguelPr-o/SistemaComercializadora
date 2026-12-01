"""Fábrica de la aplicación Flask."""
import importlib
from datetime import timedelta

from flask import Flask, jsonify, render_template
from flask_wtf.csrf import CSRFProtect
from pymongo.errors import PyMongoError

csrf = CSRFProtect()  # protege todas las rutas POST con token CSRF


def create_app() -> Flask:
    from app import config, db

    if not config.SECRET_KEY:
        raise RuntimeError("Falta SECRET_KEY en .env (consulta .env.example).")

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=config.SECRET_KEY,
        SESSION_COOKIE_HTTPONLY=True,          # JavaScript no puede leer la cookie
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,           # True solo si se sirve por HTTPS
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=config.MINUTOS_SESION),
        WTF_CSRF_TIME_LIMIT=7200,
    )
    csrf.init_app(app)

    # ---- Filtros de plantilla (formato México) -------------------------------
    @app.template_filter("mxn")
    def filtro_mxn(valor):
        """Formatea dinero como $1,234.56."""
        try:
            return f"${float(valor):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"

    @app.template_filter("fecha")
    def filtro_fecha(valor, formato="%d/%m/%Y %H:%M"):
        """Formatea un datetime (UTC sin zona) para mostrarlo."""
        return valor.strftime(formato) if valor else ""

    # ---- Manejo amable de fallas de la base (no mostrar traceback) ----------
    @app.errorhandler(PyMongoError)
    @app.errorhandler(db.BaseDeDatosNoDisponible)
    def error_base_datos(error):
        app.logger.exception("Error de base de datos: %s", error)
        return render_template("error_bd.html"), 503

    # ---- Registro automático de blueprints ----------------------------------
    # Cada módulo de app/routes debe exponer una variable `bp` (Blueprint).
    for modulo in config.MODULOS_RUTAS:
        nombre = f"app.routes.{modulo}"
        try:
            mod = importlib.import_module(nombre)
        except ModuleNotFoundError as exc:
            if exc.name == nombre:      # el módulo aún no existe (etapas futuras)
                continue
            raise
        app.register_blueprint(mod.bp)

    # ---- Ruta de salud para comprobar la conexión desde el navegador --------
    @app.get("/salud")
    def salud():
        db.verificar_conexion()
        return jsonify(ok=True, base=config.DB_NAME)

    return app