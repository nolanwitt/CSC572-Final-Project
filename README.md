# Does Optimality Survive Estimation Error?

Code for the CSC 572 project. It compares an exact integer program with
simulated annealing, a genetic algorithm and particle swarm optimization on
Fantasy Premier League roster selection, optimizing estimated values and
scoring on values the solver did not see.

## Run

    pip install -r requirements.txt
    python tests/test_solvers.py     # feasibility and exactness checks
    python src/experiments.py all    # writes results/*.csv
    python src/figures.py            # writes results/summary_*.csv, figures/
    python src/tables.py             # writes tables/*.tex

The data is downloaded to `data/raw/` on first use from
[vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League).
In Google Colab, upload this folder and run `main.ipynb`.

## Layout

| File | Contents |
|---|---|
| `src/data.py` | Download and clean; one row per player and gameweek |
| `src/projections.py` | Leakage-free forecasts, half-life choice, calibration |
| `src/instance.py` | Constraints, feasibility, repair |
| `src/solvers/` | IP, SA, GA, PSO, greedy, random |
| `src/experiments.py` | Tuning, real-data, noise, wrong-assumption, budget and solve-time runs |
| `src/figures.py` | Statistics and figures |
| `src/tables.py` | LaTeX result tables |
| `tests/test_solvers.py` | IP against brute force, feasibility, reproducibility |

## Setup choices

- Roster: 2 GK, 5 DEF, 5 MID, 3 FWD, at most 100.0m and 3 per club. All 15
  count equally; no captain, bench order or transfers.
- Pool: players who appeared in at least one of their previous 5 gameweeks.
- Seasons: 2022-23 for tuning; 2021-22 and 2022-23 for calibration; 2023-24
  and 2024-25 for evaluation (gameweek 6 onwards).
- The data set's `xP` column is not used because it may contain post-match
  information.
- Heuristic results are reproducible from fixed seeds. Run times depend on the
  machine.
- HiGHS may print `HighsMipSolverData::...` lines. `solve_ip` still raises an
  error unless the solver reports an optimal solution.
