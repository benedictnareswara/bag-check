"""Forecast a player's future value from past players.

Two parts. A regression gives the expected path: what usually happens to players at this level, age and
workload. Similar past players ("comps", CARMELO-style nearest neighbours) give the spread around it: how much
players like him beat or missed that same expectation, season by season. League-agnostic.

The player's own salary is not an input. If it were, a bigger contract would raise the forecast it is judged
against, and a hypothetical offer could not be priced. Leaving it out costs under 1% in accuracy.

Input: player-season table with player_id, season, age, value_pct_cap, min and any extra numeric feature
columns. Seasons are consecutive integers.
"""
import numpy as np
import pandas as pd

# feature -> weight in the distance. Value history dominates; role and size refine.
FEATURES = {
    "val_w": 3.0,      # minutes-weighted recent value (% cap), 3 seasons
    "val_0": 1.5,      # latest season value
    "val_trend": 1.0,  # latest minus the one before
    "min_w": 1.0,      # recent minutes
    "rate_w": 1.0,     # impact per 48 above replacement
    "usg": 0.5, "height": 0.5,
}
# Size and role, added to the distance only to choose which comps to name. In the forecast they would change nothing
# (its error moves by under 0.5%), but a center named as a guard's closest match makes no sense to a reader.
ROLE = {"height": 1.5, "usg": 1.0, "ast": 1.5, "reb": 1.5, "blk": 1.5}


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
            rates = np.array([h.rate if h is not None and h["min"] > 0 else np.nan for h in hist])
            w = np.array([5, 3, 2], float) * known
            rw = w * mins
            rows.append({
                "player_id": pid, "season": s, "age": r.age,
                "val_0": vals[0], "val_w": (w * vals).sum() / w.sum(),
                "val_trend": vals[0] - vals[1] if known[1] else 0.0,
                "min_w": (w * mins).sum() / w.sum(),
                "rate_w": np.nansum(rw * np.nan_to_num(rates)) / rw.sum() if rw.sum() > 0 else 0.0,
                "usg": r.get("usg", np.nan),
                "height": r.get("height", np.nan),
                "ast": r.get("ast_pct", np.nan), "reb": r.get("reb_pct", np.nan),
                "blk": 36 * r.get("blk", np.nan) / max(r["min"], 1),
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
    """k, age_window, spread and level_power were chosen on base seasons 2016, 2018, ... 2024 and checked on
    2015, 2017, ... 2025, always forecasting with earlier seasons only."""

    def __init__(self, df, features=None, horizon=6, k=80, age_window=2, spread=1.05, level_power=1.0, ridge=30.0):
        self.df = df
        self.features = features or FEATURES
        self.horizon, self.k, self.age_window = horizon, k, age_window
        self.spread, self.level_power, self.ridge = spread, level_power, ridge
        self.last = int(df.season.max())
        keys, self.fut = future_values(df, horizon)
        self.feat = keys.merge(build_features(df), on=["player_id", "season"], how="left")
        self.wts = np.array(list(self.features.values()))
        self._rows = {key: i for i, key in enumerate(zip(self.feat.player_id, self.feat.season))}
        self._views = {}

    def _view(self, known_through):
        """Everything learned from seasons up to `known_through`: feature scaling and the expected paths."""
        if known_through not in self._views:
            f = self.feat
            X = f[list(self.features)].astype(float)
            seen = (f.season <= known_through).to_numpy()
            Z = ((X - X[seen].mean()) / X[seen].std().replace(0, 1)).fillna(0).to_numpy()
            age, v = (f.age.to_numpy() - 26) / 4, f.val_w.to_numpy() / 8
            A = np.c_[np.ones(len(f)), Z, age, age ** 2, age ** 3 / 3, v * age, v * age ** 2, v ** 2]
            expected = np.full((len(f), self.horizon), np.nan)
            for h in range(self.horizon):
                train = (f.season + h + 1 <= known_through).to_numpy() & (f.val_w > 0.5).to_numpy()
                if train.sum() < 200:
                    continue
                G = A[train]
                beta = np.linalg.solve(G.T @ G + self.ridge * np.eye(G.shape[1]), G.T @ self.fut[train, h])
                expected[:, h] = np.clip(A @ beta, 0, None)
            self._views[known_through] = Z, expected
        return self._views[known_through]

    def row(self, player_id, season):
        return self._rows[player_id, season]

    def comps(self, player_id, season, horizon, known_through=None):
        """The k most similar past player-seasons whose next `horizon` seasons were over by `known_through`.
        A player can appear more than once, with different seasons."""
        known = self.last if known_through is None else known_through
        i = self.row(player_id, season)
        Z, _ = self._view(known)
        t, f = self.feat.iloc[i], self.feat
        ok = ((f.age - t.age).abs() <= self.age_window) & (f.player_id != player_id) \
            & (f.season + horizon <= known) & (f.min_w > 0)
        idx = np.flatnonzero(ok.to_numpy())
        d = np.sqrt((((Z[idx] - Z[i]) ** 2) * self.wts).sum(1) / self.wts.sum())
        d += 0.25 * (f.age.to_numpy()[idx] != t.age)  # prefer exact age
        order = np.argsort(d)[: self.k]
        idx, d = idx[order], d[order]
        sim = np.exp(-(d / max(np.median(d) if len(d) else 0, 1e-6)) ** 2 / 2)
        out = f.iloc[idx][["player_id", "season", "age", "val_0", "val_w"]].copy()
        out["distance"], out["weight"] = d, sim / sim.sum()
        return t, out, idx

    def closest(self, player_id, season, comps, n=8):
        """The comps to name: the n nearest to him once size and role (ROLE) count too, each player once."""
        role = self.feat[list(ROLE)]
        gap = ((role.loc[comps.index] - role.iloc[self.row(player_id, season)]) / role.std()).fillna(0) ** 2
        weights = pd.Series(ROLE)
        total = self.wts.sum() + weights.sum()
        d = np.sqrt((comps.distance ** 2 * self.wts.sum() + gap @ weights) / total)
        out = comps.assign(similarity=(100 * np.exp(-d)).round())
        return out.loc[d.sort_values().index].drop_duplicates("player_id").head(n)

    def project(self, player_id, season, horizon=None, known_through=None):
        """Value paths (% cap) for the next `horizon` seasons, one per comp:
        his expected value + how far the comp landed from his own expected value, scaled to the player's level."""
        horizon = horizon or self.horizon
        known = self.last if known_through is None else known_through
        t, comps, idx = self.comps(player_id, season, horizon, known)
        expected = self._view(known)[1][:, :horizon]
        mine, theirs = expected[self.row(player_id, season)], expected[idx]
        scale = np.clip(((mine + 2) / (theirs + 2)) ** self.level_power, 1 / 3, 3)
        paths = np.clip(mine + self.spread * scale * (self.fut[idx][:, :horizon] - theirs), 0, None)
        return t, comps, paths


def range_error(paths, weights, actual):
    """How far a whole range was from what happened (CRPS): the average distance to the result, less half the
    average distance between paths. For a single guess it is the plain miss. Lower is better."""
    w = weights / weights.sum()
    return float(np.abs(paths - actual) @ w - 0.5 * (np.abs(paths[:, None] - paths[None]) @ w) @ w)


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
