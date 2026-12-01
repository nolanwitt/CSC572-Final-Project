"""Particle swarm optimization with a continuous roster encoding.

Each particle has one coordinate in [0, 1) per roster slot. The coordinate is
mapped to a player in that slot's position, with players ordered by price, so
that nearby coordinates mean similarly priced players. Infeasible decodes are
fixed by the shared value-blind repair.
"""
import random

import numpy as np


def decode(instance, x, rng):
    roster = []
    for s, u in enumerate(x):
        group = instance.by_pos[instance.slot_pos[s]]
        roster.append(group[min(int(u * len(group)), len(group) - 1)])
    return instance.repair(roster, rng)


def solve_pso(instance, values, max_evals=10000, seed=0, swarm=40,
              inertia=0.7, c1=1.5, c2=1.5, v_max=0.4):
    rng = random.Random(seed)
    gen = np.random.default_rng(seed)
    v = [float(x) for x in values]
    swarm = min(swarm, max(4, max_evals // 2))
    dim = instance.size

    pos = gen.random((swarm, dim))
    vel = gen.uniform(-v_max, v_max, (swarm, dim))
    pbest = pos.copy()
    pbest_f = np.full(swarm, -np.inf)
    gbest, gbest_f, best_roster = pos[0].copy(), -np.inf, None
    evals, history = 0, []

    while evals < max_evals:
        for k in range(min(swarm, max_evals - evals)):
            roster = decode(instance, pos[k].tolist(), rng)
            f = sum(v[i] for i in roster)
            evals += 1
            if f > pbest_f[k]:
                pbest_f[k], pbest[k] = f, pos[k]
            if f > gbest_f:
                gbest_f, gbest, best_roster = f, pos[k].copy(), roster
                history.append((evals, gbest_f))
        r1, r2 = gen.random((swarm, dim)), gen.random((swarm, dim))
        vel = (inertia * vel + c1 * r1 * (pbest - pos)
               + c2 * r2 * (gbest - pos))
        vel = np.clip(vel, -v_max, v_max)
        pos = np.clip(pos + vel, 0.0, 1.0 - 1e-9)
    history.append((evals, gbest_f))
    return best_roster, history
