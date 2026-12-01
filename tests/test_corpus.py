import json

from app.config import DOCS_DIR, ROOT


def test_corpus_has_ten_docs():
    assert len(list(DOCS_DIR.glob("*.md"))) == 10


def test_questions_balanced():
    q_path = ROOT / "eval" / "questions.json"
    questions = json.loads(q_path.read_text(encoding="utf-8"))
    assert len(questions) == 30
    singles = [q for q in questions if q["type"] == "single"]
    multis = [q for q in questions if q["type"] == "multi"]
    assert len(singles) == 15
    assert len(multis) == 15
    ids = [q["id"] for q in questions]
    assert len(set(ids)) == 30
    doc_names = {p.name for p in DOCS_DIR.glob("*.md")}
    for q in questions:
        assert q["gold_docs"]
        for d in q["gold_docs"]:
            assert d in doc_names, f"{d} missing for {q['id']}"


def test_indirection_holds():
    assert "SwiftCab" not in (DOCS_DIR / "policy_travel.md").read_text(encoding="utf-8")
    assert "CloudNest" not in (DOCS_DIR / "incident_INC-2026-014.md").read_text(encoding="utf-8")
    assert "Vikram" not in (DOCS_DIR / "policy_vendor_security.md").read_text(encoding="utf-8")
