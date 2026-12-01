# CSC 572 Project Plan: Does Optimality Survive Estimation Error?

Team: Nolan, Kyle, Eshwar. Drafted 2026-11-30. **Due 2026-12-01 (time: _fill in_). Follow the one-day schedule in section 7.**

## 1. What we have to hand in

| Deliverable | Requirement |
|---|---|
| Report (PDF) | IEEE conference template, 10-11 pages, double column, single spaced |
| Figures | Multiple (target 7) |
| Table | Summarizes and classifies key references, with columns showing tradeoffs |
| Appendix | Who worked on which part |
| References | Every one cited in the text; all writing in our own words |
| Source code | All code that solves the problems and makes the plots, commented |
| Slides | PPT conveying what we learned |
| Packaging | One ZIP. No hard copy, no late submission |

## 2. Fix these before building

### 2.1 The hypothesis needs a sharper form

The abstract expects the IP's advantage to "shrink or invert" as noise grows. Shrinking is expected. Inversion is not automatic.

For a roster `x` chosen using estimates `v_hat`, the expected true value is `sum_i E[v_i | v_hat] x_i`. So:

- If projections are calibrated (`E[v | v_hat] = v_hat`), the IP on `v_hat` maximizes expected realized value. No heuristic can beat it on average.
- In general, the best roster in expectation is the IP solved on the corrected values `E[v | v_hat]`.
- With a normal prior and fixed position counts, if every player in all positions is shrunk by the same factor, the winning roster does not change. If the factor differs between positions, it can (see THEORY.md).
- The naive IP can plausibly lose when error differs between players (for example, rarely used players are harder to forecast) or when projections are biased.

The optimizer's curse means the IP's projected score overstates what it will get. It does not by itself mean another roster is better.

**Proposed change:** keep the research question and test three things:

1. Equal noise for all players (control: we predict the gap closes but does not invert).
2. Player-dependent noise (where inversion is possible).
3. A shrinkage-corrected IP as an extra method (the standard remedy for the curse).

This also gives the report its technical depth.

### 2.2 Claims in the abstract to correct in the report

- **"The literature does not separate projected from realized value."** Too strong. Sokol studies robustness to uncertain skill estimates, Pantuso uses stochastic programming, and Hunter et al. evaluate lineups in real contests. Say instead that we found no controlled exact-versus-heuristic comparison under varying error, and only after searching for one.
- **[10] Sokol is listed as a metaheuristic.** It is a problem-specific heuristic built on a Markov chain model.
- **[3] has no authors listed.** A catalog record gives J. M. Mahoney and T. B. Paniak; confirm on arXiv.
- **"Game-playing work is almost exclusively metaheuristic."** Three papers cannot support this. Soften it or find a survey.

## 3. Research needed

### 3.1 Reference status (checked by web search on 2026-11-30, full texts not read)

| Ref | Status | To do |
|---|---|---|
| [1] Hunter et al. | Found on arXiv | Read |
| [2] Newell & Easton | Citation found; full text not found | Get through the NCSU library (ProQuest listing). Do not summarize it from the related thesis |
| [3] Daily fantasy football ML + LP | Found | Add authors, read |
| [4] Sharp et al. | Likely DOI 10.1057/jors.2010.122 | Confirm authors, volume, pages |
| [5] Pantuso | Confirmed, DOI 10.1515/jqas-2017-0030 | Read (paywalled) |
| [7] Pokémon GO | Confirmed, DOI 10.5753/jis.2026.6773 | Read |
| [8] Hearthstone | Confirmed, DOI 10.1109/CIG.2016.7860426 | Cite this one, not the same-titled paper by Nolte et al. |
| [9] Runeterra | Found | Read |
| [10] Sokol | Confirmed, free PDF from author | Read, reclassify |
| [6], [11], [12], [13] | Not checked | Verify details and read the relevant parts |

### 3.2 Gaps to fill (candidate additions)

- Haugh and Singal, "How to play fantasy sports strategically (and win)," *Management Science* 67(1), 2021: fantasy sports with uncertainty and opponents.
- Bertsimas and Sim, "The price of robustness," *Operations Research*, 2004: robust optimization (verify citation).
- A source for the genetic algorithm (for example Holland or Goldberg). The abstract cites sources for SA and PSO only.
- A source for binary or discrete PSO, since standard PSO is continuous.
- A source for knapsack complexity (for example Kellerer, Pferschy and Pisinger, *Knapsack Problems*).
- A search for prior work on the optimizer's curse in knapsack or lineup selection. **Do this first**: it determines what we can claim as new.

### 3.3 Reading notes: record these for every paper

These are the columns of the classification table, so filling them while reading builds the table.

Domain · Problem formulation · Objective availability (closed form / simulation / adversarial) · Uncertainty (deterministic / stochastic / robust) · Method class · Optimality guarantee · Problem size · Reported runtime · Evaluated on held-out outcomes? · Main limitation

Write "not reported" rather than guessing. Note page numbers for anything we plan to state.

### 3.4 Data

**Recommended: Fantasy Premier League**, from [vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League). It is free and has player prices and points by gameweek.

- **Do not use its `xP` column as the projection.** The repository warns that it may include post-match information. This would leak the answer into the solve.
- Build our own projection from earlier gameweeks only (for example an exponentially weighted average of points, adjusted for minutes played).
- Check on download: which seasons have position, club, price and points for every row; how double and blank gameweeks appear; players who changed clubs.
- DraftKings alternative: I found no free source combining salaries, projections and actual points.

**Instance (one per gameweek):** pick 2 GK, 5 DEF, 5 MID, 3 FWD within £100.0m, at most 3 per club. Maximize the summed points of all 15. State as simplifications: no captain, bench order or transfers.

## 4. Experiment design

**Methods**

| Method | Role |
|---|---|
| Exact IP (branch and bound, e.g. HiGHS or CBC) | Certified optimum of the estimate |
| Shrinkage-corrected IP | Remedy for the optimizer's curse |
| Simulated annealing | Swap moves that keep the roster feasible |
| Genetic algorithm | Crossover followed by repair |
| Particle swarm | Random-key or binary encoding with repair |
| Random feasible roster, greedy | Baselines |
| IP on true values | Upper bound (hindsight on real data) |

**Two tracks**

- **Real projections:** solve each gameweek on projected points, score on actual points.
- **Controlled noise:** fix a "true" value per player, add noise to make the estimate, score against the truth. Sweep noise from 0 to about 2 times the spread of true values, with equal and player-dependent variance. Do not clip noisy values, which would add bias.

**Rules for a fair comparison**

- Same evaluation budget for all heuristics, swept over about 10² to 10⁵.
- Tune settings on one season, report on others.
- At least 10 random seeds for full sweeps, 30 for headline results.
- Compare methods on the same instances and report confidence intervals.

**Metrics:** projected value; realized value; optimality gap on projected value; disappointment (projected minus realized); roster overlap with the IP; runtime.

**Figures (7)**

1. Player projected versus actual points (how large the error is)
2. Projected versus realized roster value by method
3. Realized value versus noise level, both noise types
4. Solution quality versus evaluation budget
5. Convergence traces
6. Exact solve time versus player pool size
7. Roster overlap with the IP

## 5. Code layout

```
src/data.py          download and clean
src/projections.py   leakage-free forecasts
src/instance.py      constraints, feasibility check, repair
src/solvers/         ip.py, sa.py, ga.py, pso.py
src/experiments.py   real and noise-sweep runs, results to CSV
src/figures.py       figures from the CSVs
main.ipynb           Colab entry point
README.md, requirements.txt
```

Agree on one solver interface first: `solve(instance, values, budget, seed) -> (roster, history)`. With a small made-up instance, solver and harness work can start before the data is ready.

Test that every solver returns feasible rosters, and that on tiny instances the IP matches brute force.

## 6. Report outline (11 pages)

| Section | Pages | Lead |
|---|---|---|
| Abstract and introduction | 1.0 | Kyle |
| Problem formulations and complexity | 1.25 | Kyle |
| Literature review: exact methods | 1.25 | Nolan |
| Literature review: heuristic and stochastic methods | 1.25 | Eshwar |
| Classification table and cross-domain synthesis | 1.0 | Nolan, all |
| Methodology (data, theory, solvers, protocol) | 1.75 | Each writes their own part |
| Results | 2.25 | Kyle, Eshwar |
| Discussion, limitations, conclusion | 0.5 | Kyle, all |
| References and contribution appendix | 0.75 | All |

Roles follow the abstract's contribution table. The appendix should describe what each person actually did.

## 7. One-day schedule

Hours count from when we start. Assumes all three of us are available. **Submit at least 2 hours before the deadline.**

| Hours | Nolan | Kyle | Eshwar | Checkpoint |
|---|---|---|---|---|
| 0-1 | Download and check data | Solver interface, constraints | SA on a made-up instance | Interface agreed |
| 1-4 | Instances and projections | IP, shrinkage IP, evaluation harness | SA, GA, PSO | All solvers run on a real gameweek |
| 4-7 | Read exact-method papers, fill table | Real-data and noise runs | Budget and convergence runs; read heuristic papers | **Results frozen at hour 7** |
| 7-13 | Exact review, table, data section | Introduction, formulations, theory, results | Heuristic review, solver section, figures | Full draft |
| 13-15 | Check every citation against its source | Merge, fit to 10-11 pages | Comment code, run from a fresh Colab | Report final |
| 15-17 | Slides (all) | Slides (all) | Slides, ZIP | Submitted |

**Reduced scope**

- Data: one season to tune, one or two to evaluate.
- Heuristics: default settings with light tuning, 10 seeds, 4 evaluation budgets.
- Noise sweep: 6 levels, both noise types.
- Figures: all 7 if the runs finish; never fewer than 6. Drop solve time first.
- References: the 13 in the abstract plus only what we need for GA and the new claims. Drop [2] if we cannot get the full text; that still leaves 12.
- Claim no novelty we have not searched for.

**Fallbacks**

- Data not usable by hour 2: use generated instances, and say so plainly in the report.
- A heuristic not working by hour 5: fix or report it as incomplete. Never fill in results.
- Results not ready at hour 7: write up what ran and state what did not.

## 8. Risks

| Risk | Response |
|---|---|
| No inversion appears | Report it. The abstract already treats a negative result as valid |
| Weak projections make every method look random | Compare with the random baseline; rely on the noise sweep |
| Heuristics match the IP on projected value | Use smaller budgets and report where they converge |
| Solve times too small to be interesting | Say so; it undercuts tractability as a reason to prefer heuristics at this size |
| Paywalled papers | Request through the library on day 1; cite only what we have read |

## 9. Open questions

1. When is the report due?
2. Do the references and appendix count toward the 10-11 pages?
3. Is there a presentation time limit?
4. What is the course policy on AI assistance with code and writing?
