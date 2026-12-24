"""Write ../src/data/sign_one.json: the deals and daily rounds for the Sign One game.

The deals are the signed contracts in data/past_deals.csv, each with the page its terms came from. A deal
is only listed if salary records show he was paid about that total over those seasons. Players known mainly
for defense are left out of the list, because the stats miss much of what they do.

Each round shows two deals that started in the same season for similar yearly pay. The better deal is the
one that returned more per dollar: what the player was worth over the deal, divided by its total.

The schedule is kept between runs. A round is only replaced if it stops qualifying, for example when a
model change makes the two deals too close to call. That way a data update doesn't change the game a fan
is halfway through.
"""
import itertools
import json
import os
import random
from collections import Counter

import pandas as pd

from riskcard import backtest, nba, value
from riskcard.card import season_label
from riskcard.comps import CompModel
from riskcard.contracts import season_end_year
from riskcard.nba_names import norm_name

OUT = "../src/data/sign_one.json"
START = "2026-12-24"          # the day game 1 is played
DAYS = 180
ROUNDS = 5
MAX_PAY_RATIO = 1.35          # "similar yearly pay": within 35%
MIN_GAP = 0.25                # returns at least 25 cents per dollar apart, so the answer isn't noise
REST_DAYS = 3                 # a player sits out this many days after appearing
MIN_TOTAL_M = 40              # smaller deals are mostly forgotten, and guessing isn't fun
MAX_PAY_ERROR = 0.05          # salary records must match the signed total this closely


def load_deals(path="data/past_deals.csv", salaries_path="data/salaries_by_season.csv"):
    """Past deals with the salary paid each season, in the shape backtest.run expects."""
    salaries = pd.read_csv(salaries_path).set_index(["season", "k"]).salary
    out = []
    for r in pd.read_csv(path).itertuples():
        first = season_end_year(r.first_season)
        paid = [salaries.get((s, norm_name(r.player)), 0) / 1e6 for s in range(first, first + r.years)]
        if abs(sum(paid) / r.total_M - 1) > MAX_PAY_ERROR:
            raise ValueError(f"{r.player} {r.first_season}: signed for {r.total_M}, salary records say {sum(paid):.1f}")
        out.append({"name": r.player, "team": r.team, "first_season": first, "years": r.years, "salaries_M": paid,
                    "signed_M": r.total_M, "source": r.source, "id": f"{norm_name(r.player).replace(' ', '-')}-{first}"})
    return pd.DataFrame(out)


def find_pairs(d):
    """Every pair of deals that makes a fair question, as {(id, id): gap in dollars returned per dollar}."""
    pairs = {}
    for _, g in d[d.signed_M >= MIN_TOTAL_M].groupby("first_season"):
        for a, b in itertools.combinations(g.sort_values("id").itertuples(), 2):
            pay_a, pay_b = a.signed_M / a.years, b.signed_M / b.years
            gap = abs(a.returned - b.returned)
            if max(pay_a, pay_b) / min(pay_a, pay_b) <= MAX_PAY_RATIO and abs(a.years - b.years) <= 1 and gap >= MIN_GAP:
                pairs[(a.id, b.id)] = gap
    return pairs


def player(deal_id):
    return deal_id.rsplit("-", 1)[0]


def schedule(pairs, money, previous=(), days=DAYS):
    """Five rounds a day, biggest names first. Prefers the pairs and players used least so far."""
    used, seen, last_seen = Counter(), Counter(), {}
    kept = [[tuple(p) for p in rounds if tuple(sorted(p)) in pairs] for rounds in previous]
    out = []
    for day in range(days):
        rng = random.Random(day)
        today = list(kept[day]) if day < len(kept) else []
        players = {player(i) for p in today for i in p}
        pool = sorted(pairs)
        rng.shuffle(pool)
        pool.sort(key=lambda p: (used[p], sum(seen[player(i)] for i in p)))
        for rest in range(REST_DAYS, -1, -1):          # relax the rest rule only if a day can't be filled
            soon = {player(i) for rounds in kept[day + 1:day + 1 + rest] for p in rounds for i in p}
            for p in pool:
                if len(today) == ROUNDS:
                    break
                who = {player(i) for i in p}
                if who & (players | soon) or any(day - last_seen.get(w, -99) <= rest for w in who):
                    continue
                today.append(p if rng.random() < 0.5 else p[::-1])
                players |= who
        if len(today) < ROUNDS:
            raise ValueError(f"day {day + 1}: only {len(today)} rounds can be made")
        today.sort(key=lambda p: -sum(money[i] for i in p))
        used.update(tuple(sorted(p)) for p in today)
        seen.update(players)
        last_seen.update(dict.fromkeys(players, day))
        out.append(today)
    return out


def main():
    df = value.add_value(nba.load())
    deals = load_deals()
    deals["player_id"] = [nba.find(df, n) for n in deals.name]
    _, forecast = backtest.run(CompModel(df), df, deals)
    d = deals.merge(forecast[["name", "first_season", "actual_surplus", "proj_surplus_p50"]], on=["name", "first_season"])
    paid = d.salaries_M.map(sum)
    d["returned"] = (paid + d.actual_surplus) / d.signed_M
    d["model_returned"] = (paid + d.proj_surplus_p50) / d.signed_M

    pairs = find_pairs(d)
    previous = json.load(open(OUT))["days"] if os.path.exists(OUT) else []
    days = schedule(pairs, d.set_index("id").signed_M, previous)

    box = df.set_index(["player_id", "season"])
    shown = {i for day in days for p in day for i in p}
    rows = {}
    for r in d[d.id.isin(shown)].sort_values("id").itertuples():
        before = box.loc[(r.player_id, r.first_season - 1)]
        rows[r.id] = {
            "name": r.name, "team": r.team,
            "from": season_label(r.first_season), "to": season_label(r.first_season + r.years - 1), "years": int(r.years),
            "before": season_label(r.first_season - 1), "age": int(before.age),
            "ppg": round(float(before.pts / before.gp), 1),
            "rpg": round(float((before.oreb + before.dreb) / before.gp), 1),
            "apg": round(float(before.ast / before.gp), 1),
            "paid": float(r.signed_M), "worth": round(float(r.returned * r.signed_M), 1),
            "model": round(float(r.model_returned), 3), "source": r.source,
        }
    json.dump({"start": START, "deals": rows, "days": days}, open(OUT, "w"), allow_nan=False, separators=(",", ":"))

    right = [(rows[a]["worth"] / rows[a]["paid"] > rows[b]["worth"] / rows[b]["paid"])
             == (rows[a]["model"] > rows[b]["model"]) for day in days for a, b in day]
    print(f"sign one: {len(days)} days, {len(rows)} of {len(deals)} deals, {len(pairs)} possible rounds; "
          f"the model gets {sum(right) / len(right):.0%} right")


if __name__ == "__main__":
    main()
