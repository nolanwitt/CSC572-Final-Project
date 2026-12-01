# Results notes (working notes for the team, not report text)

All numbers come from `results/*.csv`, produced by the code in `src/`.
"Points" means total roster points per gameweek. Intervals are 95% bootstrap
intervals over gameweeks and are not adjusted for multiple comparisons.

## Real projections (66 gameweeks, 2023-24 and 2024-25)

| Method | Projected | Actual | Actual minus IP (interval) |
|---|---|---|---|
| IP | 85.9 | 62.7 | 0 |
| IP, corrected | 85.8 | 63.5 | +0.8 (0.0 to +1.7) |
| SA | 84.7 | 62.8 | +0.2 (-1.2 to +1.6) |
| GA | 84.9 | 63.2 | +0.5 (-0.8 to +2.0) |
| PSO | 74.7 | 58.9 | -3.7 (-6.3 to -1.3) |
| Greedy | 73.9 | 58.0 | -4.7 (-7.4 to -1.8) |
| Random | 30.9 | 31.0 | -31.7 (-36.3 to -27.2) |

**The seasons disagree** (`summary_real_by_season.csv`):

| Actual minus IP | 2023-24 | 2024-25 |
|---|---|---|
| SA | +2.4 (+1.0 to +4.0) | -2.1 (-4.3 to -0.2) |
| GA | +2.4 (+0.7 to +4.3) | -1.3 (-3.3 to +0.6) |
| IP, corrected | +1.3 (-0.1 to +2.9) | +0.3 (-0.5 to +1.2) |

- The IP overstates its own score by 23 points on average.
- Pooled, there is no clear difference between IP, SA and GA.
- One season alone would support "heuristics beat the exact optimum"; the other
  would not. Report both.

## Controlled noise (noise level = noise std / std of true values)

- **No inversion:** mean true value of SA, GA and PSO never exceeds the IP's,
  at any level, with either noise type.
- **The gap closes:** SA and GA trail the IP by about 1.1 points with no noise
  and by 0.5 or less at level 2. Under player-dependent noise some intervals
  include zero (SA from level 1).
- **Equal noise:** the corrected IP does not help; it is slightly worse (about
  0.3 points) from level 1.
- **Player-dependent noise:** the corrected IP gains 1.3 points at level 0.5,
  7.9 at level 1 and 22.9 at level 2.

## Optimizer's curse (figure 8)

Estimated minus true value of the chosen roster, in points:

| Noise level | 0.5 | 1 | 2 |
|---|---|---|---|
| IP, equal noise | 9.3 | 29.2 | 79.3 |
| SA, equal noise | 9.4 | 29.2 | 79.2 |
| IP, player-dependent | 10.6 | 36.3 | 100.4 |
| SA, player-dependent | 10.4 | 36.1 | 100.3 |

- SA and GA are about as overoptimistic as the IP. Being slightly short of the
  optimum does not protect them.
- PSO is less overoptimistic, but its true value is also lower than the IP's.
  Less disappointment is not the same as a better roster.

## Wrong noise assumptions (figure 9, player-dependent noise only)

Corrected IP minus ordinary IP, in true points:

| Assumed noise | 0.5 | 1 | 2 |
|---|---|---|---|
| Known exactly | +1.3 | +7.9 | +22.6 |
| All std halved | +0.6 | +4.0 | +6.3 |
| All std doubled | -6.0 | +6.1 | +23.9 |
| 10% of players mislabeled | +0.5 | +4.2 | +13.5 |
| 25% of players mislabeled | -0.4 | +0.2 | +4.9 |
| Assumed equal | +0.0 | -0.2 | +1.2 |

- The gain depends on knowing **which** players are noisy. Mislabeling 10%
  removes roughly 40-60% of it, and mislabeling 25% removes most of it.
- A wrong overall noise scale can make the correction worse than no correction
  (std doubled, low noise).
- These numbers use a rescaled form of the correction for numerical stability.
  With known noise it matches the earlier sweep to within about 0.2 points.

## Budget, solve time, overlap

- Actual points mostly rise with more evaluations. SA and GA dip slightly from
  10,000 to 30,000, but neither value differs clearly from the IP (22
  gameweeks). This is not evidence that stopping early helps.
- The IP solves in milliseconds (all timed runs under 0.1 s), so tractability
  gives no reason to prefer a heuristic at this size.
- Roster overlap with the IP: SA 81%, GA 82%, PSO 48%.
- Evaluation budget needed: SA is ahead at small budgets; GA catches up by
  about 10,000.

## Caveats the report must state

- The corrected IP in the noise study is **given each player's noise level**.
  Real forecasters would have to estimate it, so those gains are optimistic.
- Player-dependent noise is a **random half** of players (multipliers 0.2 and
  1.4). It is not tied to playing time, unlike the example in the plan.
- In the noise study the "true" values are our projections.
- The correction assumes a normal prior, but player values are skewed, so it is
  not exactly optimal. This and the different shrink factors per position are
  likely, untested reasons for the equal-noise loss.
- At high noise the estimated prior variance is often floored (see THEORY.md).
- The real-data projection is simple (weighted past points). It overstates high
  values and understates low ones (figure 1).
- PSO's weakness reflects our encoding and tuning ranges, not PSO in general.
- Tuning was light, on 2022-23 only. The calibration data includes that season.
- One roster per gameweek; no captain, bench or transfers.
- Solve times depend on the machine (measured on a Windows PC, not Colab).
