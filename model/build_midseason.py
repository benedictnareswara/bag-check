"""Fit and test how a season in progress is finished (riskcard/midseason.py). Writes data/midseason.json.

    git clone --depth 1 https://github.com/NocturneBear/NBA-Data-2010-2024 ../NBA-Data-2010-2024
    python build_midseason.py ../NBA-Data-2010-2024

Every season from 2011-12 to 2023-24 is stopped at several points and finished, then compared with what happened.
Then the forecasts themselves are tested a third of the way into a season, about where a December forecast stands:
once using that season's games so far, once ignoring them. The formula used on a season is always fitted on the
other seasons, and the forecasts only use seasons that were over.
"""
import itertools, json, sys
import numpy as np, pandas as pd
from riskcard import backtest as B, midseason as M, nba, value
from riskcard.card import CAP
from riskcard.comps import CompModel, range_error, weighted_quantiles
from riskcard.contracts import MIN_PAY

src = sys.argv[1] if len(sys.argv) > 1 else "../NBA-Data-2010-2024"
SHARES = (0.2, 0.34, 0.5, 0.65, 0.8)
DECEMBER = 0.34
SEASONS = range(2012, 2025)
cols = {"season_year": "season", "game_date": "date", "gameId": "game", "teamId": "team", "personId": "player_id",
        "minutes": "min", "fieldGoalsMade": "fgm", "fieldGoalsAttempted": "fga", "freeThrowsMade": "ftm",
        "freeThrowsAttempted": "fta", "reboundsOffensive": "oreb", "reboundsDefensive": "dreb", "assists": "ast",
        "steals": "stl", "blocks": "blk", "turnovers": "tov", "foulsPersonal": "pf", "points": "pts", "plusMinusPoints": "pm"}
box = pd.concat([pd.read_csv(f"{src}/regular_season_box_scores_2010_2024_part_{i}.csv", usecols=list(cols))
                 for i in (1, 2, 3)]).rename(columns=cols)
clock = box["min"].astype(str).str.extract(r"^(\d+):(\d+)").astype(float)
box["min"] = (clock[0] + clock[1] / 60).fillna(0)
box = box[box["min"] > 0].drop_duplicates(["game", "player_id"])
box["season"] = box.season.str[:4].astype(int) + 1
games = box.groupby(["season", "team", "game"]).date.first().reset_index().sort_values(["season", "team", "date"])
games["n"] = games.groupby(["season", "team"]).cumcount() + 1
box = box.merge(games[["season", "team", "game", "n"]], on=["season", "team", "game"])
LENGTH = games.groupby("season").n.max()

history = nba.load()
full = value.add_value(history)
true_value = full.set_index(["player_id", "season"]).value_pct_cap


def stopped(season, share):
    """(so far, last season) for everyone who played by then or last season, `share` of the way through."""
    now = box[(box.season == season) & (box.n <= round(share * LENGTH[season]))]
    now = now.groupby("player_id")[["min"] + M.COUNTS].sum().assign(gp=now.groupby("player_id").size())
    last = history[history.season == season - 1].set_index("player_id")
    ids = now.index.union(last.index)
    return tuple(d[["min", "gp"] + M.COUNTS].reindex(ids).fillna(0.0) for d in (now, last))


# ---- workload: minutes per team game over the rest of the season ----
rows = []
for s in SEASONS:
    final = box[box.season == s].groupby("player_id")["min"].sum()
    for share in SHARES:
        now, last = stopped(s, share)
        n = pd.Series(float(round(share * LENGTH[s])), now.index)
        X = M.workload(*M.workload_inputs(now, last, n, LENGTH[s - 1]), n / LENGTH[s])
        rest = (final.reindex(now.index).fillna(0) - now["min"]) / (LENGTH[s] - n)
        rows.append(pd.DataFrame(X).assign(rest=rest.to_numpy(), season=s))
work = pd.concat(rows)
X, y, by = work.drop(columns=["rest", "season"]).to_numpy(), work.rest.to_numpy(), work.season.to_numpy()
fit = lambda keep: np.linalg.solve(X[keep].T @ X[keep] + 1e-3 * np.eye(X.shape[1]), X[keep].T @ y[keep])


def finished(season, share):
    """The season table a forecast made then would have used: past seasons, plus this one finished."""
    now, last = stopped(season, share)
    n = pd.Series(float(round(share * LENGTH[season])), now.index)
    done = M.finish(now, last, n, LENGTH[season], LENGTH[season - 1], coef=fit(by != season))
    who = history.sort_values("season").drop_duplicates("player_id", keep="last").set_index("player_id").reindex(done.index)
    done = M.add_rates(done.join(who[["name", "team"]])).assign(season=season, salary=np.nan)
    done = nba.add_bio(done.rename_axis("player_id").reset_index()).dropna(subset=["age"])
    return value.add_value(pd.concat([history[history.season < season], done], ignore_index=True))


# ---- size of the miss ----
tables = {s: finished(s, DECEMBER) for s in SEASONS}
miss = []
for share in SHARES:
    for s in SEASONS:
        t = tables[s] if share == DECEMBER else finished(s, share)
        t = t[(t.season == s) & (t.value_pct_cap >= 1)]
        actual, before = (np.array([true_value.get((p, y), 0.0) for p in t.player_id]) for y in (s, s - 1))
        miss.append(pd.DataFrame({"value": t.value_pct_cap.to_numpy(), "before": before,
                                  "miss": actual - t.value_pct_cap.to_numpy(), "share": share}))
miss = pd.concat(miss)


def size(power, fade, fall):
    """Expected size of the miss, before scaling. It grows with his value and shrinks as the season goes on. A player
    far below last season, usually because he's hurt, can still come back, so part of the fall counts as value."""
    return (miss.value + fall * (miss.before - miss.value).clip(lower=0) + 2) ** power * (1 - miss.share) ** fade


def surprise(powers):
    z = miss.miss / size(*powers)
    return np.log(z.std()) + np.log(size(*powers)).mean()          # normal likelihood, scale solved for


grid = itertools.product(np.arange(0.3, 1.01, 0.05), np.arange(0.5, 1.21, 0.05), np.arange(0, 1.01, 0.1))
power, fade, fall = min(grid, key=surprise)
z = miss.miss / size(power, fade, fall)
scale = z.std()
quantiles = np.r_[0.005, np.linspace(0.05, 0.95, 19), 0.995]
print("miss by share:", {k: round(float(g.std()), 2) for k, g in (z / scale).groupby(miss.share)},
      "| by value:", {str(k): round(float(g.std()), 2) for k, g in (z / scale).groupby(pd.cut(miss.value, [0, 4, 10, 20, 90]))})

# ---- do the forecasts get better? Deals that began the season after, judged a third of the way into this one ----
contracts = B.all_contracts(full, pd.read_csv("data/salaries_by_season.csv"), "data/past_deals.csv")
pay = [np.mean([100 * p / CAP[c.first_season + i] for i, p in enumerate(c.salaries_M)]) for c in contracts.itertuples()]
contracts = contracts[np.array(pay) >= MIN_PAY]
stops = {s: stopped(s, DECEMBER) for s in SEASONS}
complete = CompModel(full)
partial = {s: CompModel(t) for s, t in tables.items()}
curves = {s: value.MarketCurve(full[full.season <= s], CAP) for s in range(2011, 2025)}


estimate = {(r.player_id, s): r.value_pct_cap for s, t in tables.items() for r in t[t.season == s].itertuples()}


def hurt(player, season):
    """A regular last season who has played 40% or less of this one."""
    now, last = stops[season]
    return last["min"].get(player, 0) >= 1000 and now.gp.get(player, 0) <= 0.4 * round(DECEMBER * LENGTH[season])


def forecast(kind, player, season, years):
    """Paths for the `years` seasons after `season`. kind: 'over' knows all of `season`, 'so far' a third, 'ignored' none."""
    model, base, known, skip = {"over": (complete, season, season, 0), "so far": (partial.get(season), season, season - 1, 0),
                                "ignored": (complete, season - 1, season - 1, 1)}[kind]
    t, comps, paths = model.project(player, base, horizon=years + skip, known_through=known)
    if len(comps) < 30 or np.isnan(paths).any():
        raise KeyError("not enough history")
    return curves[known], comps.weight.to_numpy(), paths[:, skip:]


deals, players, linked = [], [], []
for kind in ("over", "so far", "ignored"):
    for c in contracts.itertuples():
        s = c.first_season - 1
        if s not in partial:
            continue
        try:
            curve, w, paths = forecast(kind, c.player_id, s, c.years)
        except KeyError:
            continue
        ahead = np.arange(c.first_season, c.first_season + c.years)
        caps = np.array([CAP[x] for x in ahead])
        worth = (curve(paths) * caps / 100).sum(1)
        got = (curve(np.array([true_value.get((c.player_id, x), 0.0) for x in ahead])) * caps / 100).sum()
        deals.append((kind, c.player_id, s, w @ (worth >= sum(c.salaries_M)), got >= sum(c.salaries_M)))
    for r in full[full.season.isin(SEASONS) & (full["min"] >= 800)].itertuples():
        try:
            curve, w, paths = forecast(kind, r.player_id, r.season, 1)
        except KeyError:
            continue
        got, p = float(curve(true_value.get((r.player_id, r.season + 1), 0.0))), curve(paths[:, 0])
        lo, hi = weighted_quantiles(p[:, None], w, np.array([.1, .9]))[0]
        players.append((kind, r.player_id, r.season, range_error(p, w, got), lo <= got <= hi))
        if kind == "so far" and (r.player_id, r.season) in estimate:
            guess, after = estimate[r.player_id, r.season], true_value.get((r.player_id, r.season + 1), 0.0)
            linked.append(((r.value_pct_cap - guess) / (guess + 2) ** power, (after - w @ paths[:, 0]) / (w @ paths[:, 0] + 2) ** power))


def scores(rows, name, stat):
    d = pd.DataFrame(rows, columns=["kind", "player", "season", "a", "b"])
    everywhere = d.groupby(["player", "season"]).kind.transform("nunique") == 3
    d = d[everywhere]
    return {name: int(len(d) / 3), **{k.replace(" ", "_"): stat(g) for k, g in d.groupby("kind")}}


deal_scores = scores(deals, "deals", lambda g: round(float(((g.a - g.b) ** 2).mean()), 3))
won = pd.DataFrame(deals)[lambda d: d[0] == "over"][4].mean()
player_scores = scores(players, "player_seasons", lambda g: {"error": round(float(g.a.mean()), 2), "inside": round(float(g.b.mean()), 3)})
# ---- the site's cards: what is left of a deal, judged a third of the way into each season it runs ----
constants = {"scale": round(float(scale), 3), "power": round(float(power), 2), "fade": round(float(fade), 2),
             "fall": round(float(fall), 1),
             "quantiles": quantiles.round(3).tolist(), "z": ((z - z.median()) / scale).quantile(quantiles).round(3).tolist(),
             # how much a better finish than expected goes with a better season after
             "link": round(float(np.corrcoef(np.array(linked).T)[0, 1]), 2)}
running, inside, inside_lookup, inside_hurt = [], [], [], []
for c in contracts.itertuples():
    for s in range(c.first_season, c.first_season + c.years):
        if s not in partial:
            continue
        ahead = np.arange(s, c.first_season + c.years)
        n, model, curve = len(ahead), partial[s], curves[s - 1]
        try:
            t, comps, paths = model.project(c.player_id, s, horizon=max(n - 1, 1), known_through=s - 1)
        except KeyError:
            continue
        if len(comps) < 30 or np.isnan(paths).any():
            continue
        simple = B.lookup(model, c.player_id, s, max(n - 1, 1), s - 1)
        whole = lambda p, w: curve(np.c_[M.season_paths(estimate[c.player_id, s], true_value.get((c.player_id, s - 1), 0.0), DECEMBER, p[:, 0], w, constants), p][:, :n])
        caps, pay = np.array([CAP[x] for x in ahead]) / 100, sum(c.salaries_M[s - c.first_season:])
        w = comps.weight.to_numpy()
        even = np.ones(len(simple))
        worth, simple = whole(paths, w), whole(simple, even)
        got = curve(np.array([true_value.get((c.player_id, x), 0.0) for x in ahead]))
        running.append((c.player_id, c.first_season, c.verified and n > 1, n, w @ (worth @ caps >= pay), (simple @ caps >= pay).mean(), got @ caps >= pay))
        within = lambda p, w: [lo <= g <= hi for (lo, hi), g in zip(weighted_quantiles(p, w, np.array([.1, .9])), got)]
        hits = within(worth, w)
        inside += hits
        inside_lookup += within(simple, even)
        if hurt(c.player_id, s):
            inside_hurt += hits
running = pd.DataFrame(running, columns=["player", "first", "long", "left", "p", "p_lookup", "won"])


def judge(d):
    won, brier = d.won.astype(float), lambda p, w: round(float(((p - w) ** 2).mean()), 3)
    return {"checks": len(d), "brier": brier(d.p, won), "brier_lookup": brier(d.p_lookup, won), "brier_average": brier(won.mean(), won)}


low = running[running.long & running.p.between(0.05, 0.4)]            # the checked deals are mostly long and large
bins = running.groupby(pd.cut(running.p, [0, .05, .2, .4, .6, .8, .95, 1], include_lowest=True), observed=True)
out = {"share_tested": DECEMBER, "seasons": f"{min(SEASONS) - 1}-{str(min(SEASONS))[2:]} to {max(SEASONS) - 1}-{str(max(SEASONS))[2:]}",
       "workload": fit(by > 0).round(4).tolist(), "miss": constants,
       "brier": {**deal_scores, "average": round(float(won * (1 - won)), 3)}, "next_season": player_scores,
       "running": {**judge(running), "deals": len(running[["player", "first"]].drop_duplicates()),
                   "inside": round(float(np.mean(inside)), 3),
                   "inside_lookup": round(float(np.mean(inside_lookup)), 3),
                   "inside_hurt": {"seasons": len(inside_hurt), "inside": round(float(np.mean(inside_hurt)), 3)},
                   "two_or_more_left": judge(running[running.left > 1]),
                   "big_and_doubtful": {"checks": len(low), "predicted": round(float(low.p.mean()), 3), "actual": round(float(low.won.mean()), 3)},
                   "calibration": [{"checks": len(g), "predicted": round(float(g.p.mean()), 3), "actual": round(float(g.won.mean()), 3)}
                                   for _, g in bins]}}
json.dump(out, open("data/midseason.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "miss"}))
