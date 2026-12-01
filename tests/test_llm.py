import math
import pytest

from app import llm
from app.llm import LLMUnavailable, OllamaClient
from tests.fakes import FakeLLM


def test_fake_embed_is_deterministic_and_normalised():
    fake = FakeLLM()
    v1 = fake.embed(["a b"])[0]
    v2 = fake.embed(["a b"])[0]
    assert v1 == v2
    assert len(v1) == 64
    norm = math.sqrt(sum(x * x for x in v1))
    assert math.isclose(norm, 1.0, rel_tol=1e-6)


def test_ollama_unreachable_raises(monkeypatch):
    monkeypatch.setattr(llm, "OLLAMA_URL", "http://127.0.0.1:9")
    client = OllamaClient()
    with pytest.raises(LLMUnavailable) as exc:
        client.chat("hi")
    assert "ollama serve" in str(exc.value)
