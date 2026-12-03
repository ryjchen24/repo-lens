from functools import lru_cache
from ..config import load_config

@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(load_config().embed_model)

def embed_docs(texts):
    return _model().encode(texts, normalize_embeddings=True, batch_size=64, show_progress_bar=len(texts) > 200)

def embed_query(q):
    return _model().encode([q], normalize_embeddings=True)[0]