"""Write ../src/data/offers.json: what the offer page needs to judge any contract starting next season.

For each player: his worth in each path for the next five seasons, and the deals similar players signed. The page
adds up the offer itself (src/lib/offer.ts). `checks` are offers worked out here by risk_card, so a test can hold the
page to the same answers.
"""
import json

import numpy as np
import pandas as pd

from riskcard import contracts as C, midseason, nba, signings, value
from riskcard.card import CAP, risk_card, season_label
from riskcard.comps import CompModel, weighted_quantiles
from riskcard.nba_names import norm_name

OUT = "../src/data/offers.json"
NOW, STARTED = 2026, 2027
YEARS = np.arange(STARTED + 1, STARTED + 6)
# The most a new deal can start at: a share of the cap set by seasons in the league, or 105% of his last salary if
# that's more, or what he's already signed for then. https://basketball.realgm.com/analysis/248491/CBA-Encyclopedia-Individual-Maximum-Salaries
# Award winners can qualify for the next share up. That isn't in the data, and the page says so.
MAX_SHARE = ((10, 35), (7, 30), (0, 25))
CHECKS = [("Tyler Herro", 30, 5, .05, None), ("Giannis Antetokounmpo", 58, 5, .08, "PO"), ("Austin Reaves", 45, 5, 0, "TO")]


def rounded(x):
    """The same dicts and lists, with every number that isn't whole cut to three decimals."""
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rounded(v) for v in x]
    return int(x) if isinstance(x, (int, np.integer)) else round(float(x), 3)


def main():
    history = nba.load()
    df = value.add_value(history)
    curve = value.MarketCurve(df, CAP)
    live = value.add_value(pd.concat([history, midseason.load(C.STATS_NOW, history, STARTED)], ignore_index=True))
    model = CompModel(live)
    now = live[(live.season == STARTED) & (live.games_so_far > 0)]
    names = live.drop_duplicates("player_id", keep="last").set_index("player_id").name
    contracts, teams = C.current(), C.current_teams()
    caps = np.array([CAP[y] for y in YEARS])
    debut = live.groupby("player_id").season.min()      # a season missed through injury still counts as service
    worth_then = df.set_index(["player_id", "season"]).value_pct_cap

    salaries = pd.read_csv("data/salaries_by_season.csv")
    deals = signings.load(live, salaries, "data/past_deals.csv", through=STARTED)
    who = signings.profiles(model)

    def back(deal):
        """Worth per dollar paid, over the seasons already played."""
        seasons = [y for y in range(deal.first_season, deal.first_season + deal.years) if y <= NOW]
        if not seasons:
            return None
        got = sum(float(curve(worth_then.get((deal.player_id, y), 0.0))) * CAP[y] / 100 for y in seasons)
        return round(got / sum(deal.salaries_M[: len(seasons)]), 2)

    players, used, too_few = [], {}, []
    # Still on the injury adjustment, which an offer can't show: see run_all.py.
    out = {norm_name(c["player"]) for c in C.load() if c["return_season"]}
    for r in now.itertuples():
        key = norm_name(r.name)
        if key in out and r.minutes_so_far < 300:
            continue
        _, comps, paths = model.project(r.player_id, STARTED, horizon=len(YEARS), known_through=NOW)
        w, share = comps.weight.to_numpy(), curve(paths)
        if weighted_quantiles(share[:, [0]], w, [.9])[0, 0] < C.MIN_PAY:
            continue                    # even his good case is under the smallest offer the forecast is any good for
        near = signings.similar(who, deals, r.player_id, STARTED, STARTED)
        if len(comps) < model.k or len(near) < signings.SHOWN:
            too_few.append(r.name)      # LeBron James at 43: almost nobody has played that long
            continue
        used.update({int(i): d for i, d in zip(near.index, near.itertuples())})
        pay, options = (contracts.get(key, {}).get(k, {}) for k in ("salary", "option"))
        service = STARTED - int(debut[r.player_id]) + 1
        share_max = next(share for seasons, share in MAX_SHARE if service >= seasons)
        players.append({
            "name": r.name, "team": teams.get(key, r.team), "age": int(r.age) + 1,
            "salary_M": pay.get(STARTED), "next_M": pay.get(STARTED + 1), "next_option": options.get(STARTED + 1) or "",
            "service": service, "max_share": share_max,
            "max_M": round(max(share_max * caps[0] / 100, 1.05 * pay.get(STARTED, 0), pay.get(STARTED + 1, 0)), 1),
            # He's better than the players he's matched with, so their deals price him too low, unless they got the most.
            "low": bool(near.above.median() >= signings.ABOVE and round(near.pay.median(), 1) < share_max),
            "weights": (1000 * w / w.max()).round().astype(int).tolist(),
            "worth": (10 * share.T).round().astype(int).tolist(),      # by season, then path: tenths of a % of the cap
            "similar": near.index.tolist()})

    checks = []
    for name, start, years, up, option in CHECKS:
        pay = [start * (1 + up * i) for i in range(years)]
        card = risk_card(model, curve, live, nba.find(live, name), pay, int(YEARS[0]), [None] * (years - 1) + [option],
                         now=NOW, base_season=STARTED, decided_through=STARTED)
        checks.append({"player": name, "start": start, "years": years, "raise": up, "option": option or "",
                       "chance": round(card["p_worth_it"], 3), "by_season": card["years"].p_worth_salary.tolist()})

    test = rounded(signings.test(who, deals))
    chances = rounded(signings.test_chances(model, who, live, deals, C.MIN_PAY))
    json.dump({
        "seasons": [season_label(int(y)) for y in YEARS], "caps_M": caps.round(1).tolist(),
        "min_M": round(C.MIN_PAY * caps[0] / 100, 1), "players": players,
        "deals": {i: {"name": names[d.player_id], "began": season_label(d.first_season),
                      "pay": round(d.pay, 1), "back": back(d), "over": d.first_season + d.years - 1 <= NOW}
                  for i, d in sorted(used.items())},
        "too_few": too_few, "test": test, "chances": chances, "checks": checks,
        "lines": C.LINES, "payrolls": C.payrolls(teams=teams)}, open(OUT, "w"), allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    print(f"offers: {len(players)} players, {len(used)} of {len(deals)} past deals shown;", test)


if __name__ == "__main__":
    main()
