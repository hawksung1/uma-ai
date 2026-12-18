"""Rule-based decision policy. Pure functions, no I/O -> easy to test and tune."""
from __future__ import annotations
from dataclasses import dataclass, field

from .state import STATS, Action, GameState, TrainingOption


@dataclass
class PolicyConfig:
    # relative value of each stat (tune per target build)
    stat_weight: dict[str, float] = field(default_factory=lambda: {
        "speed": 1.0, "stamina": 0.9, "power": 0.8, "guts": 0.5, "wit": 0.6})
    friend_bonus: float = 6.0
    rainbow_bonus: float = 25.0
    hint_bonus: float = 5.0
    fail_penalty: float = 60.0     # cost of a failed training, in score units
    max_fail_rate: float = 0.20
    rest_energy: int = 30          # at or below this -> rest
    low_mood: int = 2              # at or below this -> outing when training is weak
    weak_score: float = 20.0


def option_score(opt: TrainingOption, cfg: PolicyConfig) -> float:
    base = sum(cfg.stat_weight.get(s, 0.0) * g for s, g in opt.gains.items() if s in STATS)
    base += cfg.friend_bonus * opt.friends + cfg.rainbow_bonus * opt.rainbow
    base += cfg.hint_bonus if opt.hint else 0.0
    return base * (1.0 - opt.fail_rate) - cfg.fail_penalty * opt.fail_rate


def partners(opt: TrainingOption) -> int:
    return opt.friends + opt.rainbow


def decide(state: GameState, cfg: PolicyConfig | None = None) -> tuple[Action, TrainingOption | None]:
    cfg = cfg or PolicyConfig()
    if state.goal_race_today:
        return Action.RACE, None
    if state.bad_condition:
        return Action.INFIRMARY, None
    safe = [o for o in state.options if o.fail_rate <= cfg.max_fail_rate]
    best = max(safe, key=lambda o: option_score(o, cfg), default=None)
    if state.energy <= cfg.rest_energy or best is None:
        return Action.REST, None
    # Guide rule: recreation only when no training has >=2 partners, and never at full energy / Great mood.
    if (partners(best) < 2 and state.mood < 5 and state.energy < 100
            and option_score(best, cfg) < cfg.weak_score):
        return Action.OUTING, None
    return Action.TRAIN, best
