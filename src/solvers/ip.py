"""Exact 0-1 integer program, solved by HiGHS branch-and-cut via SciPy."""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csr_matrix


def solve_ip(instance, values, max_evals=None, seed=None):
    """Maximize sum(values[i] * x[i]) subject to the roster constraints.

    max_evals and seed are unused; they keep the common solver interface.
    """
    n = instance.n
    rows, lower, upper = [], [], []
    for p, k in enumerate(instance.counts):           # position quotas
        rows.append([1.0 if q == p else 0.0 for q in instance.pos])
        lower.append(k)
        upper.append(k)
    rows.append([float(c) for c in instance.price])   # salary cap
    lower.append(-np.inf)
    upper.append(instance.budget)
    for c in sorted(set(instance.club)):              # club limit
        rows.append([1.0 if d == c else 0.0 for d in instance.club])
        lower.append(-np.inf)
        upper.append(instance.max_club)

    res = milp(
        c=-np.asarray(values, dtype=float),           # milp minimizes
        constraints=LinearConstraint(csr_matrix(np.array(rows)), lower, upper),
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        options={"mip_rel_gap": 0.0},                 # prove optimality
    )
    if res.status != 0:
        raise RuntimeError(f"IP not solved to optimality: {res.message}")
    chosen = np.flatnonzero(res.x > 0.5)
    roster = sorted((int(i) for i in chosen), key=lambda i: instance.pos[i])
    return roster, []
