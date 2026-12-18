from uma_ai.screens import Click, Screen, Stop, Wait, dispatch
from uma_ai.state import GameState, TrainingOption as T


def test_simple_screens():
    s = GameState()
    assert dispatch(Screen.MISSION, s) == Click("mission_claim_all")
    assert dispatch(Screen.GIFT, s) == Click("gift_claim_all")
    assert dispatch(Screen.RACE_RESULT, s) == Click("result_next")
    assert isinstance(dispatch(Screen.UNKNOWN, s), Wait)
    assert isinstance(dispatch(Screen.LOADING, s), Wait)


def test_event_choice_button():
    assert dispatch(Screen.EVENT_CHOICE, GameState(), event_choice=1) == Click("event_choice_2")
    assert dispatch(Screen.EVENT_CHOICE, GameState()) == Click("event_choice_1")


def test_training_uses_policy():
    s = GameState(turn=5, energy=80, options=[T("power", {"power": 30})])
    assert dispatch(Screen.TRAINING, s) == Click("train_power")
    assert dispatch(Screen.TRAINING, GameState(turn=5, energy=10)) == Click("rest")
    assert dispatch(Screen.TRAINING, GameState(goal_race_today=True)) == Click("race")


def test_unhandled_screen_stops():
    assert isinstance(dispatch("weird", GameState()), Stop)
