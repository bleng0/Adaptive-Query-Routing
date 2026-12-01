import time
import requests

from app.config import EMBED_MODEL, LLM_MODEL, OLLAMA_URL
from app.models import LLMOut


class LLMUnavailable(Exception):
    pass


class OllamaClient:
    def __init__(
        self,
        url: str | None = None,
        llm_model: str | None = None,
        embed_model: str | None = None,
        timeout: int = 600,
    ):
        self._url = url
        self._llm_model = llm_model
        self._embed_model = embed_model
        self.timeout = timeout

    @property
    def url(self) -> str:
        return (self._url or OLLAMA_URL).rstrip("/")

    @property
    def llm_model(self) -> str:
        return self._llm_model or LLM_MODEL

    @property
    def embed_model(self) -> str:
        return self._embed_model or EMBED_MODEL

    def _unavailable(self) -> LLMUnavailable:
        return LLMUnavailable(
            f"Ollama is not reachable at {self.url}. Start it with 'ollama serve' and pull the models."
        )

    def chat(self, prompt: str, json_mode: bool = False) -> LLMOut:
        payload: dict = {
            "model": self.llm_model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0},
        }
        if json_mode:
            payload["format"] = "json"
        t0 = time.perf_counter()
        try:
            for attempt in range(3):
                resp = requests.post(
                    f"{self.url}/api/chat",
                    json=payload,
                    timeout=self.timeout,
                )
                if resp.status_code >= 500 and attempt < 2:
                    time.sleep(3)
                    continue
                break
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise self._unavailable() from exc
        data = resp.json()
        ms = int((time.perf_counter() - t0) * 1000)
        return LLMOut(
            text=data.get("message", {}).get("content", ""),
            prompt_tokens=int(data.get("prompt_eval_count") or 0),
            completion_tokens=int(data.get("eval_count") or 0),
            ms=ms,
        )

    def embed(self, texts: list[str], kind: str = "doc") -> list[list[float]]:
        if not texts:
            return []
        prepared = texts
        if self.embed_model.startswith("embeddinggemma"):
            prefix = (
                "title: none | text: "
                if kind == "doc"
                else "task: search result | query: "
            )
            prepared = [prefix + t for t in texts]

        vectors: list[list[float]] = []
        for i in range(0, len(prepared), 32):
            batch = prepared[i : i + 32]
            try:
                for attempt in range(3):
                    resp = requests.post(
                        f"{self.url}/api/embed",
                        json={"model": self.embed_model, "input": batch},
                        timeout=self.timeout,
                    )
                    if resp.status_code >= 500 and attempt < 2:
                        time.sleep(3)
                        continue
                    break
                resp.raise_for_status()
            except requests.RequestException as exc:
                raise self._unavailable() from exc
            vectors.extend(resp.json()["embeddings"])
        return vectors
