"""Download and clean Fantasy Premier League gameweek data.

Source: https://github.com/vaastav/Fantasy-Premier-League
One output row per (player, gameweek).
"""
from pathlib import Path
from urllib.request import urlretrieve

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
URL = ("https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/"
       "master/data/{season}/gws/merged_gw.csv")
SEASONS = ["2021-22", "2022-23", "2023-24", "2024-25"]
POSITIONS = ["GK", "DEF", "MID", "FWD"]

# The repository's "xP" column is deliberately NOT loaded: its documentation
# warns that it may contain post-match information (leakage).
COLUMNS = ["name", "position", "team", "element", "GW", "kickoff_time",
           "minutes", "total_points", "value"]


def download(season):
    """Return the local path of a season's CSV, downloading it if needed."""
    path = RAW / f"merged_gw_{season}.csv"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        urlretrieve(URL.format(season=season), path)
    return path


def load_season(season):
    """Load one season and collapse double gameweeks into a single row."""
    df = pd.read_csv(download(season), usecols=COLUMNS)
    df["position"] = df["position"].replace({"GKP": "GK"})
    df = df[df["position"].isin(POSITIONS)]  # drops 2024-25 "AM" (managers)
    df = df.sort_values(["element", "GW", "kickoff_time"])
    out = df.groupby(["element", "GW"], as_index=False).agg(
        name=("name", "first"),
        position=("position", "first"),
        team=("team", "first"),
        price=("value", "first"),          # in tenths of a million pounds
        points=("total_points", "sum"),    # summed over a double gameweek
        minutes=("minutes", "sum"),
        fixtures=("kickoff_time", "size"),
    )
    out["season"] = season
    return out
