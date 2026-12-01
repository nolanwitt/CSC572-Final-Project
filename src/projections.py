"""Leakage-free point projections built only from earlier gameweeks."""
import numpy as np
import pandas as pd

from data import POSITIONS, load_season

TUNING_SEASON = "2022-23"                  # used for all tuning decisions
CALIBRATION_SEASONS = ["2021-22", "2022-23"]
EVAL_SEASONS = ["2023-24", "2024-25"]      # never used for tuning
FIRST_GW = 6          # earlier gameweeks only provide history
RECENT_WINDOW = 5     # pool = players who appeared in their last 5 gameweeks
HALFLIVES = [1, 2, 3, 5, 8, 12, 20]


def add_projections(df, halflife):
    """Add `proj`, `n_hist` and `in_pool` columns to one season.

    proj = exponentially weighted mean of past points per fixture, times the
    number of fixtures in the target gameweek (known from the schedule).
    Every feature is shifted by one row, so gameweek t never sees itself.
    """
    df = df.sort_values(["element", "GW"]).copy()
    per_fixture = df["points"] / df["fixtures"]
    ewm = per_fixture.groupby(df["element"]).transform(
        lambda s: s.ewm(halflife=halflife).mean().shift(1))
    df["proj"] = ewm.fillna(0.0) * df["fixtures"]
    df["n_hist"] = df.groupby("element").cumcount()
    played = (df["minutes"] > 0).astype(float)
    df["in_pool"] = played.groupby(df["element"]).transform(
        lambda s: s.rolling(RECENT_WINDOW, min_periods=1).max().shift(1)) == 1
    return df


def eligible(df):
    """Rows that can appear in an optimization instance."""
    return df[df["in_pool"] & (df["GW"] >= FIRST_GW)]


def choose_halflife():
    """Pick the half-life with the lowest RMSE on the tuning season."""
    season = load_season(TUNING_SEASON)
    rows = []
    for h in HALFLIVES:
        pool = eligible(add_projections(season, h))
        rmse = float(np.sqrt(((pool["points"] - pool["proj"]) ** 2).mean()))
        rows.append({"halflife": h, "rmse": rmse})
    table = pd.DataFrame(rows)
    return int(table.loc[table["rmse"].idxmin(), "halflife"]), table


def fit_calibration(halflife):
    """Fit E[points | projection] = a + b * projection for each position.

    This is the shrinkage correction used by the "corrected IP". It is fitted
    on past seasons only. Returns {position: (a, b)}.
    """
    pool = pd.concat(
        [eligible(add_projections(load_season(s), halflife))
         for s in CALIBRATION_SEASONS])
    coef = {}
    for pos in POSITIONS:
        part = pool[pool["position"] == pos]
        b, a = np.polyfit(part["proj"], part["points"], 1)
        coef[pos] = (float(a), float(b))
    return coef
