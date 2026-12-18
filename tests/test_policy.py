from uma_ai.policy import decide, option_score, PolicyConfig
from uma_ai.state import Action, GameState, TrainingOption as T


def test_rest_when_low_energy():
    s = GameState(energy=20, options=[T("speed", {"speed": 30})])
    assert decide(s)[0] == Action.REST


def test_picks_highest_score():
    a = T("speed", {"speed": 20}); b = T("power", {"power": 30, "wit": 10}, friends=2)
    s = GameState(energy=80, options=[a, b])
    act, opt = decide(s)
    assert act == Action.TRAIN and opt is b


def test_rainbow_beats_plain():
    s = GameState(energy=80, options=[T("speed", {"speed": 35}), T("stamina", {"stamina": 20}, rainbow=1)])
    assert decide(s)[1].stat == "stamina"


def test_skips_high_fail_rate():
    s = GameState(energy=80, options=[T("speed", {"speed": 60}, fail_rate=0.4)])
    assert decide(s)[0] == Action.REST


def test_outing_when_mood_low_and_weak():
    s = GameState(energy=80, mood=1, options=[T("guts", {"guts": 8})])
    assert decide(s)[0] == Action.OUTING


def test_goal_race_and_infirmary_priority():
    assert decide(GameState(goal_race_today=True))[0] == Action.RACE
    assert decide(GameState(bad_condition=True))[0] == Action.INFIRMARY


def test_fail_rate_lowers_score():
    cfg = PolicyConfig()
    assert option_score(T("speed", {"speed": 30}, fail_rate=0.15), cfg) < option_score(T("speed", {"speed": 30}), cfg)


def test_no_outing_with_two_partners_even_if_mood_low():
    s = GameState(energy=80, mood=1, options=[T("guts", {"guts": 8}, friends=2)])
    assert decide(s)[0] == Action.TRAIN


def test_no_outing_when_mood_great_or_energy_full():
    assert decide(GameState(energy=80, mood=5, options=[T("guts", {"guts": 8})]))[0] == Action.TRAIN
    assert decide(GameState(energy=100, mood=1, options=[T("guts", {"guts": 8})]))[0] == Action.TRAIN
