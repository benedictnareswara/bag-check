"""Learn the impact-rating weights and test them against Game Score.

    git clone --depth 1 https://github.com/NocturneBear/NBA-Data-2010-2024 ../NBA-Data-2010-2024
    python build_impact.py ../NBA-Data-2010-2024

The question: knowing only last season's stats and tonight's minutes, how well can you predict tonight's margin?
For every game, each player's rates from the season before are multiplied by his minutes and summed by team; the
difference between the teams predicts the margin. A measure that misses defense does badly at this. Scores are
from leave-one-season-out tests, so no season is graded with weights it helped choose.
Writes data/impact_weights.json.
"""
import json, re, sys
import numpy as np, pandas as pd
from riskcard.value import STATS, add_shots, game_score, rate_table

src = sys.argv[1] if len(sys.argv) > 1 else "../NBA-Data-2010-2024"
RIDGE = 100
MAKES = ["fgm", "fga", "fg3m", "ftm", "fta"]       # for the test with separate weights for makes and misses
cols = {"season_year": "season", "gameId": "game", "teamTricode": "team", "matchup": "matchup", "personId": "player_id",
        "minutes": "min", "fieldGoalsMade": "fgm", "fieldGoalsAttempted": "fga", "threePointersMade": "fg3m",
        "freeThrowsMade": "ftm", "freeThrowsAttempted": "fta",
        "reboundsOffensive": "oreb", "reboundsDefensive": "dreb", "assists": "ast", "steals": "stl", "blocks": "blk",
        "turnovers": "tov", "foulsPersonal": "pf", "points": "pts", "plusMinusPoints": "pm"}
box = pd.concat([pd.read_csv(f"{src}/regular_season_box_scores_2010_2024_part_{i}.csv", usecols=list(cols))
                 for i in (1, 2, 3)]).rename(columns=cols)


def to_min(s):
    m = re.match(r"^(\d+):(\d+)", str(s))
    return int(m.group(1)) + int(m.group(2)) / 60 if m else 0.0


box["min"] = box["min"].map(to_min)
box = box[box["min"] > 0].drop_duplicates(["game", "player_id"])
box = add_shots(box)
box["season"] = box.season.str[:4].astype(int) + 1
box["home"] = box.matchup.str.contains("vs")
totals = box.groupby(["season", "player_id"])[["min"] + MAKES + STATS].sum().reset_index()
totals["gs"] = game_score(totals)

# rates from the season before; players without one count as bench players
prev = []
for s, g in totals.groupby("season"):
    r, base = rate_table(g, stats=STATS + MAKES)
    r["gs"] = 36 * g.gs / g["min"].clip(lower=1)
    base["gs"] = 36 * g.gs[g["min"] < 500].sum() / g["min"][g["min"] < 500].sum()
    r["player_id"], r["season"] = g.player_id, s + 1
    prev.append(pd.concat([r, pd.DataFrame([{**base, "player_id": -1, "season": s + 1}])]))
prev = pd.concat(prev)
F = STATS + MAKES + ["gs", "pm_stayed", "pm_moved"]
x = box[["game", "season", "player_id", "min", "home", "team"]]
x = x[x.season > box.season.min()].merge(prev, on=["season", "player_id"], how="left")
bench = prev[prev.player_id == -1].set_index("season")
new = x.gs.isna()
for c in STATS + MAKES + ["gs"]:
    x.loc[new, c] = x.loc[new, "season"].map(bench[c]).to_numpy()
    x[c] *= x["min"] / 48
# the same margin, split by whether he played most of last season for tonight's team
last = box.groupby(["season", "player_id", "team"])["min"].sum().reset_index().sort_values("min")
last = last.drop_duplicates(["season", "player_id"], keep="last").assign(season=lambda d: d.season + 1)
x = x.merge(last[["season", "player_id", "team"]], on=["season", "player_id"], how="left", suffixes=("", "_last"))
x["pm_stayed"] = x.pm.where(x.team == x.team_last, 0)
x["pm_moved"] = x.pm - x.pm_stayed
t = x.groupby(["game", "season", "home"])[F].sum().reset_index()
h, a = t[t.home].set_index("game"), t[~t.home].set_index("game")
D = (h[F] - a[F]).assign(season=h.season, margin=box[box.home].groupby("game").pm.sum() / 5).dropna()


def fit(X, y):
    sd = X.std(0)
    Z = np.c_[np.ones(len(X)), X / sd]
    b = np.linalg.solve(Z.T @ Z + RIDGE * np.diag([0] + [1] * X.shape[1]), Z.T @ y)
    return b[0], b[1:] / sd


def held_out(use):
    X, y, s = D[use].to_numpy(), D.margin.to_numpy(), D.season.to_numpy()
    p = np.zeros(len(y))
    for k in np.unique(s):
        b0, b = fit(X[s != k], y[s != k])
        p[s == k] = b0 + X[s == k] @ b
    r2 = lambda m: 1 - ((y[m] - p[m]) ** 2).sum() / ((y[m] - y.mean()) ** 2).sum()
    return {"r2": round(r2(s > 0), 4), "winner_picked": round(float(((p > 0) == (y > 0)).mean()), 4),
            "by_season": {int(k): round(r2(s == k), 3) for k in np.unique(s)}}


tests = {"game_score": held_out(["gs"]), "box_score_refit": held_out([c for c in STATS if c != "pm"]), "impact": held_out(STATS), 
         "makes_and_misses": held_out(MAKES + [c for c in STATS if c not in ("pts", "tsa")])}
better = int(sum(tests["impact"]["by_season"][k] > v for k, v in tests["game_score"]["by_season"].items()))
_, moved = fit(D[[c for c in STATS if c != "pm"] + ["pm_stayed", "pm_moved"]].to_numpy(), D.margin.to_numpy())
_, w = fit(D[STATS].to_numpy(), D.margin.to_numpy())
json.dump({"weights": {c: round(float(v), 4) for c, v in zip(STATS, w)}, "games": len(D),
           "seasons": f"{int(D.season.min())}-{int(D.season.max())}", "held_out": tests, "seasons_better": better,
           "margin_weight": {"stayed": round(float(moved[-2]), 3), "changed_teams": round(float(moved[-1]), 3)}},
          open("data/impact_weights.json", "w"), indent=1)
print(json.dumps(tests, indent=1)); print(dict(zip(STATS, w.round(3))))
