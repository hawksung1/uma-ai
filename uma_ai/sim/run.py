"""Run N episodes of a policy in the simulator and report stats.

    python3 -m uma_ai.sim.run --n 200 --policy default|random|greedy
"""
from __future__ import annotations
import argparse
import random
import statistics as st
import time
from typing import Callable

from ..policy import decide_planned
from ..state import STATS, Action, GameState, TrainingOption
from .env import UmaEnv

Policy = Callable[[GameState], tuple[Action, "TrainingOption | None"]]


def _forced(s: GameState):
    if s.goal_race_today:
        return Action.RACE, None
    if s.bad_condition:
        return Action.INFIRMARY, None
    return None


def random_policy(seed: int = 0) -> Policy:
    rng = random.Random(seed)

    def pol(s: GameState):
        f = _forced(s)
        if f:
            return f
        k = rng.randrange(7)
        if k < 5:
            return Action.TRAIN, s.options[k]
        return (Action.REST, None) if k == 5 else (Action.OUTING, None)
    return pol


def greedy_policy(s: GameState):
    """Highest raw gain sum, ignoring failure rate; rests only when energy <= 10."""
    f = _forced(s)
    if f:
        return f
    if s.energy <= 10:
        return Action.REST, None
    return Action.TRAIN, max(s.options, key=lambda o: sum(o.gains.values()))


def run_episode(env: UmaEnv, policy: Policy, seed: int) -> dict:
    s = env.reset(seed)
    d = False
    info = {}
    while not d:
        a, o = policy(s)
        s, _, d, info = env.step(a, o)
    return {"score": info["score"], "stats": list(env.stats), "turns": env.turn - 1,
            "goal_failed": env.goal_failed, "train_fails": env.train_fails, "rests": env.rests,
            "outings": env.outings, "rainbows": env.rainbows, "finale_ok": bool(env.finale_ok)}


def run_many(policy: Policy, seeds, env: UmaEnv | None = None) -> list[dict]:
    env = env or UmaEnv()
    return [run_episode(env, policy, sd) for sd in seeds]


def mean_ci(xs) -> tuple[float, float]:
    n = len(xs)
    m = st.fmean(xs)
    return m, (1.96 * st.stdev(xs) / n ** 0.5 if n > 1 else 0.0)


def summarize(res: list[dict]) -> dict:
    n = len(res)
    m, ci = mean_ci([r["score"] for r in res])
    out = {"n": n, "score": m, "score_ci95": ci,
           "total_stats": st.fmean(sum(r["stats"]) for r in res),
           "goal_fail_rate": sum(r["goal_failed"] for r in res) / n,
           "finale_ok_rate": sum(r["finale_ok"] for r in res) / n,
           "train_fails": st.fmean(r["train_fails"] for r in res),
           "rests": st.fmean(r["rests"] for r in res), "outings": st.fmean(r["outings"] for r in res),
           "rainbows": st.fmean(r["rainbows"] for r in res)}
    for i, name in enumerate(STATS):
        out[name] = st.fmean(r["stats"][i] for r in res)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed0", type=int, default=0)
    ap.add_argument("--policy", choices=("default", "random", "greedy", "all"), default="all")
    a = ap.parse_args(argv)
    pols = {"default": lambda: (lambda s: decide_planned(s)), "random": lambda: random_policy(1),
            "greedy": lambda: greedy_policy}
    names = list(pols) if a.policy == "all" else [a.policy]
    for nm in names:
        t = time.time()
        res = run_many(pols[nm](), range(a.seed0, a.seed0 + a.n))
        r = summarize(res)
        ms = (time.time() - t) / a.n * 1000
        print(f"{nm:8s} score {r['score']:.0f}+-{r['score_ci95']:.0f}  total {r['total_stats']:.0f}  "
              f"goalfail {r['goal_fail_rate']:.2f}  finale {r['finale_ok_rate']:.2f}  trainfail {r['train_fails']:.1f}  "
              f"rest {r['rests']:.1f} out {r['outings']:.1f} rainbow {r['rainbows']:.1f}  {ms:.1f} ms/ep")
        print("         " + " ".join(f"{k[:3]} {r[k]:.0f}" for k in STATS))


if __name__ == "__main__":
    main()
