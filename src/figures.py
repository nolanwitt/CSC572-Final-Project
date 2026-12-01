"""Summary statistics (results/summary_*.csv) and the report figures
(figures/*.pdf and *.png) from the CSVs written by experiments.py.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from data import ROOT  # noqa: E402

RESULTS, FIGURES = ROOT / "results", ROOT / "figures"
COL, WIDE = 3.45, 7.1          # IEEE column and page widths in inches

# One fixed style per method (color AND marker AND line, so grayscale works).
STYLE = {
    "IP":           ("#2a78d6", "o", "-"),
    "IP-corrected": ("#1baf7a", "s", "--"),
    "SA":           ("#eda100", "^", "-."),
    "GA":           ("#008300", "D", ":"),
    "PSO":          ("#4a3aa7", "v", (0, (5, 1))),
    "Greedy":       ("#6b6b6b", "x", (0, (1, 1))),
    "Random":       ("#9a9a9a", "+", (0, (3, 1, 1, 1))),
}

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.titlesize": 8,
    "legend.fontsize": 7, "lines.linewidth": 1.4, "lines.markersize": 4,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.dpi": 300,
    "pdf.fonttype": 42,
})


def save(fig, name):
    fig.savefig(FIGURES / f"{name}.pdf")
    fig.savefig(FIGURES / f"{name}.png")
    plt.close(fig)


def line(ax, x, y, method, label=None):
    color, marker, style = STYLE[method]
    ax.plot(x, y, color=color, marker=marker, linestyle=style,
            label=label or method)


def bootstrap_ci(values, reps=5000, seed=0):
    """95% percentile interval for the mean, resampling gameweeks."""
    rng = np.random.default_rng(seed)
    values = np.asarray(values, float)
    means = values[rng.integers(0, len(values), (reps, len(values)))].mean(1)
    return np.percentile(means, [2.5, 97.5])


def summarize(df, keys):
    """Means per method plus the paired realized difference from the IP.

    Seeds and noise draws are averaged within a gameweek first, so the
    confidence interval treats gameweeks as the independent units.
    """
    unit = keys + ["method", "season", "gw"]
    per_gw = df.groupby(unit, as_index=False)[
        ["projected", "realized", "gap_pct", "overlap_ip", "seconds"]].mean()
    base = per_gw[per_gw.method == "IP"][keys + ["season", "gw", "realized"]]
    per_gw = per_gw.merge(base.rename(columns={"realized": "ip_realized"}),
                          on=keys + ["season", "gw"])
    per_gw["diff"] = per_gw.realized - per_gw.ip_realized
    oracle = per_gw[per_gw.method == "Oracle"][
        keys + ["season", "gw", "realized"]]
    per_gw = per_gw.merge(oracle.rename(columns={"realized": "best"}),
                          on=keys + ["season", "gw"])
    per_gw["pct_oracle"] = 100.0 * per_gw.realized / per_gw.best
    rows = []
    for group, part in per_gw.groupby(keys + ["method"]):
        low, high = bootstrap_ci(part["diff"])
        row = dict(zip(keys + ["method"], group))
        row.update(
            instances=len(part), projected=part.projected.mean(),
            realized=part.realized.mean(),
            disappointment=(part.projected - part.realized).mean(),
            gap_pct=part.gap_pct.mean(), overlap_ip=part.overlap_ip.mean(),
            pct_oracle=part.pct_oracle.mean(), diff_vs_ip=part["diff"].mean(),
            ci_low=low, ci_high=high, seconds=part.seconds.mean())
        rows.append(row)
    return pd.DataFrame(rows)


def fig_projection_error():
    df = pd.read_csv(RESULTS / "player_projections.csv")
    bins = pd.qcut(df.proj, 15, duplicates="drop")
    g = df.groupby(bins, observed=True).agg(
        proj=("proj", "mean"), actual=("actual", "mean"),
        low=("actual", lambda s: s.quantile(0.25)),
        high=("actual", lambda s: s.quantile(0.75)))
    fig, ax = plt.subplots(figsize=(COL, 2.4))
    ax.fill_between(g.proj, g.low, g.high, color="#2a78d6", alpha=0.15,
                    label="Middle 50% of actual points")
    ax.plot(g.proj, g.actual, color="#2a78d6", marker="o",
            label="Mean actual points")
    top = g.proj.max()
    ax.plot([0, top], [0, top], color="#6b6b6b", linestyle="--",
            label="Perfect calibration")
    ax.set(xlabel="Projected points (binned)", ylabel="Actual points")
    ax.legend()
    save(fig, "fig1_projection_error")


def fig_projected_vs_realized(summary):
    order = ["IP", "IP-corrected", "SA", "GA", "PSO", "Greedy", "Random"]
    s = summary.set_index("method").loc[order]
    y = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(COL, 2.4))
    ax.hlines(y, s.realized, s.projected, color="#c8c8c8", linewidth=2)
    ax.plot(s.projected, y, "o", color="#2a78d6", label="Projected")
    ax.plot(s.realized, y, "D", color="#eb6834", label="Realized")
    ax.set_yticks(y, order)
    ax.invert_yaxis()
    ax.set_xlabel("Mean roster points per gameweek")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
    save(fig, "fig2_projected_vs_realized")


def fig_noise(summary):
    fig, axes = plt.subplots(2, 2, figsize=(WIDE, 4.2), sharex=True)
    titles = {"equal": "Equal noise", "unequal": "Player-dependent noise"}
    for col, kind in enumerate(("equal", "unequal")):
        part = summary[summary.kind == kind]
        for method in ("IP", "IP-corrected", "SA", "GA", "PSO", "Random"):
            m = part[part.method == method].sort_values("level")
            line(axes[0, col], m.level, m.pct_oracle, method)
            if method in ("IP-corrected", "SA", "GA"):
                color = STYLE[method][0]
                line(axes[1, col], m.level, m.diff_vs_ip, method)
                axes[1, col].fill_between(m.level, m.ci_low, m.ci_high,
                                          color=color, alpha=0.15, lw=0)
        axes[0, col].set_title(titles[kind])
        axes[1, col].axhline(0, color=STYLE["IP"][0], linewidth=1)
        axes[1, col].set_xlabel("Noise std / std of true values")
    axes[0, 0].set_ylabel("True value (% of oracle)")
    axes[1, 0].set_ylabel("True value minus IP (points)")
    low = min(a.get_ylim()[0] for a in axes[1])
    high = max(a.get_ylim()[1] for a in axes[1])
    for a in axes[1]:
        a.set_ylim(low, high)
    axes[0, 1].sharey(axes[0, 0])
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6,
               bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig3_noise_sweep")


def fig_budget():
    df = pd.read_csv(RESULTS / "budget.csv")
    ip = df[df.method == "IP"].realized.mean()
    g = df[df.method != "IP"].groupby(["method", "evals"], as_index=False)[
        ["gap_pct", "realized"]].mean()
    fig, axes = plt.subplots(2, 1, figsize=(COL, 3.8), sharex=True)
    for method in ("SA", "GA", "PSO"):
        m = g[g.method == method]
        line(axes[0], m.evals, m.gap_pct, method)
        line(axes[1], m.evals, m.realized, method)
    axes[1].axhline(ip, color=STYLE["IP"][0], linewidth=1, label="IP")
    axes[0].set_ylabel("Gap on projected (%)")
    axes[1].set_ylabel("Realized points")
    axes[1].set_xlabel("Objective evaluations")
    axes[1].set_xscale("log")
    axes[0].legend()
    axes[1].legend()
    save(fig, "fig4_budget")


def fig_convergence():
    df = pd.read_csv(RESULTS / "traces.csv")
    fig, ax = plt.subplots(figsize=(COL, 2.2))
    for method in ("SA", "GA", "PSO"):
        m = df[df.method == method]
        color, _, style = STYLE[method]
        ax.plot(m["eval"], m.gap_pct, color=color, linestyle=style,
                label=method)
    ax.set(xscale="log", xlabel="Objective evaluations",
           ylabel="Best-so-far gap (%)")
    ax.legend()
    save(fig, "fig5_convergence")


def fig_solve_time():
    df = pd.read_csv(RESULTS / "solvetime.csv")
    g = df[~df.full].groupby("size").seconds.quantile(
        [0.25, 0.5, 0.75]).unstack() * 1000
    whole = df[df.full]
    fig, ax = plt.subplots(figsize=(COL, 2.4))
    ax.fill_between(g.index, g[0.25], g[0.75], alpha=0.15, color="#2a78d6",
                    lw=0)
    ax.plot(g.index, g[0.5], color="#2a78d6", marker="o",
            label="Random sub-pools (median, middle 50%)")
    ax.scatter(whole["size"], 1000 * whole.seconds, s=12, color="#eb6834",
               marker="D", label="Full gameweek pools")
    ax.set(xlabel="Players in pool", ylabel="IP solve time (ms)", yscale="log")
    ax.legend()
    save(fig, "fig6_solve_time")


def fig_overlap(summary):
    order = ["IP-corrected", "SA", "GA", "PSO", "Greedy", "Random"]
    s = summary.set_index("method").loc[order]
    fig, ax = plt.subplots(figsize=(COL, 2.1))
    bars = ax.barh(order, 100 * s.overlap_ip, color="#2a78d6", height=0.65)
    ax.bar_label(bars, fmt="%.0f%%", padding=2, fontsize=7)
    ax.invert_yaxis()
    ax.set(xlim=(0, 105), xlabel="Players shared with the IP roster (%)")
    ax.grid(axis="y", visible=False)
    save(fig, "fig7_overlap")


def fig_curse(summary):
    """Optimizer's curse: how much a roster's estimate overstates its value.

    IP-corrected is left out: its "projected" column is measured with the raw
    estimate, not with the corrected values it optimized.
    """
    fig, axes = plt.subplots(1, 2, figsize=(WIDE, 2.5), sharey=True)
    titles = {"equal": "Equal noise", "unequal": "Player-dependent noise"}
    for ax, kind in zip(axes, ("equal", "unequal")):
        part = summary[summary.kind == kind]
        for method in ("IP", "SA", "GA", "PSO", "Random"):
            m = part[part.method == method].sort_values("level")
            line(ax, m.level, m.disappointment, method)
        ax.axhline(0, color="#6b6b6b", linewidth=0.8)
        ax.set(title=titles[kind], xlabel="Noise std / std of true values")
    axes[0].set_ylabel("Estimated minus true (points)")
    axes[0].legend(ncol=2)
    fig.tight_layout()
    save(fig, "fig8_optimizers_curse")


def fig_misspec():
    df = pd.read_csv(RESULTS / "misspec.csv")
    per_gw = df.groupby(["variant", "level", "season", "gw"],
                        as_index=False).diff_vs_ip.mean()
    rows = []
    for (variant, level), part in per_gw.groupby(["variant", "level"]):
        low, high = bootstrap_ci(part.diff_vs_ip)
        rows.append({"variant": variant, "level": level,
                     "diff_vs_ip": part.diff_vs_ip.mean(),
                     "ci_low": low, "ci_high": high})
    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / "summary_misspec.csv", index=False)
    styles = {
        "known": ("#2a78d6", "o", "-"),
        "std x0.5": ("#1baf7a", "s", "--"),
        "std x2": ("#eda100", "^", "-."),
        "10% mislabeled": ("#008300", "D", ":"),
        "25% mislabeled": ("#4a3aa7", "v", (0, (5, 1))),
        "assumed equal": ("#6b6b6b", "x", (0, (1, 1))),
    }
    fig, ax = plt.subplots(figsize=(COL, 2.8))
    for variant, (color, marker, style) in styles.items():
        m = table[table.variant == variant].sort_values("level")
        ax.plot(m.level, m.diff_vs_ip, color=color, marker=marker,
                linestyle=style, label=variant)
        ax.fill_between(m.level, m.ci_low, m.ci_high, color=color,
                        alpha=0.12, lw=0)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(xlabel="Noise std / std of true values",
           ylabel="Corrected IP minus IP (points)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2)
    save(fig, "fig9_wrong_noise_levels")
    print(table.round(2).to_string(index=False))


def main():
    FIGURES.mkdir(exist_ok=True)
    real = pd.read_csv(RESULTS / "real.csv")
    noise = pd.read_csv(RESULTS / "noise.csv")
    real_summary = summarize(real, [])
    noise_summary = summarize(noise, ["level", "kind"])
    real_summary.to_csv(RESULTS / "summary_real.csv", index=False)
    # The pooled result can hide season-to-season reversals, so report both.
    by_season = pd.concat(
        [summarize(part, []).assign(season=season)
         for season, part in real.groupby("season")])
    by_season.to_csv(RESULTS / "summary_real_by_season.csv", index=False)
    noise_summary.to_csv(RESULTS / "summary_noise.csv", index=False)
    fig_projection_error()
    fig_projected_vs_realized(real_summary)
    fig_noise(noise_summary)
    fig_budget()
    fig_convergence()
    fig_solve_time()
    fig_overlap(real_summary)
    fig_curse(noise_summary)
    fig_misspec()
    pd.set_option("display.width", 200)
    print(real_summary.round(3).to_string(index=False))
    print(noise_summary[["level", "kind", "method", "pct_oracle",
                         "diff_vs_ip", "ci_low", "ci_high", "gap_pct"]]
          .round(2).to_string(index=False))


if __name__ == "__main__":
    main()
