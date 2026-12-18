from uma_ai.policy import (PolicyConfig, calendar_turn, decide, decide_planned, in_summer_camp,
                           option_score, turns_to_camp)
from uma_ai.state import Action, GameState, TrainingOption as T


def test_calendar_arithmetic():
    assert calendar_turn(1) == (1, 0)
    assert calendar_turn(25) == (2, 0)      # Classic Early Jan
    assert calendar_turn(72) == (3, 23)     # Senior Late Dec


def test_summer_camp_turns():
    assert [t for t in range(1, 73) if in_summer_camp(t)] == [37, 38, 39, 40, 61, 62, 63, 64]
    assert turns_to_camp(36) == 1 and turns_to_camp(60) == 1 and turns_to_camp(64) is None


def test_scenario_hook_unknown_falls_back():
    assert in_summer_camp(37, "no_such_scenario")


def test_pre_camp_rests_when_tired():
    s = GameState(turn=36, energy=60, mood=5, options=[T("speed", {"speed": 20})])
    assert decide_planned(s)[0] == Action.REST


def test_pre_camp_outing_when_mood_low():
    s = GameState(turn=36, energy=90, mood=3, options=[T("speed", {"speed": 20})])
    assert decide_planned(s)[0] == Action.OUTING


def test_pre_camp_double_rainbow_still_trains():
    s = GameState(turn=36, energy=60, mood=3, options=[T("speed", {"speed": 40}, rainbow=2)])
    assert decide_planned(s)[0] == Action.TRAIN


def test_finale_prep_avoids_risk():
    s = GameState(turn=71, energy=80, options=[T("speed", {"speed": 40}, fail_rate=0.10)])
    assert decide_planned(s)[0] == Action.REST
    assert decide_planned(GameState(turn=71, energy=50, options=[T("speed", {"speed": 9})]))[0] == Action.REST


def test_fail_threshold_boundary():
    assert decide(GameState(energy=80, options=[T("speed", {"speed": 30}, fail_rate=0.20)]))[0] == Action.REST
    assert decide(GameState(energy=80, mood=5, options=[T("speed", {"speed": 30}, fail_rate=0.19)]))[0] == Action.TRAIN


def test_double_rainbow_tolerates_25pct():
    s = GameState(energy=80, options=[T("speed", {"speed": 40}, rainbow=2, fail_rate=0.22)])
    assert decide(s)[0] == Action.TRAIN
    s = GameState(energy=80, options=[T("speed", {"speed": 40}, rainbow=1, fail_rate=0.22)])
    assert decide(s)[0] == Action.REST


def test_rainbow_stack_scores_superlinear():
    cfg = PolicyConfig()
    one = option_score(T("speed", {"speed": 30}, rainbow=1), cfg)
    two = option_score(T("speed", {"speed": 30}, rainbow=2), cfg)
    assert two - one > cfg.rainbow_bonus


def test_rainbow_prevents_outing():
    s = GameState(energy=80, mood=1, options=[T("guts", {"guts": 3}, rainbow=1)])
    assert decide(s)[0] == Action.TRAIN
