import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_answer_key_covers_eval_questions_and_sample_buttons():
    rows = json.loads((ROOT / "web" / "answer_key.json").read_text(encoding="utf-8"))
    key = {r["question"]: r["expect"] for r in rows}
    assert len(key) == len(rows)

    for q in json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8")):
        assert key[q["question"]] == q["answer_keywords"]

    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for sample in re.findall(r'data-q="([^"]+)"', html):
        assert sample in key
