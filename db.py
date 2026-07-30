import pandas as pd
from sqlalchemy import create_engine, text
from config import Config

_engine = None

def get_db_engine():
    """Retorna una instancia reutilizable del motor de SQLAlchemy con pool protegido."""
    global _engine
    if _engine is None:
        db_uri = Config.get_db_uri()
        _engine = create_engine(
            db_uri,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_recycle=3600,
            pool_pre_ping=True
        )
    return _engine

def test_connection():
    """Verifica si la conexión a MySQL es exitosa y retorna información básica."""
    try:
        engine = get_db_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT DATABASE(), VERSION();")).fetchone()
            return {
                "success": True,
                "database": result[0] if result else Config.DB_DATABASE,
                "version": result[1] if result else "Unknown"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def run_query(query: str, params: dict = None) -> pd.DataFrame:
    """Ejecuta una consulta SQL y retorna los resultados como un DataFrame de pandas."""
    engine = get_db_engine()
    with engine.connect() as conn:
        df = pd.read_sql_query(text(query), conn, params=params)
    return df

if __name__ == '__main__':
    print("Probando conexión a MySQL...")
    res = test_connection()
    if res["success"]:
        print(f"✅ Conexión exitosa a la BD '{res['database']}' (MySQL versión: {res['version']})")
    else:
        print(f"❌ Error de conexión: {res['error']}")
