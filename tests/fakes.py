import math
import re
import zlib

from app.models import LLMOut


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
