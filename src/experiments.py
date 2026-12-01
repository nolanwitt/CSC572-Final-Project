"""Run all experiments and write CSV files to results/.

Usage:  python src/experiments.py [tune|real|noise|budget|solvetime|misspec|all]

Experiments
  tune      heuristic settings, tuning season only
  real      optimize on projections, score on actual points
  noise     optimize on synthetic noisy values, score on the known truth
  budget    solution quality against evaluation budget, plus traces
  solvetime exact solve time against pool size
  misspec   corrected IP when the assumed noise levels are wrong
"""
import itertools
import random
import sys
import time
import zlib
from multiprocessing import Pool, cpu_count
from pathlib import Path

import numpy as np
import pandas as pd

from data import ROOT, load_season
from instance import from_frame
from projections import (EVAL_SEASONS, TUNING_SEASON, add_projections,
                         choose_halflife, eligible, fit_calibration)
from solvers import (HEURISTICS, solve_greedy, solve_ip, solve_random)

RESULTS = ROOT / "results"
MAX_EVALS = 10000
SEEDS = 10                                  # heuristic seeds, real track
NOISE_LEVELS = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0]  # x std of true values
NOISE_DRAWS = 3                             # noise draws per gameweek
HET_MULTIPLIERS = (0.2, 1.4)                # mean of squares is 1.0
BUDGETS = [100, 300, 1000, 3000, 10000, 30000]
POOL_SIZES = [50, 100, 150, 200, 250, 300]


def stable_seed(*parts):
    """Reproducible seed from labels (Python's hash() changes between runs)."""
    return zlib.crc32("|".join(map(str, parts)).encode())


def build_instances(seasons, halflife, calibration):
    """One dict of arrays per (season, gameweek)."""
    out = []
    for season in seasons:
        pool = eligible(add_projections(load_season(season), halflife))
        for gw, frame in pool.groupby("GW"):
            a = np.array([calibration[p][0] for p in frame["position"]])
            b = np.array([calibration[p][1] for p in frame["position"]])
            proj = frame["proj"].to_numpy(float)
            out.append({
                "season": season, "gw": int(gw), "inst": from_frame(frame),
                "proj": proj, "corrected": a + b * proj,
                "actual": frame["points"].to_numpy(float),
            })
    return out


def total(values, roster):
    return float(sum(values[i] for i in roster))


def overlap(a, b):
    return len(set(a) & set(b)) / len(a)


def score(method, roster, est, truth, ip_roster, ip_value, seconds):
    """Metrics for one roster. est: values optimized; truth: values scored."""
    return {
        "method": method,
        "projected": total(est, roster),
        "realized": total(truth, roster),
        "gap_pct": 100.0 * (ip_value - total(est, roster)) / abs(ip_value),
        "overlap_ip": overlap(roster, ip_roster),
        "seconds": seconds,
    }


def run_methods(inst, est, corrected, truth, seeds, max_evals, label):
    """Run every method on one instance. Returns a list of metric rows."""
    rows = []

    def timed(solve, values, seed):
        start = time.perf_counter()
        roster, _ = solve(inst, values, max_evals=max_evals, seed=seed)
        assert inst.is_feasible(roster)
        return roster, time.perf_counter() - start

    ip_roster, ip_time = timed(solve_ip, est, 0)
    ip_value = total(est, ip_roster)

    def add(method, roster, seconds, seed):
        row = score(method, roster, est, truth, ip_roster, ip_value, seconds)
        row["seed"] = seed
        rows.append(row)

    add("IP", ip_roster, ip_time, 0)
    for method, solve, values in (("IP-corrected", solve_ip, corrected),
                                  ("Oracle", solve_ip, truth),
                                  ("Greedy", solve_greedy, est)):
        roster, seconds = timed(solve, values, 0)
        add(method, roster, seconds, 0)
    for seed in range(seeds):
        s = stable_seed(label, seed)
        roster, seconds = timed(solve_random, est, s)
        add("Random", roster, seconds, seed)
        for method, solve in HEURISTICS.items():
            roster, seconds = timed(solve, est, s)
            add(method, roster, seconds, seed)
    return rows


# ---------------------------------------------------------------- tuning ----
GRIDS = {
    "SA": {"t0": [0.3, 1.0, 3.0], "t_end": [0.005, 0.02, 0.1]},
    "GA": {"pop_size": [40, 80, 160], "mutation": [0.01, 0.03, 0.07]},
    "PSO": {"swarm": [10, 20, 40], "inertia": [0.7, 0.9],
            "v_max": [0.1, 0.2, 0.4]},
}


def _tune_one(job):
    method, params, item = job
    inst, est = item["inst"], item["proj"]
    best = total(est, solve_ip(inst, est)[0])
    gaps = []
    for seed in range(3):
        roster, _ = HEURISTICS[method](inst, est, max_evals=MAX_EVALS,
                                       seed=seed, **params)
        gaps.append(100.0 * (best - total(est, roster)) / best)
    return {"method": method, "params": str(params), "gw": item["gw"],
            "gap_pct": float(np.mean(gaps))}


def tune(pool, halflife, calibration):
    items = build_instances([TUNING_SEASON], halflife, calibration)[::4]
    jobs = [(m, dict(zip(grid, combo)), item)
            for m, grid in GRIDS.items()
            for combo in itertools.product(*grid.values())
            for item in items]
    table = pd.DataFrame(pool.map(_tune_one, jobs))
    table = table.groupby(["method", "params"], as_index=False).gap_pct.mean()
    table = table.sort_values(["method", "gap_pct"])
    table.to_csv(RESULTS / "tuning.csv", index=False)
    print(table.groupby("method").head(3).to_string(index=False))


# ------------------------------------------------------------- real data ----
def _real_one(item):
    label = f"real|{item['season']}|{item['gw']}"
    rows = run_methods(item["inst"], item["proj"], item["corrected"],
                       item["actual"], SEEDS, MAX_EVALS, label)
    for r in rows:
        r.update(season=item["season"], gw=item["gw"], pool=item["inst"].n)
    return rows


def real(pool, halflife, calibration):
    items = build_instances(EVAL_SEASONS, halflife, calibration)
    rows = list(itertools.chain.from_iterable(pool.map(_real_one, items)))
    pd.DataFrame(rows).to_csv(RESULTS / "real.csv", index=False)
    proj = pd.DataFrame({
        "proj": np.concatenate([i["proj"] for i in items]),
        "actual": np.concatenate([i["actual"] for i in items]),
    })
    proj.to_csv(RESULTS / "player_projections.csv", index=False)


# ----------------------------------------------------------- noise sweep ----
def noisy_estimate(truth, positions, level, kind, rng):
    """Add Gaussian noise to `truth` and also return the corrected estimate.

    equal  : every player has the same noise standard deviation
    unequal: a random half of players is far noisier than the other half,
             with the same average noise variance as `equal`
    The correction is the normal-normal posterior mean per position. The
    prior moments are estimated from the noisy values themselves (empirical
    Bayes); the noise standard deviations are assumed known.
    """
    base = level * truth.std()
    if kind == "equal":
        sigma = np.full(len(truth), base)
    else:
        sigma = base * rng.choice(HET_MULTIPLIERS, size=len(truth))
    est = truth + sigma * rng.standard_normal(len(truth))   # not clipped
    corrected = est.copy()
    for p in np.unique(positions):
        m = positions == p
        mu = est[m].mean()
        tau2 = max(est[m].var() - np.mean(sigma[m] ** 2), 1e-6)
        corrected[m] = mu + tau2 / (tau2 + sigma[m] ** 2) * (est[m] - mu)
    return est, corrected


def _noise_one(job):
    item, level, kind, draw = job
    truth = item["proj"]        # plays the role of the unknown true value
    inst = item["inst"]
    label = f"noise|{item['season']}|{item['gw']}|{level}|{kind}|{draw}"
    rng = np.random.default_rng(stable_seed(label))
    est, corrected = noisy_estimate(truth, np.array(inst.pos), level, kind,
                                    rng)
    rows = run_methods(inst, est, corrected, truth, 1, MAX_EVALS, label)
    for r in rows:
        r.update(season=item["season"], gw=item["gw"], level=level,
                 kind=kind, draw=draw)
    return rows


def noise(pool, halflife, calibration):
    items = build_instances(EVAL_SEASONS, halflife, calibration)
    jobs = [(item, level, kind, draw) for item in items
            for level in NOISE_LEVELS for kind in ("equal", "unequal")
            for draw in range(NOISE_DRAWS)]
    rows = list(itertools.chain.from_iterable(
        pool.map(_noise_one, jobs, chunksize=4)))
    pd.DataFrame(rows).to_csv(RESULTS / "noise.csv", index=False)


# ---------------------------------------------------------- budget sweep ----
def _budget_one(job):
    item, method, evals, seed = job
    inst, est, truth = item["inst"], item["proj"], item["actual"]
    ip_value = total(est, solve_ip(inst, est)[0])
    s = stable_seed("budget", item["season"], item["gw"], seed)
    roster, history = HEURISTICS[method](inst, est, max_evals=evals, seed=s)
    row = {"method": method, "evals": evals, "seed": seed,
           "season": item["season"], "gw": item["gw"],
           "gap_pct": 100.0 * (ip_value - total(est, roster)) / ip_value,
           "realized": total(truth, roster)}
    trace = []
    if evals == max(BUDGETS):
        grid = np.unique(np.geomspace(1, evals, 80).astype(int))
        k = 0
        for g in grid:
            while k + 1 < len(history) and history[k + 1][0] <= g:
                k += 1
            if history[k][0] <= g:
                trace.append({"method": method, "eval": int(g),
                              "gap_pct": 100.0 * (ip_value - history[k][1])
                              / ip_value})
    return row, trace


def budget(pool, halflife, calibration):
    items = build_instances(EVAL_SEASONS, halflife, calibration)[::3]
    jobs = [(item, m, e, seed) for item in items for m in HEURISTICS
            for e in BUDGETS for seed in range(5)]
    out = pool.map(_budget_one, jobs, chunksize=2)
    rows = [r for r, _ in out]
    for item in items:      # exact optimum as the reference line
        r = solve_ip(item["inst"], item["proj"])[0]
        rows.append({"method": "IP", "evals": 0, "seed": 0,
                     "season": item["season"], "gw": item["gw"],
                     "gap_pct": 0.0, "realized": total(item["actual"], r)})
    pd.DataFrame(rows).to_csv(RESULTS / "budget.csv", index=False)
    traces = pd.DataFrame(itertools.chain.from_iterable(t for _, t in out))
    traces.groupby(["method", "eval"], as_index=False).gap_pct.mean().to_csv(
        RESULTS / "traces.csv", index=False)


# ------------------------------------------------------------ solve time ----
def solvetime(pool, halflife, calibration):
    """Timed serially (no multiprocessing) so runs do not compete for CPU."""
    items = build_instances(EVAL_SEASONS, halflife, calibration)[::4]
    rows = []
    for item in items:
        rng = random.Random(item["gw"])
        full = item["inst"].n
        frame_season = load_season(item["season"])
        frame = eligible(add_projections(frame_season, halflife))
        frame = frame[frame["GW"] == item["gw"]]
        for size in [s for s in POOL_SIZES if s < full] + [full]:
            sub = frame.iloc[sorted(rng.sample(range(full), size))]
            inst = from_frame(sub)
            values = sub["proj"].to_numpy(float)
            start = time.perf_counter()
            try:
                solve_ip(inst, values)
            except RuntimeError:       # a small random pool can be infeasible
                continue
            rows.append({"size": size, "seconds": time.perf_counter() - start,
                         "season": item["season"], "gw": item["gw"],
                         "full": size == full})
    pd.DataFrame(rows).to_csv(RESULTS / "solvetime.csv", index=False)


# ------------------------------------------------- wrong noise assumptions ----
# Each variant is what the corrected IP *believes* about the noise levels.
VARIANTS = ["known", "std x0.5", "std x2", "10% mislabeled", "25% mislabeled",
            "assumed equal"]


def shrink_centered(est, sigma, positions):
    """Same correction as noisy_estimate, minus each position's prior mean.

    With fixed position counts, subtracting a per-position constant and
    rescaling all values by one positive factor leaves the optimal roster
    unchanged. The rescaling keeps the IP well conditioned when a position's
    estimated prior variance is close to zero. Also returns how many positions
    hit that floor.
    """
    out, floored = np.zeros(len(est)), 0
    for p in np.unique(positions):
        m = positions == p
        raw = est[m].var() - np.mean(sigma[m] ** 2)
        floored += int(raw <= 1e-6)
        tau2 = max(raw, 1e-6)
        out[m] = tau2 / (tau2 + sigma[m] ** 2) * (est[m] - est[m].mean())
    return out / max(np.abs(out).max(), 1e-12), floored


def assumed_sigma(variant, sigma, base, rng):
    if variant == "known":
        return sigma
    if variant == "assumed equal":
        return np.full(len(sigma), base)
    if variant.startswith("std x"):
        return sigma * float(variant.split("x")[1])
    share = float(variant.split("%")[0]) / 100.0
    low, high = (m * base for m in HET_MULTIPLIERS)
    wrong = rng.random(len(sigma)) < share
    return np.where(wrong, np.where(np.isclose(sigma, low), high, low), sigma)


def _misspec_one(job):
    item, level, draw = job
    truth, inst = item["proj"], item["inst"]
    positions = np.array(inst.pos)
    # Same label as the noise sweep, so the noisy estimates are identical.
    label = f"noise|{item['season']}|{item['gw']}|{level}|unequal|{draw}"
    rng = np.random.default_rng(stable_seed(label))
    base = level * truth.std()
    sigma = base * rng.choice(HET_MULTIPLIERS, size=len(truth))
    est = truth + sigma * rng.standard_normal(len(truth))
    ip_true = total(truth, solve_ip(inst, est)[0])
    rows = []
    for variant in VARIANTS:
        guess = assumed_sigma(
            variant, sigma, base,
            np.random.default_rng(stable_seed(label, variant)))
        values, floored = shrink_centered(est, guess, positions)
        roster = solve_ip(inst, values)[0]
        rows.append({"variant": variant, "level": level, "draw": draw,
                     "season": item["season"], "gw": item["gw"],
                     "diff_vs_ip": total(truth, roster) - ip_true,
                     "floored_positions": floored})
    return rows


def misspec(pool, halflife, calibration):
    items = build_instances(EVAL_SEASONS, halflife, calibration)
    jobs = [(item, level, draw) for item in items
            for level in NOISE_LEVELS if level > 0
            for draw in range(NOISE_DRAWS)]
    rows = itertools.chain.from_iterable(
        pool.map(_misspec_one, jobs, chunksize=4))
    pd.DataFrame(list(rows)).to_csv(RESULTS / "misspec.csv", index=False)


STAGES = {"tune": tune, "misspec": misspec, "real": real, "noise": noise, "budget": budget,
          "solvetime": solvetime}


def main(argv):
    RESULTS.mkdir(exist_ok=True)
    names = argv or ["all"]
    if names == ["all"]:
        names = list(STAGES)
    halflife, rmse = choose_halflife()
    rmse.to_csv(RESULTS / "halflife.csv", index=False)
    calibration = fit_calibration(halflife)
    pd.DataFrame([{"position": p, "intercept": a, "slope": b}
                  for p, (a, b) in calibration.items()]).to_csv(
        RESULTS / "calibration.csv", index=False)
    print("half-life", halflife, "calibration", calibration, flush=True)
    with Pool(max(1, cpu_count() - 1)) as pool:
        for name in names:
            start = time.perf_counter()
            STAGES[name](pool, halflife, calibration)
            print(f"{name} done in {time.perf_counter() - start:.0f}s",
                  flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
