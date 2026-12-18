# Offline career simulator (uma_ai/sim)

CPU-only, pure Python, ~3 ms per 72-turn episode. Purpose: relative comparison and coarse tuning of
`PolicyConfig`, like the Slay the Spire AI. It is NOT a faithful KR-client emulator: absolute numbers
are meaningless, only rankings between policies are (weakly) informative.

    python3 -m uma_ai.sim.run --n 300            # default vs random vs greedy
    python3 tools/sim_tune.py --iters 40 --lam 8 --init-random 30 --train 300 --test 1000 --write-doc

API: `env = UmaEnv(); s = env.reset(seed); s, reward, done, info = env.step(Action, TrainingOption|None)`.
`s` is a `uma_ai.state.GameState`. Extra attributes: `TrainingOption.lvl`. Reward = delta of score proxy.

## What is modelled
5 facilities, level = 1 + trainings//4 (max 5, forced 5 at camp); 6 support cards re-placed randomly each
turn; bond +7 per training with the card (+5 more on a hint); orange/rainbow at bond >= 80 on the card's
own facility (pal cards: any facility); gain formula from mechanics.md (friendship, mood, training
effect, 5%/card, growth); energy cost per facility/level (Wit +5); failure rate vs energy; failed
training = -5 on the stat, mood -1, half energy cost, 30% bad condition; rest / outing / infirmary;
10 goal races (missing one or too-weak stats ends the run); optional race; summer camp turns 37-40,
61-64 (rest/outing +40 energy, +1 mood, cure); 22%/turn generic events resolved with
`policy.choose_event` over keyword-bearing option texts; URA finale = pass/fail flag at turn 72.

## Simplifications / unverified numbers (?)
All of the following are guesses, not read from the game:
- Base gains per facility/level (BASE table) and energy cost table (cost range from mechanics.md; per-level interpolation is ours).
- Fail curve: 0% at energy >= 65, then +0.95% per missing energy point. Real curve differs; this makes
  "keep energy >= 65" look free, which biases tuning toward resting more. TREAT TUNED rest_* VALUES WITH SUSPICION.
- Mood multiplier +-10% per step; mood does not affect failure rate or race results.
- Card stats (friend % 20-35, training eff 0-10, stat bonus 0-2, specialty weight 3-5 vs 1 each elsewhere),
  deck composition, start stats, hint chance 10% per card, 4% card-event chance: invented.
- Rest = 30/50/50/50/70 energy, outing = +10 energy +1 mood, infirmary = cure only, failure = bad
  condition 30%.  Race: goal win = +5 all stats, -15 energy; optional race +3 all, -15 energy.
- Goal-race pass = total stats >= 14.4*turn and stamina >= 2.1*turn and not bad condition (lenient, invented).
  No real race simulation, no aptitudes, no skills/skill points, no scenario gimmicks, no
  inspiration/spark, no Charming status, no lvl-ups from cards events, no training-type-specific events.
- Score proxy per stat: `s + s^2/1200` with cap 1200, summed. The real rank table is different.
- Event table is 6 generic events; real events are much richer.

## Baselines (300 seeds, `run.py`)
default `decide_planned` ~2300 score, greedy-gain ~1300, random ~1000.

## Tuned config (sim_tune.py output; DO NOT apply blindly, policy.py defaults unchanged)
<!-- TUNED:BEGIN -->
```
held-out seeds 50000..50999 (n=1000), train n=300
default: score 2353 +-34  total_stats 1687  goal_fail 0.153  train_fails 1.97
tuned  : score 2771 +-31  total_stats 1910  goal_fail 0.100  train_fails 0.31
paired diff (tuned-default): +418 +-37 (95% CI)
```

| param | default | tuned |
|---|---|---|
| friend_bonus | 6 | 0 |
| rainbow_bonus | 25 | 60 |
| hint_bonus | 5 | 6.242 |
| fail_penalty | 60 | 72.964 |
| max_fail_rate | 0.2 | 0.087 |
| big_gain_fail_rate | 0.25 | 0.05 |
| rainbow_stack_bonus | 20 | 44.707 |
| pre_camp_rest_energy | 70 | 77 |
| finale_rest_energy | 60 | 51 |
| rest_energy | 30 | 48 |
| weak_score | 20 | 37.559 |
| w_speed | 1 | 1.091 |
| w_stamina | 0.9 | 1.443 |
| w_power | 0.8 | 0.932 |
| w_guts | 0.5 | 0.922 |
| w_wit | 0.6 | 2 |
<!-- TUNED:END -->
