"""Stop the weekly update if the new forecasts moved more than a week of games can explain.

    python pipeline/check_update.py          # compares src/data with the last commit

Between December 21 and 24, 2026, chances moved 3 points on average and worth moved $0.9M.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAX_CHANCE = 0.08        # average move in the chance a contract is worth it
MAX_WORTH = 4.0          # average move in this season's worth, $M
MAX_LOST = 0.05          # share of cards or players that may disappear


def problems(cards, cards_before, pace, pace_before):
    chance, chance_before = ({c["player"]: c["p_worth_it"] for c in x} for x in (cards, cards_before))
    worth, worth_before = ({p["pid"]: p["worth_M"] for p in x["players"]} for x in (pace, pace_before))
    out = []
    for name, now, before, limit in (("chances", chance, chance_before, MAX_CHANCE),
                                     ("worth", worth, worth_before, MAX_WORTH)):
        both = now.keys() & before.keys()
        if len(both) < (1 - MAX_LOST) * len(before):
            out.append(f"{name}: {len(before) - len(both)} of {len(before)} players are gone")
            continue
        move = sum(abs(now[k] - before[k]) for k in both) / len(both)
        print(f"- {name}: {len(both)} players, average move {move:.3f} (limit {limit})")
        if move > limit:
            out.append(f"{name} moved {move:.3f} on average, over the limit of {limit}")
    return out


def committed(name):
    return json.loads(subprocess.check_output(["git", "show", f"HEAD:src/data/{name}.json"], cwd=ROOT))


if __name__ == "__main__":
    files = [json.loads((ROOT / f"src/data/{n}.json").read_text()) for n in ("cards", "season_pace")]
    found = problems(files[0], committed("cards"), files[1], committed("season_pace"))
    if found:
        sys.exit("Not publishing: " + "; ".join(found))
