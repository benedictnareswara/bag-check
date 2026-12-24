"""Write ../src/data/season_pace.json: what each player is worth this season at his current pace.

Uses the same value measure and market curve as the risk cards. Totals so far are scaled up to a full
82-game season, so games a player missed count against him, as they do in the forecasts. The same sum on
the previous stats file gives the change since the last update.
"""
import json

import pandas as pd

from riskcard import nba, value
from riskcard.card import CAP
from riskcard.nba_names import norm_name

SEASON, LABEL = 2027, "2026-27"
SOURCE = f"data/sources/nbacom_player_pergame_{LABEL}"
OUT = "../src/data/season_pace.json"
TOTALS = {"min": "MIN", "pts": "PTS", "fgm": "FGM", "fga": "FGA", "ftm": "FTM", "fta": "FTA", "oreb": "OREB",
          "dreb": "DREB", "ast": "AST", "stl": "STL", "blk": "BLK", "tov": "TOV", "pf": "PF", "pm": "PLUS_MINUS"}


def full_season(stats):
    """Per-game stats so far, as the season totals they are on pace for."""
    pace = stats.GP * 82 / stats.GP.max()
    df = pd.DataFrame({"player_id": stats.PLAYER_ID, "name": stats.PLAYER_NAME, "team": stats.TEAM_ABBREVIATION,
                       "season": SEASON, "age": stats.AGE, "gp": stats.GP})
    for ours, theirs in TOTALS.items():
        df[ours] = stats[theirs] * pace
    return df


def worth(stats, curve):
    df = value.add_value(full_season(stats))
    return df.assign(worth_M=curve(df.value_pct_cap) * CAP[SEASON] / 100).set_index("player_id")


def main():
    curve = value.MarketCurve(value.add_value(nba.load()), CAP)
    now = worth(pd.read_csv(f"{SOURCE}.csv"), curve)
    before = worth(pd.read_csv(f"{SOURCE}.prev.csv"), curve)
    pay = pd.read_csv("data/salaries_by_season.csv").query("season == @SEASON").set_index("k").salary / 1e6

    rows = []
    for r in now.itertuples():
        salary = pay.get(norm_name(r.name))
        if salary is None:
            continue
        rows.append({"pid": int(r.Index), "name": r.name, "team": r.team, "gp": int(r.gp),
                     "salary_M": round(float(salary), 1), "worth_M": round(float(r.worth_M), 1),
                     "was_M": round(float(before.worth_M[r.Index]), 1) if r.Index in before.index else None})
    dates = [json.load(open(f"{SOURCE}{part}.meta.json"))["fetched"] for part in ("", ".prev")]
    json.dump({"season": LABEL, "as_of": dates[0], "since": dates[1], "games": int(now.gp.max()), "players": rows},
              open(OUT, "w"), allow_nan=False, separators=(",", ":"))
    print(f"season pace: {len(rows)} players with a salary, {len(now) - len(rows)} without, as of {dates[0]}")


if __name__ == "__main__":
    main()
