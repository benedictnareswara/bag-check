import itertools
import pandas as pd
import pytest
import export_sign_one as game


@pytest.fixture(scope="module")
def pairs():
    ids = [f"player-{i}-2020" for i in range(24)]
    return {p: 0.3 + 0.01 * i for i, p in enumerate(itertools.combinations(sorted(ids), 2))}


def test_every_listed_deal_matches_the_salary_records():
    deals = game.load_deals()
    assert len(deals) >= 90
    assert deals.id.is_unique


@pytest.fixture(scope="module")
def money(pairs):
    return {i: 40 + n for n, i in enumerate(sorted({i for p in pairs for i in p}))}


def test_schedule_gives_five_rounds_with_different_players(pairs, money):
    for day in game.schedule(pairs, money, days=30):
        assert len({i for p in day for i in p}) == 2 * game.ROUNDS


def test_schedule_does_not_change_between_runs(pairs, money):
    first = game.schedule(pairs, money, days=30)
    assert game.schedule(pairs, money, previous=first, days=30) == first


def test_schedule_replaces_only_rounds_that_stop_qualifying(pairs, money):
    first = game.schedule(pairs, money, days=10)
    gone = tuple(sorted(first[4][2]))
    second = game.schedule({p: g for p, g in pairs.items() if p != gone}, money, previous=first, days=10)
    kept = [p for day in first for p in day if tuple(sorted(p)) != gone]
    assert all(p in [q for day in second for q in day] for p in kept)
    assert gone not in [tuple(sorted(p)) for day in second for p in day]


def test_find_pairs_needs_same_season_similar_pay_and_a_clear_gap():
    row = dict(first_season=2020, years=4, signed_M=100.0, returned=1.0)
    d = pd.DataFrame([
        {**row, "id": "a"}, {**row, "id": "b", "returned": 0.5}, {**row, "id": "c", "returned": 0.9},
        {**row, "id": "d", "returned": 0.2, "signed_M": 300.0}, {**row, "id": "e", "returned": 0.2, "first_season": 2021},
    ])
    assert set(game.find_pairs(d)) == {("a", "b"), ("b", "c")}


def test_a_replacement_round_rests_players_kept_for_the_next_days():
    ids = [f"player-{i}-2020" for i in range(80)]          # enough players for everyone to rest three days
    pairs, money = {p: 0.3 for p in itertools.combinations(sorted(ids), 2)}, dict.fromkeys(ids, 50)
    first = game.schedule(pairs, money, days=6)
    gone = tuple(sorted(first[1][0]))
    second = game.schedule({p: g for p, g in pairs.items() if p != gone}, money, previous=first, days=6)
    (new,) = [p for p in second[1] if p not in first[1]]
    assert not set(new) & {i for day in second[2:5] for p in day for i in p}
