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
from .comps import range_error, weighted_quantiles
from .nba_names import norm_name
from .value import ROOKIE_SEASONS, MarketCurve

LAST_PAID = 2026       # last complete season
MAX_RAISE = 0.085      # contracts allow raises of up to 8% of the first salary
NEW_DEAL = 0.12        # a smaller change in pay than this doesn't prove a new deal
NEW_DEAL_EARLY = 0.4   # the same in a player's first four seasons, when the rookie scale itself has big raises
SHIFTED = {2010, 2011, 2012, 2013, 2017, 2018, 2019, 2020, 2022}  # seasons where 16% to 44% of pay repeats in the next one


def _salary_history(salaries, keys, last_game, through=LAST_PAID):
    """{player_id: {season: salary}} with the known faults repaired or removed."""
    out = {}
    for pid, g in salaries.merge(keys, on="k").groupby("player_id"):
        s = {int(y): float(v) for y, v in zip(g.season, g.salary) if y <= through}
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


def detect_contracts(df, salaries, max_len=5, through=LAST_PAID):
    """Split each player's salary history into deals with a steady raise. A deal that starts close to the pay of
    the season before is left out: it may be the middle of a longer one."""
    keys = df.drop_duplicates("player_id").assign(k=lambda d: d.name.map(norm_name))[["player_id", "k", "name"]]
    keys = keys[~keys.k.duplicated(keep=False)]            # skip ambiguous names
    names = keys.set_index("player_id").name
    out = []
    seasons = df.groupby("player_id").season
    first, last = seasons.min(), seasons.max()
    for pid, s in _salary_history(salaries, keys, last, through).items():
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


def _by_season(total, start, years, paid):
    """What a deal worth `total` paid each season, in $M. The file of checked deals has only totals, so the seasons
    come from the salary history when they add up to the total (within 5%, for bonuses). With only the first season
    missing, it's what is left of the total. Otherwise the total is split evenly."""
    pay = [paid.get(start + i, 0) / 1e6 for i in range(years)]
    if not pay[0] and all(pay[1:]):
        first = total - sum(pay[1:])
        if abs(pay[1] - first) <= MAX_RAISE * first:
            pay[0] = first
    if all(pay) and abs(sum(pay) / total - 1) <= 0.05:
        return [round(p, 2) for p in pay]
    return [total / years] * years


def verified_contracts(df, salaries, path):
    """Deals checked one by one against news reports."""
    ids = df.drop_duplicates("player_id").assign(k=lambda d: d.name.map(norm_name)).drop_duplicates("k", keep=False)
    paid = _salary_history(salaries, ids[["player_id", "k"]], df.groupby("player_id").season.max(), salaries.season.max())
    ids = ids.set_index("k")
    out = []
    for r in pd.read_csv(path).itertuples():
        k = norm_name(r.player)
        if k in ids.index:
            pid, start = ids.player_id[k], int(r.first_season[:4]) + 1
            out.append({"player_id": pid, "name": ids.name[k], "first_season": start, "years": r.years,
                        "salaries_M": _by_season(r.total_M, start, r.years, paid.get(pid, {})), "verified": True,
                        "source": r.source})
    return pd.DataFrame(out)


def all_contracts(df, salaries, path, first=2013, last=LAST_PAID):
    """Verified deals, plus detected ones that don't overlap a verified deal of the same player. Only deals that end
    by `last` count, which by default means every season has been played."""
    good, found = verified_contracts(df, salaries, path), detect_contracts(df, salaries, through=last)
    taken = {(r.player_id, t) for r in good.itertuples() for t in range(r.first_season, r.first_season + r.years)}
    clash = [any((r.player_id, t) in taken for t in range(r.first_season, r.first_season + r.years))
             for r in found.itertuples()]
    d = pd.concat([good, found[~np.array(clash)]], ignore_index=True)
    return d[(d.first_season >= first) & (d.first_season + d.years - 1 <= last)].reset_index(drop=True)


def lookup(model, player_id, season, horizon, known_through):
    """The benchmark: a forecast from recent worth and age alone. Take the past players within two years of his age
    whose recent worth is closest to his, as many as the model uses, and give him the changes they went through."""
    f, i = model.feat, model.row(player_id, season)
    ok = ((f.age - f.age[i]).abs() <= 2) & (f.season + horizon <= known_through) & (f.player_id != player_id) & (f.min_w > 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(np.abs(f.val_w.to_numpy()[idx] - f.val_w[i]), kind="stable")[: model.k]]
    change = model.fut[idx][:, :horizon] - f.val_w.to_numpy()[idx][:, None]
    return np.clip(f.val_w[i] + change, 0, None)


def against_lookup(model, df, first=2013, min_minutes=1000, horizon=3):
    """Model and lookup on every regular player, with a contract in the test or not. Error of the ranges, % of cap."""
    val, errors = df.set_index(["player_id", "season"]).value_pct_cap, []
    for r in df[(df["min"] >= min_minutes) & df.season.between(first, df.season.max() - 1)].itertuples():
        ahead = min(horizon, df.season.max() - r.season)
        t, comps, paths = model.project(r.player_id, r.season, horizon=ahead, known_through=r.season)
        if len(comps) < 30 or np.isnan(paths).any():
            continue
        simple = lookup(model, r.player_id, r.season, ahead, r.season)
        for h in range(ahead):
            got = val.get((r.player_id, r.season + h + 1), 0.0)
            errors.append((range_error(paths[:, h], comps.weight.to_numpy(), got),
                           range_error(simple[:, h], np.ones(len(simple)), got)))
    model_error, lookup_error = np.mean(errors, axis=0)
    return {"forecasts": len(errors), "error": model_error, "error_lookup": lookup_error}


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
        M, S = curve(paths), curve(lookup(model, c.player_id, base, c.years, base))
        even = np.ones(len(S))
        band, simple = weighted_quantiles(M, w, np.array(qs)), weighted_quantiles(S, even, np.array(qs))
        actual = curve(np.array([val.get((c.player_id, s), 0.0) for s in seasons]))
        last_mkt = curve(np.array([val.get((c.player_id, base), 0.0)]))[0]
        pay = float((100 * sal / caps).mean())
        for j, s in enumerate(seasons):
            year_rows.append({"name": c["name"], "first_season": c.first_season, "year": j + 1, "cap_M": caps[j],
                              "p10": band[j, 0], "p50": band[j, 1], "p90": band[j, 2], "actual": actual[j],
                              "pay_pct_cap": pay, "persist": last_mkt, "error": range_error(M[:, j], w, actual[j]),
                              "error_lookup": range_error(S[:, j], even, actual[j]),
                              "inside_lookup": simple[j, 0] <= actual[j] <= simple[j, 2]})
        surplus = (M * caps / 100).sum(1) - sal.sum()
        q = weighted_quantiles(surplus[:, None], w, np.array([.1, .5, .9]))[0]
        surplus_lookup = (S * caps / 100).sum(1) - sal.sum()
        deal_rows.append({"name": c["name"], "first_season": c.first_season, "years": c.years,
                          "total_M": sal.sum().round(1), "pay_pct_cap": pay,
                          "p_worth_it": float((w * (surplus >= 0)).sum() / w.sum()),
                          "proj_surplus_p10": float(q[0]), "proj_surplus_p50": float(q[1]), "proj_surplus_p90": float(q[2]),
                          "actual_surplus": float((actual * caps / 100).sum() - sal.sum()),
                          "p_lookup": float((surplus_lookup >= 0).mean()), "lookup_surplus": float(np.median(surplus_lookup)),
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
            "brier_lookup": brier(deals.p_lookup), "brier_repeat": brier((deals.persist_surplus >= 0).astype(float)), "skill": 1 - model / average}


def by_price(deals, edges=(0, 1, 1.25, 1.5, np.inf)):
    """Did paying more than the forecast's middle case matter? Deals grouped by pay over the worth in the middle."""
    ratio = deals.total_M / (deals.total_M + deals.proj_surplus_p50).clip(lower=0.1)
    groups = deals.groupby(pd.cut(ratio, edges), observed=True)
    return [{"from": k.left, "to": k.right if np.isfinite(k.right) else None, "deals": len(g),
             "paid_off": g.worth_it.mean(), "predicted": g.p_worth_it.mean()} for k, g in groups]


def after_short_seasons(model, df, salaries, first=2014, max_minutes=800, was_worth=5):
    """What became of players who had been worth `was_worth`% of the cap, then lost most of a season, and were still
    paid the year after. Average worth (% of cap) before, after, and as forecast from the short season."""
    val = df.set_index(["player_id", "season"]).value_pct_cap
    paid, rows = set(zip(salaries.k, salaries.season)), []
    for r in df[df.season.between(first, df.season.max() - 1) & (df["min"] < max_minutes)].itertuples():
        before = max(val.get((r.player_id, r.season - i), 0.0) for i in (1, 2))
        if before < was_worth or (norm_name(r.name), r.season + 1) not in paid:
            continue
        t, comps, paths = model.project(r.player_id, r.season, horizon=1, known_through=r.season)
        rows.append((before, val.get((r.player_id, r.season + 1), 0.0), comps.weight.to_numpy() @ paths[:, 0]))
    before, after, forecast = np.mean(rows, axis=0)
    return {"players": len(rows), "before": before, "after": after, "forecast": forecast}


def team_moves(df, gap=6, min_minutes=800):
    """How worth changes when a player joins a much better or much worse team (points a game), against players who
    stayed put. A team's margin includes his own play, so this is a rough guide."""
    margin = df.groupby(["season", "team"]).pm.sum() / 5 / 82
    d = df[df["min"] >= min_minutes][["player_id", "season", "team", "value_pct_cap"]]
    d = d.assign(margin=margin.reindex(pd.MultiIndex.from_frame(d[["season", "team"]])).to_numpy())
    d = d.merge(d.assign(season=d.season - 1), on=["player_id", "season"], suffixes=("", "_next"))
    change, moved = d.margin_next - d.margin, d.team != d.team_next
    worth = d.value_pct_cap_next - d.value_pct_cap
    row = lambda keep: {"moves": int(keep.sum()), "change": worth[keep].mean()}
    return {"gap": gap, "worse": row(moved & (change <= -gap)), "better": row(moved & (change >= gap)), "stayed": row(~moved)}


def calibration(deals):
    """The chance given against the share that paid off, in five groups by chance."""
    bins = pd.cut(deals.p_worth_it, [0, .2, .4, .6, .8, 1.0], include_lowest=True)
    return deals.groupby(bins, observed=True).agg(n=("worth_it", "size"), predicted=("p_worth_it", "mean"),
                                                  actual=("worth_it", "mean"))


def summarize(years, deals):
    coverage = years.groupby("year").inside.agg(["mean", "size"])
    miss = lambda col: (years[col] - years.actual).abs()
    return {**skill(deals), "seasons": len(years), "inside": years.inside.mean(), "coverage": coverage,
            "below": (years.actual < years.p10).mean(), "above": (years.actual > years.p90).mean(),
            "share_worth_it": deals.worth_it.mean(), "calibration": calibration(deals),
            "miss_season_pct_cap": miss("p50").mean(), "miss_season_pct_cap_repeat": miss("persist").mean(),
            "miss_season_M": (miss("p50") * years.cap_M / 100).mean(),
            "miss_season_M_repeat": (miss("persist") * years.cap_M / 100).mean(),
            "error": years.error.mean(), "error_lookup": years.error_lookup.mean(), "inside_lookup": years.inside_lookup.mean(),
            "miss_deal_M": (deals.proj_surplus_p50 - deals.actual_surplus).abs().mean(),
            "miss_deal_M_lookup": (deals.lookup_surplus - deals.actual_surplus).abs().mean(),
            "miss_deal_M_pay": deals.actual_surplus.abs().mean(),
            "miss_deal_M_repeat": (deals.persist_surplus - deals.actual_surplus).abs().mean(),
            "corr_surplus": deals.proj_surplus_p50.corr(deals.actual_surplus)}
