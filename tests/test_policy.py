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


from uma_ai.policy import choose_event, decide_planned, in_summer_camp, turns_to_camp


def test_event_generic_prefers_stat_and_avoids_gamble():
    opts = ["도박: 랜덤 결과", "스피드 +10", "체력 감소"]
    assert choose_event("unknown", opts, table=None) == 1
    assert choose_event("x", ["Gamble ??", "Energy +20"]) == 1


def test_event_title_table_wins():
    t = {"by_title": {"Foo": 0}, "generic": {"energy": 5}}
    assert choose_event("Foo", ["nothing", "energy +10"], table=t) == 0
    assert choose_event("Bar", ["nothing", "energy +10"], table=t) == 1


def test_event_empty_and_tie():
    assert choose_event("x", []) == 0
    assert choose_event("x", ["a", "b"], table={"generic": {}}) == 0


def test_camp_calendar():
    assert in_summer_camp(37) and in_summer_camp(64) and not in_summer_camp(41)
    assert turns_to_camp(36) == 1 and turns_to_camp(70) is None


def test_pre_camp_rests_then_outing():
    opts = [T("speed", {"speed": 40})]
    assert decide_planned(GameState(turn=36, energy=60, mood=5, options=opts))[0] == Action.REST
    assert decide_planned(GameState(turn=36, energy=90, mood=3, options=opts))[0] == Action.OUTING
    assert decide_planned(GameState(turn=36, energy=100, mood=5, options=opts))[0] == Action.TRAIN


def test_finale_prep_conservative():
    opts = [T("speed", {"speed": 60}, fail_rate=0.15)]
    assert decide_planned(GameState(turn=71, energy=80, options=opts))[0] == Action.REST
    assert decide_planned(GameState(turn=71, energy=40, options=opts))[0] == Action.REST


def test_planned_matches_decide_midgame():
    s = GameState(turn=10, energy=80, options=[T("speed", {"speed": 30})])
    assert decide_planned(s) == decide(s)
