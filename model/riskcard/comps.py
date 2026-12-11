"""Find similar past player-seasons ("comps") and project future value from what
happened to them next. CARMELO-style nearest neighbours, league-agnostic.

Input: player-season table with player_id, season, age, value_pct_cap, min and
any extra numeric feature columns. Seasons are consecutive integers.
"""
import numpy as np
import pandas as pd

# feature -> weight in the distance. Value history dominates; style/size refine.
DEFAULT_FEATURES = {
    "val_w": 3.0,      # minutes-weighted recent value (% cap), 3 seasons
    "val_0": 1.5,      # latest season value
    "val_trend": 1.0,  # latest minus the one before
    "min_w": 1.0,      # recent minutes
    "rate_w": 1.0,     # production per 36
    "usg": 0.5, "ts": 0.5, "ast_pct": 0.5, "reb_pct": 0.5, "height": 0.5,
    "next_pay": 1.5,   # next season's salary, % cap: the market's view (defense, health, upside)
}


def build_features(df):
    """One row per player-season with history-aware features (as of end of that season).
    Seasons before the first season in the data are unknown (left out of the weighted averages),
    while a season inside the data with no row means the player did not play (value 0)."""
    first = df.season.min()
    df = df.sort_values(["player_id", "season"]).copy()
    rows = []
    for pid, g in df.groupby("player_id"):
        g = g.set_index("season")
        for s, r in g.iterrows():
            known = np.array([(s - i) >= first for i in range(3)])
            hist = [g.loc[s - i] if (s - i) in g.index else None for i in range(3)]
            vals = np.array([h.value_pct_cap if h is not None else 0.0 for h in hist])
            mins = np.array([h["min"] if h is not None else 0.0 for h in hist])
            rates = np.array([h.rate36 if h is not None and h["min"] > 0 else np.nan for h in hist])
            w = np.array([5, 3, 2], float) * known
            rw = w * mins
            rows.append({
                "player_id": pid, "season": s, "age": r.age,
                "val_0": vals[0], "val_w": (w * vals).sum() / w.sum(),
                "val_trend": vals[0] - vals[1] if known[1] else 0.0,
                "min_w": (w * mins).sum() / w.sum(),
                "rate_w": np.nansum(rw * np.nan_to_num(rates)) / rw.sum() if rw.sum() > 0 else 0.0,
                "usg": r.get("usg", np.nan), "ts": r.get("ts", np.nan),
                "ast_pct": r.get("ast_pct", np.nan), "reb_pct": r.get("reb_pct", np.nan),
                "height": r.get("height", np.nan), "next_pay": r.get("next_pay", np.nan),
            })
    return pd.DataFrame(rows)


def future_values(df, horizon):
    """Matrix of value_pct_cap at offsets 1..horizon after each player-season.
    Missing season inside observed history = 0 (injured / out of league).
    NaN = not yet observable (beyond the last season in the data)."""
    last = df.season.max()
    v = df.set_index(["player_id", "season"]).value_pct_cap
    keys = df[["player_id", "season"]].drop_duplicates()
    fut = np.zeros((len(keys), horizon))
    for k in range(1, horizon + 1):
        idx = pd.MultiIndex.from_arrays([keys.player_id, keys.season + k])
        col = v.reindex(idx).to_numpy()
        col = np.where(np.isnan(col), 0.0, col)
        col = np.where((keys.season + k).to_numpy() > last, np.nan, col)
        fut[:, k - 1] = col
    return keys.reset_index(drop=True), fut


class CompModel:
    def __init__(self, df, features=None, horizon=6, k=60, age_window=1, pay_filter=True, shift=1.0, spread=1.1):
        self.df = df
        self.features = features or DEFAULT_FEATURES
        self.horizon, self.k, self.age_window, self.pay_filter = horizon, k, age_window, pay_filter
        # v2 recalibration, fit on the backtest of 246 past deals: v1 under-predicted (13.5% of seasons above
        # the 90th percentile, 8.8% below the 10th). shift adds 1% of cap per season; spread widens the comps'
        # changes by 10%. Tested and not kept: steals+blocks per 36 and minutes trend as extra features,
        # k=40 or 100, and a logistic recalibration of the chance (no gain in leave-one-season-out tests).
        self.shift, self.spread = shift, spread
        self.feat = build_features(df)
        keys, fut = future_values(df, horizon)
        self.feat = keys.merge(self.feat, on=["player_id", "season"], how="left")
        self.fut = fut
        cols = list(self.features)
        X = self.feat[cols].astype(float)
        self.mu, self.sd = X.mean(), X.std().replace(0, 1)
        self.Z = ((X - self.mu) / self.sd).fillna(0).to_numpy()
        self.wts = np.array([self.features[c] for c in cols])

    def comps(self, player_id, season, max_comp_season=None, exclude_player=True):
        """Return comps table for a target player-season (as of end of `season`)."""
        i = np.flatnonzero((self.feat.player_id == player_id) & (self.feat.season == season))
        if not len(i):
            raise KeyError((player_id, season))
        i = i[0]
        t = self.feat.iloc[i]
        cand = (self.feat.age - t.age).abs() <= self.age_window
        if exclude_player:
            cand &= self.feat.player_id != player_id
        if max_comp_season is not None:
            cand &= self.feat.season <= max_comp_season
        # selection: players who got paid like the target. A team committing real money says
        # something the box score doesn't (defense, health, role), so comps must also have been
        # paid at least half as much the next season.
        tp = t.get("next_pay", np.nan)
        if self.pay_filter and not np.isnan(tp) and tp >= 5:
            cand &= self.feat.next_pay.fillna(0) >= 0.5 * tp
        # need at least the first future year observed, and some playing time
        cand &= ~np.isnan(self.fut[:, 0]) & (self.feat.min_w > 0)
        idx = np.flatnonzero(cand.to_numpy())
        d = np.sqrt((((self.Z[idx] - self.Z[i]) ** 2) * self.wts).sum(1) / self.wts.sum())
        d += 0.25 * (self.feat.age.to_numpy()[idx] != t.age)  # prefer exact age
        order = np.argsort(d)[: self.k]
        idx, d = idx[order], d[order]
        sim = np.exp(-(d / max(np.median(d), 1e-6)) ** 2 / 2)
        out = self.feat.iloc[idx][["player_id", "season", "age", "val_0", "val_w"]].copy()
        out["distance"], out["weight"] = d, sim / sim.sum()
        out["similarity"] = (100 * np.exp(-d)).round(0)
        return t, out, self.fut[idx]

    def project(self, player_id, season, max_comp_season=None):
        """Simulated value paths (% cap) for offsets 1..horizon.
        Additive transfer: target_base + (comp_future - comp_base), floored at 0."""
        t, comps, fut = self.comps(player_id, season, max_comp_season)
        base_t = t.val_w
        delta = fut - comps.val_w.to_numpy()[:, None]
        paths = np.clip(base_t + self.spread * delta + self.shift, 0, None)
        return t, comps, paths  # paths may contain NaN where comp future unobserved


def weighted_quantiles(values, weights, qs):
    out = []
    for j in range(values.shape[1]):
        v, w = values[:, j], weights
        ok = ~np.isnan(v)
        v, w = v[ok], w[ok]
        if not len(v):
            out.append([np.nan] * len(qs)); continue
        o = np.argsort(v); v, w = v[o], w[o]
        c = (np.cumsum(w) - 0.5 * w) / w.sum()
        out.append(np.interp(qs, c, v))
    return np.array(out)  # (horizon, len(qs))
