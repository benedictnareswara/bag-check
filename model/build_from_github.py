"""Build data/player_seasons.csv from the public NocturneBear/NBA-Data-2010-2024 box scores
(NBA.com data, seasons 2010-11 .. 2023-24) plus data/player_bio.csv (birthdates/heights merged
from public nba_api `common_player_info` dumps on GitHub).

    git clone --depth 1 https://github.com/NocturneBear/NBA-Data-2010-2024 ../NBA-Data-2010-2024
    python build_from_github.py ../NBA-Data-2010-2024
"""
import sys, re
import numpy as np, pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "../NBA-Data-2010-2024"
cols = {"season_year": "season_str", "personId": "player_id", "personName": "name", "teamTricode": "team",
        "minutes": "min", "fieldGoalsMade": "fgm", "fieldGoalsAttempted": "fga", "threePointersMade": "fg3m",
        "plusMinusPoints": "pm",
        "freeThrowsMade": "ftm", "freeThrowsAttempted": "fta", "reboundsOffensive": "oreb",
        "reboundsDefensive": "dreb", "assists": "ast", "steals": "stl", "blocks": "blk",
        "turnovers": "tov", "foulsPersonal": "pf", "points": "pts", "gameId": "game"}
box = pd.concat([pd.read_csv(f"{src}/regular_season_box_scores_2010_2024_part_{i}.csv", usecols=list(cols))
                 for i in (1, 2, 3)]).rename(columns=cols)

def to_min(s):
    m = re.match(r"^(\d+):(\d+)", str(s))
    return int(m.group(1)) + int(m.group(2)) / 60 if m else 0.0
box["min"] = box["min"].map(to_min)
box = box[box["min"] > 0]
box["season"] = box.season_str.str[:4].astype(int) + 1     # 2023-24 -> 2024
stats = ["min", "fgm", "fga", "fg3m", "ftm", "fta", "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "pts", "pm"]
ps = (box.groupby(["player_id", "season"])
         .agg(name=("name", "last"), team=("team", "last"), gp=("game", "nunique"), **{c: (c, "sum") for c in stats})
         .reset_index())

bio = pd.read_csv("data/player_bio.csv", parse_dates=["bd"])
def height_in(h):
    m = re.match(r"^(\d+)\D+(\d+)", str(h))
    return int(m.group(1)) * 12 + int(m.group(2)) if m else np.nan
bio["height"] = bio.h.map(height_in)
ps = ps.merge(bio[["pid", "bd", "height"]].rename(columns={"pid": "player_id"}), on="player_id", how="left")
# NBA convention: age as of Feb 1 of the season
ps["age"] = ((pd.to_datetime(ps.season.astype(str) + "-02-01") - ps.bd).dt.days / 365.25).round(1)

# box-score style features (approximate the NBA.com advanced ones)
poss_used = ps.fga + 0.44 * ps.fta + ps.tov
ps["usg"] = poss_used / ps["min"].clip(lower=1) * 36           # possessions used per 36
ps["ts"] = ps.pts / (2 * (ps.fga + 0.44 * ps.fta)).replace(0, np.nan)
ps["ast_pct"] = ps.ast / ps["min"].clip(lower=1) * 36           # assists per 36
ps["reb_pct"] = (ps.oreb + ps.dreb) / ps["min"].clip(lower=1) * 36
print("missing age:", ps.age.isna().mean().round(3), "of player-seasons;",
      round(ps.loc[ps.age.isna(), "min"].sum() / ps["min"].sum(), 3), "of minutes (dropped)")
ps = ps.dropna(subset=["age"])
ps.drop(columns=["bd"]).to_csv("data/player_seasons_github.csv", index=False)
print(len(ps), "player-seasons", ps.season.min(), "-", ps.season.max())
