"""Tune PolicyConfig on the offline simulator: random search + (1+lambda) hill-climb.

    python3 tools/sim_tune.py --iters 25 --lam 6 --train 200 --test 600 [--write-doc]

Fixed seeds (common random numbers) -> deterministic objective. 2 worker processes.
Does NOT touch policy.py defaults; tuned values go to docs/simulator.md only.
"""
from __future__ import annotations
import argparse
import math
import random
import re
import statistics as st
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from uma_ai.policy import PolicyConfig, decide_planned  # noqa: E402
from uma_ai.sim.env import UmaEnv  # noqa: E402
from uma_ai.sim.run import run_episode, summarize  # noqa: E402

# name -> (lo, hi, is_int)
SPACE = {
    "friend_bonus": (0.0, 20.0, False), "rainbow_bonus": (0.0, 60.0, False),
    "hint_bonus": (0.0, 20.0, False), "fail_penalty": (10.0, 200.0, False),
    "max_fail_rate": (0.03, 0.45, False), "big_gain_fail_rate": (0.05, 0.5, False),
    "rainbow_stack_bonus": (0.0, 60.0, False), "pre_camp_rest_energy": (30, 95, True),
    "finale_rest_energy": (20, 90, True), "rest_energy": (5, 60, True),
    "weak_score": (0.0, 60.0, False),
    "w_speed": (0.1, 2.0, False), "w_stamina": (0.1, 2.0, False), "w_power": (0.1, 2.0, False),
    "w_guts": (0.0, 2.0, False), "w_wit": (0.0, 2.0, False),
}
_W = {"w_speed": "speed", "w_stamina": "stamina", "w_power": "power", "w_guts": "guts", "w_wit": "wit"}


def make_cfg(v: dict) -> PolicyConfig:
    c = PolicyConfig()
    sw = dict(c.stat_weight)
    for k, x in v.items():
        if k in _W:
            sw[_W[k]] = x
        else:
            setattr(c, k, int(round(x)) if SPACE[k][2] else x)
    c.stat_weight = sw
    return c


def default_vec() -> dict:
    c = PolicyConfig()
    v = {k: getattr(c, k) for k in SPACE if k not in _W}
    for k, s in _W.items():
        v[k] = c.stat_weight[s]
    return v


_ENV = None


def _scores(args):
    v, seeds = args
    global _ENV
    _ENV = _ENV or UmaEnv()
    cfg = make_cfg(v)
    pol = lambda s: decide_planned(s, cfg)  # noqa: E731
    return [run_episode(_ENV, pol, sd) for sd in seeds]


def evaluate(pool, vecs, seeds):
    """-> list of per-vector result lists (episodes split across 2 workers per vector)."""
    half = len(seeds) // 2
    jobs = []
    for v in vecs:
        jobs += [(v, seeds[:half]), (v, seeds[half:])]
    out = pool.map(_scores, jobs, chunksize=1)
    return [out[2 * i] + out[2 * i + 1] for i in range(len(vecs))]


def mean_score(res):
    return st.fmean(r["score"] for r in res)


def clip(k, x):
    lo, hi, isint = SPACE[k]
    x = min(hi, max(lo, x))
    return float(int(round(x))) if isint else x


def mutate(rng, v, sigma):
    n = dict(v)
    for k in rng.sample(list(SPACE), k=rng.randint(2, 5)):
        lo, hi, _ = SPACE[k]
        n[k] = clip(k, n[k] + rng.gauss(0, sigma * (hi - lo)))
    return n


def paired_ci(a, b):
    d = [x["score"] - y["score"] for x, y in zip(a, b)]
    return st.fmean(d), 1.96 * st.stdev(d) / math.sqrt(len(d))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=25)
    ap.add_argument("--lam", type=int, default=6)
    ap.add_argument("--init-random", type=int, default=12)
    ap.add_argument("--train", type=int, default=200)
    ap.add_argument("--test", type=int, default=600)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--write-doc", action="store_true")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    train = list(range(10_000, 10_000 + a.train))
    test = list(range(50_000, 50_000 + a.test))
    base = default_vec()
    with Pool(2) as pool:
        # stage 1: random search around/over the space
        cands = [base] + [{k: clip(k, rng.uniform(lo, hi)) if rng.random() < 0.5 else base[k]
                           for k, (lo, hi, _) in SPACE.items()} for _ in range(a.init_random)]
        res = evaluate(pool, cands, train)
        scores = [mean_score(r) for r in res]
        bi = max(range(len(cands)), key=scores.__getitem__)
        best, best_s = cands[bi], scores[bi]
        print(f"default train score {scores[0]:.0f}; random-search best {best_s:.0f}", flush=True)
        # stage 2: (1+lambda) hill-climb with shrinking sigma
        sigma = 0.15
        for it in range(a.iters):
            kids = [mutate(rng, best, sigma) for _ in range(a.lam)]
            ks = [mean_score(r) for r in evaluate(pool, kids, train)]
            j = max(range(len(kids)), key=ks.__getitem__)
            if ks[j] > best_s:
                best, best_s = kids[j], ks[j]
                sigma = min(0.3, sigma * 1.2)
            else:
                sigma = max(0.02, sigma * 0.85)
            print(f"iter {it:2d} best {best_s:.0f} sigma {sigma:.3f}", flush=True)
        # held-out evaluation, paired seeds
        rd, rt = evaluate(pool, [base, best], test)
    sd, stt = summarize(rd), summarize(rt)
    dm, dci = paired_ci(rt, rd)
    lines = [f"held-out seeds {test[0]}..{test[-1]} (n={a.test}), train n={a.train}",
             f"default: score {sd['score']:.0f} +-{sd['score_ci95']:.0f}  total_stats {sd['total_stats']:.0f}  "
             f"goal_fail {sd['goal_fail_rate']:.3f}  train_fails {sd['train_fails']:.2f}",
             f"tuned  : score {stt['score']:.0f} +-{stt['score_ci95']:.0f}  total_stats {stt['total_stats']:.0f}  "
             f"goal_fail {stt['goal_fail_rate']:.3f}  train_fails {stt['train_fails']:.2f}",
             f"paired diff (tuned-default): {dm:+.0f} +-{dci:.0f} (95% CI)"]
    vals = ["| param | default | tuned |", "|---|---|---|"]
    for k in SPACE:
        t = best[k]
        vals.append(f"| {k} | {base[k]:g} | {int(t) if SPACE[k][2] else round(t, 3):g} |")
    print("\n".join(lines + vals))
    if a.write_doc:
        doc = ROOT / "docs" / "simulator.md"
        txt = doc.read_text(encoding="utf-8")
        block = ("<!-- TUNED:BEGIN -->\n```\n" + "\n".join(lines) + "\n```\n\n" + "\n".join(vals)
                 + "\n<!-- TUNED:END -->")
        txt = re.sub(r"<!-- TUNED:BEGIN -->.*?<!-- TUNED:END -->", lambda m: block, txt, flags=re.S)
        doc.write_text(txt, encoding="utf-8")


if __name__ == "__main__":
    main()
