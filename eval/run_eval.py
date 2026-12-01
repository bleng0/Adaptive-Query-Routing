import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.confidence import score
from app.config import CONF_THRESHOLD, INDEX_DIR, LLM_MODEL
from app.llm import OllamaClient
from app.pipeline import Engine


def is_correct(answer_text: str, keywords: list[str]) -> bool:
    low = answer_text.lower()
    return all(kw.lower() in low for kw in keywords)


def simulate_auto(
    conf: float,
    vec_ok: bool,
    vec_not_found: bool,
    graph_ok: bool,
    threshold: float,
) -> tuple[bool, bool]:
    escalated = conf < threshold or vec_not_found
    return (graph_ok if escalated else vec_ok, escalated)


def _auto_cost(
    conf: float,
    vec_ms: int,
    vec_tok: int,
    vec_nf: bool,
    ret_ms: int,
    graph_ms: int,
    graph_tok: int,
    threshold: float,
) -> tuple[int, int]:
    if conf < threshold:
        return ret_ms + graph_ms, graph_tok
    if vec_nf:
        return vec_ms + graph_ms, vec_tok + graph_tok
    return vec_ms, vec_tok


def _summarize(records: list[dict]) -> dict:
    n = len(records) or 1
    singles = [r for r in records if r["type"] == "single"]
    multis = [r for r in records if r["type"] == "multi"]
    return {
        "single_acc": round(sum(r["ok"] for r in singles) / (len(singles) or 1), 3),
        "multi_acc": round(sum(r["ok"] for r in multis) / (len(multis) or 1), 3),
        "overall_acc": round(sum(r["ok"] for r in records) / n, 3),
        "avg_ms": round(sum(r["ms"] for r in records) / n, 1),
        "avg_tokens": round(sum(r["tokens"] for r in records) / n, 1),
        "escalation_rate": round(sum(r["esc"] for r in records) / n, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate RouteLens routing")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of questions")
    args = parser.parse_args()

    questions = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
    if args.limit > 0:
        questions = questions[: args.limit]

    engine = Engine.load(INDEX_DIR, OllamaClient())
    cache_path = ROOT / "eval" / ".eval_cache.json"
    cache: dict[str, dict] = {}
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))

    per_q: list[dict] = []

    for i, item in enumerate(questions, start=1):
        print(f"[{i}/{len(questions)}] {item['id']}", flush=True)
        if item["id"] in cache:
            per_q.append(cache[item["id"]])
            continue
        q = item["question"]
        kws = item["answer_keywords"]
        v = engine.ask(q, mode="vector")
        g = engine.ask(q, mode="graph")
        conf = score(q, v.hits, engine.g, threshold=CONF_THRESHOLD)

        vec_ok = is_correct(v.answer.text, kws)
        graph_ok = is_correct(g.answer.text, kws)
        rec = {
            "id": item["id"],
            "type": item["type"],
            "question": q,
            "conf": conf.score,
            "vec_ok": vec_ok,
            "vec_nf": v.answer.not_found,
            "vec_ms": v.timings["total_ms"],
            "vec_tok": v.tokens,
            "ret_ms": v.timings["retrieve_ms"],
            "graph_ok": graph_ok,
            "graph_ms": g.timings["total_ms"],
            "graph_tok": g.tokens,
        }
        per_q.append(rec)
        cache[item["id"]] = rec
        cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")

    vec_rows = [{"type": r["type"], "ok": r["vec_ok"], "ms": r["vec_ms"], "tokens": r["vec_tok"], "esc": False} for r in per_q]
    graph_rows = [{"type": r["type"], "ok": r["graph_ok"], "ms": r["graph_ms"], "tokens": r["graph_tok"], "esc": True} for r in per_q]

    auto_rows = []
    oracle_rows = []
    for r in per_q:
        a_ok, a_esc = simulate_auto(r["conf"], r["vec_ok"], r["vec_nf"], r["graph_ok"], CONF_THRESHOLD)
        a_ms, a_tok = _auto_cost(r["conf"], r["vec_ms"], r["vec_tok"], r["vec_nf"], r["ret_ms"], r["graph_ms"], r["graph_tok"], CONF_THRESHOLD)
        auto_rows.append({"type": r["type"], "ok": a_ok, "ms": a_ms, "tokens": a_tok, "esc": a_esc})

        o_ok = r["vec_ok"] or r["graph_ok"]
        if r["vec_ok"] and r["graph_ok"]:
            o_ms, o_tok = (r["vec_ms"], r["vec_tok"]) if r["vec_ms"] <= r["graph_ms"] else (r["graph_ms"], r["graph_tok"])
        elif r["graph_ok"]:
            o_ms, o_tok = r["graph_ms"], r["graph_tok"]
        else:
            o_ms, o_tok = r["vec_ms"], r["vec_tok"]
        oracle_rows.append({"type": r["type"], "ok": o_ok, "ms": o_ms, "tokens": o_tok, "esc": False})

    sweep = []
    for step in range(30, 85, 5):
        t = round(step / 100.0, 2)
        s_rows = []
        for r in per_q:
            ok, esc = simulate_auto(r["conf"], r["vec_ok"], r["vec_nf"], r["graph_ok"], t)
            ms, _ = _auto_cost(r["conf"], r["vec_ms"], r["vec_tok"], r["vec_nf"], r["ret_ms"], r["graph_ms"], r["graph_tok"], t)
            s_rows.append({"ok": ok, "esc": esc, "ms": ms})
        n = len(s_rows) or 1
        sweep.append(
            {
                "threshold": t,
                "accuracy": round(sum(x["ok"] for x in s_rows) / n, 3),
                "escalation_rate": round(sum(x["esc"] for x in s_rows) / n, 3),
                "avg_ms": round(sum(x["ms"] for x in s_rows) / n, 1),
            }
        )

    results = {
        "model": LLM_MODEL,
        "threshold": CONF_THRESHOLD,
        "n": len(per_q),
        "rows": {
            "vector": _summarize(vec_rows),
            "graph": _summarize(graph_rows),
            "auto": _summarize(auto_rows),
            "oracle": _summarize(oracle_rows),
        },
        "sweep": sweep,
        "per_question": per_q,
    }

    out_path = ROOT / "eval" / "results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("\n| Route | Single | Multi | Overall | Avg s | Tokens | Esc |")
    print("|---|---|---|---|---|---|---|")
    for name in ("vector", "graph", "auto", "oracle"):
        row = results["rows"][name]
        print(
            f"| {name} | {row['single_acc']:.3f} | {row['multi_acc']:.3f} | {row['overall_acc']:.3f} | "
            f"{row['avg_ms']/1000:.2f} | {row['avg_tokens']:.0f} | {row['escalation_rate']*100:.0f}% |"
        )


if __name__ == "__main__":
    main()
