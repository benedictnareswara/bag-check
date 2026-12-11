"""Backtest: contracts that started 2014-15 .. 2021-22, projected from the season before they began.

Contracts are detected from the salary history: a new deal starts when a player's salary is at least
10% of the cap and jumps by more than 15% (or appears) versus the season before; it runs while the
salary stays within -15%/+15% of the previous year, up to 5 years. Seasons a player missed count as
zero production. Options are not known here, so every deal is treated as running its full length.

Comps are leave-player-out (the player's own seasons are excluded), drawn from all seasons. With data
only starting in 2010-11, a strict "only the past" rule would leave too few comps for 2015 deals.
"""
import numpy as np
import pandas as pd
from .card import CAP
from .comps import weighted_quantiles
from .nba_names import norm_name


def detect_contracts(df, salaries, first=2015, last=2022, min_pct=10.0, max_len=5):
    keys = df.drop_duplicates("player_id").assign(k=lambda d: d.name.map(norm_name))[["player_id", "k", "name"]]
    keys = keys[~keys.k.duplicated(keep=False)]            # skip ambiguous names
    sal = salaries.merge(keys, on="k")
    sal = sal[sal.season <= 2026]
    out = []
    for pid, g in sal.groupby("player_id"):
        s = g.set_index("season").salary.sort_index()
        pct = {y: 100 * v / (CAP[y] * 1e6) for y, v in s.items() if y in CAP}
        for y in range(first, last + 1):
            if y not in s.index or pct.get(y, 0) < min_pct:
                continue
            prev = s.get(y - 1)
            if prev is not None and 0.85 <= s[y] / prev <= 1.15:
                continue                                    # continuing deal, not a new one
            years = [y]
            while len(years) < max_len and (years[-1] + 1) in s.index and \
                    0.85 <= s[years[-1] + 1] / s[years[-1]] <= 1.15:
                years.append(years[-1] + 1)
            if len(years) < 2:
                continue
            out.append({"player_id": pid, "name": g.name.iloc[0], "first_season": y, "years": len(years),
                        "salaries_M": [round(s[t] / 1e6, 2) for t in years]})
    return pd.DataFrame(out)


def run(model, curve, df, contracts, qs=(0.1, 0.5, 0.9)):
    val = df.set_index(["player_id", "season"]).value_pct_cap
    played = set(zip(model.feat.player_id, model.feat.season))
    year_rows, deal_rows = [], []
    for _, c in contracts.iterrows():
        base = c.first_season - 1
        if (c.player_id, base) not in played or c.years > model.horizon:
            continue
        t, comps, paths = model.project(c.player_id, base)
        w = comps.weight.to_numpy()
        seasons = np.arange(c.first_season, c.first_season + c.years)
        caps = np.array([CAP[s] for s in seasons])
        sal = np.array(c.salaries_M)
        M = curve(paths[:, :c.years])
        band = weighted_quantiles(M, w, np.array(qs))
        actual = curve(np.array([val.get((c.player_id, s), 0.0) for s in seasons]))
        last_mkt = curve(np.array([val.get((c.player_id, base), 0.0)]))[0]
        for j, s in enumerate(seasons):
            year_rows.append({"name": c["name"], "first_season": c.first_season, "year": j + 1,
                              "p10": band[j, 0], "p50": band[j, 1], "p90": band[j, 2], "actual": actual[j],
                              "salary_pct": 100 * sal[j] / caps[j], "persist": last_mkt})
        surplus = (M * caps / 100).sum(1) - sal.sum()
        deal_rows.append({"name": c["name"], "first_season": c.first_season, "years": c.years,
                          "total_M": sal.sum().round(1), "p_worth_it": float((w * (surplus >= 0)).sum() / w.sum()),
                          "proj_surplus_p50": float(weighted_quantiles(surplus[:, None], w, np.array([.5]))[0, 0]),
                          "actual_surplus": float((actual * caps / 100).sum() - sal.sum()),
                          "persist_surplus": float((last_mkt * caps / 100).sum() - sal.sum())})
    years, deals = pd.DataFrame(year_rows), pd.DataFrame(deal_rows)
    years["inside"] = (years.actual >= years.p10) & (years.actual <= years.p90)
    deals["worth_it"] = deals.actual_surplus >= 0
    return years, deals


def summarize(years, deals):
    cov = years.groupby("year").inside.agg(["mean", "size"]).rename(columns={"mean": "inside_10_90"})
    cov.loc["all"] = [years.inside.mean(), len(years)]
    below = (years.actual < years.p10).mean(); above = (years.actual > years.p90).mean()
    base = deals.worth_it.mean()
    brier = ((deals.p_worth_it - deals.worth_it) ** 2).mean()
    brier_base = ((base - deals.worth_it) ** 2).mean()
    persist_pred = (deals.persist_surplus >= 0).astype(float)
    brier_persist = ((persist_pred - deals.worth_it) ** 2).mean()
    bins = pd.cut(deals.p_worth_it, [0, .2, .4, .6, .8, 1.0], include_lowest=True)
    calib = deals.groupby(bins, observed=True).agg(n=("worth_it", "size"), predicted=("p_worth_it", "mean"),
                                                   actual=("worth_it", "mean"))
    mae_model = (years.p50 - years.actual).abs().mean(); mae_persist = (years.persist - years.actual).abs().mean()
    return {"coverage": cov, "below_p10": below, "above_p90": above, "n_deals": len(deals),
            "base_rate_worth_it": base, "brier": brier, "brier_base_rate": brier_base,
            "brier_persistence": brier_persist, "brier_skill_vs_base": 1 - brier / brier_base,
            "calibration": calib, "mae_p50": mae_model, "mae_persistence": mae_persist,
            "corr_surplus": deals[["proj_surplus_p50", "actual_surplus"]].corr().iloc[0, 1]}

