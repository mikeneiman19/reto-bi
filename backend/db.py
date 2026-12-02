"""Conexión a PostgreSQL. Las credenciales salen de variables de entorno o del archivo .env."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


@contextmanager
def conexion():
    con = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
        dbname=os.getenv("PGDATABASE", "etl_reto"),
        connect_timeout=5,
    )
    try:
        # Solo lectura: las simulaciones nunca modifican los datos originales.
        con.set_session(readonly=True)
        yield con
    finally:
        con.close()


def consultar(sql, params=None):
    with conexion() as con, con.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params or {})
        return [dict(f) for f in cur.fetchall()]
