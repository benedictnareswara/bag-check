"""Fetch this season's per-game player stats from public copies of NBA.com's numbers on GitHub.

SportsDataverse publishes them daily under CC BY 4.0. Two other projects keep the same table and stand in when it's
missing. The copy covering the most games is used, after checking it against itself, the other copies and last week's
file. Nothing here contacts NBA.com.

    python pipeline/fetch_stats.py 2026-27

Writes model/data/sources/nbacom_player_pergame_<season>.csv and .meta.json. The file it replaces is kept as .prev, so
the site can show what changed. Stops with an error, changing nothing, if no copy is usable or the stats have gone stale.
"""
import csv
import datetime
import email.utils
import io
import json
import pathlib
import sys
import urllib.request

SPORTSDATAVERSE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_player_season_stats/player_season_stats_{end}.csv"
COPIES = [
    ("sportsdataverse/sportsdataverse-data", SPORTSDATAVERSE),
    ("meharpalbasi/NBA_Lineup202324_Analyzer", "https://raw.githubusercontent.com/meharpalbasi/NBA_Lineup202324_Analyzer/HEAD/data/player_stats_{season}.csv"),
    ("vuksannemanja-sketch/nba-quant-engine", "https://raw.githubusercontent.com/vuksannemanja-sketch/nba-quant-engine/HEAD/data/players_{season}_base.csv"),
]
COLUMNS = ["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "GP", "MIN", "FGM", "FGA", "FG3M", "FTM", "FTA",
           "OREB", "DREB", "AST", "STL", "BLK", "TOV", "PF", "PTS", "PLUS_MINUS"]
NUMBERS = [c for c in COLUMNS if c not in ("PLAYER_NAME", "TEAM_ABBREVIATION")]
SOURCES = pathlib.Path(__file__).resolve().parent.parent / "model" / "data" / "sources"
STALE_DAYS = 8       # in season, stats older than this mean every copy has stopped
WEEK_DAYS = 4        # the .prev file is only replaced by one at least this much newer, so a rerun keeps a week's gap


def read(text):
    """The per-game rows of a copy, as {player id: row}. SportsDataverse's file has other tables in it too."""
    rows = [{k.upper(): v for k, v in r.items()} for r in csv.DictReader(io.StringIO(text))]
    if rows and "MEASURE_TYPE" in rows[0]:
        rows = [r for r in rows if (r["SEASON_TYPE"], r["MEASURE_TYPE"], r["PER_MODE"]) == ("regular-season", "base", "pergame")]
    if not rows:
        raise ValueError("no rows")
    missing = [c for c in COLUMNS if c not in rows[0]]
    if missing:
        raise ValueError(f"missing columns {missing}")
    out = {}
    for r in rows:
        r = {c: r[c] for c in COLUMNS}
        for c in NUMBERS:
            r[c] = float(r[c])
        pid = int(r["PLAYER_ID"])
        if pid in out:
            raise ValueError(f"{r['PLAYER_NAME']} is listed twice")
        out[pid] = r
    return out


def games(rows):
    return sum(r["GP"] for r in rows.values())


def problem(rows, before=None):
    """Why these stats can't be right, or None. `before` is the file they would replace."""
    if len(rows) < 250:
        return f"only {len(rows)} players"
    if len({r["TEAM_ABBREVIATION"] for r in rows.values()}) != 30:
        return "not 30 teams"
    if max(r["MIN"] for r in rows.values()) > 48:
        return "minutes look like totals, not per game"
    if not 1 <= max(r["GP"] for r in rows.values()) <= 82:
        return "games played out of range"
    points, minutes = (sum(r[c] * r["GP"] for r in rows.values()) for c in ("PTS", "MIN"))
    team_points = points / (minutes / 240)
    if not 95 <= team_points <= 135:
        return f"teams average {team_points:.0f} points a game"
    if before:
        gone = [r["PLAYER_NAME"] for pid, r in before.items() if pid not in rows]
        fewer = [r["PLAYER_NAME"] for pid, r in before.items() if pid in rows and rows[pid]["GP"] < r["GP"]]
        if len(gone) + len(fewer) > 0.02 * len(before):
            return f"{len(gone)} players are gone and {len(fewer)} have fewer games than last time"
    return None


def disagreement(a, b):
    """Share of players, among those with the same games in both copies, whose points or minutes differ."""
    same = [(a[p], b[p]) for p in a.keys() & b.keys() if a[p]["GP"] == b[p]["GP"]]
    if len(same) < 50:
        return 0.0
    return sum(abs(x[c] - y[c]) > 0.15 for x, y in same for c in ("PTS", "MIN")) / (2 * len(same))


def in_season(day, season):
    """From a week after opening night to mid April."""
    start = int(season[:4])
    return datetime.date(start, 10, 28) <= day <= datetime.date(start + 1, 4, 14) or day >= datetime.date(start + 1, 10, 28)


def download(url):
    """Text and the day it was published. raw.githubusercontent.com gives no date, so those count as today."""
    request = urllib.request.Request(url, headers={"User-Agent": "BagCheckBot/1.0"})
    with urllib.request.urlopen(request, timeout=120) as r:
        stamp = r.headers.get("Last-Modified")
        day = email.utils.parsedate_to_datetime(stamp).date() if stamp else datetime.date.today()
        return r.read().decode("utf-8"), day


def main(season):
    data = SOURCES / f"nbacom_player_pergame_{season}.csv"
    meta = data.with_suffix(".meta.json")
    before = read(data.read_text()) if data.exists() else {}
    as_of = datetime.date.fromisoformat(json.loads(meta.read_text())["as_of"]) if before else None
    today = datetime.date.today()

    good = []
    for repo, pattern in COPIES:
        url = pattern.format(season=season, end=int(season[:4]) + 1)
        try:
            text, day = download(url)
            rows = read(text)
        except (OSError, ValueError) as e:
            print(f"- skipped {repo}: {e}")
            continue
        why = problem(rows, before)
        print(f"- {'skipped' if why else 'read'} {repo}: {why or f'{len(rows)} players, {games(rows):.0f} player-games, {day}'}")
        if not why:
            good.append((repo, url, rows, day))
    if not good:
        sys.exit("No usable copy of this season's stats. Keeping last week's.")

    repo, url, rows, day = max(good, key=lambda g: games(g[2]))      # the first listed wins a tie
    for other, _, theirs, _ in good:
        share = disagreement(rows, theirs)
        if share > 0.05:
            sys.exit(f"{repo} and {other} disagree on {share:.0%} of the numbers for the same games. Keeping last week's.")

    if games(rows) <= games(before):
        if in_season(today, season) and (today - as_of).days > STALE_DAYS:
            sys.exit(f"No new games since {as_of}: every copy has stopped updating, or a new season needs setting up.")
        print(f"No new games since {as_of}. Nothing to update.")
        return
    if before and (day - as_of).days >= WEEK_DAYS:
        data.replace(data.with_suffix(".prev.csv"))
        meta.replace(data.with_suffix(".prev.meta.json"))
    with data.open("w", newline="") as f:
        out = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        out.writeheader()
        for r in rows.values():
            out.writerow({c: f"{v:.10g}" if c in NUMBERS else v for c, v in r.items()})
    meta.write_text(json.dumps({"season": season, "source_repo": repo, "source_url": url, "players": len(rows),
                                "max_games": int(max(r["GP"] for r in rows.values())), "as_of": day.isoformat()}, indent=1) + "\n")
    print(f"Using {repo}: {len(rows)} players, stats as of {day}")


if __name__ == "__main__":
    main(sys.argv[1])
