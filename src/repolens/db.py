import psycopg
from pgvector.psycopg import register_vector
from .config import DB_URL

def connect():
    conn = psycopg.connect(DB_URL, autocommit=True)
    register_vector(conn)
    return conn

def parse_repo(full_name):
    parts = full_name.strip("/").split("/")
    if len(parts) != 2 or not all(parts):
        raise SystemExit(f"Expected owner/name (e.g. pallets/click), got: {full_name!r}")
    return parts[0], parts[1]

def get_repo_ids(conn, full_name):
    owner, name = parse_repo(full_name)
    rows = conn.execute("SELECT id FROM repos WHERE owner=%s AND name=%s", (owner, name)).fetchall()
    if not rows:
        raise SystemExit(f"{full_name} not ingested yet. Run: repolens ingest {full_name}")
    return [r[0] for r in rows]