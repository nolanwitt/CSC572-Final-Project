"""All solvers share one interface:

    solve(instance, values, max_evals, seed) -> (roster, history)

values  : estimated value of every player (what the solver may see)
history : list of (evaluation number, best objective so far)
"""
from .baselines import solve_greedy, solve_random
from .ga import solve_ga
from .ip import solve_ip
from .pso import solve_pso
from .sa import solve_sa

HEURISTICS = {"SA": solve_sa, "GA": solve_ga, "PSO": solve_pso}
