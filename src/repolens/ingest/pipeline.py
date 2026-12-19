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
