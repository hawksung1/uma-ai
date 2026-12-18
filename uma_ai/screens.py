"""Screen enum + dispatcher: (detected screen, GameState) -> next abstract action.
Pure logic; button names are abstract keys resolved through Layout.buttons later."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

from .policy import PolicyConfig, decide_planned
from .state import Action, GameState


class Screen(str, Enum):
    HOME = "home"
    MISSION = "mission"
    DAILY_RACE_LIST = "daily_race_list"
    RACE_ENTRY = "race_entry"
    RACE_RESULT = "race_result"
    TRAINING = "training"
    EVENT_CHOICE = "event_choice"
    GIFT = "gift"
    DIALOG = "dialog"
    LOADING = "loading"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Click:
    button: str


@dataclass(frozen=True)
class Wait:
    seconds: float = 1.0


@dataclass(frozen=True)
class Stop:
    reason: str


AbstractAction = Click | Wait | Stop

# Career action -> button name on the career home / training screen.
CAREER_BUTTONS = {
    Action.REST: "rest",
    Action.OUTING: "outing",
    Action.INFIRMARY: "infirmary",
    Action.RACE: "race",
}


def dispatch(screen: Screen, state: GameState, cfg: PolicyConfig | None = None,
             event_choice: int | None = None) -> AbstractAction:
    """Pick the next abstract action. `event_choice` is the 0-based option index
    chosen by policy.choose_event (computed by the caller once OCR is available)."""
    if screen in (Screen.LOADING,):
        return Wait(1.0)
    if screen == Screen.UNKNOWN:
        return Wait(1.0)
    if screen == Screen.MISSION:
        return Click("mission_claim_all")
    if screen == Screen.GIFT:
        return Click("gift_claim_all")
    if screen == Screen.DIALOG:
        return Click("dialog_ok")          # safety.py vetoes paid dialogs
    if screen == Screen.DAILY_RACE_LIST:
        return Click("daily_race_first")
    if screen == Screen.RACE_ENTRY:
        return Click("race_start")
    if screen == Screen.RACE_RESULT:
        return Click("result_next")
    if screen == Screen.EVENT_CHOICE:
        return Click(f"event_choice_{(event_choice or 0) + 1}")
    if screen == Screen.TRAINING:
        act, opt = decide_planned(state, cfg)
        if act == Action.TRAIN and opt is not None:
            return Click(f"train_{opt.stat}")
        return Click(CAREER_BUTTONS[act])
    if screen == Screen.HOME:
        return Click("home_career") if state.turn else Click("home_daily")
    return Stop(f"unhandled screen {screen}")
