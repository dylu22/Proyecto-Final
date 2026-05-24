"""
========================================================
db.py — Configuración de bases de datos
========================================================
"""

import mysql.connector
from pymongo import MongoClient
import numpy as np
import random

# Configuracion de conexiones
MYSQL_CONFIG = {
    "host"    : "localhost",
    "user"    : "root",
    "password": ""
}

MONGO_HOST = "localhost"
MONGO_PORT = 27017
# MySQL


def setup_mysql():
    """Crea la base de datos retail_db y puebla ventas_historicas con 7,000 registros."""
    print("=" * 50)
    print("CONFIGURANDO MySQL")
    print("=" * 50)

    conn   = None
    cursor = None

    try:
        conn   = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()

        # Crear base de datos y seleccionarla
        cursor.execute("CREATE DATABASE IF NOT EXISTS retail_db")
        cursor.execute("USE retail_db")
        print("Base de datos 'retail_db' lista.")

        # Crear tabla (DROP si ya existe para evitar duplicados al re-ejecutar)
        cursor.execute("DROP TABLE IF EXISTS ventas_historicas")
        cursor.execute("""
            CREATE TABLE ventas_historicas (
                id_transaccion INT PRIMARY KEY,
                id_cliente     INT NOT NULL,
                monto          DECIMAL(10, 2) NOT NULL,
                fecha          DATETIME NOT NULL,
                id_tienda      INT NOT NULL
            )
        """)
        print("Tabla 'ventas historicas' creada.")

        # Generar 7,000 registros simulados
        np.random.seed(42)
        n = 7000

        fechas = [
            (np.datetime64("2024-01-01") + np.timedelta64(i * 60, "m"))
            for i in range(n)
        ]

        registros = []
        for i in range(n):
            fecha_str = str(fechas[i]).replace("T", " ")[:19]
            registros.append((
                i + 1,
                int(np.random.randint(1, 2001)),
                round(float(np.random.exponential(500)), 2),
                fecha_str,
                int(np.random.randint(1, 21))
            ))

        cursor.executemany("""
            INSERT INTO ventas_historicas
            (id_transaccion, id_cliente, monto, fecha, id_tienda)
            VALUES (%s, %s, %s, %s, %s)
        """, registros)

        conn.commit()

        # Verificar
        cursor.execute("SELECT COUNT(*) FROM ventas_historicas")
        total = cursor.fetchone()[0]
        print(f"{total:,} registros insertados en 'ventas_historicas'.")

    except mysql.connector.Error as e:
        print(f"Error MySQL: {e}")
        raise
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
            print("  Conexión MySQL cerrada.\n")

# MongoDB
def setup_mongo():
    """Crea la colección perfiles_usuarios con 2,000 documentos simulados."""
    print("=" * 50)
    print("CONFIGURANDO MongoDB")
    print("=" * 50)

    client = None

    try:
        client = MongoClient(MONGO_HOST, MONGO_PORT, serverSelectionTimeoutMS=5000)
        # Forzar verificación de conexión
        client.server_info()

        db  = client["retail_db"]
        col = db["perfiles_usuarios"]

        # Limpiar colección anterior para evitar duplicados al re-ejecutar
        col.drop()
        print("Colección anterior eliminada.")

        # Generar 2,000 perfiles simulados
        np.random.seed(42)
        random.seed(42)

        paises       = ["México", "Mexico", "mex", "MX", "Colombia", "col",
                        "Argentina", "arg", "Chile", "chile"]
        preferencias = ["electrónica", "ropa", "hogar", "deportes", "alimentos", "juguetes"]

        perfiles = []
        for i in range(1, 2001):
            perfil = {
                "id_cliente"     : i,
                "edad"           : int(np.random.randint(18, 70)),
                "ingreso_mensual": round(float(np.random.normal(15000, 5000)), 2),
                "puntos_lealtad" : int(np.random.randint(0, 5000)),
                "gastos_mensuales": round(float(np.random.normal(3000, 1500)), 2),
                "pais"           : random.choice(paises),
                "preferencia"    : random.choice(preferencias),
                "geolocalizacion": {
                    "latitud" : round(float(np.random.uniform(14, 32)), 4),
                    "longitud": round(float(np.random.uniform(-117, -87)), 4)
                }
            }

            # Insertar ~10% de nulos para simular datos sucios
            if i % 10 == 0:
                perfil["ingreso_mensual"] = None
            if i % 12 == 0:
                perfil["puntos_lealtad"] = None
            if i % 9 == 0:
                perfil["gastos_mensuales"] = None

            perfiles.append(perfil)

        col.insert_many(perfiles)

        # Verificar
        total   = col.count_documents({})
        ejemplo = col.find_one({"id_cliente": 1}, {"_id": 0})
        print(f"{total:,} perfiles insertados en 'perfiles_usuarios'.")
        print(f"  Ejemplo documento: {ejemplo}")

    except Exception as e:
        print(f"Error MongoDB: {e}")
        raise
    finally:
        if client:
            client.close()
            print("  Conexión MongoDB cerrada.\n")

# Main

if __name__ == "__main__":
    errores = []

    try:
        setup_mysql()
    except Exception as e:
        errores.append(f"MySQL: {e}")

    try:
        setup_mongo()
    except Exception as e:
        errores.append(f"MongoDB: {e}")

    print("=" * 50)
    if errores:
        print("Setup completado con errores:")
        for err in errores:
            print(f"   - {err}")
    else:
        print("Setup completo con ambas bases de datos")
    print("=" * 50)
