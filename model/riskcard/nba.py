"""NBA adapter: load the generic player-season table built by build_data.py."""
import re

import numpy as np
import pandas as pd
from .nba_names import norm_name

GENERIC = ["player_id", "name", "team", "season", "age", "gp", "min", "pts", "fgm", "fga", "ftm", "fta",
           "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "pm", "usg", "ts", "ast_pct", "reb_pct", "height", "salary"]

def load(path="data/player_seasons.csv"):
    return pd.read_csv(path)[GENERIC]


def _inches(height):
    m = re.match(r"(\d+)\D+(\d+)", str(height))
    return int(m[1]) * 12 + int(m[2]) if m else np.nan


def add_bio(df, path="data/player_bio.csv"):
    """Height, and age in whole years on February 1 of each season, the league's convention. Where the birth date is
    missing, the age the row came with, if any, is kept."""
    bio = pd.read_csv(path, parse_dates=["bd"]).set_index("pid")
    born = df.player_id.map(bio.bd)
    age = df.season - born.dt.year - ((born.dt.month > 2) | ((born.dt.month == 2) & (born.dt.day > 1)))
    if "age" in df:
        age = age.fillna(df.age // 1)
    return df.assign(age=age.astype(float), height=df.player_id.map(bio.h.map(_inches)))


def find(df, name):
    names = df.name.map(norm_name); q = norm_name(name)
    m = df[names == q]
    if m.empty:
        raise KeyError(name)
    return int(m.player_id.iloc[-1])
