"""What similar players signed for.

The forecast says what a player should be worth. This says what teams have paid players like him. Teams pay for points
and minutes too, not only for what wins games, so the deals are matched on the price a player's numbers usually bring,
then on size and role. Deals still running count, since their price is known even if their result isn't.
"""
import numpy as np
import pandas as pd
from .backtest import all_contracts, run
from .card import CAP

SHOWN = 15          # deals looked at
TOP = 24            # % of the cap: close to a maximum salary
AGE_WINDOW = 3      # years older or younger. There are far fewer signings than seasons, so wider than the forecast's 2
PRICED = ["pts", "ast", "reb", "blk", "min", "worth", "age"]     # what the usual price is worked out from
ROLE = ["height", "ast", "reb", "blk"]
DOUBTFUL = (0.1, 0.4)     # the chance most free agents get at this price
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
    z = (deals - deals.mean()) / deals.std()
    fit = np.linalg.solve(z.T @ z + ridge * np.eye(z.shape[1]), z.T @ (pay - pay.mean()))
    return pay.mean() + (x - deals.mean()) / deals.std() @ fit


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
        role = ((then[ROLE] - him[ROLE]) / then[ROLE].std()).fillna(0)
        apart = PRICE_WEIGHT * (d.above / price.std()) ** 2 + (role ** 2).mean(axis=1)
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


def test_chances(model, who, df, contracts, deals, min_pay):
    """The chance the site gives at the similar deals' price, against what happened. Past deals are priced again as
    the site prices one, with 5% raises. What the team really paid isn't used, not even to pick the deals."""
    c = contracts[[(c.player_id, c.first_season - 1) in who.index for c in contracts.itertuples()]].copy()
    near = [similar(who, deals, c.player_id, c.first_season - 1, c.first_season - 1).pay for c in c.itertuples()]
    c["pay"] = [pay.median() if len(pay) == SHOWN else np.nan for pay in near]
    c = c[c.pay >= min_pay]
    c["salaries_M"] = [[c.pay * CAP[c.first_season] / 100 * (1 + 0.05 * i) for i in range(c.years)] for c in c.itertuples()]
    _, d = run(model, df, c)
    doubtful = d[d.p_worth_it.between(*DOUBTFUL)]
    brier, brier_lookup, brier_average = (((p - d.worth_it) ** 2).mean() for p in (d.p_worth_it, d.p_lookup, d.worth_it.mean()))
    return {"deals": len(d), "expected": d.p_worth_it.mean(), "paid_off": d.worth_it.mean(),
            "brier": brier, "brier_lookup": brier_lookup, "brier_average": brier_average,
            "doubtful": len(doubtful), "doubtful_expected": doubtful.p_worth_it.mean(),
            "doubtful_paid_off": doubtful.worth_it.mean()}
