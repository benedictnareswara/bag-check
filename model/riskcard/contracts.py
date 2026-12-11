"""Contract list from content/contracts.json (editable in the admin view).

Salaries come from data/salaries_by_season.csv (ESPN for past seasons, HoopsHype for current
contracts) unless a contract lists them explicitly in salaries_M.
Seasons are written like "2025-26"; internally a season is its end year (2026).
"""
import json
import re
import pandas as pd
from .nba_names import norm_name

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
