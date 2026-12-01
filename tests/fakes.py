import math
import re
import zlib
from pathlib import Path

from app.graph import build_graph
from app.hybrid import HybridIndex
from app.models import Chunk, LLMOut, Triple
from app.pipeline import Engine


class FakeLLM:
    def __init__(self, replies: list[str] | None = None):
        self._replies = list(replies or [])
        self.prompts: list[str] = []

    def chat(self, prompt: str, json_mode: bool = False) -> LLMOut:
        self.prompts.append(prompt)
        text = self._replies.pop(0) if self._replies else "NOT_FOUND"
        return LLMOut(
            text=text,
            prompt_tokens=len(prompt) // 4,
            completion_tokens=10,
            ms=1,
        )

    def embed(self, texts: list[str], kind: str = "doc") -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * 64
            for token in re.findall(r"\w+", text.lower()):
                idx = zlib.crc32(token.encode("utf-8")) % 64
                vec[idx] += 1.0
            norm = math.sqrt(sum(v * v for v in vec))
            if norm > 0:
                vec = [v / norm for v in vec]
            else:
                vec[0] = 1.0
            vectors.append(vec)
        return vectors


def make_engine(
    tmp_path: Path,
    replies: list[str] | None = None,
    threshold: float = 0.55,
) -> Engine:
    chunks = [
        Chunk("t#0", "vendor_register", "Ledgerly", "Ledgerly is payroll software."),
        Chunk("t#1", "policy_vendor_security", "Review", "IT Security Lead reviews personal data vendors."),
        Chunk("t#2", "org_chart", "Engineering", "Vikram Shah is the IT Security Lead."),
        Chunk("t#3", "policy_leave", "Leave", "Employees get 24 days of annual leave."),
    ]
    fake = FakeLLM(replies=replies)
    idx = HybridIndex()
    idx.build(chunks, fake, tmp_path)
    triples = [
        Triple("Ledgerly", "is", "payroll software", "t#0"),
        Triple("IT Security Lead", "reviews", "Ledgerly", "t#1"),
        Triple("Vikram Shah", "is", "IT Security Lead", "t#2"),
    ]
    g = build_graph(triples)
    chunks_by_id = {c.id: c for c in chunks}
    return Engine(index=idx, g=g, chunks_by_id=chunks_by_id, client=fake, threshold=threshold)
