import json
import time
from pathlib import Path

import networkx as nx

from app.answer import answer
from app.confidence import score
from app.config import CONF_THRESHOLD
from app.graph import graph_search, load_graph
from app.hybrid import HybridIndex
from app.models import AskResult, Chunk

# All 5 hits feed the confidence score; only the best 3 are sent to the LLM.
ANSWER_CHUNKS = 3


class Engine:
    def __init__(
        self,
        index: HybridIndex,
        g: nx.MultiDiGraph,
        chunks_by_id: dict[str, Chunk],
        client,
        threshold: float = CONF_THRESHOLD,
    ) -> None:
        self.index = index
        self.g = g
        self.chunks_by_id = chunks_by_id
        self.client = client
        self.threshold = threshold

    @classmethod
    def load(cls, index_dir: Path, client, threshold: float = CONF_THRESHOLD) -> "Engine":
        chunks_path = index_dir / "chunks.json"
        graph_path = index_dir / "graph.json"
        bm25_path = index_dir / "bm25.pkl"
        if not (chunks_path.exists() and graph_path.exists() and bm25_path.exists()):
            raise FileNotFoundError("Index not built. Run: python -m app.build_index")
        raw_chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
        chunks_by_id = {c["id"]: Chunk(**c) for c in raw_chunks}
        index = HybridIndex.load(index_dir)
        g = load_graph(index_dir)
        return cls(index=index, g=g, chunks_by_id=chunks_by_id, client=client, threshold=threshold)

    def ask(self, question: str, mode: str = "auto", threshold: float | None = None) -> AskResult:
        if not question or not question.strip():
            raise ValueError("Question is empty")
        if mode not in {"auto", "vector", "graph"}:
            raise ValueError(f"Invalid mode: {mode}")
        if threshold is None:
            threshold = self.threshold

        t_total = time.perf_counter()
        t_ret = time.perf_counter()
        hits = self.index.search(question, self.client, k=5, depth=20)
        retrieve_ms = int((time.perf_counter() - t_ret) * 1000)

        graph_ms = 0
        llm_ms = 0
        tokens = 0

        if mode == "vector":
            ans = answer(question, [h.chunk for h in hits[:ANSWER_CHUNKS]], self.client)
            llm_ms += ans.ms
            tokens += ans.tokens
            total_ms = int((time.perf_counter() - t_total) * 1000)
            return AskResult(
                question=question,
                mode=mode,
                route="vector",
                escalated=False,
                escalation_stage=None,
                confidence=None,
                answer=ans,
                hits=hits,
                graph=None,
                timings={
                    "retrieve_ms": retrieve_ms,
                    "graph_ms": 0,
                    "llm_ms": llm_ms,
                    "total_ms": total_ms,
                },
                tokens=tokens,
            )

        if mode == "graph":
            t_g = time.perf_counter()
            gr = graph_search(question, self.g, self.chunks_by_id, hits)
            graph_ms = int((time.perf_counter() - t_g) * 1000)
            ans = answer(question, gr.chunks, self.client)
            llm_ms += ans.ms
            tokens += ans.tokens
            total_ms = int((time.perf_counter() - t_total) * 1000)
            return AskResult(
                question=question,
                mode=mode,
                route="graph",
                escalated=False,
                escalation_stage=None,
                confidence=None,
                answer=ans,
                hits=hits,
                graph=gr,
                timings={
                    "retrieve_ms": retrieve_ms,
                    "graph_ms": graph_ms,
                    "llm_ms": llm_ms,
                    "total_ms": total_ms,
                },
                tokens=tokens,
            )

        conf = score(question, hits, self.g, threshold=threshold)
        if conf.score < threshold:
            t_g = time.perf_counter()
            gr = graph_search(question, self.g, self.chunks_by_id, hits)
            graph_ms = int((time.perf_counter() - t_g) * 1000)
            ans = answer(question, gr.chunks, self.client)
            llm_ms += ans.ms
            tokens += ans.tokens
            total_ms = int((time.perf_counter() - t_total) * 1000)
            return AskResult(
                question=question,
                mode=mode,
                route="vector→graph",
                escalated=True,
                escalation_stage="retrieval",
                confidence=conf,
                answer=ans,
                hits=hits,
                graph=gr,
                timings={
                    "retrieve_ms": retrieve_ms,
                    "graph_ms": graph_ms,
                    "llm_ms": llm_ms,
                    "total_ms": total_ms,
                },
                tokens=tokens,
            )

        ans = answer(question, [h.chunk for h in hits[:ANSWER_CHUNKS]], self.client)
        llm_ms += ans.ms
        tokens += ans.tokens
        if ans.not_found:
            conf.reasons.append("Hybrid answer was NOT_FOUND → escalate to GraphRAG")
            t_g = time.perf_counter()
            gr = graph_search(question, self.g, self.chunks_by_id, hits)
            graph_ms = int((time.perf_counter() - t_g) * 1000)
            ans = answer(question, gr.chunks, self.client)
            llm_ms += ans.ms
            tokens += ans.tokens
            total_ms = int((time.perf_counter() - t_total) * 1000)
            return AskResult(
                question=question,
                mode=mode,
                route="vector→graph",
                escalated=True,
                escalation_stage="answer",
                confidence=conf,
                answer=ans,
                hits=hits,
                graph=gr,
                timings={
                    "retrieve_ms": retrieve_ms,
                    "graph_ms": graph_ms,
                    "llm_ms": llm_ms,
                    "total_ms": total_ms,
                },
                tokens=tokens,
            )

        total_ms = int((time.perf_counter() - t_total) * 1000)
        return AskResult(
            question=question,
            mode=mode,
            route="vector",
            escalated=False,
            escalation_stage=None,
            confidence=conf,
            answer=ans,
            hits=hits,
            graph=None,
            timings={
                "retrieve_ms": retrieve_ms,
                "graph_ms": 0,
                "llm_ms": llm_ms,
                "total_ms": total_ms,
            },
            tokens=tokens,
        )
