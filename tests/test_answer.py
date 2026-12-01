from app.answer import answer
from app.models import Chunk
from tests.fakes import FakeLLM


def test_citations_mapped():
    chunks = [
        Chunk("d1#0", "doc1", "Sec A", "First chunk text."),
        Chunk("d2#0", "doc2", "Sec B", "Second chunk text."),
    ]
    fake = FakeLLM(replies=["Vikram Shah reviews it [2][1]."])
    res = answer("Who reviews it?", chunks, fake)
    assert [c.n for c in res.citations] == [2, 1]
    assert res.citations[0].doc == "doc2"
    assert res.citations[1].doc == "doc1"
    assert res.not_found is False


def test_out_of_range_citation_dropped():
    chunks = [
        Chunk("d1#0", "doc1", "Sec A", "First chunk text."),
        Chunk("d2#0", "doc2", "Sec B", "Second chunk text."),
    ]
    fake = FakeLLM(replies=["x [9] [1]"])
    res = answer("q", chunks, fake)
    assert [c.n for c in res.citations] == [1]


def test_not_found_sentinel():
    chunks = [Chunk("d1#0", "doc1", "Sec A", "Irrelevant.")]
    fake = FakeLLM(replies=["NOT_FOUND"])
    res = answer("q", chunks, fake)
    assert res.not_found is True
    assert res.text == "I couldn't find this in the documents."


def test_empty_chunks_no_llm_call():
    fake = FakeLLM()
    res = answer("q", [], fake)
    assert fake.prompts == []
    assert res.not_found is True
    assert res.text == "I couldn't find this in the documents."
