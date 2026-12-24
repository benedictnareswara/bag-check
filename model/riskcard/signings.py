"""What similar players signed for.

The forecast says what a player should be worth. This says what teams have paid players like him: the deals that the
most similar players, by the same measure of similarity as the forecast, began the next season. Deals still running
count, since their price is known even if their result isn't.
"""
import numpy as np
from .backtest import all_contracts
from .card import CAP

SHOWN = 15          # deals looked at
STAR = 15           # % of the cap: from here up, similar deals run low, because few players are that good
TOP = 24            # % of the cap: close to a maximum salary, where the lookup does as well
AGE_WINDOW = 3      # years older or younger. There are far fewer signings than seasons, so wider than the forecast's 2


def load(df, salaries, path, through):
    """Every multi-year deal that began by season `through`, with `pay`: its first salary in % of the cap."""
    last = int(salaries.season.max())
    d = all_contracts(df, salaries, path, first=int(df.season.min()) + 2, last=last)
    d = d[d.first_season <= through].copy()
    d["pay"] = [100 * c.salaries_M[0] / CAP[c.first_season] for c in d.itertuples()]
    played = set(zip(df.player_id, df.season))
    return d[[(c.player_id, c.first_season - 1) in played for c in d.itertuples()]].reset_index(drop=True)


def similar(model, deals, player_id, season, known_through, k=SHOWN, recent_worth_only=False):
    """The k deals begun by `known_through` + 1 whose players, the season before, were most like him in `season`.
    recent_worth_only is the simple lookup this is compared with."""
    Z, _ = model._view(known_through)
    f, i = model.feat, model.row(player_id, season)
    d = deals[(deals.first_season <= known_through + 1) & (deals.player_id != player_id)]
    rows = np.array([model.row(c.player_id, c.first_season - 1) for c in d.itertuples()])
    near = np.abs(f.age.to_numpy()[rows] - f.age[i]) <= AGE_WINDOW
    d, rows = d[near], rows[near]
    if recent_worth_only:
        apart = np.abs(f.val_w.to_numpy()[rows] - f.val_w[i])
    else:
        apart = np.sqrt(((Z[rows] - Z[i]) ** 2 * model.wts).sum(1))
    return d.iloc[np.argsort(apart, kind="stable")[:k]]


def test(model, deals, first=2017):
    """For each deal: the middle first salary of the similar deals begun before it, against what he got. % of the cap."""
    miss, lookup, inside, stars, top = [], [], [], [], []
    for c in deals[deals.first_season >= first].itertuples():
        ask = (model, deals, c.player_id, c.first_season - 1, c.first_season - 2)
        pay = similar(*ask).pay
        miss.append(abs(pay.median() - c.pay))
        lookup.append(abs(similar(*ask, recent_worth_only=True).pay.median() - c.pay))
        inside.append(pay.quantile(.25) <= c.pay <= pay.quantile(.75))
        top.append(c.pay >= TOP)
        if pay.median() >= STAR:
            stars.append(c.pay - pay.median())
    miss, lookup, top = np.array(miss), np.array(lookup), np.array(top)
    return {"deals": len(miss), "first": first, "miss": float(np.mean(miss)), "miss_lookup": float(np.mean(lookup)),
            "inside_middle_half": float(np.mean(inside)), "star_pay": STAR, "stars": len(stars),
            "stars_got_more": float(np.mean(stars)), "top_pay": TOP, "top": int(top.sum()),
            "top_miss": float(miss[top].mean()), "top_miss_lookup": float(lookup[top].mean())}
