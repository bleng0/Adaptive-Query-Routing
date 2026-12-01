import math
from pathlib import Path

from app.confidence import score
from app.graph import build_graph
from app.models import Chunk, Hit, Triple


def test_score_high_when_signals_agree():
    g = build_graph([Triple("Ledgerly", "runs on", "CloudNest", "c#0")])
    hits = [
        Hit(Chunk("c#0", "d", "S", "Ledgerly runs on CloudNest."), 0.03, 1, 1, 0.8),
        Hit(Chunk("c#1", "d", "S", "Other text"), 0.03, 2, 2, 0.6),
        Hit(Chunk("c#2", "d", "S", "Other text"), 0.03, 3, 3, 0.5),
    ]
    conf = score("What does Ledgerly run on?", hits, g, threshold=0.55)
    # top_sim = 0.8, agreement = 3/5 = 0.6, coverage = 1.0, cue = False
    # 0.5*0.8 + 0.25*0.6 + 0.25*1.0 = 0.4 + 0.15 + 0.25 = 0.80
    assert math.isclose(conf.score, 0.80)
    assert conf.cue is False


def test_cue_lowers_score():
    g = build_graph([Triple("Ledgerly", "runs on", "CloudNest", "c#0")])
    hits = [
        Hit(Chunk("c#0", "d", "S", "Ledgerly runs on CloudNest."), 0.03, 1, 1, 0.8),
    ]
    conf = score("Who by name owns Ledgerly?", hits, g, threshold=0.55)
    # 0.5*0.8 + 0.25*(1/5) + 0.25*1.0 - 0.15 = 0.4 + 0.05 + 0.25 - 0.15 = 0.55
    assert math.isclose(conf.score, 0.55)
    assert conf.cue is True
