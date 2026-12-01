"""Genetic algorithm with position-wise crossover and repair."""
import random


def crossover(instance, a, b, rng):
    """For each position, draw the child's players from both parents."""
    child, start = [], 0
    for k in instance.counts:
        union = sorted(set(a[start:start + k]) | set(b[start:start + k]))
        child.extend(rng.sample(union, k))
        start += k
    return child


def mutate(instance, roster, rng, rate):
    """Replace each player with a random same-position player w.p. rate."""
    out = list(roster)
    for s in range(instance.size):
        if rng.random() < rate:
            out[s] = rng.choice(instance.by_pos[instance.slot_pos[s]])
    return out


def solve_ga(instance, values, max_evals=10000, seed=0, pop_size=80,
             mutation=0.03, tournament=3, elite=2):
    rng = random.Random(seed)
    v = [float(x) for x in values]

    def fitness(r):
        return sum(v[i] for i in r)

    pop_size = min(pop_size, max(4, max_evals // 2))
    pop = [instance.random_roster(rng) for _ in range(pop_size)]
    scored = sorted(((fitness(r), r) for r in pop), reverse=True)
    evals = pop_size
    history = [(evals, scored[0][0])]

    def select():
        return max(rng.sample(scored, tournament))[1]

    while evals < max_evals:
        next_gen = scored[:elite]          # elitism: not re-evaluated
        while len(next_gen) < pop_size and evals < max_evals:
            child = crossover(instance, select(), select(), rng)
            child = instance.repair(mutate(instance, child, rng, mutation), rng)
            next_gen.append((fitness(child), child))
            evals += 1
        scored = sorted(next_gen, reverse=True)
        if scored[0][0] > history[-1][1]:
            history.append((evals, scored[0][0]))
    history.append((evals, scored[0][0]))
    return scored[0][1], history
