"""Write ../src/data/players.json: one record per player from last season, this season or a current contract, with
bio basics and every completed season since 2010-11 (per-game rates). Rookies have an empty seasons list."""
import json
import re
import unicodedata
import pandas as pd
from riskcard.card import season_label

LATEST = 2026
df = pd.read_csv("data/player_seasons.csv")
bio = pd.read_csv("data/player_bio.csv").set_index("pid")
from riskcard.nba_names import norm_name
from riskcard.contracts import current_teams
tracked = {norm_name(c["player"]) for c in json.load(open("../content/contracts.json"))["contracts"]}
teams = current_teams()
# Everyone who played last season, plus players on a team or tracked contract who missed it (their last season).
latest_rows = df.sort_values("season").groupby("player_id").tail(1)
current = latest_rows[(latest_rows.season == LATEST) | latest_rows.k.isin(tracked | set(teams))]
current = current.sort_values("min", ascending=False)


def slug(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s))


def r1(x):
    return None if pd.isna(x) else round(float(x), 1)


# This season so far (public per-game dump, see pipeline/fetch_season_dump.py). Display only: the model
# waits for complete seasons.
NOW_SEASON = "2026-27"
now_path = f"data/sources/nbacom_player_pergame_{NOW_SEASON}.csv"
now_rows, now_meta, nd = {}, None, pd.DataFrame()
try:
    nd = pd.read_csv(now_path)
    now_meta = json.load(open(now_path.replace(".csv", ".meta.json")))
    for r in nd.itertuples():
        tsa = 2 * (r.FGA + 0.44 * r.FTA)
        now_rows[int(r.PLAYER_ID)] = {
            "season": NOW_SEASON, "team": r.TEAM_ABBREVIATION, "gp": int(r.GP), "mpg": r1(r.MIN),
            "ppg": r1(r.PTS), "rpg": r1(r.OREB + r.DREB), "apg": r1(r.AST), "spg": r1(r.STL), "bpg": r1(r.BLK),
            "fg_pct": r1(100 * r.FGM / r.FGA) if r.FGA else None,
            "ft_pct": r1(100 * r.FTM / r.FTA) if r.FTA else None,
            "tpm": r1(r.FG3M), "ts_pct": r1(100 * r.PTS / tsa) if tsa else None, "salary_M": None,
        }
except FileNotFoundError:
    pass

ages = {int(r.PLAYER_ID): int(r.AGE) for r in nd.itertuples()}
out = []
for p in current.itertuples():
    rows = df[df.player_id == p.player_id].sort_values("season")
    seasons = []
    for r in rows.itertuples():
        gp = int(r.gp) or 1
        seasons.append({
            "season": season_label(int(r.season)), "team": r.team, "gp": int(r.gp),
            "mpg": r1(r.min / gp), "ppg": r1(r.pts / gp), "rpg": r1((r.oreb + r.dreb) / gp),
            "apg": r1(r.ast / gp), "spg": r1(r.stl / gp), "bpg": r1(r.blk / gp),
            "fg_pct": r1(100 * r.fgm / r.fga) if r.fga else None,
            "ft_pct": r1(100 * r.ftm / r.fta) if r.fta else None,
            "tpm": r1(r.fg3m / gp), "ts_pct": r1(100 * r.ts) if r.ts == r.ts else None,
            "salary_M": r1(r.salary / 1e6) if r.salary == r.salary else None,
        })
    tot = rows[["gp", "min", "pts", "oreb", "dreb", "ast", "stl", "blk"]].sum()
    gp = int(tot.gp) or 1
    bd = bio.bd.get(p.player_id) if p.player_id in bio.index else None
    out.append({
        "pid": int(p.player_id), "name": p.name, "slug": slug(p.name),
        # team now; "active" is false for players with no team this season (team is then their last one)
        "team": teams.get(norm_name(p.name), p.team), "active": norm_name(p.name) in teams,
        # this season's age, or his age in his last season plus the seasons since
        "age": ages.get(int(p.player_id), int(p.age) + LATEST + 1 - int(p.season) if p.age == p.age else None),
        "height_in": int(p.height) if p.height == p.height else None,
        "birthdate": bd if isinstance(bd, str) else None,
        "first_season": seasons[0]["season"], "season_count": len(seasons),
        "career": {"gp": int(tot.gp), "ppg": r1(tot.pts / gp), "rpg": r1((tot.oreb + tot.dreb) / gp),
                   "apg": r1(tot.ast / gp), "spg": r1(tot.stl / gp), "bpg": r1(tot.blk / gp)},
        "seasons": seasons,
        "now": now_rows.get(int(p.player_id)),
    })
seen = {o["pid"] for o in out} | set(df.player_id)
for r in nd.itertuples():
    if r.PLAYER_ID in seen:
        continue
    b = bio.loc[r.PLAYER_ID] if r.PLAYER_ID in bio.index else None
    out.append({
        "pid": int(r.PLAYER_ID), "name": r.PLAYER_NAME, "slug": slug(r.PLAYER_NAME), "team": r.TEAM_ABBREVIATION,
        "active": True, "age": int(r.AGE), "height_in": None,
        "birthdate": b.bd if b is not None and isinstance(b.bd, str) else None,
        "first_season": NOW_SEASON, "season_count": 0,
        "career": dict.fromkeys(("ppg", "rpg", "apg", "spg", "bpg"), None) | {"gp": 0},
        "seasons": [], "now": now_rows[int(r.PLAYER_ID)],
    })
slugs = [o["slug"] for o in out]
assert len(slugs) == len(set(slugs)), "duplicate player slugs"
json.dump(out, open("../src/data/players.json", "w"), allow_nan=False, separators=(",", ":"))
json.dump(now_meta or {}, open("../src/data/season_now.json", "w"), indent=1)
cm = json.load(open("data/sources/contracts_2026-27.meta.json"))
json.dump({k: cm[k] for k in ("season", "as_of", "contracts", "checked_against_espn", "sources")},
          open("../src/data/contracts_meta.json", "w"), indent=1)
print(f"players: {len(out)}, with {NOW_SEASON} stats: {sum(1 for o in out if o['now'])}")
