"""Contracts: the tracked list from content/contracts.json (editable in the admin view) and every current
contract from data/sources/contracts_2026-27.csv.

Salaries come from data/salaries_by_season.csv (ESPN for past seasons, HoopsHype for 2025-26, the
current-contracts file from 2026-27) unless a contract lists them explicitly in salaries_M.
Seasons are written like "2025-26"; internally a season is its end year (2026).
"""
import json
import re
import pandas as pd
from .card import CAP, season_label
from .nba_names import norm_name

MIN_PAY = 5.0          # % of the cap a season. The backtest shows no skill on much smaller deals, so they get no card.
OPTIONS = {"none": None, "PO": "PO", "TO": "TO", "ETO": "ETO"}


def season_end_year(label):
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(label).strip())
    if not m:
        raise ValueError(f"season must look like 2025-26, got {label!r}")
    start = int(m.group(1))
    if (start + 1) % 100 != int(m.group(2)):
        raise ValueError(f"season years don't follow each other: {label!r}")
    return start + 1


def load(path="../content/contracts.json", salaries_path="data/salaries_by_season.csv"):
    rows = json.load(open(path))["contracts"]
    sal = pd.read_csv(salaries_path).set_index(["season", "k"]).salary
    out = []
    for r in rows:
        first = season_end_year(r["first_season"])
        years = int(r["years"])
        seasons = list(range(first, first + years))
        opts = r.get("options") or ["none"] * years
        if len(opts) != years:
            raise ValueError(f"{r['player']}: {years} years but {len(opts)} options")
        if r.get("salaries_M"):
            s = [float(x) for x in r["salaries_M"]]
            if len(s) != years:
                raise ValueError(f"{r['player']}: {years} years but {len(s)} salaries")
        else:
            k = norm_name(r["player"])
            s = [round(float(sal.get((y, k), float("nan"))) / 1e6, 2) for y in seasons]
        if any(pd.isna(s)):
            raise ValueError(f"missing salary for {r['player']}: {s}. Add salaries_M in the admin view.")
        base = r.get("base_season")
        ret = r.get("return_season")
        out.append(dict(player=r["player"], first_season=first, salaries=s, note=r.get("note", ""),
                        options=[OPTIONS[o] for o in opts],
                        base_season=season_end_year(base) if base else None,
                        return_season=season_end_year(ret) if ret else None))
    return out


CURRENT = "data/sources/contracts_2026-27.csv"
STATS_NOW = "data/sources/nbacom_player_pergame_2026-27.csv"    # this season so far, refreshed weekly
WAIVED = "data/sources/dead_money_2027-28.csv"      # what teams still owe players they waived or bought out

# What a 2027-28 payroll is held against, in $M. The tax line is the league's own projection:
# https://www.nbcsports.com/nba/news/nba-informs-teams-of-slight-increase-in-salary-cap-projection-for-2027-28-season-to-176-million
# The rest grow with the cap, so they're this season's (https://pr.nba.com/2026-27-salary-cap/) scaled up. The minimums
# are https://www.yardbarker.com/nba/articles/nba_minimum_salaries_for_202627/s1_14822_44016395
LINES = {"cap": CAP[2028], "tax": 213.0} | {name: round(this_season * CAP[2028] / CAP[2027], 2) for name, this_season in {
    "first_apron": 209.015, "second_apron": 221.686, "mid_level": 15.044,
    "minimum": 2.449, "rookie_minimum": 1.358}.items()}


def current(path=CURRENT):
    """Every contract in force in 2026-27, keyed by normalized name: team, and salary ($M) and option per season."""
    out = {}
    for r in pd.read_csv(path, keep_default_na=False).to_dict("records"):
        pay = {season_end_year(c): float(r[c]) for c in r if re.fullmatch(r"\d{4}-\d{2}", c) and r[c] != ""}
        opts = {season_end_year(x.split()[0]): x.split()[1] for x in r["options"].split(";") if x}
        out[norm_name(r["player"])] = dict(player=r["player"], team=r["team"], salary=pay, option=opts, note=r["note"])
    return out


def current_teams(stats_path=STATS_NOW, path=CURRENT):
    """Team by normalized name: this season's stats file first (refreshed weekly, so it follows trades),
    then the current-contracts file for players who haven't played yet."""
    teams = {k: c["team"] for k, c in current(path).items()}
    try:
        now = pd.read_csv(stats_path, usecols=["PLAYER_NAME", "TEAM_ABBREVIATION"])
    except FileNotFoundError:
        return teams
    teams.update(zip(now.PLAYER_NAME.map(norm_name), now.TEAM_ABBREVIATION))
    return teams


def payrolls(season=2028, teams=None):
    """Each team's payroll for `season` ($M): players under contract or option and their pay, the part of that still open
    to an option, and what's owed to players it waived."""
    teams = teams or current_teams()
    out = {}
    for k, c in current().items():
        team = out.setdefault(teams.get(k, c["team"]),
                              {"signed": 0, "pay_M": 0.0, "options": 0, "options_M": 0.0, "waived_M": 0.0})
        if season in c["salary"]:
            team["signed"] += 1
            team["pay_M"] += c["salary"][season]
            if season in c["option"]:
                team["options"] += 1
                team["options_M"] += c["salary"][season]
    waived = pd.read_csv(WAIVED)
    for team, owed in waived[season_label(season)].groupby(waived.team).sum().items():
        out[team]["waived_M"] = owed
    return {t: {k: round(v, 1) for k, v in out[t].items()} for t in sorted(out)}


def average_pay(salaries, first):
    """Average pay as % of the cap in each season."""
    return sum(100 * s / CAP[first + i] for i, s in enumerate(salaries)) / len(salaries)


def auto(df, first=2027, min_years=2, min_pay=MIN_PAY, exclude=(), path=CURRENT):
    """Every current contract with at least `min_years` seasons from `first` (2026-27) and average pay of at least
    `min_pay`% of the cap, for players who have a season on record. Options come from the current-contracts file."""
    known = df.sort_values("season").drop_duplicates("player_id", keep="last").copy()
    known = known[known.season >= first - 2]
    names = {norm_name(n): n for n in known.name}
    skip = {norm_name(x) for x in exclude}
    out = []
    for k, c in current(path).items():
        seasons = sorted(y for y in c["salary"] if y >= first)
        if k in skip or k not in names or len(seasons) < min_years:
            continue
        salaries = [c["salary"][y] for y in seasons]
        if average_pay(salaries, first) < min_pay:
            continue
        out.append(dict(player=names[k], first_season=first, salaries=salaries,
                        note="Rest of current contract",
                        options=[c["option"].get(y) for y in seasons], base_season=None, return_season=None, auto=True))
    return out
