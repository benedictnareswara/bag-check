"""Compare the contracts file with this week's rosters and list what needs looking up by hand.

    python pipeline/check_contracts.py report.md

Writes a Markdown report, or an empty file when nothing needs doing. Trades need nothing: teams come from the rosters.
Players looked up and left out on purpose are in model/data/sources/contracts_reviewed.csv, and aren't listed again.
"""
import csv
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "model"))
from riskcard.contracts import current  # noqa: E402
from riskcard.nba_names import norm_name  # noqa: E402

SOURCES = ROOT / "model" / "data" / "sources"
MAX_AGE_DAYS = 45


def compare(contracts, rosters, reviewed=()):
    """(signed, gone, moved, two_way): standard players with no contract on file, contracts whose player no team lists,
    players who signed with another team than the one on file, and players on a two-way with a standard contract on file."""
    skip = {norm_name(name) for name in reviewed}
    listed = {norm_name(r["player"]): r for r in rosters}
    signed = [r for k, r in listed.items() if k not in contracts and k not in skip and r["two_way"] == "0"]
    gone = [c for k, c in contracts.items() if k not in listed]
    moved = [r for k, r in listed.items() if k in contracts and r["team"] != contracts[k]["team"]
             and not r["how_acquired"].startswith("Traded")]
    two_way = [r for k, r in listed.items() if k in contracts and r["two_way"] == "1"]
    return signed, gone, moved, two_way


def report(contracts, rosters, reviewed, as_of, today):
    signed, gone, moved, two_way = compare(contracts, rosters, reviewed)
    age = (today - as_of).days
    parts = [
        ("No contract on file. Add his salary, or a line in contracts_reviewed.csv saying why not:",
         [f"{r['player']}, {r['team']} ({r['how_acquired']})" for r in signed]),
        ("On no roster. If he was waived, move what he's owed to the dead money file:",
         [f"{c['player']}, {c['team']}" for c in gone]),
        ("Signed with another team. The contract on file is his old one:",
         [f"{r['player']}, {r['team']} ({r['how_acquired']})" for r in moved]),
        ("On a two-way deal but has a standard contract on file:", [f"{r['player']}, {r['team']}" for r in two_way]),
    ]
    text = "".join(f"{title}\n\n" + "".join(f"- {x}\n" for x in rows) + "\n" for title, rows in parts if rows)
    if age > MAX_AGE_DAYS:
        text += f"The contracts file was last checked on {as_of}, {age} days ago. Check extensions and options too.\n"
    return text


if __name__ == "__main__":
    with open(SOURCES / "rosters_2026-27.csv", newline="") as f:
        rosters = list(csv.DictReader(f))
    with open(SOURCES / "contracts_reviewed.csv", newline="") as f:
        reviewed = [r["player"] for r in csv.DictReader(f)]
    as_of = datetime.date.fromisoformat(json.loads((SOURCES / "contracts_2026-27.meta.json").read_text())["as_of"])
    text = report(current(SOURCES / "contracts_2026-27.csv"), rosters, reviewed, as_of,
                  datetime.date.today())
    pathlib.Path(sys.argv[1]).write_text(text)
    print(text or "Contracts match the rosters.")
