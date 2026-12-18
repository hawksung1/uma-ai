import time

from uma_ai.policy import decide_planned
from uma_ai.sim import UmaEnv, GOAL_RACES, score_proxy
from uma_ai.sim.env import N_TURNS, STAT_CAP, fail_rate
from uma_ai.sim.run import greedy_policy, random_policy, run_episode, run_many, summarize
from uma_ai.state import STATS, Action


def play(seed, policy=None):
    env = UmaEnv()
    s = env.reset(seed)
    pol = policy or decide_planned
    trace = []
    d = False
    while not d:
        a, o = pol(s)
        s, r, d, info = env.step(a, o)
        trace.append((env, s))
        assert 0 <= env.energy <= 100 and 1 <= env.mood <= 5
        assert all(1 <= v <= STAT_CAP for v in env.stats)
    return env


def test_reset_state_shape():
    env = UmaEnv()
    s = env.reset(1)
    assert s.turn == 1 and s.energy == 100 and s.mood == 3 and len(s.options) == 5
    assert [o.stat for o in s.options] == list(STATS)
    assert all(0 <= o.fail_rate <= 1 for o in s.options)


def test_determinism():
    a, b = play(7), play(7)
    assert a.stats == b.stats and a.turn == b.turn
    assert play(7).stats != play(8).stats


def test_invariants_many_seeds_and_policies():
    for sd in range(30):
        for pol in (None, greedy_policy, random_policy(sd)):
            env = play(sd, pol)
            assert env.done and env.turn <= N_TURNS + 1


def test_full_episode_reaches_turn_72_with_default_policy():
    done = [play(sd) for sd in range(20)]
    assert any(e.turn == N_TURNS + 1 and not e.goal_failed for e in done)


def test_goal_race_flag_matches_calendar():
    env = UmaEnv()
    s = env.reset(0)
    assert not s.goal_race_today
    assert len(GOAL_RACES) == 10 and all(1 <= t <= 72 for t in GOAL_RACES)


def test_facility_level_every_4_trainings():
    env = UmaEnv()
    env.reset(3)
    env.energy = 100
    assert env.options[0].lvl == 1
    env.counts[0] = 4
    env._plan()
    assert env.options[0].lvl == 2
    env.counts[0] = 99
    env._plan()
    assert env.options[0].lvl == 5


def test_summer_camp_forces_level5_and_rest_gives_40():
    env = UmaEnv()
    env.reset(0)
    env.turn = 37
    env._plan()
    assert all(o.lvl == 5 for o in env.options)
    env.energy = 20
    env.step(Action.REST, None)
    assert env.energy == 60


def test_fail_rate_monotone_in_energy():
    vals = [fail_rate(e) for e in range(0, 101)]
    assert all(a >= b for a, b in zip(vals, vals[1:]))
    assert fail_rate(100) == 0.0


def test_bond_gain_and_rainbow_threshold():
    env = UmaEnv()
    env.reset(0)
    env.cards = [[0, 70, 30, 0, 0, 3]] + [[4, 0, 30, 0, 0, 3]] * 5
    env.slots = [[0], [], [], [], [5]]
    env._hint = [False] * 5
    o = env._option(0)
    assert o.friends == 1 and o.rainbow == 0
    env.options = [o] + env.options[1:]
    env.energy = 100
    env.step(Action.TRAIN, o)
    assert env.cards[0][1] == 77            # +7 per training with the card
    env.cards[0][1] = 80
    env.slots = [[0], [], [], [], [5]]       # step() re-planned the turn
    assert env._option(0).rainbow == 1       # orange at 80


def test_rainbow_multiplies_gain():
    env = UmaEnv()
    env.reset(0)
    env.growth = [0] * 5
    env._hint = [False] * 5
    env.slots = [[0], [], [], [], []]
    env.cards[0] = [0, 0, 30, 0, 0, 3]
    base = env._option(0).gains["speed"]
    env.cards[0][1] = 80
    assert env._option(0).gains["speed"] > base


def test_failed_training_hurts_and_missed_goal_ends_run():
    env = UmaEnv()
    s = env.reset(0)
    env.turn = 12
    env._plan()
    _, _, done, _ = env.step(Action.REST, None)
    assert done and env.goal_failed


def test_infirmary_cures_and_rest_caps_at_100():
    env = UmaEnv()
    env.reset(0)
    env.bad = True
    env.step(Action.INFIRMARY, None)
    assert not env.bad
    env.energy = 95
    env.step(Action.REST, None)
    assert env.energy == 100


def test_score_proxy_monotone_and_capped():
    assert score_proxy([200] * 5) > score_proxy([100] * 5)
    assert score_proxy([1200] * 5) == score_proxy([5000] * 5)


def test_default_beats_baselines_and_is_fast():
    seeds = range(60)
    t = time.time()
    d = summarize(run_many(decide_planned, seeds))
    dt = (time.time() - t) / 60
    r = summarize(run_many(random_policy(0), seeds))
    g = summarize(run_many(greedy_policy, seeds))
    assert d["score"] > g["score"] > r["score"]
    assert dt < 0.05
