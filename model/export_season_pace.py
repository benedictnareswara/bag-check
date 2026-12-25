"""Write ../src/data/season_pace.json: what each player's season is on course to be worth.

This is the season the risk cards start from (riskcard/midseason.py), so both show the same worth. The same sum on
the previous stats file gives the change since the last update.
"""
import json

import pandas as pd

from riskcard import midseason, nba, value
from riskcard.contracts import current_teams
from riskcard.card import CAP
from riskcard.nba_names import norm_name

SEASON, LABEL = 2027, "2026-27"
SOURCE = f"data/sources/nbacom_player_pergame_{LABEL}"
OUT = "../src/data/season_pace.json"


def worth(path, history, curve):
    df = value.add_value(midseason.load(path, history, SEASON))
    df = df.assign(worth_M=curve(df.value_pct_cap) * CAP[SEASON] / 100)
    return df[df.games_so_far > 0].set_index("player_id")


def main():
    history = nba.load()
    curve = value.MarketCurve(value.add_value(history), CAP)
    now, before = (worth(f"{SOURCE}{part}.csv", history, curve) for part in ("", ".prev"))
    pay = pd.read_csv("data/salaries_by_season.csv").query("season == @SEASON").set_index("k").salary / 1e6

    teams = current_teams()
    rows = []
    for r in now.itertuples():
        salary = pay.get(norm_name(r.name))
        if salary is None:
            continue
        rows.append({"pid": int(r.Index), "name": r.name, "team": teams.get(norm_name(r.name), r.team), "gp": int(r.games_so_far),
                     "salary_M": round(float(salary), 1), "worth_M": round(float(r.worth_M), 1),
                     "was_M": round(float(before.worth_M[r.Index]), 1) if r.Index in before.index else None})
    dates = [json.load(open(f"{SOURCE}{part}.meta.json"))["as_of"] for part in ("", ".prev")]
    json.dump({"season": LABEL, "as_of": dates[0], "since": dates[1], "games": int(now.games_so_far.max()), "players": rows},
              open(OUT, "w"), allow_nan=False, separators=(",", ":"))
    print(f"season pace: {len(rows)} players with a salary, {len(now) - len(rows)} without, as of {dates[0]}")


if __name__ == "__main__":
    main()
