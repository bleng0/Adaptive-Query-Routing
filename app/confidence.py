import networkx as nx

from app.config import CONF_THRESHOLD
from app.graph import query_seed_nodes
from app.models import Confidence, Hit

CUES: tuple[str, ...] = (
    "who by name",
    "by name",
    "which person",
    "which team",
    "reports to",
    "depends on",
    "connected",
    "relationship",
    "relate",
    "through",
    "whose",
    "owner of the vendor",
    "of the vendor",
    "responsible for",
)


def score(
    query: str,
    hits: list[Hit],
    g: nx.MultiDiGraph,
    threshold: float = CONF_THRESHOLD,
) -> Confidence:
    top_sim = max((h.vec_sim for h in hits if h.vec_sim is not None), default=0.0)
    agree_count = sum(
        1
        for h in hits[:5]
        if h.bm25_rank is not None
        and h.bm25_rank <= 5
        and h.vec_rank is not None
        and h.vec_rank <= 5
    )
    agreement = agree_count / 5.0

    seeds = query_seed_nodes(query, g)
    hit_texts = [h.chunk.index_text.lower() for h in hits[:5]]
    if not seeds:
        coverage = 1.0
        cov_found = 0
    else:
        cov_found = sum(1 for s in seeds if any(s in t for t in hit_texts))
        coverage = cov_found / len(seeds)

    q_lower = query.lower()
    matched_cue = next((c for c in CUES if c in q_lower), None)
    cue = matched_cue is not None

    raw = 0.5 * top_sim + 0.25 * agreement + 0.25 * coverage - (0.15 if cue else 0.0)
    final = round(max(0.0, min(1.0, raw)), 2)

    reasons: list[str] = [
        f"Best vector match {top_sim:.2f}",
        f"Keyword and vector results agree on {agree_count} of 5",
    ]
    if not seeds:
        reasons.append("No named graph entities in question")
    else:
        reasons.append(f"{cov_found} of {len(seeds)} named entities found in retrieved text")
    if matched_cue:
        reasons.append(f"Question asks for a relationship ('{matched_cue}')")
    if final < threshold:
        reasons.append(f"Score {final:.2f} < threshold {threshold:.2f} → escalate to GraphRAG")
    else:
        reasons.append(f"Score {final:.2f} ≥ threshold {threshold:.2f} → answer with hybrid search")

    return Confidence(
        score=final,
        top_sim=round(top_sim, 2),
        agreement=round(agreement, 2),
        coverage=round(coverage, 2),
        cue=cue,
        reasons=reasons,
    )
