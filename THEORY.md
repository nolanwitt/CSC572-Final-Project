# Theory notes (study notes for the team, not report text)

Check each step yourselves before using it, and write it in your own words.

## Setup

- `X`: the set of feasible rosters. A roster `x` is a 0/1 vector.
- `v`: true player values. `v_hat`: the estimates the solver sees.
- A method picks `x` using `v_hat` and possibly its own random numbers, which
  are independent of `v`.

## Result 1: the IP on posterior means is best on average

Let `mu = E[v | v_hat]`. Because `x` is fixed once `v_hat` (and the method's
random numbers) are known, linearity gives

    E[ v'x | v_hat, x ] = mu'x  <=  max over y in X of mu'y

So no method using the same information, exact or heuristic, has higher
expected true value than the exact IP solved on `mu`.

## Result 2: calibrated estimates need no correction

If `E[v | v_hat] = v_hat`, then `mu = v_hat`, so the ordinary IP is optimal in
expectation.

## Result 3: the optimizer's curse

Treat `v` as fixed, with unbiased estimates `E[v_hat] = v`, and let
`x*(v_hat)` be an exact maximizer of `v_hat'x`.

    E[ v_hat'x* ]  =  E[ max_x v_hat'x ]
                  >=  max_x E[ v_hat'x ]      (max is convex; Jensen)
                   =  max_x v'x
                  >=  E[ v'x* ]

So on average the optimum's estimated value is at least its true value. This
shows the estimate is too optimistic. It does **not** show that another roster
would be better. The proof needs an exact maximizer; for SA and GA we only
observe the effect (figure 8).

Background: Smith and Winkler [6]. Read it and cite it for this idea.

## The correction under a normal model

If `v_i ~ N(m_p, tau_p^2)` for position `p` and `v_hat_i = v_i + e_i` with
`e_i ~ N(0, s_i^2)`, then

    mu_i = m_p + tau_p^2 / (tau_p^2 + s_i^2) * (v_hat_i - m_p)

- If every player in **all** positions has the same shrink factor, then with
  fixed position counts the best roster does not change.
- If the factor is equal within a position but differs between positions, the
  ranking within each position is unchanged, but the salary trade-off between
  positions can change the best roster.
- If `s_i` differs between players, rankings within a position change. This is
  where the correction pays off.

## How our experiments differ from the theory

- Player values are skewed, not normal, so our correction is an approximation
  of `E[v | v_hat]`. Result 1 does not apply to it exactly.
- `m_p` and `tau_p` are estimated from the noisy values. At high noise the
  estimate of `tau_p^2` often falls to zero or below and is floored (74% of
  position groups at level 2 with player-dependent noise). The correction then
  amounts to ranking by `(v_hat - mean) / s^2`: it relies almost entirely on
  knowing who is noisy.
- On real data the correction is a straight line fitted per position, not a
  true posterior mean.

## What the results do not cover

- **Expected value only.** Some fantasy contests reward the chance of a very
  high score, where variance matters (check how Hunter et al. [1] treat this).
- **Averages, not every case.** A heuristic can beat the IP in one gameweek or
  season, as SA and GA did in 2023-24.
- **Uncalibrated estimates.** With them, Result 2 does not apply, and the naive
  IP can lose to another method.
