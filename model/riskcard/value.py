"""Season value, in three steps.

1. Impact rating: points added per 48 minutes, from box-score rates and the team's margin while he's on the
   court. The weights are learned, not chosen: they are the ones that best predict the margin of the *next*
   season's games from each player's stats in the season before (build_impact.py). Tables without plus-minus,
   such as leagues that don't publish it, fall back to Game Score per 36 minutes.
2. Production share (`value_pct_cap`): rating above replacement level, times minutes, converted to a share of
   what the league spends above the minimum that season. Comparable across seasons and leagues because it is a
   share within a season.
3. Market value (`MarketCurve`): what a veteran with that production is typically paid. Fitted by rank-matching
   production to salaries within each season (the k-th most productive veteran is paired with the k-th highest
   salary) and pooling the pairs into one monotone curve. Players in their first four seasons are left out: a
   scale sets rookie pay, so it isn't a price. For stars, max-salary rules cap what the market can pay, so their
   worth is the higher of the market price and their production share.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

WEIGHTS = Path(__file__).resolve().parent.parent / "data" / "impact_weights.json"
STATS = ["pts", "tsa", "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "pm"]
PRIOR_MIN = 300       # minutes of bench-level play mixed into every player's rates, so small samples can't look elite
N_ROTATION = 300      # players in regular rotations: 10 a team
ROOKIE_SEASONS = 4    # length of a first-round rookie contract


def game_score(df):
    return (df.pts + 0.4 * df.fgm - 0.7 * df.fga - 0.4 * (df.fta - df.ftm)
            + 0.7 * df.oreb + 0.3 * df.dreb + df.stl + 0.7 * df.ast
            + 0.7 * df.blk - 0.4 * df.pf - df.tov)


def add_shots(df):
    """tsa: true shooting attempts, the shots and free-throw trips a player used."""
    return df.assign(tsa=df.fga + 0.44 * df.fta)


def rate_table(g, n_rotation=N_ROTATION, stats=STATS):
    """One season: each stat per 36 minutes, pulled toward the average bench player by PRIOR_MIN minutes.
    Returns (rates, bench rates)."""
    bench = g[g["min"].rank(ascending=False, method="first") > n_rotation]
    if bench["min"].sum() < 1000:
        bench = g
    base = 36 * bench[stats].sum() / bench["min"].sum()
    r = (36 * g[stats] + PRIOR_MIN * base).div(g["min"] + PRIOR_MIN, axis=0)
    return r, base


def impact_rating(df, weights=None):
    """Points added per 48 minutes. Only differences within a season mean anything."""
    w = pd.Series(weights or json.loads(WEIGHTS.read_text())["weights"])[STATS]
    return pd.concat([rate_table(g)[0] @ w for _, g in df.groupby("season")]).reindex(df.index)


def is_veteran(df):
    """Past his first four seasons. Players already in the first season of the table count if they were 25 then."""
    first = df.groupby("player_id").season.transform("min")
    age_then = df.age - (df.season - first)
    return (df.season - first >= ROOKIE_SEASONS) | ((first == df.season.min()) & (age_then >= 25))


def add_value(df, n_rotation=N_ROTATION, teams=30, payroll_pct_cap=108.0,
              roster_spots=450, min_pct_cap=1.5):
    df = add_shots(df.reset_index(drop=True))
    if set(STATS) <= set(df.columns) and df[STATS].notna().all().all():
        df["rate"] = impact_rating(df)
    else:
        df["rate"] = 36 * game_score(df) / df["min"].clip(lower=1)
    df["veteran"] = is_veteran(df)
    pool = teams * payroll_pct_cap - roster_spots * min_pct_cap
    out = []
    for season, g in df.groupby("season"):
        g = g.copy()
        # scale rotation size to league size in this table (keeps it league-agnostic)
        rank = g["min"].rank(ascending=False, method="first")
        repl = g[(rank > n_rotation) & (g["min"] >= 100)]
        repl_rate = np.average(repl.rate, weights=repl["min"]) if len(repl) else g.rate.quantile(0.2)
        g["rate"] -= repl_rate                              # now: above replacement
        g["vor"] = g.rate * g["min"] / 48
        pos = g.vor.clip(lower=0)
        g["value_pct_cap"] = pool * pos / pos.sum() + min_pct_cap * (g["min"] / 1500).clip(upper=1)
        out.append(g)
    return pd.concat(out, ignore_index=True)


class MarketCurve:
    """Monotone map from production share (% cap) to a veteran's typical salary (% cap)."""

    def __init__(self, df, cap_pct, min_minutes=200):
        if "veteran" in df:
            df = df[df.veteran]
        xs, ys = [], []
        for season, g in df[df.salary.notna() & (df["min"] >= min_minutes)].groupby("season"):
            if season not in cap_pct:
                continue
            v = np.sort(g.value_pct_cap.to_numpy())
            s = np.sort(100 * g.salary.to_numpy() / (cap_pct[season] * 1e6))
            xs.append(v); ys.append(s)
        x, y = np.concatenate(xs), np.concatenate(ys)
        o = np.argsort(x); x, y = x[o], y[o]
        # smooth: medians in quantile bins, then enforce monotonicity
        edges = np.unique(np.quantile(x, np.r_[np.linspace(0, .95, 39), [.97, .985, .995, 1]]))
        bx, by = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            m = (x >= a) & (x <= b)
            if m.sum():
                bx.append(np.median(x[m])); by.append(np.median(y[m]))
        self.x = np.r_[0, bx]                               # a season not played is worth nothing
        self.y = np.maximum.accumulate(np.r_[0, by])

    def __call__(self, v):
        v = np.asarray(v, float)
        out = np.interp(v, self.x, self.y)
        # Stars: max-salary rules cap what the market can pay, so their worth to a team is their
        # production share when that is higher than the market price.
        out = np.maximum(out, v)
        return np.where(np.isnan(v), np.nan, out)
