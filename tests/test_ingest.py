from app.config import DOCS_DIR
from app.ingest import chunk_documents, load_documents


def test_md_sections_become_separate_chunks(tmp_path):
    p = tmp_path / "x.md"
    p.write_text(
        "## A\n" + " ".join(["alpha"] * 10) + "\n\n## B\n" + " ".join(["beta"] * 10),
        encoding="utf-8",
    )
    sections = load_documents(tmp_path)
    chunks = chunk_documents(sections)
    assert len(chunks) == 2
    assert chunks[0].section == "A"
    assert chunks[1].section == "B"
    assert chunks[0].id == "x#0"
    assert chunks[1].id == "x#1"


def test_long_section_overlaps():
    text = " ".join(f"w{i}" for i in range(500))
    chunks = chunk_documents([("doc", "Sec", text)], size=220, overlap=40)
    assert len(chunks) == 3
    w0 = chunks[0].text.split()
    w1 = chunks[1].text.split()
    assert w1[:40] == w0[-40:]


def test_real_corpus_chunks():
    chunks = chunk_documents(load_documents(DOCS_DIR))
    assert len(chunks) >= 20
    assert all(c.text.strip() for c in chunks)


def test_vendor_register_chunks_are_indexed_with_vendor_name():
    chunks = chunk_documents(load_documents(DOCS_DIR))
    ledgerly = next(c for c in chunks if c.doc == "vendor_register" and c.section == "Ledgerly")
    assert "Ledgerly" not in ledgerly.text
    assert "Ledgerly" in ledgerly.index_text
