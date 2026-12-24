"""Finish a season that is still being played, so a forecast made in December can use the games since October.

Each player's season is completed: what he has done so far, plus the games left at an expected workload and at
rates that mix this season with up to LAST_SEASON_MIN minutes of the one before. The finished row then goes through
the same value and forecast code as any other season. The workload formula and the size of the usual miss come from
past seasons stopped partway (build_midseason.py).
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .nba import add_bio

FIT = Path(__file__).resolve().parent.parent / "data" / "midseason.json"
COUNTS = ["fgm", "fga", "ftm", "fta", "oreb", "dreb", "ast", "stl", "blk", "tov", "pf", "pts", "pm"]
LAST_SEASON_MIN = 1000     # minutes of last season that count next to this season's
NEWCOMER_MIN = 150         # minutes of bench play mixed in for a player with no last season
ROTATION = 300             # players in regular rotations: 10 a team


def workload(so_far, before, share):
    """What the minutes still to come depend on, per team game: his minutes so far and last season, the share of
    games he has played, his minutes in those games, and each of these times the share of the season played."""
    x = np.c_[np.ones(len(share)), so_far, before]
    return np.c_[x, x * np.asarray(share)[:, None]]


def workload_inputs(played, last, games_so_far, last_games=82):
    """played: this season's `min` and `gp`; last: last season's `min`. Same index as games_so_far (team games)."""
    so_far = np.c_[played["min"] / games_so_far, (played.gp / games_so_far).clip(upper=1),
                   (played["min"] / played.gp.clip(lower=1))]
    return so_far, last["min"].to_numpy()[:, None] / last_games


def finish(so_far, last, games_so_far, games=82, last_games=82, coef=None):
    """Season totals at the end of the season.

    so_far, last: `min`, `gp` and COUNTS for the same players this season and last (zeros if he didn't play).
    games_so_far: games each player's team has played, out of `games`.
    """
    coef = np.array(json.loads(FIT.read_text())["workload"] if coef is None else coef)
    share = games_so_far / games
    per_game = np.clip(workload(*workload_inputs(so_far, last, games_so_far, last_games), share) @ coef, 0, 40)
    left = per_game * (games - games_so_far)
    deep_bench = so_far[so_far["min"].rank(ascending=False, method="first") > ROTATION]
    bench = deep_bench[COUNTS].sum() / max(deep_bench["min"].sum(), 1)
    new = last["min"] <= 0
    weight = last["min"].clip(upper=LAST_SEASON_MIN).mask(new, NEWCOMER_MIN)
    before = last[COUNTS].div(last["min"].clip(lower=1), axis=0)
    before[new] = bench.to_numpy()
    rates = (so_far[COUNTS] + before.mul(weight, axis=0)).div(so_far["min"] + weight, axis=0)
    out = so_far[COUNTS] + rates.mul(left, axis=0)
    out["min"] = (so_far["min"] + left).clip(lower=1)
    out["gp"] = so_far.gp + (left / (so_far["min"] / so_far.gp.clip(lower=1)).clip(lower=20)).round()
    return out


def add_rates(df):
    """The per-player rates the forecast needs, as in build_data.py."""
    shots, per_36 = df.fga + 0.44 * df.fta, 36 / df["min"].clip(lower=1)
    return df.assign(usg=(shots + df.tov) * per_36, ts=df.pts / (2 * shots).replace(0, np.nan),
                     ast_pct=df.ast * per_36, reb_pct=(df.oreb + df.dreb) * per_36)


def so_far(path):
    """Season totals to date from this season's per-game file."""
    r = pd.read_csv(path)
    return pd.DataFrame({"player_id": r.PLAYER_ID, "name": r.PLAYER_NAME, "team": r.TEAM_ABBREVIATION,
                         "age": r.AGE, "gp": r.GP, "min": r.MIN * r.GP,
                         **{c: r["PLUS_MINUS" if c == "pm" else c.upper()] * r.GP for c in COUNTS}})


def load(path, history, season):
    """This season as finished rows, for everyone who has played in it or in one of the last two seasons: a player who
    hasn't appeared yet is probably hurt, and that counts."""
    now = so_far(path).set_index("player_id")
    team_games = now.groupby("team").gp.max()
    recent = history[history.season >= season - 2].sort_values("season").drop_duplicates("player_id", keep="last")
    recent = recent.set_index("player_id")
    ids = now.index.union(recent.index)
    who = now[["name", "team", "age"]].reindex(ids)
    who["age"] = who.age.fillna(recent.age + season - recent.season)
    who["name"], who["team"] = who.name.fillna(recent.name), who.team.fillna(recent.team)
    totals = lambda d: d[["min", "gp"] + COUNTS].reindex(ids).fillna(0.0)
    played, last = totals(now), totals(history[history.season == season - 1].set_index("player_id"))
    games = who.team.map(team_games)
    done = add_rates(who.join(finish(played, last, games))).assign(
        season=season, minutes_so_far=played["min"], games_so_far=played.gp, team_games=games, share=games / 82)
    return add_bio(done.rename_axis("player_id").reset_index())


def season_paths(value, before, share, after, weights, miss=None, seed=2):
    """Possible results for the season being played (% of cap), with his finished value in the middle: one for each path
    in `after`, the season that follows. A better finish goes with a better season after, as often as it has before.
    `before` is last season's value: the further he is below it, the more room there is to come back."""
    f = miss or json.loads(FIT.read_text())["miss"]
    k = len(after)
    rank = np.argsort(np.argsort(after))
    order = np.argsort(f["link"] * (rank - rank.mean()) / rank.std()
                       + np.sqrt(1 - f["link"] ** 2) * np.random.default_rng(seed).standard_normal(k))
    w = weights[order]
    z = np.empty(k)
    z[order] = np.interp((np.cumsum(w) - w / 2) / w.sum(), f["quantiles"], f["z"])
    level = value + f["fall"] * max(before - value, 0) + 2
    size = f["scale"] * level ** f["power"] * (1 - share) ** f["fade"]
    return np.clip(value + size * z, 0, None)
