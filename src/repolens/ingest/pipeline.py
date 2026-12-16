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
    