import json
import numpy as np
import pandas as pd
import pytest
from riskcard import contracts, value
from riskcard.contracts import season_end_year


def test_season_labels():
    assert season_end_year("2025-26") == 2026
    assert season_end_year("1999-00") == 2000
    with pytest.raises(ValueError):
        season_end_year("2025-27")
    with pytest.raises(ValueError):
        season_end_year("2026")


def test_every_contract_loads_with_salaries():
    cs = contracts.load()
    assert len(cs) >= 1
    for c in cs:
        assert len(c["salaries"]) == len(c["options"])
        assert all(s > 0 for s in c["salaries"])
        assert all(o in (None, "PO", "TO", "ETO") for o in c["options"])


def test_current_contracts_file():
    """Each deal has pay for consecutive seasons from 2026-27, sane amounts, a real team and known option codes."""
    cur = contracts.current()
    assert len(cur) > 400
    for c in cur.values():
        seasons = sorted(c["salary"])
        assert seasons == list(range(2027, 2027 + len(seasons))), c["player"]
        assert all(0.5 < v < 90 for v in c["salary"].values()), c["player"]
        assert set(c["option"]) <= set(seasons) and set(c["option"].values()) <= {"PO", "TO"}, c["player"]
        assert len(c["team"]) == 3


def test_tracked_contracts_match_the_current_file():
    """Pay and options left on the tracked contracts agree with the current-contracts file."""
    cur = contracts.current()
    for c in contracts.load():
        f = cur[contracts.norm_name(c["player"])]
        for i, (s, o) in enumerate(zip(c["salaries"], c["options"])):
            y = c["first_season"] + i
            if y >= 2027:
                assert f["salary"][y] == pytest.approx(s, abs=0.05), (c["player"], y)
            if y > 2027:
                assert f["option"].get(y) == o, (c["player"], y)


def test_options_for_a_started_season_are_settled():
    """A player on the last year of his deal can't still opt out of it."""
    from riskcard import nba
    from riskcard.card import CAP, risk_card
    from riskcard.comps import CompModel
    df = value.add_value(nba.load())
    model, curve = CompModel(df), value.MarketCurve(df, CAP)
    pid = nba.find(df, "Austin Reaves")
    args = (model, curve, df, pid, [12.9, 13.9, 14.9], 2025, [None, None, "PO"])
    still_open, settled = risk_card(*args), risk_card(*args, decided_through=2027)
    assert settled["surplus_M"]["p90"] > still_open["surplus_M"]["p90"]
    assert settled["years"].option.isna().all()


def test_contract_names_are_unique():
    rows = json.load(open("../content/contracts.json"))["contracts"]
    names = [r["player"] for r in rows]
    assert len(names) == len(set(names))


def test_quotes_have_sources():
    for q in json.load(open("../content/quotes.json"))["quotes"]:
        assert q["url"].startswith("https://")
        assert q["quote"].strip() and q["speaker"].strip() and q["source"].strip()


def test_market_curve_is_monotone_and_respects_star_floor():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"season": 2020, "value_pct_cap": rng.gamma(2, 3, 400), "min": 1500})
    df["salary"] = (df.value_pct_cap * 1e6 * 1.1).clip(lower=1e6)
    curve = value.MarketCurve(df, {2020: 109.14})
    xs = np.linspace(0, 40, 50)
    ys = curve(xs)
    assert np.all(np.diff(ys) >= -1e-9)
    assert np.all(ys >= xs - 1e-9)


def test_backtest_range_is_calibrated():
    """v2 guard: the 8-in-10 range should hold about 80% of real seasons, with misses split on both sides."""
    from riskcard import nba, backtest as B
    from riskcard.comps import CompModel
    from riskcard.card import CAP
    df = value.add_value(nba.load())
    curve = value.MarketCurve(df, CAP)
    con = B.detect_contracts(df, pd.read_csv("data/salaries_by_season.csv"))
    years, deals = B.run(CompModel(df, horizon=6, k=60), curve, df, con)
    assert len(deals) >= 200
    assert 0.76 <= years.inside.mean() <= 0.86
    assert (years.actual > years.p90).mean() <= 0.12
    assert (years.actual < years.p10).mean() <= 0.12
    assert ((deals.p_worth_it - deals.worth_it) ** 2).mean() < 0.15
