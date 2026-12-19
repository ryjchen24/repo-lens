import hashlib
from pathlib import Path
import anthropic
from tqdm import tqdm
from ..config import load_config
from ..db import connect
from ..textutil import split_ident
from ..types import Chunk
from .fetch import clone, iter_files, fetch_issues, fetch_comments
from .chunk_code import chunk_code, python_edges, SUFFIXES
from .chunk_text import chunk_markdown, chunk_issue
from .embed import embed_docs
from .blurbs import make_blurb

def _sha(t): return hashlib.sha256(t.encode()).hexdigest()

def build_chunks(owner, name, with_issues):
    root, commit = clone(owner, name)
    files, chunks = dict(iter_files(root)), []
    for path, text in files.items():
        if path.endswith(".md"):
            for hp, s, e, body in chunk_markdown(path, text):
                chunks.append(Chunk(f"doc:{path}:{s}:{_sha(body)[:8]}", "doc", path, hp or None, s, e, commit, body))
        elif Path(path).suffix in SUFFIXES:
            try:
                parts = chunk_code(path, text)
            except Exception as ex:
                print("parse failed, skipping:", path, ex); continue
            for sym, s, e, body in parts:
                chunks.append(Chunk(f"code:{path}:{sym}:{s}", "code", path, sym, s, e, commit, body))
    if with_issues:
        for issue in fetch_issues(owner, name):
            comments = fetch_comments(issue) if issue.get("comments") else []
            for i, (kind, n, body) in enumerate(chunk_issue(issue, comments)):
                chunks.append(Chunk(f"{kind}:{n}:{i}", kind, None, None, None, None, str(n), body))
    return {c.key: c for c in chunks}, files, commit

def ingest(owner, name, issues=True, blurbs=False, force=False):
    cfg, conn = load_config(), connect()
    repo_id = conn.execute(
        "INSERT INTO repos (owner, name) VALUES (%s, %s) ON CONFLICT (owner, name) DO UPDATE SET owner = EXCLUDED.owner RETURNING id",
        (owner, name)).fetchone()[0]

    chunks, files, commit = build_chunks(owner, name, issues)
    existing = dict(conn.execute("SELECT key, content_hash FROM chunks WHERE repo_id=%s", (repo_id,)).fetchall())
    todo = [c for k, c in chunks.items() if force or blurbs or existing.get(k) != _sha(c.text)]   # only new/changed
    gone = [k for k in existing if k not in chunks]
    print(f"{len(chunks)} chunks total, {len(todo)} to embed, {len(gone)} to delete")

    if blurbs:
        client = anthropic.Anthropic()
        for c in tqdm(todo, desc="blurbs"):
            if c.path in files:
                c.blurb = make_blurb(client, cfg.llm_small, files[c.path], c.text)

    texts = [c.embed_text for c in todo]
    vectors = embed_docs(texts) if texts else []
    for c, v, t in zip(todo, vectors, texts):
        search_text = t + " " + " ".join(split_ident(t))        # lets "parse config" match parse_config
        conn.execute(
            """INSERT INTO chunks (repo_id, key, source_type, path, symbol, start_line, end_line, ref,
                                   content_hash, text, blurb, search_text, embedding)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT (repo_id, key) DO UPDATE SET
                 content_hash=EXCLUDED.content_hash, text=EXCLUDED.text, blurb=EXCLUDED.blurb,
                 search_text=EXCLUDED.search_text, embedding=EXCLUDED.embedding, ref=EXCLUDED.ref""",
            (repo_id, c.key, c.source_type, c.path, c.symbol, c.start_line, c.end_line, c.ref,
             _sha(c.text), c.text, c.blurb, search_text, v))
    if gone:
        conn.execute("DELETE FROM chunks WHERE repo_id=%s AND key = ANY(%s)", (repo_id, gone))

    edges = []
    for path, text in files.items():
        if path.endswith(".py"):
            try: edges += python_edges(path, text)
            except Exception: pass
    conn.execute("DELETE FROM edges WHERE repo_id=%s", (repo_id,))
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO edges (repo_id, src_path, src_symbol, dst_name, kind) VALUES (%s,%s,%s,%s,%s)",
                        [(repo_id, *e) for e in edges])
    conn.execute("UPDATE repos SET last_synced_sha=%s WHERE id=%s", (commit, repo_id))
    print("done")
