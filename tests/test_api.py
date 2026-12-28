from fastapi.testclient import TestClient

from app.llm import LLMUnavailable
from app.main import app, get_engine
from tests.fakes import make_engine


def test_ask_returns_route_and_citations(tmp_path):
    engine = make_engine(tmp_path, replies=["24 days [1]."], threshold=0.0)
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        client = TestClient(app)
        resp = client.post("/api/ask", json={"question": "How many days of annual leave?", "mode": "auto"})
        assert resp.status_code == 200
        data = resp.json()
        assert "route" in data
        assert "citations" in data["answer"]
        assert "reasons" in data["confidence"]
        assert "total_ms" in data["timings"]
    finally:
        app.dependency_overrides.clear()


def test_ask_empty_is_400(tmp_path):
    engine = make_engine(tmp_path)
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        client = TestClient(app)
        resp = client.post("/api/ask", json={"question": "   ", "mode": "auto"})
        assert resp.status_code == 400
        assert resp.json()["detail"] == "Question is empty"
    finally:
        app.dependency_overrides.clear()


def test_ask_accepts_threshold_and_rejects_out_of_range(tmp_path):
    engine = make_engine(tmp_path, replies=["24 days [1]."], threshold=0.0)
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        client = TestClient(app)
        body = {"question": "How many days of annual leave?", "mode": "auto"}
        resp = client.post("/api/ask", json={**body, "threshold": 1.0})
        assert resp.json()["escalation_stage"] == "retrieval"
        assert client.post("/api/ask", json={**body, "threshold": 1.5}).status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_ask_ollama_down_is_503(tmp_path):
    engine = make_engine(tmp_path)

    def _boom(*args, **kwargs):
        raise LLMUnavailable("Ollama is not reachable at http://localhost:11434. Start it with 'ollama serve' and pull the models.")

    engine.client.embed = _boom
    app.dependency_overrides[get_engine] = lambda: engine
    try:
        client = TestClient(app)
        resp = client.post("/api/ask", json={"question": "Annual leave?", "mode": "auto"})
        assert resp.status_code == 503
        assert "ollama serve" in resp.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_root_serves_html():
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
