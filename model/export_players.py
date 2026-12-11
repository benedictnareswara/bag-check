"""Write ../src/data/players.json: one record per player who appeared in the latest season,
with bio basics and every season since 2010-11 (box-score totals and per-game rates)."""
import json
import re
import unicodedata
import pandas as pd
from riskcard.card import season_label

LATEST = 2026
df = pd.read_csv("data/player_seasons.csv")
bio = pd.read_csv("data/player_bio.csv").set_index("pid")
from riskcard.nba_names import norm_name
tracked = {norm_name(c["player"]) for c in json.load(open("../content/contracts.json"))["contracts"]}
# Everyone who played this season, plus tracked-contract players who are out injured (their last season).
latest_rows = df.sort_values("season").groupby("player_id").tail(1)
current = latest_rows[(latest_rows.season == LATEST) | latest_rows.k.isin(tracked)]
current = current.sort_values("min", ascending=False)


def slug(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s))


def r1(x):
    return None if pd.isna(x) else round(float(x), 1)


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
        "pid": int(p.player_id), "name": p.name, "slug": slug(p.name), "team": p.team,
        "age": int(p.age) if p.age == p.age else None,
        "height_in": int(p.height) if p.height == p.height else None,
        "birthdate": bd if isinstance(bd, str) else None,
        "first_season": seasons[0]["season"], "season_count": len(seasons),
        "career": {"gp": int(tot.gp), "ppg": r1(tot.pts / gp), "rpg": r1((tot.oreb + tot.dreb) / gp),
                   "apg": r1(tot.ast / gp), "spg": r1(tot.stl / gp), "bpg": r1(tot.blk / gp)},
        "seasons": seasons,
    })
slugs = [o["slug"] for o in out]
assert len(slugs) == len(set(slugs)), "duplicate player slugs"
json.dump(out, open("../src/data/players.json", "w"), allow_nan=False, separators=(",", ":"))
print(len(out), "players")
