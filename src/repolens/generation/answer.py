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

