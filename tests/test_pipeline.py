import pytest

from tests.fakes import make_engine


def test_auto_escalates_on_low_confidence(tmp_path):
    engine = make_engine(tmp_path, replies=["Vikram Shah [1]"], threshold=0.99)
    res = engine.ask("Who reviews Ledgerly?", mode="auto")
    assert res.route == "vector→graph"
    assert res.escalation_stage == "retrieval"
    assert res.escalated is True
    assert len(engine.client.prompts) == 1


def test_auto_escalates_on_not_found(tmp_path):
    engine = make_engine(tmp_path, replies=["NOT_FOUND", "Answer [1]"], threshold=0.0)
    res = engine.ask("Who reviews Ledgerly?", mode="auto")
    assert res.route == "vector→graph"
    assert res.escalation_stage == "answer"
    assert len(engine.client.prompts) == 2
    assert res.answer.not_found is False


def test_auto_stays_vector(tmp_path):
    engine = make_engine(tmp_path, replies=["Answer [1]"], threshold=0.0)
    res = engine.ask("How many days of annual leave?", mode="auto")
    assert res.route == "vector"
    assert res.graph is None
    assert res.escalated is False


def test_threshold_can_be_set_per_question(tmp_path):
    engine = make_engine(tmp_path, replies=["Answer [1]", "Answer [1]", "Answer [1]"], threshold=0.0)
    res = engine.ask("How many days of annual leave?", threshold=1.0)
    assert res.escalation_stage == "retrieval"
    assert "threshold 1.00" in res.confidence.reasons[-1]
    # The engine's own default is untouched, and 0 is a real value, not "unset".
    assert engine.ask("How many days of annual leave?").route == "vector"
    engine.threshold = 1.0
    assert engine.ask("How many days of annual leave?", threshold=0.0).route == "vector"


def test_empty_question_raises(tmp_path):
    engine = make_engine(tmp_path)
    with pytest.raises(ValueError, match="Question is empty"):
        engine.ask("   ")
