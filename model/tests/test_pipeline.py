"""The weekly update's checks: each one must stop bad data, and none may stop the real files."""
import csv
import datetime
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
import check_contracts  # noqa: E402
import check_update  # noqa: E402
import fetch_rosters  # noqa: E402
import fetch_stats  # noqa: E402

SOURCES = Path("data/sources")


@pytest.fixture
def stats():
    return fetch_stats.read((SOURCES / "nbacom_player_pergame_2026-27.csv").read_text())


def test_real_stats_pass(stats):
    before = fetch_stats.read((SOURCES / "nbacom_player_pergame_2026-27.prev.csv").read_text())
    assert fetch_stats.problem(stats, before) is None
    assert fetch_stats.games(stats) > fetch_stats.games(before)


def test_bad_stats_are_refused(stats):
    before = {pid: dict(r) for pid, r in stats.items()}
    few = dict(list(stats.items())[:100])
    assert "only 100 players" in fetch_stats.problem(few)
    totals = {pid: r | {"MIN": r["MIN"] * r["GP"]} for pid, r in stats.items()}
    assert "totals" in fetch_stats.problem(totals)
    doubled = {pid: r | {"PTS": r["PTS"] * 2} for pid, r in stats.items()}
    assert "points a game" in fetch_stats.problem(doubled)
    older = {pid: r | {"GP": max(r["GP"] - 1, 1)} for pid, r in stats.items()}
    assert "fewer games" in fetch_stats.problem(older, before)


def test_copies_that_disagree_are_noticed(stats):
    assert fetch_stats.disagreement(stats, stats) == 0
    other = {pid: r | {"PTS": r["PTS"] + 1} for pid, r in stats.items()}
    assert fetch_stats.disagreement(stats, other) == 0.5


def run_fetch(monkeypatch, tmp_path, copy, day, today):
    """Run the fetch in tmp_path, with one copy on offer, published on `day`. None stands for a missing file."""
    def download(url):
        if copy is None:
            raise OSError("HTTP Error 404")
        return copy, day

    class Clock(datetime.date):
        @classmethod
        def today(cls):
            return cls(*today)

    monkeypatch.setattr(fetch_stats, "SOURCES", tmp_path)
    monkeypatch.setattr(fetch_stats, "download", download)
    monkeypatch.setattr(fetch_stats.datetime, "date", Clock)
    fetch_stats.main("2026-27")


@pytest.fixture
def saved(tmp_path):
    """tmp_path with the older of our two files as the current one. Its date is set here, because the weekly update
    moves the real one on and these tests run inside it."""
    source = SOURCES / "nbacom_player_pergame_2026-27.prev.csv"
    (tmp_path / "nbacom_player_pergame_2026-27.csv").write_bytes(source.read_bytes())
    (tmp_path / "nbacom_player_pergame_2026-27.meta.json").write_text('{"as_of": "2026-12-14"}')
    return tmp_path


def test_a_new_week_replaces_the_old_one(monkeypatch, saved, stats):
    old = (saved / "nbacom_player_pergame_2026-27.csv").read_text()
    new = (SOURCES / "nbacom_player_pergame_2026-27.csv").read_text()
    run_fetch(monkeypatch, saved, new, datetime.date(2026, 12, 24), (2026, 12, 24))
    assert fetch_stats.read((saved / "nbacom_player_pergame_2026-27.csv").read_text()) == stats
    assert (saved / "nbacom_player_pergame_2026-27.prev.csv").read_text() == old


def test_failures_leave_last_weeks_file_alone(monkeypatch, saved):
    path = saved / "nbacom_player_pergame_2026-27.csv"
    old = path.read_text()
    with pytest.raises(SystemExit, match="No usable copy"):
        run_fetch(monkeypatch, saved, None, None, (2026, 12, 21))
    run_fetch(monkeypatch, saved, old, datetime.date(2026, 12, 21), (2026, 12, 21))       # no new games yet
    with pytest.raises(SystemExit, match="stopped updating"):
        run_fetch(monkeypatch, saved, old, datetime.date(2026, 12, 28), (2026, 12, 28))
    run_fetch(monkeypatch, saved, old, datetime.date(2027, 6, 1), (2027, 6, 1))           # summer: nothing to play
    with pytest.raises(SystemExit, match="new season"):
        run_fetch(monkeypatch, saved, old, datetime.date(2027, 11, 1), (2027, 11, 1))
    assert path.read_text() == old and len(list(saved.iterdir())) == 2


def test_rosters_look_complete(stats):
    with open(SOURCES / "rosters_2026-27.csv", newline="") as f:
        players = list(csv.DictReader(f))
    assert fetch_rosters.problem(players) is None
    assert "odd roster sizes" in fetch_rosters.problem([p for p in players if p["team"] != "NYK"])
    # The team ids are read right if nearly everyone is where the stats have him. A few were traded since their last game.
    same = [p["team"] == stats[int(p["player_id"])]["TEAM_ABBREVIATION"] for p in players if int(p["player_id"]) in stats]
    assert sum(same) > 0.85 * len(same)


def test_contract_report_names_only_what_needs_doing():
    row = lambda player, two_way="0", team="NYK", how="Signed on 12/25/26": {
        "player": player, "team": team, "two_way": two_way, "how_acquired": how}
    contracts = {k: {"player": k, "team": "NYK"} for k in ("signed player", "waived player", "sent down", "cut and signed", "traded")}
    rosters = [row("Cut And Signed", team="POR"), row("Traded", team="POR", how="Traded from NYK on 12/16/26"), row("Signed Player"), row("Sent Down", "1"), row("New Player"), row("Two Way", "1"), row("Left Out")]
    signed, gone, moved, two_way = check_contracts.compare(contracts, rosters, ["Left Out"])
    assert [r["player"] for r in signed] == ["New Player"]
    assert [c["player"] for c in gone] == ["waived player"]
    assert [r["player"] for r in moved] == ["Cut And Signed"]
    assert [r["player"] for r in two_way] == ["Sent Down"]
    day = datetime.date(2026, 12, 24)
    assert check_contracts.report({}, [], [], day, day) == ""
    assert "90 days ago" in check_contracts.report({}, [], [], day, day + datetime.timedelta(90))


def test_forecasts_that_jump_are_not_published():
    cards = [{"player": str(i), "p_worth_it": 0.5} for i in range(100)]
    pace = {"players": [{"pid": i, "worth_M": 20.0} for i in range(100)]}
    assert check_update.problems(cards, cards, pace, pace) == []
    jumped = [c | {"p_worth_it": 0.7} for c in cards]
    assert "chances moved" in check_update.problems(jumped, cards, pace, pace)[0]
    assert "10 of 100 players are gone" in check_update.problems(cards[10:], cards, pace, pace)[0]
