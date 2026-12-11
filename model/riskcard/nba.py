"""NBA adapter: load the generic player-season table built by build_data.py."""
import numpy as np
import pandas as pd
from .nba_names import norm_name

GENERIC = ["player_id", "name", "team", "season", "age", "gp", "min", "pts", "fgm", "fga", "ftm", "fta",
           "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "usg", "ts", "ast_pct", "reb_pct", "height", "salary"]

def load(path="data/player_seasons.csv", salaries_path="data/salaries_by_season.csv", cap=None):
    """Adds next_pay: salary next season as % of that season's cap (0 if out of the league,
    NaN if unknown). League adapters supply it when salaries exist; comps work without it."""
    from .card import CAP
    cap = cap or CAP
    df = pd.read_csv(path)
    df["age"] = df.age.astype(float).round().astype(int)
    df = df[GENERIC].copy()
    sal = pd.read_csv(salaries_path).set_index(["season", "k"]).salary
    k = df.name.map(norm_name)
    nxt = [sal.get((s + 1, kk), np.nan) for s, kk in zip(df.season, k)]
    df["next_pay"] = [100 * v / (cap[s + 1] * 1e6) if s + 1 in cap else np.nan for v, s in zip(nxt, df.season)]
    in_league = set(zip(df.player_id, df.season))
    last = df.season.max()
    gone = [(p, s + 1) not in in_league and s < last for p, s in zip(df.player_id, df.season)]
    df.loc[df.next_pay.isna() & pd.Series(gone, index=df.index), "next_pay"] = 0.0
    return df

def find(df, name):
    names = df.name.map(norm_name); q = norm_name(name)
    m = df[names == q]
    if m.empty:
        raise KeyError(name)
    return int(m.player_id.iloc[-1])
