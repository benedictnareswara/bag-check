"""Save who is on which team, and fill in birth dates and heights, from NBA.com rosters.

SportsDataverse publishes the rosters daily as files on GitHub (CC BY 4.0), so nothing here contacts NBA.com.

    python pipeline/fetch_rosters.py                  # this season, for the weekly job
    python pipeline/fetch_rosters.py 2011 2027        # birth dates and heights from every season in a range, by end year

Writes model/data/player_bio.csv and, for the last season asked for, model/data/sources/rosters_<season>.csv. Stops
with an error, changing nothing, if the rosters look incomplete.
"""
import csv
import datetime
import io
import pathlib
import sys
import urllib.request

SOURCE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_rosters/rosters_{}.csv"
DATA = pathlib.Path(__file__).resolve().parent.parent / "model" / "data"
BIO = DATA / "player_bio.csv"
# NBA.com's team ids run from 1610612737 in this order.
TEAMS = dict(enumerate(("ATL BOS CLE NOP CHI DAL DEN GSW HOU LAC LAL MIA MIL MIN BKN "
                        "NYK ORL IND PHI PHX POR SAC SAS OKC TOR UTA MEM WAS DET CHA").split(), 1610612737))


def label(end_year):
    return f"{end_year - 1}-{end_year % 100:02d}"


def roster(rows):
    """One row per player: team, whether his deal is a two-way, and how the team got him."""
    return [{"player_id": r["player_id"], "player": r["player"], "team": TEAMS[int(r["team_id"])],
             "two_way": r["supplemental_status"], "how_acquired": r["how_acquired"]} for r in rows]


def problem(players):
    """Why these rosters can't be right, or None."""
    sizes = {t: sum(p["team"] == t for p in players) for t in TEAMS.values()}
    odd = {t: n for t, n in sizes.items() if not 12 <= n <= 21}
    if odd:
        return f"odd roster sizes: {odd}"
    if len({p["player_id"] for p in players}) != len(players):
        return "a player is on two teams"
    return None


def add_bios(bio, rows):
    for r in rows:
        kept = bio.setdefault(r["player_id"], {"pid": r["player_id"], "bd": "", "h": ""})
        if r["birth_date"]:
            kept["bd"] = datetime.datetime.strptime(r["birth_date"].title(), "%b %d, %Y").date().isoformat()
        if r["height"]:
            kept["h"] = r["height"].replace("-", '"')


def write(path, rows):
    with path.open("w", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main(first, last):
    with BIO.open() as f:
        bio = {r["pid"]: r for r in csv.DictReader(f)}
    known = len(bio)
    for season in range(first, last + 1):
        request = urllib.request.Request(SOURCE.format(season), headers={"User-Agent": "BagCheckBot/1.0"})
        with urllib.request.urlopen(request, timeout=60) as r:
            rows = list(csv.DictReader(io.StringIO(r.read().decode())))
        add_bios(bio, rows)
    players = roster(rows)
    why = problem(players)
    if why:
        sys.exit(f"Rosters not saved: {why}")
    write(DATA / "sources" / f"rosters_{label(last)}.csv", players)
    write(BIO, list(bio.values()))
    print(f"- rosters: {len(players)} players, {len(bio) - known} new to us")


if __name__ == "__main__":
    today = datetime.date.today()
    this_season = today.year + (today.month >= 10)
    main(*(map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (this_season, this_season)))
