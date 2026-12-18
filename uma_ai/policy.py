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
    max_fail_rate: float = 0.20    # prydwen: rest at >=20% risk unless the gain is huge -> strict '<'
    big_gain_fail_rate: float = 0.25   # allowed only for a stacked rainbow (>=2) training
    rainbow_stack_bonus: float = 20.0  # extra per rainbow beyond the first (stacking is the goal)
    pre_camp_rest_energy: int = 70     # last turn before camp: rest at or below this
    finale_rest_energy: int = 60
    finale_max_fail_rate: float = 0.06
    rest_energy: int = 30          # at or below this -> rest
    low_mood: int = 2              # at or below this -> outing when training is weak
    weak_score: float = 20.0


def option_score(opt: TrainingOption, cfg: PolicyConfig) -> float:
    base = sum(cfg.stat_weight.get(s, 0.0) * g for s, g in opt.gains.items() if s in STATS)
    base += cfg.friend_bonus * opt.friends + cfg.rainbow_bonus * opt.rainbow
    base += cfg.hint_bonus if opt.hint else 0.0
    base += cfg.rainbow_stack_bonus * max(0, opt.rainbow - 1)
    return base * (1.0 - opt.fail_rate) - cfg.fail_penalty * opt.fail_rate


def partners(opt: TrainingOption) -> int:
    return opt.friends + opt.rainbow


def _fail_ok(o: TrainingOption, cfg: PolicyConfig) -> bool:
    if o.fail_rate < cfg.max_fail_rate:
        return True
    return o.rainbow >= 2 and o.fail_rate <= cfg.big_gain_fail_rate


def decide(state: GameState, cfg: PolicyConfig | None = None) -> tuple[Action, TrainingOption | None]:
    cfg = cfg or PolicyConfig()
    if state.goal_race_today:
        return Action.RACE, None
    if state.bad_condition:
        return Action.INFIRMARY, None
    safe = [o for o in state.options if _fail_ok(o, cfg)]
    best = max(safe, key=lambda o: option_score(o, cfg), default=None)
    if state.energy <= cfg.rest_energy or best is None:
        return Action.REST, None
    # Guide rule: recreation only when no training has >=2 partners, and never at full energy / Great mood.
    if (partners(best) < 2 and best.rainbow == 0 and state.mood < 5 and state.energy < 100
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
# Calendar (month-based, verified): 2 turns per month; Junior/Classic/Senior = 24 turns each
# (Early Jan .. Late Dec), 72 regular turns (umamusu.wiki Game:Career_Mode). Summer camp = Early Jul..Late Aug,
# 4 turns, Classic and Senior only (uma.guide, altema.jp). Turn numbers below are DERIVED from that
# arithmetic (Classic Early Jan = turn 25 -> Early Jul = 37; Senior Early Jan = 49 -> Early Jul = 61);
# no source prints them. Prefer a date read from the screen when available (see docs/knowledge/mechanics.md).
TURNS_PER_YEAR = 24


@dataclass(frozen=True)
class ScenarioProfile:
    name: str
    camps: tuple[range, ...] = (range(37, 41), range(61, 65))
    finale_prep: range = range(70, 73)   # last 3 regular turns before the finale (turn 72 = Senior Late Dec)
    # per-scenario hook: extra stat weights merged over the default config (e.g. Uninhabited Island)
    stat_weight_overrides: tuple[tuple[str, float], ...] = ()


SCENARIOS: dict[str, ScenarioProfile] = {
    "default": ScenarioProfile("default"),
    "ura": ScenarioProfile("ura"),
    # Uninhabited Island (KR 2026-10-16): same Jan-Dec calendar assumed; scenario-specific rules unverified.
    "uninhabited_island": ScenarioProfile("uninhabited_island"),
}


def calendar_turn(turn: int) -> tuple[int, int]:
    """(year 1..3, half-month index 0..23) for a 1-based regular turn."""
    return (turn - 1) // TURNS_PER_YEAR + 1, (turn - 1) % TURNS_PER_YEAR


def in_summer_camp(turn: int, scenario: str = "default") -> bool:
    return any(turn in r for r in SCENARIOS.get(scenario, SCENARIOS["default"]).camps)


def turns_to_camp(turn: int, scenario: str = "default") -> int | None:
    sp = SCENARIOS.get(scenario, SCENARIOS["default"])
    starts = [r.start - turn for r in sp.camps if r.start > turn]
    return min(starts) if starts else None


# Back-compat module constants
SUMMER_CAMPS = SCENARIOS["default"].camps
FINALE_PREP = SCENARIOS["default"].finale_prep


def decide_planned(state: GameState, cfg: PolicyConfig | None = None,
                   scenario: str = "default") -> tuple[Action, TrainingOption | None]:
    """decide() plus calendar rules: arrive at summer camp with good energy + Great mood
    (camp rest/outing give +40 energy, so inside camp the normal policy is fine);
    stay safe (no risky training) during finale prep."""
    cfg = cfg or PolicyConfig()
    sp = SCENARIOS.get(scenario, SCENARIOS["default"])
    if state.goal_race_today or state.bad_condition:
        return decide(state, cfg)
    if turns_to_camp(state.turn, scenario) == 1:      # last turn before camp
        best_rainbow = any(o.rainbow >= 2 and _fail_ok(o, cfg) for o in state.options)
        if not best_rainbow:
            if state.energy <= cfg.pre_camp_rest_energy:
                return Action.REST, None
            if state.mood < 5 and state.energy < 100:
                return Action.OUTING, None
    if state.turn in sp.finale_prep:
        if state.energy < cfg.finale_rest_energy:
            return Action.REST, None
        safe = PolicyConfig(**{**cfg.__dict__, "max_fail_rate": cfg.finale_max_fail_rate,
                               "big_gain_fail_rate": cfg.finale_max_fail_rate})
        return decide(state, safe)
    return decide(state, cfg)
