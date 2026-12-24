"""Compare the current-contracts file with this season's stats and report what looks out of date.

    python pipeline/check_contracts.py
Prints a Markdown report. It never fails a build: a midweek trade should not block other changes.
"""
import csv, datetime, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "model"))
from riskcard.contracts import current  # noqa: E402
from riskcard.nba_names import norm_name  # noqa: E402

SRC = ROOT / "model" / "data" / "sources"
MAX_AGE_DAYS = 45

contracts = current(SRC / "contracts_2026-27.csv")
meta = json.loads((SRC / "contracts_2026-27.meta.json").read_text())
with open(SRC / "nbacom_player_pergame_2026-27.csv", newline="") as f:
    stats = {norm_name(r["PLAYER_NAME"]): r for r in csv.DictReader(f)}

age = (datetime.date.today() - datetime.date.fromisoformat(meta["as_of"])).days
moved = [(c["player"], c["team"], stats[k]["TEAM_ABBREVIATION"]) for k, c in contracts.items()
         if k in stats and stats[k]["TEAM_ABBREVIATION"] != c["team"]]
missing = [(r["PLAYER_NAME"], r["TEAM_ABBREVIATION"], r["GP"]) for k, r in stats.items()
           if k not in contracts and float(r["GP"]) >= 10 and float(r["MIN"]) >= 15]

print("### Contracts check")
print(f"- Contracts as of {meta['as_of']} ({age} days ago)" + (": **refresh them**" if age > MAX_AGE_DAYS else ""))
print(f"- On a different team in the stats file: {len(moved)}")
for p, a, b in moved:
    print(f"  - {p}: {a} in contracts, {b} in stats (the site shows {b})")
print(f"- Regular players with no contract on file (two-way, 10-day or new deals): {len(missing)}")
for p, t, gp in missing:
    print(f"  - {p}, {t}, {gp} games")
