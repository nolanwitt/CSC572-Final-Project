"""Random and greedy baselines."""
import random


def solve_random(instance, values, max_evals=None, seed=0):
    """One random feasible roster: the floor any method should beat."""
    return instance.random_roster(random.Random(seed)), []


def _completion_cost(instance, roster, need):
    """Cost of filling the empty slots with the cheapest club-legal players,
    or None if they cannot all be filled."""
    taken = set(roster)
    clubs = instance.club_counts(roster)
    cost = 0
    for p, k in enumerate(need):
        for j in instance.by_pos[p]:              # sorted by price
            if k == 0:
                break
            c = instance.club[j]
            if j not in taken and clubs[c] < instance.max_club:
                taken.add(j)
                clubs[c] += 1
                cost += instance.price[j]
                k -= 1
        if k:
            return None
    return cost


def solve_greedy(instance, values, max_evals=None, seed=None):
    """Repeatedly add the highest-value player that still leaves a legal,
    affordable way to fill every other slot."""
    need = list(instance.counts)
    order = sorted(range(instance.n), key=lambda i: (-values[i], i))
    roster = []
    while len(roster) < instance.size:
        clubs = instance.club_counts(roster)
        for i in order:
            p = instance.pos[i]
            if (i in roster or need[p] == 0
                    or clubs[instance.club[i]] >= instance.max_club):
                continue
            need[p] -= 1
            rest = _completion_cost(instance, roster + [i], need)
            if rest is not None and instance.cost(roster + [i]) + rest \
                    <= instance.budget:
                roster.append(i)
                break
            need[p] += 1
        else:
            raise RuntimeError("greedy could not complete a roster")
    return sorted(roster, key=lambda i: instance.pos[i]), []
