"""Write LaTeX table bodies (tables/*.tex) from the summary CSVs.

Run after figures.py. Tables need the booktabs package.
"""
import pandas as pd

from data import ROOT

RESULTS, TABLES = ROOT / "results", ROOT / "tables"
METHODS = ["IP", "IP-corrected", "SA", "GA", "PSO", "Greedy", "Random"]


def interval(row):
    return f"{row.diff_vs_ip:+.1f} [{row.ci_low:+.1f}, {row.ci_high:+.1f}]"


def write(name, header, rows):
    align = "l" + "r" * (len(header) - 1)
    lines = [rf"\begin{{tabular}}{{{align}}}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    lines += [" & ".join(r).replace("%", r"\%") + r" \\" for r in rows]
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    (TABLES / f"{name}.tex").write_text("\n".join(lines), encoding="utf-8")


def main():
    TABLES.mkdir(exist_ok=True)

    real = pd.read_csv(RESULTS / "summary_real.csv").set_index("method")
    write("real", ["Method", "Proj.", "Actual", "Actual $-$ IP [95\\% CI]"],
          [[m, f"{real.projected[m]:.1f}", f"{real.realized[m]:.1f}",
            "--" if m == "IP" else interval(real.loc[m])] for m in METHODS])

    seasons = pd.read_csv(RESULTS / "summary_real_by_season.csv")
    seasons = seasons.set_index(["season", "method"])
    names = sorted(seasons.index.get_level_values(0).unique())
    write("seasons", ["Method"] + names,
          [[m] + [interval(seasons.loc[(s, m)]) for s in names]
           for m in ("IP-corrected", "SA", "GA", "PSO")])

    noise = pd.read_csv(RESULTS / "summary_noise.csv")
    for kind in ("equal", "unequal"):
        part = noise[noise.kind == kind].set_index(["method", "level"])
        levels = sorted(noise.level.unique())
        write(f"noise_{kind}", ["Method"] + [f"{v:g}" for v in levels],
              [[m] + [f"{part.diff_vs_ip[(m, v)]:+.1f}" for v in levels]
               for m in ("IP-corrected", "SA", "GA", "PSO")])

    wrong = pd.read_csv(RESULTS / "summary_misspec.csv")
    wrong = wrong.set_index(["variant", "level"])
    levels = sorted(wrong.index.get_level_values(1).unique())
    order = ["known", "std x0.5", "std x2", "10% mislabeled",
             "25% mislabeled", "assumed equal"]
    write("misspec", ["Assumed noise"] + [f"{v:g}" for v in levels],
          [[n.replace(" x", r" $\times$")]
           + [f"{wrong.diff_vs_ip[(n, v)]:+.1f}" for v in levels]
           for n in order])


if __name__ == "__main__":
    main()
