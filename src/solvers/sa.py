"""Simulated annealing over feasible rosters."""
import math
import random


def neighbor(instance, roster, rng):
    """Replace one player (or two) with others of the same position.

    The two-player move allows "downgrade one, upgrade another", which single
    swaps cannot do when the salary cap is tight. Returns None on failure.
    """
    new = list(roster)
    double = rng.random() < 0.4
    slots = rng.sample(range(instance.size), 2 if double else 1)
    cost = instance.cost(new)
    clubs = instance.club_counts(new)
    taken = set(new)
    for k, s in enumerate(slots):
        old = new[s]
        group = instance.by_pos[instance.slot_pos[s]]
        clubs[instance.club[old]] -= 1
        # The first of two swaps may exceed the cap; the last must restore it.
        last = k == len(slots) - 1
        for _ in range(40):
            j = group[rng.randrange(len(group))]
            if j in taken or clubs[instance.club[j]] >= instance.max_club:
                continue
            if last and cost - instance.price[old] + instance.price[j] \
                    > instance.budget:
                continue
            break
        else:
            return None
        new[s] = j
        taken.discard(old)
        taken.add(j)
        clubs[instance.club[j]] += 1
        cost += instance.price[j] - instance.price[old]
    return new


def solve_sa(instance, values, max_evals=10000, seed=0, t0=1.0, t_end=0.02):
    """Geometric cooling from t0 to t_end over max_evals evaluations."""
    rng = random.Random(seed)
    v = [float(x) for x in values]
    current = instance.random_roster(rng)
    f_current = sum(v[i] for i in current)
    best, f_best = current, f_current
    history = [(1, f_best)]
    alpha = (t_end / t0) ** (1.0 / max(1, max_evals - 1))
    temp = t0
    evals, attempts = 1, 0
    while evals < max_evals and attempts < 20 * max_evals:
        attempts += 1
        cand = neighbor(instance, current, rng)
        if cand is None:
            continue
        f = sum(v[i] for i in cand)
        evals += 1
        # Metropolis acceptance (maximization).
        if f >= f_current or rng.random() < math.exp((f - f_current) / temp):
            current, f_current = cand, f
            if f > f_best:
                best, f_best = cand, f
                history.append((evals, f_best))
        temp *= alpha
    history.append((evals, f_best))
    return best, history
