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
