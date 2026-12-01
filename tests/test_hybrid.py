import math

from app.hybrid import HybridIndex, rrf
from app.models import Chunk
from tests.fakes import FakeLLM


def test_rrf_order():
    res = rrf([["a", "b", "c"], ["b", "a", "d"]])
    ids = [r[0] for r in res]
    assert set(ids[:2]) == {"a", "b"}
    assert math.isclose(res[0][1], res[1][1])
    assert ids[2:] == ["c", "d"]


def test_keyword_query_finds_exact_code(tmp_path):
    chunks = [
        Chunk("c#0", "doc", "S", "Annual leave is 24 days."),
        Chunk("c#1", "doc", "S", "Purchases above 200000 follow POL-PRC-02."),
        Chunk("c#2", "doc", "S", "CloudNest uptime SLA is 99.9%."),
        Chunk("c#3", "doc", "S", "Ledgerly handles payroll."),
    ]
    fake = FakeLLM()
    idx = HybridIndex()
    idx.build(chunks, fake, tmp_path)
    hits = idx.search("POL-PRC-02", fake)
    assert hits[0].chunk.id == "c#1"
    assert hits[0].bm25_rank == 1


def test_load_roundtrip(tmp_path):
    chunks = [
        Chunk("c#0", "doc", "S", "Annual leave is 24 days."),
        Chunk("c#1", "doc", "S", "Ledgerly handles payroll."),
    ]
    fake = FakeLLM()
    idx = HybridIndex()
    idx.build(chunks, fake, tmp_path)
    loaded = HybridIndex.load(tmp_path)
    h1 = [h.chunk.id for h in idx.search("payroll", fake)]
    h2 = [h.chunk.id for h in loaded.search("payroll", fake)]
    assert h1 == h2
