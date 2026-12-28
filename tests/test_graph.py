from app.graph import build_graph, extract_triples, graph_search, load_graph, save_graph
from app.models import Chunk, Hit, Triple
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


def _linked_corpus():
    chunks = [
        Chunk("reg#0", "vendor_register", "Ledgerly", "Contract Owner: Payroll Manager."),
        Chunk("pol#0", "policy", "Failed reviews", "The contract owner of Ledgerly must pause its renewal."),
        Chunk("org#0", "org_chart", "Finance", "Payroll Manager: Rohan Kulkarni. He reports to the Head of Finance."),
        Chunk("org#1", "org_chart", "Leads", "Head of Finance: Priya Nair."),
    ]
    g = build_graph(
        [
            Triple("Ledgerly", "is a", "Payroll software", "reg#0"),
            Triple("Payroll Manager", "owns contract of", "Ledgerly", "reg#0"),
            Triple("Rohan Kulkarni", "is", "Payroll Manager", "org#0"),
            Triple("Priya Nair", "is", "Head of Finance", "org#1"),
        ]
    )
    return g, {c.id: c for c in chunks}


def test_follows_vendor_to_role_to_person(tmp_path):
    g, by_id = _linked_corpus()
    save_graph(g, tmp_path)
    hits = [Hit(by_id["pol#0"], 0.03, 1, 1, 0.8)]
    res = graph_search("Who by name must pause it?", load_graph(tmp_path), by_id, hits)
    assert [c.id for c in res.chunks] == ["pol#0", "reg#0", "org#0", "org#1"]
    assert any(e.head == "Rohan Kulkarni" and e.tail == "Payroll Manager" for e in res.edges)


def test_linked_chunks_are_capped():
    g, by_id = _linked_corpus()
    hits = [Hit(by_id["pol#0"], 0.03, 1, 1, 0.8)]
    res = graph_search("Who by name must pause it?", g, by_id, hits, max_linked=1)
    assert [c.id for c in res.chunks] == ["pol#0", "reg#0"]


def test_no_seeds_returns_empty():
    g = build_graph([Triple("Ledgerly", "runs on", "CloudNest", "c1")])
    res = graph_search("Unrelated question about nothing", g, {}, [])
    assert res.edges == []
    assert res.chunks == []
