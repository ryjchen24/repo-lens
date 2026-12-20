from dataclasses import dataclass
from ..types import Chunk
from .dense import dense
from .keyword import keyword
from .fusion import rrf
from .rerank import rerank
from .rewrite import rewrite
from .assemble import assemble

@dataclass
class SearchResult:
    chunks: list
    ranked: list
    top_score: float | None

def fetch_chunks(conn, ids):
    rows = conn.execute(
        "SELECT id, key, source_type, path, symbol, start_line, end_line, ref, text, blurb FROM chunks WHERE id = ANY(%s)",
        (ids,)).fetchall()
    by_id = {r[0]: Chunk(id=r[0], key=r[1], source_type=r[2], path=r[3], symbol=r[4], start_line=r[5],
                         end_line=r[6], ref=r[7], text=r[8], blurb=r[9] or "") for r in rows}
    return [by_id[i] for i in ids if i in by_id]

def search(conn, question, repo_ids, cfg, types=None):
    f, r = cfg.features, cfg.retrieval
    queries = rewrite(question, cfg) if f.rewrite else [question]
    lists = []
    for q in queries:
        lists.append(dense(conn, q, repo_ids, r.dense_k, types))
        if f.keyword:
            lists.append(keyword(conn, q, repo_ids, r.keyword_k, types))
    ids = rrf(lists, r.rrf_k)[: r.rerank_in]
    cands = fetch_chunks(conn, ids)
    ranked = rerank(question, cands, r.final_k) if f.rerank else [(c, None) for c in cands[: r.final_k]]
    top = ranked[0][1] if ranked else None
    return SearchResult(assemble(ranked, r.max_context_tokens), ranked, top)