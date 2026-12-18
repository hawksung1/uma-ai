# Uma Musume career mechanics (research notes, 2026-12-18)

Sources: uma.guide career-mechanics, prydwen URA training guide, game8 / gamewith / deltiasgaming
friendship-training guides, gametora scenario list (KR). Items marked (?) are unverified for the KR client.

## Per-turn decision rules (prydwen URA guide)
1. Check who is on each of the 5 trainings.
2. Train the main stat if it has >=2 partners; otherwise train wherever most partners are.
3. Recreation only if no training has >=2 partners; never when energy is full or mood is Great.
4. Rest if failure/injury risk >= 20% (unless the gain is huge). Failure rate rises when energy < 50%.
5. Prioritise hints (+5 bond) even without a wanted skill.
6. Do not train a useless stat just for bond.
7. Facility levels up every 4 trainings (URA), lvl 5 after 16 turns.

## Friendship (rainbow) training
- Bond bar turns orange at 80% -> that card can trigger rainbow on its specialty stat (rainbow glow around icon).
- Rainbow is ~2-3x a normal training; stack >=2 rainbows when possible. Do it if energy allows.
- Bond gain: +7 normal training with the card, +5 hint, +2 extra with Charming status.

## Gain formula (uma.guide)
floor[(Base+StatBonus) * prod(1+Friendship/100) * (1+Mood*(1+sum MoodEff/100)) * (1+sum TrainEff/100)
      * (1+0.05*NumCharacters) * (1+Growth/100)]
Max ~+100 per session.

## Energy
- Cost (URA lvl1..5): Speed -21..-27, Stamina -19..-25, Power -20..-26, Guts -22..-28, Wit +5.
- Practice Poor +2% fail, Practice Perfect -2% fail.
- Summer camp (Jul-Aug, Classic & Senior): all facilities lvl 5; Rest/Recreation +40 energy, +1 mood, cures conditions.
- Get to full energy + Great mood before summer camp.

## Races (URA)
- With 35% race bonus: G1 ~13 stat/60 SP (~15 energy); G2/G3 10 stat/47 SP; OP 6 stat/47 SP.
- Budget: 70 turns = ~10 goal races + ~8 summer + ~58 regular.

## Stat targets (1200 Spd/Pow, 600 Wit assumed)
Stamina: sprint 460-520, mile 700-790, medium(2400) 980-1100, long 940-1200.
Guts: sprint 210, mile 260, medium 320, long 380-440.

## Scenarios on the KR server (gametora)
URA(2022-06) / Aoharu / New Track / Grand Live / Grand Masters / Arc / U.A.F. / Taifu / Mecha /
Twinkle Legend (2026-06-15) / Uninhabited Island 무인도 (2026-10-16, newest).
Newer scenarios have higher stat caps (powercreep). Best-horse goal -> prefer the newest scenario.

## Calendar (verified 2026-12-18)
- 72 regular turns, 2 per month, Junior/Classic/Senior 24 each (Early Jan..Late Dec) + finale after Senior Late Dec (umamusu.wiki Game:Career_Mode; uma.guide beginners-ura). Prydwen says "70 turns" (approximation, conflicts).
- Summer camp: Early Jul..Late Aug = 4 turns, Classic + Senior only (uma.guide, altema.jp). Derived turn numbers: 37-40 and 61-64 (UNVERIFIED as printed numbers; derived from month arithmetic; prefer on-screen date).
- Finale prep rule uses turns 70-72. New Year events precede Early Jan; Senior Raffle before Late Jan; inspiration events after Late Mar (Classic/Senior).
- Rest at >=20% fail (strict), tolerate <=25% only for double rainbow (policy decision; prydwen says "unless huge gain").
- Uninhabited Island calendar assumed identical; scenario mechanics unverified (gametora/game8 pages not parsed).
