"""Rule-based decision policy. Pure functions, no I/O -> easy to test and tune."""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path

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


# ---------------------------------------------------------------- events
EVENTS_PATH = Path(__file__).resolve().parent.parent / "docs" / "knowledge" / "events.json"


def load_events(path: Path | str = EVENTS_PATH) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"by_title": {}, "generic": {}}


def option_text_score(text: str, generic: dict[str, float]) -> float:
    t = text.lower()
    return sum(w for k, w in generic.items() if k.lower() in t)


def choose_event(title: str, options: list[str], table: dict | None = None) -> int:
    """0-based option index. Exact title match in the table wins; otherwise keyword
    fallback: prefer energy/stat-ups, avoid gamble/penalty options. Ties -> first."""
    if not options:
        return 0
    table = table if table is not None else load_events()
    idx = table.get("by_title", {}).get(title)
    if isinstance(idx, int) and 0 <= idx < len(options):
        return idx
    generic = table.get("generic", {})
    scores = [option_text_score(o, generic) for o in options]
    return max(range(len(options)), key=lambda i: (scores[i], -i))


# ---------------------------------------------------------------- calendar rules
# URA: 72 turns; junior 1-24, classic 25-48, senior 49-72. Summer camp = Jul-Aug (4 half-months).
SUMMER_CAMPS = (range(37, 41), range(61, 65))
FINALE_PREP = range(70, 73)        # last turns before the URA finale


def in_summer_camp(turn: int) -> bool:
    return any(turn in r for r in SUMMER_CAMPS)


def turns_to_camp(turn: int) -> int | None:
    starts = [r.start - turn for r in SUMMER_CAMPS if r.start > turn]
    return min(starts) if starts else None


def decide_planned(state: GameState, cfg: PolicyConfig | None = None) -> tuple[Action, TrainingOption | None]:
    """decide() plus calendar rules: arrive at summer camp with full energy + Great mood
    (camp rest/outing give +40 energy, so inside camp the normal policy is fine);
    stay safe (no risky training) during finale prep."""
    cfg = cfg or PolicyConfig()
    if state.goal_race_today or state.bad_condition:
        return decide(state, cfg)
    if turns_to_camp(state.turn) == 1:      # last turn before camp
        if state.energy < 100 and state.energy <= 70:
            return Action.REST, None
        if state.mood < 5 and state.energy < 100:
            return Action.OUTING, None
    if state.turn in FINALE_PREP:
        if state.energy < 60:
            return Action.REST, None
        safe = PolicyConfig(**{**cfg.__dict__, "max_fail_rate": 0.05})
        return decide(state, safe)
    return decide(state, cfg)
