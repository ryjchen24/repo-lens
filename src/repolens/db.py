import psycopg
from pgvector.psycopg import register_vector
from .config import DB_URL

def connect():
    conn = psycopg.connect(DB_URL, autocommit=True)
    register_vector(conn)
    return conn

def get_repo_ids(conn, full_name):
    owner, names = full_name.split("/")
    rows = conn.execute("SELECT id FROM repos WHERE owner=%s AND name=%s", (owner, names)).fetchall();
    if not rows:
        raise SystemExit(f"{full_name} not ingested yet. Run: repolens ingest {full_name}")
    return [r[0] for r in rows]