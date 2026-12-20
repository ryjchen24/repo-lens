from dataclasses import dataclass
import anthropic
from ..config import load_config
from ..db import connect
from ..retrieval.search import search
from .prompt import SYSTEM, format_context
from .verify import verify

@dataclass
class Answer:
    text: str
    chunks: list
    bad_citations: list
    top_score: float | None
    refused: bool = False

def _messages(question, chunks):
    return [{"role": "user", "content": f"<context>\n{format_context(chunks)}\n</context>\n\nQuestion: {question}"}]

def answer(question, repo_ids, cfg=None, conn=None):
    cfg, conn = cfg or load_config(), conn or connect()
    sr = search(conn, question, repo_ids, cfg)
    th = cfg.refusal_threshold
    if th is not None and sr.top_score is not None and sr.top_score < th:
        return Answer("I couldn't find this in the repo.", sr.chunks, [], sr.top_score, True)
    r = anthropic.Anthropic().messages.create(model=cfg.llm_big, max_tokens=5000, system=SYSTEM,
                                               messages=_messages(question, sr.chunks))
    text = "".join(b.text for b in r.content if b.type == "text")
    return Answer(text, sr.chunks, verify(text, sr.chunks), sr.top_score)

def stream_answer(question, repo_ids, cfg=None, conn=None):
    cfg, conn = cfg or load_config(), conn or connect()
    sr = search(conn, question, repo_ids, cfg)
    with anthropic.Anthropic().messages.stream(model=cfg.llm_big, max_tokens=5000, system=SYSTEM,
                                               messages=_messages(question, sr.chunks)) as s:
        for piece in s.text_stream:
            yield piece