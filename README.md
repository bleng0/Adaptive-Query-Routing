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
1. **Retrieval stage:** `score < CONF_THRESHOLD` (default `0.70`) skips the hybrid LLM call and routes directly to GraphRAG.
2. **Answer stage:** if the hybrid LLM reply is `NOT_FOUND`, RouteLens escalates to GraphRAG.

In Auto mode the threshold can also be set per question, with the slider in the UI or `threshold` (0 to 1) in `POST /api/ask`.

All 5 hits feed the confidence score, but only the best 3 are sent to the LLM.

**Graph route:** starts from the best 3 hits and, for each role or vendor mentioned, adds the chunk that defines it (up to 3 more). Added chunks are read too, so vendor → role → person → manager chains are followed.

**Headings:** each chunk is indexed together with its section heading (`Chunk.index_text`). After changing documents or indexing code, rebuild with `python -m app.build_index`.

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

Measured on 28 December 2026 through the running app: 30 questions, 2 rounds, identical grading in both.

| Route | Single | Multi | Overall | Avg s | Tokens | Esc |
|---|---|---|---|---|---|---|
| vector | 0.933 | 0.200 | 0.567 | 0.41 | 383 | 0% |
| graph | 1.000 | 1.000 | 1.000 | 0.57 | 601 | 100% |
| auto | 0.933 | 1.000 | 0.967 | 0.51 | 519 | 57% |

The retrieval was improved using these questions. On 20 new ones: vector 13, graph 17, auto 17.

### Tests

```
37 passed
```

## Limitations

- Small synthetic 10-document corpus with deliberate role/vendor indirection.
- Keyword-match scoring (`answer_keywords` substring check) rather than semantic/LLM grading.
- `CONF_THRESHOLD` is tuned/swept on the same 30-question set.
- Local 4-bit `gemma4:12b` quality and latency (~10–30 s per call on laptop hardware).
