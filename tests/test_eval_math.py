from eval.run_eval import _auto_cost, is_correct, simulate_auto


def test_is_correct_case_insensitive_all_keywords():
    assert is_correct("Vikram Shah performs it.", ["vikram shah"]) is True
    assert is_correct("PAN and bank account numbers", ["PAN", "bank account"]) is True
    assert is_correct("Only PAN here", ["PAN", "bank account"]) is False


def test_simulate_auto_cases():
    # high conf + vector ok -> (True, False)
    assert simulate_auto(0.70, True, False, False, 0.55) == (True, False)
    # low conf -> takes graph
    assert simulate_auto(0.40, False, False, True, 0.55) == (True, True)
    # vector NOT_FOUND -> takes graph
    assert simulate_auto(0.70, False, True, True, 0.55) == (True, True)
    # high conf + vector wrong -> (False, False)
    assert simulate_auto(0.70, False, False, True, 0.55) == (False, False)


def test_auto_cost_counts_retrieval_once():
    # vec_ms and graph_ms are full request times, so each already includes ret_ms
    assert _auto_cost(0.40, 900, 10, False, 200, 1000, 20, 0.55) == (1000, 20)
    assert _auto_cost(0.70, 900, 10, True, 200, 1000, 20, 0.55) == (1700, 30)
    assert _auto_cost(0.70, 900, 10, False, 200, 1000, 20, 0.55) == (900, 10)
