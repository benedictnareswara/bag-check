"""Fetch this season's per-game player stats from public data dumps on GitHub.

Several public repositories save NBA.com's league player stats (per game) as CSV files. We try each
known copy, keep the ones that pass basic checks, and use the most up to date one (most games played).
Nothing here contacts NBA.com directly.

    python pipeline/fetch_season_dump.py 2026-27
Writes model/data/sources/nbacom_player_pergame_<season>.csv and ..._<season>.meta.json. The copy it
replaces is kept as ..._<season>.prev.csv, so the site can show what changed since the last update.
"""
import csv, io, json, sys, datetime, pathlib, urllib.request

SEASON = sys.argv[1] if len(sys.argv) > 1 else "2026-27"
CANDIDATES = [  # repo, path with {s} for the season label
    ("vuksannemanja-sketch/nba-quant-engine", "data/players_{s}_base.csv"),
    ("meharpalbasi/NBA_Lineup202324_Analyzer", "data/player_stats_{s}.csv"),
    ("sudhamanc/hooplytics", "data/raw/player_stats_{s}.csv"),
    ("JaszczurGra/WZUM_NBA_Prediciton", "data/raw/player_stats_{s}.csv"),
    ("shhhQuiettt/all_nba_prediction", "dataset/raw/{s}.csv"),
]
NEED = ["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION", "AGE", "GP", "MIN", "FGM", "FGA", "FG3M", "FTM", "FTA",
        "OREB", "DREB", "AST", "STL", "BLK", "TOV", "PF", "PTS"]
OUT = pathlib.Path(__file__).resolve().parent.parent / "model" / "data" / "sources"


def check(rows):
    """Return a reason the file is unusable, or None."""
    if not rows:
        return "empty"
    missing = [c for c in NEED if c not in rows[0]]
    if missing:
        return f"missing columns {missing}"
    if len(rows) < 250:
        return f"only {len(rows)} players"
    try:
        gp = [int(float(r["GP"])) for r in rows]
        mins = [float(r["MIN"]) for r in rows]
        ids = {int(r["PLAYER_ID"]) for r in rows}
    except ValueError as e:
        return f"bad number: {e}"
    if len(ids) != len(rows):
        return "duplicate players"
    if max(mins) > 48:
        return "minutes look like totals, not per game"
    if not 1 <= max(gp) <= 82:
        return f"games played out of range ({max(gp)})"
    return None


best = None
for repo, path in CANDIDATES:
    url = f"https://raw.githubusercontent.com/{repo}/HEAD/{path.format(s=SEASON)}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BagCheckBot/1.0 (https://github.com/benedictnareswara/bag-check)"})
        text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    except Exception as e:  # noqa: BLE001 - any network error just skips this copy
        print(f"skip {repo}: {e}")
        continue
    rows = list(csv.DictReader(io.StringIO(text)))
    why = check(rows)
    if why:
        print(f"skip {repo}: {why}")
        continue
    games = max(int(float(r["GP"])) for r in rows)
    print(f"ok   {repo}: {len(rows)} players, up to {games} games")
    if best is None or (games, len(rows)) > (best[2], len(best[1])):
        best = (repo, rows, games, url, text)

if best is None:
    sys.exit(f"No usable {SEASON} dump found. Keeping the previous file.")
repo, rows, games, url, text = best
OUT.mkdir(parents=True, exist_ok=True)
data, meta = OUT / f"nbacom_player_pergame_{SEASON}.csv", OUT / f"nbacom_player_pergame_{SEASON}.meta.json"
if data.exists() and data.read_text() != text:
    data.replace(OUT / f"nbacom_player_pergame_{SEASON}.prev.csv")
    meta.replace(OUT / f"nbacom_player_pergame_{SEASON}.prev.meta.json")
data.write_text(text)
meta.write_text(json.dumps({
    "season": SEASON, "source_repo": repo, "source_url": url, "players": len(rows), "max_games": games,
    "fetched": datetime.date.today().isoformat()}, indent=1) + "\n")
print(f"Using {repo}: {len(rows)} players, up to {games} games")
