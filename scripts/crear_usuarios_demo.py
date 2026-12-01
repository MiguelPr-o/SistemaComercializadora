"""
Asigna contraseñas con hash REAL (werkzeug) a tres cuentas de prueba:
un cliente, un gerente de tienda y un administrativo (si existe ese rol).
Las contraseñas se imprimen UNA sola vez en consola y NO se guardan en texto plano.
Uso:  python scripts\\crear_usuarios_demo.py
"""
import os
import secrets
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash

from app import config, db


def generar_contrasena(largo: int = 10) -> str:
    """Contraseña aleatoria legible (sin caracteres ambiguos como O, 0, I, l, 1)."""
    alfabeto = "".join(c for c in string.ascii_letters + string.digits if c not in "O0Il1")
    return "".join(secrets.choice(alfabeto) for _ in range(largo))


def asignar(base, coleccion, doc, etiqueta, resultados):
    """Guarda el hash, reinicia intentos y quita cualquier bloqueo de la cuenta."""
    contrasena = generar_contrasena()
    base[coleccion].update_one(
        {"_id": doc["_id"]},
        {"$set": {"cuenta.password_hash": generate_password_hash(contrasena),
                  "cuenta.intentos_fallidos": 0},
         "$unset": {"cuenta.bloqueado_hasta": ""}},
    )
    resultados.append((etiqueta, doc["cuenta"]["username"], contrasena))


def main():
    base = db.get_db()
    resultados = []

    # --- Cliente de prueba (activo y con rol de cliente) ----------------------
    cliente = None
    for c in base[config.COL_CLIENTES].find({"activo": True, "cuenta.username": {"$exists": True}}).limit(100):
        if db.es_rol(c["cuenta"].get("rol"), config.ROL_CLIENTE):
            cliente = c
            break
    if cliente:
        nombre = cliente.get("nombre_completo", {}).get("nombre", "")
        asignar(base, config.COL_CLIENTES, cliente, f"Cliente ({nombre})", resultados)
    else:
        print(f"AVISO: no hay un cliente activo con rol '{config.ROL_CLIENTE}'. "
              "Revisa diagnostico.py y ajusta config.ROL_CLIENTE.")

    # --- Empleados activos indexados por correo (minúsculas) -----------------
    empleados = {}
    for e in base[config.COL_EMPLEADOS].find({"activo": True, "cuenta.username": {"$exists": True}}):
        empleados[str(e.get("correo", "")).strip().lower()] = e

    # --- Gerente: el de una tienda real (tiendas.gerente.correo) ---------------
    elegido = None
    for t in base[config.COL_TIENDAS].find({"activa": True, "en_linea": {"$ne": True}}).sort("nombre", 1):
        correo = str(t.get("gerente", {}).get("correo", "")).strip().lower()
        if correo in empleados:
            elegido = (empleados[correo], t)
            break
    if elegido:
        emp, tienda = elegido
        if not db.es_rol(emp["cuenta"].get("rol"), config.ROL_GERENTE):
            print(f"AVISO: {emp['correo']} es gerente de '{tienda['nombre']}' pero su "
                  f"cuenta.rol es {emp['cuenta'].get('rol')!r}. Ajusta config.ROL_GERENTE.")
        asignar(base, config.COL_EMPLEADOS, emp, f"Gerente (tienda: {tienda['nombre']})", resultados)
    else:
        print("AVISO: ningún tiendas.gerente.correo coincide con un empleado activo con cuenta.")

    # --- Administrativo (solo si existe ese rol en los datos) -----------------
    admin = None
    for e in empleados.values():
        rol = db.normalizar(e["cuenta"].get("rol"))
        if rol == db.normalizar(config.ROL_ADMIN) or "administrativ" in rol:
            admin = e
            break
    if admin:
        asignar(base, config.COL_EMPLEADOS, admin, "Administrativo", resultados)
    else:
        print("AVISO: no hay empleados con rol administrativo; el acceso a 'cualquier "
              "tienda' queda sin usuario de prueba (se puede omitir ese rol).")

    print("\n" + "=" * 70)
    print("USUARIOS DEMO  (anótalos ahora: NO se volverán a mostrar)")
    print("=" * 70)
    for etiqueta, username, contrasena in resultados:
        print(f"{etiqueta}\n   usuario:    {username}\n   contraseña: {contrasena}\n")
    if not resultados:
        print("No se actualizó ninguna cuenta.")


if __name__ == "__main__":
    main()