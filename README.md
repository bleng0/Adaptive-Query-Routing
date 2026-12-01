# RouteLens — Adaptive Query Routing between Vector RAG and GraphRAG

RouteLens is a local question-answering web app that routes every query through a fast hybrid search route (BM25 + ChromaDB vectors) first, escalating to a NetworkX knowledge graph (GraphRAG) only when confidence is low. The UI explains every routing decision, confidence signal, citation, subgraph, and token/latency cost.

## Architecture

```
docs/*.md ──▶ section chunks ──┬──▶ ChromaDB + BM25 ──▶ RRF (top 5)
                               └──▶ LLM triples ──────▶ NetworkX graph

question ──▶ hybrid search ──▶ confidence score
                                  ├── score >= threshold ──▶ LLM answer ──▶ (if NOT_FOUND) ─┐
                                  └── score <  threshold ───────────────────────────────────┴─▶ GraphRAG ──▶ cited answer
```

## Confidence & Escalation

Confidence is computed on the top-5 hybrid hits:

`score = 0.5 * top_sim + 0.25 * agreement + 0.25 * coverage - (0.15 if cue else 0.0)`

- `top_sim`: highest cosine similarity from ChromaDB.
- `agreement`: fraction of top-5 hits appearing in both BM25 top-5 and vector top-5.
- `coverage`: fraction of query-matched graph entities present in the top-5 hit texts (`1.0` if none).
- `cue`: `-0.15` penalty when the question contains multi-hop relationship phrasing (e.g. `"by name"`, `"reports to"`, `"whose"`).

Two escalation stages:
1. **Retrieval stage:** `score < CONF_THRESHOLD` (default `0.55`) skips the hybrid LLM call and routes directly to GraphRAG.
2. **Answer stage:** if the hybrid LLM reply is `NOT_FOUND`, RouteLens escalates to GraphRAG.

## Setup (Windows / PowerShell)

```powershell
uv venv --python 3.11 .venv
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt

ollama pull embeddinggemma
# gemma4:12b is assumed already pulled

copy .env.example .env
python -m app.build_index
uvicorn app.main:app --reload
```

Open `http://localhost:8000` in your browser.

## Evaluation

```powershell
python eval/run_eval.py
```

### Results

| Route | Single | Multi | Overall | Avg s | Tokens | Esc |
|---|---|---|---|---|---|---|
| vector | 0.933 | 0.267 | 0.600 | 25.78 | 423 | 0% |
| graph | 0.733 | 0.400 | 0.567 | 31.02 | 942 | 100% |
| auto | 0.800 | 0.400 | 0.600 | 29.07 | 606 | 37% |
| oracle | 0.933 | 0.400 | 0.667 | 25.01 | 475 | 0% |

### Tests

```
31 passed, 1 warning in 5.06s
```

## Limitations

- Small synthetic 10-document corpus with deliberate role/vendor indirection.
- Keyword-match scoring (`answer_keywords` substring check) rather than semantic/LLM grading.
- `CONF_THRESHOLD` is tuned/swept on the same 30-question set.
- Local 4-bit `gemma4:12b` quality and latency (~10–30 s per call on laptop hardware).
