import pickle
import re
from pathlib import Path

import chromadb
from rank_bm25 import BM25Okapi

from app.models import Chunk, Hit


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def rrf(rank_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for rank_list in rank_lists:
        for rank, item_id in enumerate(rank_list, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


class HybridIndex:
    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        self.chunks_by_id: dict[str, Chunk] = {}
        self.tokenized: list[list[str]] = []
        self.bm25: BM25Okapi | None = None
        self.collection = None

    def build(self, chunks: list[Chunk], client, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self.chunks = list(chunks)
        self.chunks_by_id = {c.id: c for c in self.chunks}
        self.tokenized = [_tokenize(c.index_text) for c in self.chunks]
        self.bm25 = BM25Okapi(self.tokenized)

        with (path / "bm25.pkl").open("wb") as f:
            pickle.dump({"chunks": self.chunks, "tokenized": self.tokenized}, f)

        chroma_client = chromadb.PersistentClient(path=str(path / "chroma"))
        try:
            chroma_client.delete_collection("chunks")
        except Exception:
            pass
        self.collection = chroma_client.create_collection(
            name="chunks",
            metadata={"hnsw:space": "cosine"},
        )
        if self.chunks:
            embeddings = client.embed([c.index_text for c in self.chunks], kind="doc")
            self.collection.add(
                ids=[c.id for c in self.chunks],
                embeddings=embeddings,
                documents=[c.text for c in self.chunks],
                metadatas=[{"doc": c.doc, "section": c.section} for c in self.chunks],
            )

    @classmethod
    def load(cls, path: Path) -> "HybridIndex":
        idx = cls()
        with (path / "bm25.pkl").open("rb") as f:
            data = pickle.load(f)
        idx.chunks = data["chunks"]
        idx.chunks_by_id = {c.id: c for c in idx.chunks}
        idx.tokenized = data["tokenized"]
        idx.bm25 = BM25Okapi(idx.tokenized)
        chroma_client = chromadb.PersistentClient(path=str(path / "chroma"))
        idx.collection = chroma_client.get_collection("chunks")
        return idx

    def search(self, query: str, client, k: int = 5, depth: int = 20) -> list[Hit]:
        if not self.chunks or self.bm25 is None or self.collection is None:
            return []

        n_docs = len(self.chunks)
        top_n = min(depth, n_docs)

        bm25_scores = self.bm25.get_scores(_tokenize(query))
        bm25_order = sorted(
            range(n_docs),
            key=lambda i: (-bm25_scores[i], self.chunks[i].id),
        )[:top_n]
        bm25_ids = [self.chunks[i].id for i in bm25_order]
        bm25_ranks = {cid: r for r, cid in enumerate(bm25_ids, start=1)}

        q_emb = client.embed([query], kind="query")[0]
        vec_res = self.collection.query(query_embeddings=[q_emb], n_results=top_n)
        vec_ids = vec_res["ids"][0] if vec_res.get("ids") else []
        vec_dists = vec_res["distances"][0] if vec_res.get("distances") else []
        vec_ranks = {cid: r for r, cid in enumerate(vec_ids, start=1)}
        vec_sims = {cid: 1.0 - float(dist) for cid, dist in zip(vec_ids, vec_dists)}

        fused = rrf([bm25_ids, vec_ids], k=60)[:k]
        return [
            Hit(
                chunk=self.chunks_by_id[cid],
                score=score,
                bm25_rank=bm25_ranks.get(cid),
                vec_rank=vec_ranks.get(cid),
                vec_sim=vec_sims.get(cid),
            )
            for cid, score in fused
        ]
