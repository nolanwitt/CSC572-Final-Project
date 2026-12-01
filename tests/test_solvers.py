"""Checks: every solver returns feasible rosters, and the IP matches brute
force on tiny instances. Run with:  python tests/test_solvers.py
"""
import itertools
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from instance import Instance  # noqa: E402
from solvers import (HEURISTICS, solve_greedy, solve_ip,  # noqa: E402
                     solve_random)


def make_instance(seed, per_pos, counts, budget, max_club, clubs=6):
    rng = random.Random(seed)
    n = per_pos * len(counts)
    inst = Instance(price=[rng.randint(40, 120) for _ in range(n)],
                    pos=[i % len(counts) for i in range(n)],
                    club=[rng.randrange(clubs) for _ in range(n)],
                    counts=counts, budget=budget, max_club=max_club)
    values = [rng.uniform(0, 8) for _ in range(n)]
    return inst, values


def brute_force(inst, values):
    groups = [itertools.combinations(inst.by_pos[p], k)
              for p, k in enumerate(inst.counts)]
    best = -1.0
    for parts in itertools.product(*groups):
        roster = [i for part in parts for i in part]
        if inst.is_feasible(roster):
            best = max(best, sum(values[i] for i in roster))
    return best


def test_ip_matches_brute_force():
    for seed in range(25):
        inst, values = make_instance(seed, 6, (1, 2, 2, 1), 470, 2)
        roster, _ = solve_ip(inst, values)
        assert inst.is_feasible(roster)
        assert abs(sum(values[i] for i in roster)
                   - brute_force(inst, values)) < 1e-6


def test_all_solvers_feasible_and_bounded():
    solvers = dict(HEURISTICS, greedy=solve_greedy, random=solve_random)
    for seed in range(5):
        inst, values = make_instance(seed, 40, (2, 5, 5, 3), 1000, 3, 20)
        opt = sum(values[i] for i in solve_ip(inst, values)[0])
        for name, solve in solvers.items():
            roster, history = solve(inst, values, max_evals=500, seed=seed)
            total = sum(values[i] for i in roster)
            assert inst.is_feasible(roster), name
            assert total <= opt + 1e-6, name
            if history:
                assert abs(history[-1][1] - total) < 1e-6, name
                assert history[-1][0] <= 500, name


def test_same_seed_same_result():
    inst, values = make_instance(1, 40, (2, 5, 5, 3), 1000, 3, 20)
    for name, solve in HEURISTICS.items():
        a = solve(inst, values, max_evals=400, seed=7)[0]
        b = solve(inst, values, max_evals=400, seed=7)[0]
        assert a == b, name


if __name__ == "__main__":
    for test in (test_ip_matches_brute_force,
                 test_all_solvers_feasible_and_bounded,
                 test_same_seed_same_result):
        test()
        print("passed:", test.__name__)
