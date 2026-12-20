from functools import lru_cache
from ..config import load_config

@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import CrossEncoder
    return CrossEncoder(load_config().rerank_model, max_length=512)   # ~1 GB download on first use

def rerank(query, chunks, keep=8):
    if not chunks:
        return []
    scores = _model().predict([(query, c.embed_text) for c in chunks])
    ranked = sorted(zip(chunks, (float(s) for s in scores)), key=lambda x: x[1], reverse=True)
    return ranked[:keep]