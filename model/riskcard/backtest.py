"""Backtest: past contracts, each forecast with only the seasons that were over when it began.

Contracts come from two places: deals checked one by one against news reports (data/past_deals.csv), and deals read
from the salary history, where a run of seasons with a steady raise counts as one deal (contracts have fixed
raises, so a different raise means a new deal or an extension). Seasons a player missed count as zero production.

The salary history has known faults, so pay is repaired or left out when it can't be trusted:
  * in some seasons (SHIFTED) the source lists the next season's pay for many players
  * pay that repeats unchanged after a player's last NBA game is cut off, because the source keeps listing it

What is and isn't from the past: the comps, the regression, the scaling and the market curve all use only seasons
that were over when the deal began. Three things don't:
  * the impact-rating weights. They're part of the yardstick, the same for forecast and result, and were learned
    from game margins, not from contracts.
  * the length of a detected deal. It is read from what was later paid, so a season bought out or opted out of is
    missing, and nothing marks it.
  * the salary cap of the deal's later seasons, taken as known.
"""
import numpy as np
import pandas as pd
from .card import CAP
from .comps import weighted_quantiles
from .nba_names import norm_name
from .value import ROOKIE_SEASONS, MarketCurve

LAST_PAID = 2026       # last complete season
MAX_RAISE = 0.085      # contracts allow raises of up to 8% of the first salary
NEW_DEAL = 0.12        # a smaller change in pay than this doesn't prove a new deal
NEW_DEAL_EARLY = 0.4   # the same in a player's first four seasons, when the rookie scale itself has big raises
SHIFTED = {2010, 2011, 2012, 2013, 2017, 2018, 2019, 2020, 2022}  # seasons where 16% to 44% of pay repeats in the next one


def _salary_history(salaries, keys, last_game):
    """{player_id: {season: salary}} with the known faults repaired or removed."""
    out = {}
    for pid, g in salaries.merge(keys, on="k").groupby("player_id"):
        s = {int(y): float(v) for y, v in zip(g.season, g.salary) if y <= LAST_PAID}
        for y in sorted(s):
            if y > last_game[pid] and s.get(y - 1) == s[y]:
                s = {t: v for t, v in s.items() if t < y}
                break
        for y in sorted(set(s) & SHIFTED, reverse=True):
            if s[y] != s.get(y + 1):
                continue
            before = s[y + 1] - s[y - 1] if y - 1 in s else None
            after = s[y + 2] - s[y + 1] if y + 2 in s else None
            if before is not None and abs(before) <= 2 * MAX_RAISE * s[y - 1]:
                s[y] = (s[y - 1] + s[y + 1]) / 2               # same deal on both sides
            elif after is not None and abs(after) <= MAX_RAISE * s[y + 1]:
                s[y] = s[y + 1] - after                        # the deal began that season
            else:
                del s[y]
        out[pid] = s
    return out


def detect_contracts(df, salaries, max_len=5):
    """Split each player's salary history into deals with a steady raise. A deal that starts close to the pay of
    the season before is left out: it may be the middle of a longer one."""
    keys = df.drop_duplicates("player_id").assign(k=lambda d: d.name.map(norm_name))[["player_id", "k", "name"]]
    keys = keys[~keys.k.duplicated(keep=False)]            # skip ambiguous names
    names = keys.set_index("player_id").name
    out = []
    seasons = df.groupby("player_id").season
    first, last = seasons.min(), seasons.max()
    for pid, s in _salary_history(salaries, keys, last).items():
        y = min(s, default=None)
        while y is not None:
            deal = [y]
            while len(deal) < max_len and deal[-1] + 1 in s:
                raise_ = s[deal[-1] + 1] - s[deal[-1]]
                if abs(raise_) > MAX_RAISE * s[y]:
                    break
                if len(deal) > 1 and abs(raise_ - (s[y + 1] - s[y])) > 0.015 * s[y]:
                    break
                deal.append(deal[-1] + 1)
            needed = NEW_DEAL_EARLY if y - first[pid] < ROOKIE_SEASONS else NEW_DEAL
            clear_start = y - 1 not in s or abs(s[y] / s[y - 1] - 1) > needed
            if len(deal) >= 2 and clear_start:
                out.append({"player_id": pid, "name": names[pid], "first_season": y, "years": len(deal),
                            "salaries_M": [round(s[t] / 1e6, 2) for t in deal], "verified": False})
            y = min((t for t in s if t > deal[-1]), default=None)
    return pd.DataFrame(out)


def verified_contracts(df, path):
    """Deals checked one by one against news reports. The file has totals, so pay is split evenly."""
    ids = df.drop_duplicates("player_id").assign(k=lambda d: d.name.map(norm_name)).drop_duplicates("k", keep=False)
    ids = ids.set_index("k")
    out = []
    for r in pd.read_csv(path).itertuples():
        k = norm_name(r.player)
        if k in ids.index:
            out.append({"player_id": ids.player_id[k], "name": ids.name[k], "first_season": int(r.first_season[:4]) + 1,
                        "years": r.years, "salaries_M": [r.total_M / r.years] * r.years, "verified": True,
                        "source": r.source})
    return pd.DataFrame(out)


def all_contracts(df, salaries, path, first=2013, last=LAST_PAID):
    """Verified deals, plus detected ones that don't overlap a verified deal of the same player. Only deals whose
    every season has been played count."""
    good, found = verified_contracts(df, path), detect_contracts(df, salaries)
    taken = {(r.player_id, t) for r in good.itertuples() for t in range(r.first_season, r.first_season + r.years)}
    clash = [any((r.player_id, t) in taken for t in range(r.first_season, r.first_season + r.years))
             for r in found.itertuples()]
    d = pd.concat([good, found[~np.array(clash)]], ignore_index=True)
    return d[(d.first_season >= first) & (d.first_season + d.years - 1 <= last)].reset_index(drop=True)


def run(model, df, contracts, qs=(0.1, 0.5, 0.9)):
    """Returns (years, deals). Deals too early for a strict test (no past players whose next seasons were over by
    then) are skipped."""
    val = df.set_index(["player_id", "season"]).value_pct_cap
    played = set(zip(model.feat.player_id, model.feat.season))
    curves, year_rows, deal_rows = {}, [], []
    for _, c in contracts.iterrows():
        base = c.first_season - 1
        if (c.player_id, base) not in played or base - c.years < df.season.min():
            continue
        t, comps, paths = model.project(c.player_id, base, horizon=c.years, known_through=base)
        if len(comps) < 30 or np.isnan(paths).any():
            continue
        if base not in curves:
            curves[base] = MarketCurve(df[df.season <= base], CAP)
        curve = curves[base]
        w = comps.weight.to_numpy()
        seasons = np.arange(c.first_season, c.first_season + c.years)
        caps = np.array([CAP[s] for s in seasons])
        sal = np.array(c.salaries_M)
        M = curve(paths)
        band = weighted_quantiles(M, w, np.array(qs))
        actual = curve(np.array([val.get((c.player_id, s), 0.0) for s in seasons]))
        last_mkt = curve(np.array([val.get((c.player_id, base), 0.0)]))[0]
        pay = float((100 * sal / caps).mean())
        for j, s in enumerate(seasons):
            year_rows.append({"name": c["name"], "first_season": c.first_season, "year": j + 1, "cap_M": caps[j],
                              "p10": band[j, 0], "p50": band[j, 1], "p90": band[j, 2], "actual": actual[j],
                              "pay_pct_cap": pay, "persist": last_mkt})
        surplus = (M * caps / 100).sum(1) - sal.sum()
        q = weighted_quantiles(surplus[:, None], w, np.array([.1, .5, .9]))[0]
        deal_rows.append({"name": c["name"], "first_season": c.first_season, "years": c.years,
                          "total_M": sal.sum().round(1), "pay_pct_cap": pay,
                          "p_worth_it": float((w * (surplus >= 0)).sum() / w.sum()),
                          "proj_surplus_p10": float(q[0]), "proj_surplus_p50": float(q[1]), "proj_surplus_p90": float(q[2]),
                          "actual_surplus": float((actual * caps / 100).sum() - sal.sum()),
                          "persist_surplus": float((last_mkt * caps / 100).sum() - sal.sum()),
                          **{k: c[k] for k in ("verified", "source") if k in c}})
    years, deals = pd.DataFrame(year_rows), pd.DataFrame(deal_rows)
    years["inside"] = (years.actual >= years.p10) & (years.actual <= years.p90)
    deals["worth_it"] = deals.actual_surplus >= 0
    return years, deals


def simple_rule(deals, min_deals=40):
    """What the chance has to beat: a logistic curve on last season's worth against pay, fitted on the deals that
    had finished before each one began. NaN while there are fewer than `min_deals` of those."""
    x, won = (deals.persist_surplus / deals.total_M).to_numpy(), deals.worth_it.to_numpy(float)
    first, end = deals.first_season.to_numpy(), (deals.first_season + deals.years - 1).to_numpy()
    out = np.full(len(deals), np.nan)
    for season in np.unique(first):
        done = end < season
        if done.sum() < min_deals:
            continue
        A, b = np.c_[np.ones(done.sum()), x[done]], np.zeros(2)
        for _ in range(25):                                     # Newton steps, with a light ridge for stability
            p = 1 / (1 + np.exp(-A @ b))
            b += np.linalg.solve((A.T * (p * (1 - p))) @ A + 0.1 * np.eye(2), A.T @ (won[done] - p) - 0.1 * b)
        now = first == season
        out[now] = 1 / (1 + np.exp(-b[0] - b[1] * x[now]))
    return out


def skill(deals):
    """Brier score of the chances, of always guessing the average, and of assuming last season repeats."""
    won = deals.worth_it.astype(float)
    brier = lambda p: float(((p - won) ** 2).mean())
    model, average = brier(deals.p_worth_it), brier(won.mean())
    return {"deals": len(deals), "brier": model, "brier_average": average,
            "brier_repeat": brier((deals.persist_surplus >= 0).astype(float)), "skill": 1 - model / average}


def summarize(years, deals):
    coverage = years.groupby("year").inside.agg(["mean", "size"])
    bins = pd.cut(deals.p_worth_it, [0, .2, .4, .6, .8, 1.0], include_lowest=True)
    calibration = deals.groupby(bins, observed=True).agg(n=("worth_it", "size"), predicted=("p_worth_it", "mean"),
                                                         actual=("worth_it", "mean"))
    miss = lambda col: (years[col] - years.actual).abs()
    return {**skill(deals), "seasons": len(years), "inside": years.inside.mean(), "coverage": coverage,
            "below": (years.actual < years.p10).mean(), "above": (years.actual > years.p90).mean(),
            "share_worth_it": deals.worth_it.mean(), "calibration": calibration,
            "miss_season_pct_cap": miss("p50").mean(), "miss_season_pct_cap_repeat": miss("persist").mean(),
            "miss_season_M": (miss("p50") * years.cap_M / 100).mean(),
            "miss_season_M_repeat": (miss("persist") * years.cap_M / 100).mean(),
            "miss_deal_M": (deals.proj_surplus_p50 - deals.actual_surplus).abs().mean(),
            "miss_deal_M_repeat": (deals.persist_surplus - deals.actual_surplus).abs().mean(),
            "corr_surplus": deals.proj_surplus_p50.corr(deals.actual_surplus)}
