from dataclasses import dataclass

@dataclass
class Chunk:
    key: str
    source_type: str
    path: str | None
    symbol: str | None
    start_line: int | None
    end_line: int | None
    ref: str | None
    text: str
    blurb: str = ""
    id: int | None = None

    @property
    def label(self):
        return f"{self.path}:{self.start_line}-{self.end_line}" if self.path else f"#{self.ref}"
    
    @property
    def embed_text(self):
        where = self.path or f"{self.source_type} #{self.ref}"
        return f"{where}\n{self.symbol or ''}\n{self.blurb}\n\n{self.text}".strip()