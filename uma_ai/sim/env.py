"""Lightweight URA-style 72-turn career simulator.

Every number marked (?) in docs/simulator.md is unverified against the KR client.
Hot loop is plain Python (no numpy) so one episode costs a few ms.
"""
from __future__ import annotations
import random
from math import floor

from ..state import STATS, Action, GameState, TrainingOption
from ..policy import SCENARIOS, choose_event

N_TURNS = 72
STAT_CAP = 1200
SPEED, STAMINA, POWER, GUTS, WIT = STATS
FACILITIES = STATS                      # facility i trains STATS[i]; card type 5 = pal
PAL = 5
# Goal races (turn numbers, 1-based; derived from the calendar, (?) the exact turns).
GOAL_RACES = (12, 24, 31, 36, 45, 48, 57, 60, 68, 72)
CAMPS = SCENARIOS["ura"].camps          # (37-40, 61-64)
_CAMP = frozenset(t for r in CAMPS for t in r)
_GOALS = frozenset(GOAL_RACES)

# base gains per facility by level 1..5 (?)  facility -> {stat: [lvl1..lvl5]}
BASE = (
    {SPEED: (8, 9, 10, 11, 12), POWER: (4, 4, 4, 5, 5)},
    {STAMINA: (7, 8, 9, 10, 11), GUTS: (4, 4, 4, 5, 5)},
    {POWER: (7, 8, 9, 10, 11), STAMINA: (5, 5, 5, 6, 6)},
    {GUTS: (8, 9, 10, 11, 12), SPEED: (3, 3, 3, 3, 4), POWER: (3, 3, 3, 3, 4)},
    {WIT: (8, 9, 10, 11, 12), SPEED: (2, 2, 2, 3, 3)},
)
ENERGY_COST = ((21, 23, 24, 26, 27), (19, 21, 22, 24, 25), (20, 22, 23, 25, 26),
               (22, 24, 25, 27, 28), (-5, -5, -5, -5, -5))        # Wit gives +5
MOOD_MULT = (0.0, -0.2, -0.1, 0.0, 0.1, 0.2)                      # index = mood 1..5 (?)
# goal-race requirement ramps: (total stats, stamina) (?) deliberately lenient
REQ_TOTAL_PER_TURN = 18.0
REQ_STA_PER_TURN = 3.0

# generic random events: (title, [(option text, effect dict)])  effect keys: energy, mood, stats(list), bond, gamble
EVENTS = (
    ("Lunch break", [("Energy +15", {"energy": 15}), ("Mood +1", {"mood": 1})]),
    ("Friend chat", [("Mood +1, Speed +4", {"mood": 1, "speed": 4}), ("Bond +5", {"bond": 5})]),
    ("Sudden idea", [("Wit +6", {"wit": 6}), ("Gamble: random 50% Speed +15 / 50% energy -10 mood down",
                                              {"gamble": ({"speed": 15}, {"energy": -10, "mood": -1})})]),
    ("Training tip", [("Stamina +5", {"stamina": 5}), ("Power +5", {"power": 5}), ("Guts +5", {"guts": 5})]),
    ("Overwork", [("Energy -10, Speed +8", {"energy": -10, "speed": 8}), ("Energy +10", {"energy": 10})]),
    ("Fan gift", [("Skill hint, Power +3", {"power": 3, "bond": 3}), ("Mood +1", {"mood": 1})]),
)
_EV_TEXTS = tuple([o[0] for o in e[1]] for e in EVENTS)


def stat_score(s: int) -> float:
    """Rank-score proxy per stat (?): convex, capped. Real rank table differs."""
    s = min(s, STAT_CAP)
    return s + s * s / 1200.0


def score_proxy(stats) -> float:
    return sum(stat_score(s) for s in stats)


def fail_rate(energy: int, poor: int = 0) -> float:
    """Training failure probability vs energy (?): 0 above 65, then linear."""
    f = 0.0 if energy >= 65 else (65 - energy) * 0.0095
    f += 0.02 * poor
    return 0.0 if f < 0 else (0.95 if f > 0.95 else f)


class UmaEnv:
    """Gym-like. reset(seed) -> GameState; step(action, option) -> (state, reward, done, info)."""

    def __init__(self, scenario: str = "ura"):
        self.scenario = scenario
        self.rng = random.Random(0)

    # ------------------------------------------------------------ setup
    def reset(self, seed: int | None = None) -> GameState:
        rng = self.rng = random.Random(seed)
        self.turn = 1
        self.energy = 100
        self.mood = 3
        self.bad = False
        self.stats = [rng.randint(70, 110), rng.randint(60, 90), rng.randint(60, 90),
                      rng.randint(50, 80), rng.randint(50, 80)]
        self.growth = [rng.choice((0, 0, 5, 10)) for _ in range(5)]      # per-stat growth % (?)
        self.counts = [0] * 5                                           # trainings per facility
        # 6 support cards: [type, bond, friend%, train_eff%, stat_bonus, specialty_weight]
        self.cards = []
        types = [0, 0, 0, 1, 1, 2, 2, 3, 4, 5, 5]
        for _ in range(6):
            t = rng.choice(types)
            self.cards.append([t, rng.randint(0, 30), rng.choice((20, 25, 30, 35)),
                               rng.choice((0, 0, 5, 10)), rng.choice((0, 1, 1, 2)), rng.choice((3, 4, 5))])
        self.train_fails = 0
        self.rests = self.outings = self.infirm = 0
        self.rainbows = 0
        self.goal_ok = 0
        self.goal_failed = False
        self.finale_ok = None
        self.done = False
        self._prev_score = score_proxy(self.stats)
        self._plan()
        return self._state()

    def _plan(self) -> None:
        """Random card placement + build options for this turn."""
        rng = self.rng
        t = self.turn
        camp = t in _CAMP
        self.camp = camp
        slots = [[] for _ in range(5)]
        for ci, c in enumerate(self.cards):
            typ = c[0]
            if typ == PAL:
                f = rng.randrange(5)
            else:
                # specialty gets weight c[5], each other facility weight 1 (?)
                w = c[5]
                r = rng.random() * (w + 4)
                if r < w:
                    f = typ
                else:
                    k = int(r - w)
                    f = k if k < typ else k + 1
            slots[f].append(ci)
        self.slots = slots
        self._hint = [rng.random() < 0.10 * len(s) for s in slots]
        self.options = [self._option(i) for i in range(5)]

    def _option(self, i: int) -> TrainingOption:
        cards = self.cards
        lvl = 5 if self.camp else min(5, 1 + self.counts[i] // 4)
        present = self.slots[i]
        fr = 1.0
        eff = 0.0
        sb = 0
        friends = rainbow = 0
        for ci in present:
            c = cards[ci]
            if c[1] >= 80 and (c[0] == i or c[0] == PAL):
                fr *= 1.0 + c[2] / 100.0
                rainbow += 1
            else:
                friends += 1
            eff += c[3]
            sb += c[4] if c[0] == i else 0
        mood = MOOD_MULT[self.mood]
        npl = 1.0 + 0.05 * len(present)
        mult = fr * (1.0 + mood) * (1.0 + eff / 100.0) * npl
        gains = {}
        for st, vals in BASE[i].items():
            b = vals[lvl - 1] + (sb if st == STATS[i] else 0)
            g = floor(b * mult * (1.0 + self.growth[STATS.index(st)] / 100.0))
            gains[st] = g if g < 100 else 100
        o = TrainingOption(stat=STATS[i], gains=gains, fail_rate=fail_rate(self.energy, 0),
                           friends=friends, rainbow=rainbow, hint=self._hint[i])
        o.lvl = lvl      # extra attributes for the env / tools
        return o

    def _state(self) -> GameState:
        return GameState(turn=self.turn, energy=self.energy, mood=self.mood, bad_condition=self.bad,
                         goal_race_today=self.turn in _GOALS, options=self.options)

    # ------------------------------------------------------------ step
    def step(self, action: Action, option: TrainingOption | None = None):
        if self.done:
            raise RuntimeError("episode finished; call reset()")
        rng = self.rng
        t = self.turn
        info = {"action": action, "fail": False}
        goal = t in _GOALS
        if action is Action.TRAIN:
            if goal or option is None:
                self._goal(False) if goal else self._noop()
            else:
                self._train(option, info)
        elif action is Action.RACE:
            if goal:
                self._goal(True)
            else:                                    # optional race: small stat gain, costs energy (?)
                self.energy = max(0, self.energy - 15)
                for k in range(5):
                    self.stats[k] = min(STAT_CAP, self.stats[k] + 3)
        else:
            if goal:
                self._goal(False)
            elif action is Action.REST:
                self.rests += 1
                self.energy = min(100, self.energy + (40 if self.camp else rng.choice((30, 50, 50, 50, 70))))
                if self.camp:
                    self.mood = min(5, self.mood + 1)
                    self.bad = False
            elif action is Action.OUTING:
                self.outings += 1
                self.energy = min(100, self.energy + (40 if self.camp else 10))
                self.mood = min(5, self.mood + 1)
                if self.camp:
                    self.bad = False
            elif action is Action.INFIRMARY:
                self.infirm += 1
                self.bad = False
        if not self.done and not goal and rng.random() < 0.22:
            self._event()
        reward = 0.0
        if not self.done:
            self.turn += 1
            if self.turn > N_TURNS:
                self.done = True
                tot = sum(self.stats)
                self.finale_ok = tot >= REQ_TOTAL_PER_TURN * N_TURNS * 0.95 and self.stats[1] >= REQ_STA_PER_TURN * N_TURNS * 0.9
            else:
                self._plan()
        sc = score_proxy(self.stats)
        reward = sc - self._prev_score
        self._prev_score = sc
        info["score"] = sc
        return self._state(), reward, self.done, info

    def _train(self, o: TrainingOption, info: dict) -> None:
        rng = self.rng
        i = STATS.index(o.stat)
        lvl = o.lvl
        cost = ENERGY_COST[i][lvl - 1]
        if rng.random() < o.fail_rate:
            self.train_fails += 1
            info["fail"] = True
            self.stats[i] = max(1, self.stats[i] - 5)
            self.mood = max(1, self.mood - 1)
            self.energy = max(0, self.energy - cost // 2)
            if rng.random() < 0.3:
                self.bad = True
            return
        stats = self.stats
        for st, g in o.gains.items():
            k = STATS.index(st)
            v = stats[k] + g
            stats[k] = v if v < STAT_CAP else STAT_CAP
        e = self.energy - cost
        self.energy = 100 if e > 100 else (0 if e < 0 else e)
        self.counts[i] += 1
        hint = o.hint
        for ci in self.slots[i]:
            c = self.cards[ci]
            if c[1] >= 80 and (c[0] == i or c[0] == PAL):
                self.rainbows += 1
            c[1] = min(100, c[1] + 7 + (5 if hint else 0))
            if rng.random() < 0.04:                # card event (?)
                c[1] = min(100, c[1] + 5)
                self.energy = min(100, self.energy + 5)

    def _noop(self) -> None:           # TRAIN without an option == wasted turn
        pass

    def _goal(self, raced: bool) -> None:
        t = self.turn
        ok = raced and sum(self.stats) >= REQ_TOTAL_PER_TURN * t * 0.8 and self.stats[1] >= REQ_STA_PER_TURN * t * 0.7 \
            and not self.bad
        if ok:
            self.goal_ok += 1
            self.energy = max(0, self.energy - 15)
            for k in range(5):
                self.stats[k] = min(STAT_CAP, self.stats[k] + 5)
        else:
            self.goal_failed = True
            self.done = True

    def _event(self) -> None:
        rng = self.rng
        ei = rng.randrange(len(EVENTS))
        title, opts = EVENTS[ei]
        k = choose_event(title, _EV_TEXTS[ei], _EV_TABLE)
        eff = opts[k][1]
        if "gamble" in eff:
            eff = eff["gamble"][0] if rng.random() < 0.5 else eff["gamble"][1]
        if "energy" in eff:
            self.energy = max(0, min(100, self.energy + eff["energy"]))
        if "mood" in eff:
            self.mood = max(1, min(5, self.mood + eff["mood"]))
        for st in STATS:
            if st in eff:
                j = STATS.index(st)
                self.stats[j] = min(STAT_CAP, self.stats[j] + eff[st])
        if "bond" in eff:
            for c in self.cards:
                c[1] = min(100, c[1] + eff["bond"])


from ..policy import load_events  # noqa: E402
_EV_TABLE = load_events()
