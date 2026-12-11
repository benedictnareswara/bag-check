"""Season value, in two steps.

1. Production share (`value_pct_cap`): Game Score per 36 minutes above replacement level, times
   minutes, converted to a share of what the league spends above the minimum that season. Comparable
   across seasons and leagues because it is a share within a season.
2. Market value (`market_pct_cap`): what a player with that production is typically paid. Fitted by
   rank-matching production to salaries within each season (the k-th most productive player is paired
   with the k-th highest salary) and pooling the pairs into one monotone curve. For stars, max-salary
   rules cap what the market can pay, so their worth is the higher of the market price and their
   production share (an MVP-level season is worth more than a max salary).
"""
import numpy as np
import pandas as pd


def game_score(df):
    return (df.pts + 0.4 * df.fgm - 0.7 * df.fga - 0.4 * (df.fta - df.ftm)
            + 0.7 * df.oreb + 0.3 * df.dreb + df.stl + 0.7 * df.ast
            + 0.7 * df.blk - 0.4 * df.pf - df.tov)


def add_value(df, n_rotation=300, teams=30, payroll_pct_cap=108.0,
              roster_spots=450, min_pct_cap=1.5):
    df = df.copy()
    df["gmsc"] = game_score(df)
    df["rate36"] = np.where(df["min"] > 0, 36 * df.gmsc / df["min"].clip(lower=1), np.nan)
    pool = teams * payroll_pct_cap - roster_spots * min_pct_cap
    out = []
    for season, g in df.groupby("season"):
        g = g.copy()
        # scale rotation size to league size in this table (keeps it league-agnostic)
        rank = g["min"].rank(ascending=False, method="first")
        repl = g[(rank > n_rotation) & (g["min"] >= 100)]
        repl_rate = np.average(repl.rate36, weights=repl["min"]) if len(repl) else g.rate36.quantile(0.2)
        g["vor"] = (g.rate36 - repl_rate) * g["min"] / 36
        pos = g.vor.clip(lower=0)
        g["value_pct_cap"] = pool * pos / pos.sum() + min_pct_cap * (g["min"] / 1500).clip(upper=1)
        out.append(g)
    return pd.concat(out, ignore_index=True)


class MarketCurve:
    """Monotone map from production share (% cap) to typical salary (% cap)."""

    def __init__(self, df, cap_pct, min_minutes=200):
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
        self.x = np.array(bx)
        self.y = np.maximum.accumulate(np.array(by))

    def __call__(self, v):
        v = np.asarray(v, float)
        out = np.interp(v, self.x, self.y)
        # Stars: max-salary rules cap what the market can pay, so their worth to a team is their
        # production share when that is higher than the market price.
        out = np.maximum(out, v)
        return np.where(np.isnan(v), np.nan, out)
