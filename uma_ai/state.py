from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

STATS = ("speed", "stamina", "power", "guts", "wit")


class Action(str, Enum):
    TRAIN = "train"
    REST = "rest"
    OUTING = "outing"
    INFIRMARY = "infirmary"
    RACE = "race"


@dataclass
class TrainingOption:
    stat: str                      # one of STATS
    gains: dict[str, int] = field(default_factory=dict)  # stat -> expected gain
    fail_rate: float = 0.0         # 0.0 - 1.0
    friends: int = 0               # support cards present on this training
    rainbow: int = 0               # friendship-training (rainbow) cards present
    hint: bool = False


@dataclass
class GameState:
    turn: int = 0
    energy: int = 100              # 0 - 100
    mood: int = 3                  # 1 (worst) .. 5 (best)
    bad_condition: bool = False    # e.g. debuff that needs the infirmary
    goal_race_today: bool = False
    options: list[TrainingOption] = field(default_factory=list)
