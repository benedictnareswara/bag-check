"""Turn comp-based value paths into a contract risk card."""
import numpy as np
import pandas as pd
from . import midseason
from .comps import weighted_quantiles

# Salary cap by season (labelled by end year, 2026 = 2025-26), $M. 2028 is the league's projection to teams
# (September 2026); later seasons are estimates (+7% a year).
CAP = {2011: 58.044, 2012: 58.044, 2013: 58.044, 2014: 58.679, 2015: 63.065, 2016: 70.0,
       2017: 94.143, 2018: 99.093, 2019: 101.869, 2020: 109.140, 2021: 109.140, 2022: 112.414,
       2023: 123.655, 2024: 136.021, 2025: 140.588, 2026: 154.647, 2027: 164.961, 2028: 176.0}
for _y in range(2029, 2037):
    CAP[_y] = round(CAP[_y - 1] * 1.07, 3)


def season_label(s):
    return f"{s-1}-{str(s)[-2:]}"


def expected_next(before, after, w):
    """What each path's season `before` says to expect of `after`: a weighted straight-line fit across the paths."""
    x, y = np.average(before, weights=w), np.average(after, weights=w)
    spread = np.average((before - x) ** 2, weights=w)
    slope = np.average((before - x) * (after - y), weights=w) / spread if spread > 1e-9 else 0.0
    return y + slope * (before - x)


def risk_card(model, curve, df, player_id, salaries, first_season, options=None, now=2026,
              base_season=None, injury=None, qs=(0.1, 0.5, 0.9), decided_through=None):
    """Risk card for one contract. `now` is the last complete season.

    salaries: $M per contract year; options: None/'PO'/'TO' per year.
    Seasons <= now use what actually happened; later seasons are projected from `base_season` (default: the player's
    latest season in the model) with comps whose futures are fully known. That can be the season being played, when
    the model's table has it finished (midseason.py): then its own result is still uncertain too.
    decided_through: options for seasons up to this one are settled (the season has started and the player is
    on the deal), so they no longer let either side walk away. Defaults to `now`.
    injury: optional (ratios, return_season): ratios is an array (n_cases, 2) of production
    multipliers for return year 1 / year 2+ from past cases (see injuries.py); each comp path gets
    one randomly drawn case.
    Returns dict with a per-year table and the headline probability the deal is worth it.
    """
    sal = np.array(salaries, float)
    opts = list(options) if options is not None else [None] * len(sal)
    seasons = np.arange(first_season, first_season + len(sal))
    settled = now if decided_through is None else decided_through
    opts = [None if s <= settled else o for s, o in zip(seasons, opts)]
    caps = np.array([CAP[s] for s in seasons])
    sal_pct = 100 * sal / caps
    past, fut = seasons <= now, seasons > now

    rows = df[df.player_id == player_id].set_index("season")
    actual_val = np.array([rows.value_pct_cap.get(s, 0.0) if s <= now else np.nan for s in seasons])
    actual_mkt = curve(actual_val)

    out = {"player_id": player_id, "now": now}
    if fut.any():
        if base_season is None:
            base_season = int(model.feat[model.feat.player_id == player_id].season.max())
        offsets = seasons[fut] - base_season
        t, comps, paths = model.project(player_id, base_season, horizon=max(int(offsets.max()), 1), known_through=now)
        if base_season > now:
            this = rows.loc[base_season]
            before = rows.value_pct_cap.get(base_season - 1, 0.0)
            season = midseason.season_paths(this.value_pct_cap, before, this.share, paths[:, 0], comps.weight.to_numpy())
            paths = np.c_[season, paths]
        else:
            paths = np.c_[np.full(len(paths), np.nan), paths]
        V = paths[:, offsets]                       # column 0 is the base season itself
        if injury is not None:
            ratios, back = injury
            pick = np.random.default_rng(1).integers(0, len(ratios), len(V))
            col = np.array([0 if s == back else 1 for s in seasons[fut]])
            mult = np.where(seasons[fut][None, :] >= back, ratios[pick][:, col], 1.0)
            V = V * mult
        M = curve(V)
        w = comps.weight.to_numpy()
        band = weighted_quantiles(M, w, np.array(qs))
        # Options are decided before the season, so on what the season just played says about the next one: the
        # player leaves if he's expected to be worth more than the option pays, the team declines if less.
        last = curve(np.array([rows.value_pct_cap.get(now, 0.0)]))[0]
        fsal = sal_pct[fut]; active = np.ones_like(M, bool)
        for j, o in enumerate(np.array(opts, dtype=object)[fut]):
            outlook = expected_next(M[:, j - 1] if j else np.full(len(M), last), M[:, j], w)
            if o == "PO":
                leave = outlook > fsal[j]
            elif o == "TO":
                leave = outlook < fsal[j]
            else:
                continue
            active[leave, j:] = False
        fut_val = (M * caps[fut] / 100 * active).sum(1)
        fut_cost = (sal[fut][None, :] * active).sum(1)
        out.update(base_season=base_season, comps=comps, offsets=offsets)
    else:
        w = np.array([1.0]); band = np.zeros((0, len(qs)))
        fut_val = fut_cost = np.zeros(1)
    past_val = np.nansum(actual_mkt[past] * caps[past] / 100)
    past_cost = sal[past].sum()
    surplus = past_val + fut_val - past_cost - fut_cost
    rng = np.random.default_rng(0)
    draws = rng.choice(surplus, 4000, p=w / w.sum())

    table = pd.DataFrame({"season": [season_label(s) for s in seasons], "option": opts,
                          "salary_M": sal.round(1), "salary_pct_cap": sal_pct.round(1),
                          "actual_M": np.where(past, (actual_mkt * caps / 100), np.nan).round(1)})
    for i, q in enumerate(qs):
        col = np.full(len(seasons), np.nan)
        col[fut] = band[:, i] * caps[fut] / 100
        table[f"p{int(q*100)}_M"] = col.round(1)
    pw = np.full(len(seasons), np.nan)
    if fut.any():
        pw[fut] = [(w * (M[:, j] >= sal_pct[fut][j])).sum() / w.sum() for j in range(fut.sum())]
    table["p_worth_salary"] = pw.round(2)
    out.update(years=table, p_worth_it=float((w * (surplus >= 0)).sum() / w.sum()),
               surplus_M=dict(zip(["p10", "p50", "p90"], np.quantile(draws, [.1, .5, .9]).round(0))),
               realized_surplus_M=round(past_val - past_cost, 1),
               surplus_q20=np.quantile(draws, (np.arange(20) + 0.5) / 20).round(1).tolist())
    return out
