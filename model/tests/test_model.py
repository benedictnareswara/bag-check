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


@pytest.fixture(scope="module")
def history():
    from riskcard import nba, backtest as B
    from riskcard.comps import CompModel
    df = value.add_value(nba.load())
    con = B.all_contracts(df, pd.read_csv("data/salaries_by_season.csv"), "data/past_deals.csv")
    return df, CompModel(df), con


def test_forecast_ignores_everything_after_the_deal_began(history):
    """Rewriting every season after 2017-18 must not change a forecast made then."""
    from riskcard.comps import CompModel
    df, model, _ = history
    changed = df.copy()
    later = changed.season > 2018
    changed.loc[later, ["value_pct_cap", "min", "rate"]] = 7.0
    pid = df[df.name == "Jrue Holiday"].player_id.iloc[0]
    _, a, paths_a = model.project(pid, 2018, horizon=3, known_through=2018)
    _, b, paths_b = CompModel(changed).project(pid, 2018, horizon=3, known_through=2018)
    assert (a.season + 3 <= 2018).all()
    np.testing.assert_allclose(paths_a, paths_b)


def test_backtest_is_calibrated_and_beats_guessing(history):
    """The 8-in-10 range should hold about 80% of real seasons, and the chances should match what happened."""
    from riskcard import backtest as B
    df, model, con = history
    years, deals = B.run(model, df, con)
    big = deals.pay_pct_cap >= contracts.MIN_PAY
    s = B.summarize(years[years.pay_pct_cap >= contracts.MIN_PAY], deals[big])
    assert s["deals"] >= 450
    assert 0.76 <= s["inside"] <= 0.86
    assert s["skill"] > 0.15
    assert s["miss_season_pct_cap"] < s["miss_season_pct_cap_repeat"]
    assert (s["calibration"].predicted - s["calibration"].actual).abs().max() < 0.1


def test_detected_contracts_repair_the_salary_history(history):
    """Some seasons list the next season's pay, and some pay repeats after a career ended."""
    _, _, con = history
    beal = con[(con.name == "Bradley Beal") & (con.first_season == 2017)].iloc[0]
    assert beal.years == 5
    assert not con.duplicated(["player_id", "first_season"]).any()
    doncic = con[con.name == "Luka Doncic"]
    assert 2020 not in set(doncic.first_season)         # year 2 of his rookie deal, not a new one


def test_simple_rule_only_learns_from_finished_deals():
    from riskcard import backtest as B
    rng = np.random.default_rng(0)
    n = 200
    deals = pd.DataFrame({"first_season": rng.integers(2012, 2022, n), "years": rng.integers(2, 5, n),
                          "persist_surplus": rng.normal(-10, 20, n), "total_M": 50.0})
    deals["worth_it"] = deals.persist_surplus + rng.normal(0, 10, n) > 0
    p = B.simple_rule(deals)
    changed = deals.copy()
    changed.loc[changed.first_season + changed.years - 1 >= 2018, "worth_it"] = True
    early = (deals.first_season <= 2018).to_numpy()
    np.testing.assert_allclose(p[early], B.simple_rule(changed)[early])
    assert np.isnan(p[deals.first_season == 2012]).all() and not np.isnan(p[deals.first_season == 2021]).any()


def test_options_are_decided_on_the_season_before(history):
    """A team option can't dodge a bad season nobody has seen yet, so it is worth less than it would be with hindsight."""
    from riskcard.card import CAP, risk_card
    from riskcard import nba
    df, model, _ = history
    curve = value.MarketCurve(df, CAP)
    pid = nba.find(df, "Josh Hart")
    pay = [20.9, 22.4]
    plain = risk_card(model, curve, df, pid, pay, 2027, [None, None], decided_through=2027)
    option = risk_card(model, curve, df, pid, pay, 2027, [None, "TO"], decided_through=2027)
    dollars = np.array([CAP[2027], CAP[2028]]) / 100
    _, comps, paths = model.project(pid, 2026, horizon=2, known_through=2026)
    gain, w = curve(paths) * dollars - np.array(pay), comps.weight.to_numpy()
    average = lambda card: np.mean(card["surplus_q20"])
    assert average(plain) < average(option)
    assert average(option) < np.average(gain[:, 0] + gain[:, 1].clip(min=0), weights=w)


def test_players_back_from_an_achilles_tear_are_adjusted():
    back = {c["player"]: c["return_season"] for c in contracts.load() if c["return_season"]}
    assert {"Damian Lillard", "Tyrese Haliburton", "Jayson Tatum", "Dejounte Murray"} <= set(back)


def test_small_deals_get_no_card():
    from riskcard import nba
    df = nba.load()
    for c in contracts.auto(df):
        assert contracts.average_pay(c["salaries"], c["first_season"]) >= contracts.MIN_PAY
    for c in contracts.load():
        assert contracts.average_pay(c["salaries"], c["first_season"]) >= contracts.MIN_PAY


def test_rookies_do_not_set_prices():
    df = pd.DataFrame({"player_id": 1, "season": range(2015, 2022), "age": range(20, 27)})
    assert value.is_veteran(df).tolist() == [False] * 4 + [True] * 3
    old = pd.DataFrame({"player_id": [1, 2, 2], "season": [2015, 2015, 2016], "age": [25, 24, 25]})
    assert value.is_veteran(old).tolist() == [True, False, False]
