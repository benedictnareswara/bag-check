"""NBA adapter: load the generic player-season table built by build_data.py."""
import pandas as pd
from .nba_names import norm_name

GENERIC = ["player_id", "name", "team", "season", "age", "gp", "min", "pts", "fgm", "fga", "ftm", "fta",
           "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "pm", "usg", "ts", "ast_pct", "reb_pct", "height", "salary"]

def load(path="data/player_seasons.csv"):
    df = pd.read_csv(path)
    df["age"] = df.age.astype(float).round().astype(int)
    return df[GENERIC].copy()

def find(df, name):
    names = df.name.map(norm_name); q = norm_name(name)
    m = df[names == q]
    if m.empty:
        raise KeyError(name)
    return int(m.player_id.iloc[-1])
