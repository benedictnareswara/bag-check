"""What similar players signed for.

The forecast says what a player should be worth. This says what teams have paid players like him. Teams pay for points
and minutes too, not only for what wins games, so the deals are matched on the price a player's numbers usually bring,
then on size and role. Deals still running count, since their price is known even if their result isn't.
"""
import numpy as np
import pandas as pd
from .backtest import LAST_PAID, all_contracts, calibration, run
from .card import CAP

SHOWN = 15          # deals looked at
TOP = 24            # % of the cap: close to a maximum salary
AGE_WINDOW = 3      # years older or younger. There are far fewer signings than seasons, so wider than the forecast's 2
PRICED = ["pts", "ast", "reb", "blk", "min", "worth", "age"]     # what the usual price is worked out from
ROLE = ["height", "ast", "reb", "blk"]
RECENT = 2020        # the forecast's lead over the lookup is all from offers starting before this season
LONG_SHOT = 0.1      # a chance under this is shown in red, so it's checked on its own
PRICE_WEIGHT = 5     # how much a gap in price counts against the same gap in size and role
ABOVE = 3            # % of the cap: when his usual price beats his matches' by this much, they were lesser players


def load(df, salaries, path, through):
    """Every multi-year deal that began by season `through`, with `pay`: its first salary in % of the cap."""
    last = int(salaries.season.max())
    d = all_contracts(df, salaries, path, first=int(df.season.min()) + 2, last=last)
    d = d[d.first_season <= through].copy()
    d["pay"] = [100 * c.salaries_M[0] / CAP[c.first_season] for c in d.itertuples()]
    played = set(zip(df.player_id, df.season))
    return d[[(c.player_id, c.first_season - 1) in played for c in d.itertuples()]].reset_index(drop=True)


def profiles(model):
    """Each player-season as teams see it that summer: per-game numbers over three seasons, the latest counting most,
    with recent worth, age and height."""
    df = model.df.assign(reb=model.df.oreb + model.df.dreb)
    counts = ["gp", "min", "pts", "ast", "reb", "blk"]
    recent = [df[["player_id"]].join(df[counts] * w).assign(season=df.season + k) for k, w in enumerate((5, 3, 2))]
    total = pd.concat(recent).groupby(["player_id", "season"]).sum()
    who = model.feat.set_index(["player_id", "season"])[["age", "height", "val_w"]].rename(columns={"val_w": "worth"})
    return total[counts[1:]].div(total.gp.clip(lower=1), axis=0).join(who, how="inner")


def usual_price(deals, x, pay, ridge=3.0):
    """The first salary numbers like these usually bring: a straight-line fit on the deals given."""
    deals, x, pay = (np.asarray(a, dtype=float) for a in (deals, x, pay))
    middle, spread = deals.mean(axis=0), deals.std(axis=0, ddof=1)
    z = (deals - middle) / spread
    fit = np.linalg.solve(z.T @ z + ridge * np.eye(z.shape[1]), z.T @ (pay - pay.mean()))
    return pay.mean() + (x - middle) / spread @ fit


def similar(who, deals, player_id, season, begun_by, k=SHOWN, points_only=False):
    """The k deals begun by `begun_by` whose players, the season before, were most like him in `season`. `above` is
    his usual price less the player's. points_only is the simple lookup this is compared with: points per game, at
    about his age."""
    d = deals[(deals.first_season <= begun_by) & (deals.player_id != player_id)]
    then = who.loc[list(zip(d.player_id, d.first_season - 1))].set_index(d.index)
    him = who.loc[(player_id, season)]
    if points_only:
        apart = (then.pts - him.pts).abs()
    else:
        price = usual_price(then[PRICED], then[PRICED], d.pay)
        d = d.assign(above=usual_price(then[PRICED], him[PRICED], d.pay) - price)
        role = then[ROLE].to_numpy()
        role = np.nan_to_num((role - him[ROLE].to_numpy(dtype=float)) / np.nanstd(role, axis=0, ddof=1))
        apart = PRICE_WEIGHT * (d.above / price.std(ddof=1)) ** 2 + (role ** 2).mean(axis=1)
    return d.loc[apart[(then.age - him.age).abs() <= AGE_WINDOW].sort_values(kind="stable").index[:k]]


def test(who, deals, first=2017):
    """For each deal: the middle first salary of the similar deals begun before it, against what he got. % of the cap."""
    d = deals[deals.first_season >= first]
    ask = [(who, deals, c.player_id, c.first_season - 1, c.first_season - 1) for c in d.itertuples()]
    near = [similar(*a) for a in ask]
    low, middle, high = np.array([n.pay.quantile([.25, .5, .75]) for n in near]).T
    above = np.array([n.above.median() for n in near]) >= ABOVE
    miss, top = (middle - d.pay).abs(), d.pay >= TOP
    lookup = (np.array([similar(*a, points_only=True).pay.median() for a in ask]) - d.pay).abs()
    return {"deals": len(d), "first": first, "miss": miss.mean(), "miss_lookup": lookup.mean(),
            "inside_middle_half": d.pay.between(low, high).mean(),
            "top_pay": TOP, "top": int(top.sum()), "top_miss": miss[top].mean(), "top_miss_lookup": lookup[top].mean(),
            "above": int(above.sum()), "above_low": int((middle < d.pay)[above].sum())}


def test_chances(model, who, df, deals, min_pay, first=2016, min_minutes=500):
    """The chance the site gives at the similar deals' price, against what happened. Every summer, everyone who played
    enough is priced as the site prices him now: 5% raises, for four years, or two from age 35. It doesn't matter what
    he signed next, or whether he signed at all, since nobody knows that beforehand. Only offers that would be over by
    now count, so the last four-year ones are from summer 2022."""
    c = df.loc[(df["min"] >= min_minutes) & (df.season >= first - 1), ["player_id", "name", "season"]]
    c = c.assign(first_season=c.season + 1, years=[2 if who.age[key] >= 34 else 4 for key in zip(c.player_id, c.season)])
    c = c[c.first_season + c.years - 1 <= LAST_PAID]
    near = [similar(who, deals, c.player_id, c.season, c.season).pay for c in c.itertuples()]
    c["pay"] = [pay.median() if len(pay) == SHOWN else np.nan for pay in near]
    c = c[c.pay >= min_pay]
    c["salaries_M"] = [[c.pay * CAP[c.first_season] / 100 * (1 + 0.05 * i) for i in range(c.years)] for c in c.itertuples()]
    _, d = run(model, df, c)
    long_shots, recent = d[d.p_worth_it < LONG_SHOT], d.first_season >= RECENT
    miss = pd.DataFrame({"brier": d.p_worth_it, "brier_lookup": d.p_lookup, "brier_average": d.worth_it.mean()})
    miss = miss.sub(d.worth_it, axis=0) ** 2
    return {"offers": len(d), "players": d.name.nunique(), "first": first, "expected": d.p_worth_it.mean(), "paid_off": d.worth_it.mean(),
            **miss.mean(), "recent": RECENT, **miss.loc[recent, ["brier", "brier_lookup"]].mean().add_suffix("_recent"),
            "by_chance": calibration(d).to_dict("records"),
            "long_shots": len(long_shots), "long_shots_expected": long_shots.p_worth_it.mean(),
            "long_shots_paid_off": long_shots.worth_it.mean()}
