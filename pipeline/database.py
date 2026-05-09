# pipeline/database.py
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

# -------------------------
# Credenciales de Conexión
# -------------------------
USER = "root"
PASS = "Mysql@2026R"
HOST = "127.0.0.1"
DB_NAME = "supply_insight_db"

def obtener_motor():
    # -------------------------
    # Creación de URL Segura
    # -------------------------
    # URL.create gestiona caracteres especiales como el '@' en la contraseña
    url_segura = URL.create(
        drivername="mysql+pymysql",
        username=USER,
        password=PASS,
        host=HOST,
        database=DB_NAME
    )
    return create_engine(url_segura)

def guardar_datos(df, tabla):
    # -------------------------
    # Carga de Datos a MySQL
    # -------------------------
    try:
        engine = obtener_motor()
        # Usamos 'append' para respetar la estructura que creaste en MySQL Workbench
        # index=False evita que se cree una columna extra de índices
        df.to_sql(tabla, con=engine, if_exists='append', index=False)
        print(f"✅ Datos cargados exitosamente en la tabla: {tabla}")
    except Exception as e:
        print(f"❌ Error al guardar en base de datos: {e}")
