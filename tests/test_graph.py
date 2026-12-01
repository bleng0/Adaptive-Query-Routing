from app.graph import build_graph, extract_triples, graph_search, load_graph, save_graph
from app.models import Chunk, Triple
from tests.fakes import FakeLLM


def test_extract_skips_bad_json(tmp_path):
    chunks = [
        Chunk("c#0", "doc", "S", "Ledgerly runs on CloudNest."),
        Chunk("c#1", "doc", "S", "Broken json chunk."),
    ]
    fake = FakeLLM(
        replies=[
            '{"triples":[{"head":"Ledgerly","relation":"runs on","tail":"CloudNest"}]}',
            "not json",
        ]
    )
    triples, report = extract_triples(chunks, fake, tmp_path / "triples_cache.json")
    assert len(triples) == 1
    assert report["skipped_chunks"] == 1
    assert report["triples"] == 1


def test_cache_avoids_second_call(tmp_path):
    chunks = [Chunk("c#0", "doc", "S", "Ledgerly runs on CloudNest.")]
    cache = tmp_path / "triples_cache.json"
    fake = FakeLLM(
        replies=['{"triples":[{"head":"Ledgerly","relation":"runs on","tail":"CloudNest"}]}']
    )
    extract_triples(chunks, fake, cache)
    n_prompts = len(fake.prompts)
    extract_triples(chunks, fake, cache)
    assert len(fake.prompts) == n_prompts


def test_two_hop_bridge(tmp_path):
    triples = [
        Triple("Ledgerly", "processes", "employee personal data", "c1"),
        Triple("employee personal data", "requires review by", "IT Security Lead", "c2"),
        Triple("Vikram Shah", "is", "IT Security Lead", "c3"),
    ]
    g = build_graph(triples)
    save_graph(g, tmp_path)
    g2 = load_graph(tmp_path)
    chunks_by_id = {
        "c1": Chunk("c1", "d1", "S", "t1"),
        "c2": Chunk("c2", "d2", "S", "t2"),
        "c3": Chunk("c3", "d3", "S", "t3"),
    }
    res2 = graph_search("Who reviews Ledgerly?", g2, chunks_by_id, [], hops=2)
    assert res2.seeds[0] == "ledgerly"
    assert any(c.id == "c2" for c in res2.chunks)

    res3 = graph_search("Who reviews Ledgerly?", g2, chunks_by_id, [], hops=3)
    assert any(c.id == "c3" for c in res3.chunks)


def test_no_seeds_returns_empty():
    g = build_graph([Triple("Ledgerly", "runs on", "CloudNest", "c1")])
    res = graph_search("Unrelated question about nothing", g, {}, [])
    assert res.edges == []
    assert res.chunks == []
