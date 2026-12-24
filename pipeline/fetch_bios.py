"""Fill in birth dates and heights in model/data/player_bio.csv from NBA.com rosters.

SportsDataverse publishes the rosters as files on GitHub (CC BY 4.0), so nothing here contacts NBA.com.

    python pipeline/fetch_bios.py                  # this season, for the weekly job
    python pipeline/fetch_bios.py 2011 2027        # every season in a range, by end year
"""
import csv
import datetime
import io
import pathlib
import sys
import urllib.error
import urllib.request

SOURCE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_rosters/rosters_{}.csv"
BIO = pathlib.Path(__file__).resolve().parent.parent / "model" / "data" / "player_bio.csv"

today = datetime.date.today()
this_season = today.year + (today.month >= 10)
first, last = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (this_season, this_season)

with BIO.open() as f:
    bio = {r["pid"]: r for r in csv.DictReader(f)}
before = {pid: dict(r) for pid, r in bio.items()}
for season in range(first, last + 1):
    request = urllib.request.Request(SOURCE.format(season), headers={"User-Agent": "BagCheckBot/1.0"})
    try:
        rows = list(csv.DictReader(io.StringIO(urllib.request.urlopen(request, timeout=60).read().decode())))
    except urllib.error.URLError as e:
        sys.exit(f"no roster file for {season}: {e}")
    for r in rows:
        kept = bio.setdefault(r["player_id"], {"pid": r["player_id"], "bd": "", "h": ""})
        if r["birth_date"]:
            kept["bd"] = datetime.datetime.strptime(r["birth_date"].title(), "%b %d, %Y").date().isoformat()
        if r["height"]:
            kept["h"] = r["height"].replace("-", '"')

with BIO.open("w", newline="") as f:
    out = csv.DictWriter(f, ["pid", "bd", "h"], lineterminator="\n")
    out.writeheader()
    out.writerows(bio.values())
filled = sum(1 for pid, r in bio.items() if r["h"] and not before.get(pid, {}).get("h"))
moved = [pid for pid, r in before.items() if r["bd"] and bio[pid]["bd"] != r["bd"]]
print(f"player bios: {len(bio)} players, {len(bio) - len(before)} new, {filled} heights filled in, {len(moved)} birth dates changed")
