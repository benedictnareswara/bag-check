"""Build data/player_seasons.csv: one row per NBA player-season, 2010-11 .. 2025-26, with salary.

Sources (all public; no Basketball-Reference data):
  * 2010-11..2023-24 box scores: NocturneBear/NBA-Data-2010-2024 (NBA.com data) -> data/player_seasons_github.csv
    (made by build_from_github.py)
  * 2024-25, 2025-26 per-game totals: NBA.com LeagueDashPlayerStats dumps found in public GitHub repos
    -> data/sources/nbacom_player_pergame_*.csv
  * Birthdates/heights: public nba_api common_player_info dumps -> data/player_bio.csv
  * Salaries 2010-11..2024-25: ESPN salary pages (as collected in Kalifino/Bachelor_Thesis_Replication)
    -> data/sources/espn_salaries_2000_2025.csv
  * Salaries 2025-26: HoopsHype -> data/sources/hoopshype_contracts_2025-26.csv (only its 2025-26 column:
    the file predates summer 2026, so its later columns miss new deals and count options as real pay)
  * Salaries 2026-27 onward: current contracts -> data/sources/contracts_2026-27.csv (see contracts_2026-27.meta.json)
"""
import re, unicodedata
import numpy as np, pandas as pd

def norm_name(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'`]", "", s); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b", "", s)
    return re.sub(r"[^a-z]+", " ", s).strip()

old = pd.read_csv("data/player_seasons_github.csv")
bio = pd.read_csv("data/player_bio.csv")
def height_in(h):
    m = re.match(r"^(\d+)\D+(\d+)", str(h)); return int(m.group(1)) * 12 + int(m.group(2)) if m else np.nan
heights = bio.assign(height=bio.h.map(height_in)).set_index("pid").height

new = []
for y in (2025, 2026):
    r = pd.read_csv(f"data/sources/nbacom_player_pergame_{y-1}-{str(y)[-2:]}.csv")
    gp = r.GP
    d = pd.DataFrame({"player_id": r.PLAYER_ID, "season": y, "name": r.PLAYER_NAME, "team": r.TEAM_ABBREVIATION,
                      "gp": gp, "age": r.AGE.astype(float)})
    for c in ["MIN", "FGM", "FGA", "FG3M", "FTM", "FTA", "OREB", "DREB", "AST", "STL", "BLK", "TOV", "PF", "PTS"]:
        d[c.lower()] = r[c] * gp          # per game -> season totals
    d["pm"] = r.PLUS_MINUS * gp
    d["height"] = d.player_id.map(heights)
    m = d["min"].clip(lower=1)
    d["usg"] = (d.fga + 0.44 * d.fta + d.tov) / m * 36
    d["ts"] = d.pts / (2 * (d.fga + 0.44 * d.fta)).replace(0, np.nan)
    d["ast_pct"] = d.ast / m * 36
    d["reb_pct"] = (d.oreb + d.dreb) / m * 36
    new.append(d)
ps = pd.concat([old] + new, ignore_index=True)
ps = ps[ps["min"] > 0]

# ---- salaries ----
espn = pd.read_csv("data/sources/espn_salaries_2000_2025.csv")
espn = pd.DataFrame({"season": espn.SeasonEndYear, "k": espn.player.map(norm_name), "salary": espn.salary})
hh = pd.read_csv("data/sources/hoopshype_contracts_2025-26.csv")
hh_long = hh.melt(id_vars=["team", "player"], var_name="season_str", value_name="salary").dropna()
hh_long["season"] = hh_long.season_str.str[:4].astype(int) + 1
hh_long["k"] = hh_long.player.map(norm_name)
cur = pd.read_csv("data/sources/contracts_2026-27.csv")
cur_long = cur.melt(id_vars=["team", "player", "options", "note"], var_name="season_str", value_name="salary").dropna(subset=["salary"])
cur_long["season"] = cur_long.season_str.str[:4].astype(int) + 1
cur_long["k"] = cur_long.player.map(norm_name)
cur_long["salary"] = (cur_long.salary * 1e6).round()
sal = pd.concat([espn, hh_long[hh_long.season == 2026][["season", "k", "salary"]], cur_long[["season", "k", "salary"]]])
sal = sal.groupby(["season", "k"]).salary.max().reset_index()   # traded/duplicate rows: keep one
sal.to_csv("data/salaries_by_season.csv", index=False)           # includes future seasons (current contracts)
ps["k"] = ps.name.map(norm_name)
ps = ps.merge(sal, on=["season", "k"], how="left")
ps.to_csv("data/player_seasons.csv", index=False)
print(ps.groupby("season").agg(n=("player_id", "size"), with_salary=("salary", lambda s: s.notna().mean().round(2))).T)
