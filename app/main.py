import json

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import CONF_THRESHOLD, DOCS_DIR, INDEX_DIR, LLM_MODEL, ROOT
from app.llm import LLMUnavailable, OllamaClient
from app.pipeline import Engine

app = FastAPI(title="RouteLens")
app.mount("/ui", StaticFiles(directory=ROOT / "web"), name="ui")

_ENGINE_CACHE: Engine | None = None


def get_engine() -> Engine:
    global _ENGINE_CACHE
    if _ENGINE_CACHE is None:
        _ENGINE_CACHE = Engine.load(INDEX_DIR, OllamaClient())
    return _ENGINE_CACHE


class AskRequest(BaseModel):
    question: str
    mode: str = "auto"
    # Auto mode only; None uses CONF_THRESHOLD.
    threshold: float | None = Field(default=None, ge=0, le=1)


@app.get("/")
def root():
    index_html = ROOT / "web" / "index.html"
    if index_html.exists():
        return FileResponse(index_html)
    return HTMLResponse("<!doctype html><html><body><h1>RouteLens</h1></body></html>")


@app.post("/api/ask")
def api_ask(req: AskRequest, engine: Engine = Depends(get_engine)):
    try:
        res = engine.ask(req.question, mode=req.mode, threshold=req.threshold)
        return res.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/stats")
def api_stats():
    docs = len(list(DOCS_DIR.glob("*.md"))) if DOCS_DIR.exists() else 0
    chunks = 0
    nodes = 0
    edges = 0
    chunks_path = INDEX_DIR / "chunks.json"
    if chunks_path.exists():
        chunks = len(json.loads(chunks_path.read_text(encoding="utf-8")))
    graph_path = INDEX_DIR / "graph.json"
    if graph_path.exists():
        g_data = json.loads(graph_path.read_text(encoding="utf-8"))
        nodes = len(g_data.get("nodes", []))
        edges = len(g_data.get("links", []))
    return {
        "docs": docs,
        "chunks": chunks,
        "nodes": nodes,
        "edges": edges,
        "threshold": CONF_THRESHOLD,
        "llm_model": LLM_MODEL,
    }


@app.get("/api/eval")
def api_eval():
    res_path = ROOT / "eval" / "results.json"
    if not res_path.exists():
        raise HTTPException(status_code=404, detail="Run: python eval/run_eval.py")
    return json.loads(res_path.read_text(encoding="utf-8"))
