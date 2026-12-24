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
        # An option covers a season he has pay for; RFA marks the season after his last, when he can be restricted.
        for y, option in c["option"].items():
            assert option in ("PO", "TO") if y in seasons else (option, y) == ("RFA", 2028), c["player"]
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


def test_payrolls_count_every_team_once():
    from riskcard.contracts import WAIVED, current, payrolls
    from riskcard.nba_names import norm_name
    teams = payrolls()
    assert len(teams) == 30 and all(5 <= t["signed"] <= 15 for t in teams.values())
    signed = sum(c["salary"].get(2028, 0) for c in current().values())
    assert abs(sum(t["pay_M"] for t in teams.values()) - signed) < 2          # rounding only
    # A player a team waived mustn't also be on its payroll. Milwaukee still owes Lillard, and Portland pays him now.
    owed = pd.read_csv(WAIVED)
    for r in owed.itertuples():
        his = current().get(norm_name(r.player))
        assert not (his and his["team"] == r.team and 2028 in his["salary"]), r.player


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
    doncic = con[con.name == "Luka Dončić"]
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


def test_finished_season_sits_between_this_season_and_last():
    """What's left of the season is played at a mix of this season's and last season's rates; a full season is final."""
    from riskcard import midseason as M
    ids = range(400)
    base = {c: 100.0 for c in M.COUNTS}
    last = pd.DataFrame({"min": 2000.0, "gp": 70.0, **base, "pts": 1000.0}, index=ids)
    now = pd.DataFrame({"min": 800.0, "gp": 27.0, **base, "pts": 800.0}, index=ids)
    games = pd.Series(28.0, index=ids)
    done = M.finish(now, last, games)
    assert (done["min"] > 1600).all() and (done["min"] < 3000).all()
    assert 0.5 < (done.pts / done["min"]).iloc[0] < 1.0
    over = M.finish(now, last, pd.Series(82.0, index=ids))
    assert over.pts.iloc[0] == pytest.approx(800) and over["min"].iloc[0] == pytest.approx(800)


def test_a_player_who_has_not_played_gets_little():
    from riskcard import midseason as M
    zero = {c: 0.0 for c in M.COUNTS}
    now = pd.DataFrame([{"min": 0.0, "gp": 0.0, **zero}, {"min": 900.0, "gp": 28.0, **zero}])
    last = pd.DataFrame([{"min": 2500.0, "gp": 80.0, **zero}] * 2)
    done = M.finish(now, last, pd.Series([28.0, 28.0]))
    assert done["min"][0] < 400 < 2000 < done["min"][1]


def test_this_seasons_result_narrows_as_games_run_out():
    from riskcard.comps import weighted_quantiles
    from riskcard.midseason import season_paths
    after = np.random.default_rng(0).gamma(3, 5, 80)
    w = np.linspace(1, 2, 80)
    early, late = season_paths(20, 20, 0.2, after, w), season_paths(20, 20, 0.9, after, w)
    assert weighted_quantiles(early[:, None], w, [0.5])[0, 0] == pytest.approx(20, abs=0.1)
    assert early.std() > 2 * late.std() and early.min() >= 0
    assert season_paths(5, 25, 0.2, after, w).std() > season_paths(5, 5, 0.2, after, w).std()   # room to come back
    assert np.corrcoef(early, after)[0, 1] > 0.2


def test_forecasts_never_read_the_season_being_played():
    """The comps, the regression and the prices only use seasons that are over: changing this season for everyone else
    leaves a player's forecast alone."""
    from riskcard import midseason, nba
    from riskcard.comps import CompModel
    history = nba.load()
    now = midseason.load(contracts.STATS_NOW, history, 2027)
    pid = nba.find(now, "Walker Kessler")
    live = value.add_value(pd.concat([history, now], ignore_index=True))
    other = live.copy()
    others = (other.season == 2027) & (other.player_id != pid)
    other.loc[others, "value_pct_cap"] = 50.0
    a, b = (CompModel(d).project(pid, 2027, horizon=3, known_through=2026)[2] for d in (live, other))
    np.testing.assert_allclose(a, b)


def test_lookup_copies_the_closest_players():
    from riskcard import backtest
    from riskcard.comps import CompModel
    rng = np.random.default_rng(1)
    rows = [{"player_id": p, "season": 2011 + i, "age": 25 + i, "value_pct_cap": float(v), "min": 1500.0, "rate": 1.0, "vor": 1.0}
            for p in range(300) for i, v in enumerate(rng.gamma(3, 3) * np.array([1, 1, 1, .5]))]
    model = CompModel(pd.DataFrame(rows), features={"val_w": 1.0})
    paths = backtest.lookup(model, 0, 2013, 1, 2013 + 1)
    assert paths.shape == (model.k, 1) and (paths >= 0).all()


def test_age_is_counted_on_february_1(tmp_path):
    from riskcard.nba import add_bio
    bio = tmp_path / "bio.csv"
    bio.write_text('pid,bd,h\n1,2004-01-20,"6""7"\n2,2004-02-02,"7""0"\n')
    rows = pd.DataFrame({"player_id": [1, 2, 3], "season": [2028, 2028, 2028], "age": [23.0, 23.0, 30.4]})
    out = add_bio(rows, bio)
    assert out.age.tolist() == [24, 23, 30]
    assert out.height.tolist()[:2] == [79, 84]


def test_named_comps_are_different_players_of_his_size():
    from riskcard import nba
    from riskcard.comps import CompModel
    df = value.add_value(nba.load())
    model = CompModel(df)
    pid = nba.find(df, "Rudy Gobert")
    _, comps, _ = model.project(pid, 2026, horizon=2)
    named = model.closest(pid, 2026, comps)
    heights = df.drop_duplicates("player_id").set_index("player_id").height
    assert named.player_id.is_unique and len(named) == 8
    assert heights[named.player_id].median() >= 81


def test_similar_deals_were_known_before_the_offer():
    from riskcard import nba, signings
    from riskcard.comps import CompModel
    df = value.add_value(nba.load())
    model = CompModel(df)
    deals = signings.load(df, pd.read_csv("data/salaries_by_season.csv"), "data/past_deals.csv", through=2026)
    pid = nba.find(df, "Jalen Brunson")
    near = signings.similar(signings.profiles(model), deals, pid, 2022, 2022)
    assert len(near) == signings.SHOWN
    assert near.first_season.max() <= 2022 and pid not in set(near.player_id)
    # LeBron James in 2018 was far better than anyone near his age who had signed, and Brunson wasn't.
    james = signings.similar(signings.profiles(model), deals, nba.find(df, "LeBron James"), 2018, 2018)
    assert james.above.median() > signings.ABOVE > near.above.median()


def test_usual_price_follows_what_deals_paid():
    from riskcard import signings
    x = pd.DataFrame({"pts": np.arange(30.0), "age": np.tile([24.0, 27.0, 30.0], 10)})
    price = signings.usual_price(x, x, 2 + x.pts, ridge=1e-6)
    assert np.allclose(price, 2 + x.pts, atol=1e-3)


def test_chances_at_the_similar_price_match_what_happened():
    from riskcard import nba, signings
    from riskcard.comps import CompModel
    df = value.add_value(nba.load())
    model = CompModel(df)
    deals = signings.load(df, pd.read_csv("data/salaries_by_season.csv"), "data/past_deals.csv", through=2026)
    result = signings.test_chances(model, signings.profiles(model), df, deals, 5, first=2022)
    assert result["offers"] > 300                                     # far more than ever sign a deal
    assert abs(result["expected"] - result["paid_off"]) < 0.06
    assert result["brier"] < result["brier_average"]


def test_no_deal_starts_above_the_league_maximum():
    """35% of the cap, or 105% of the last salary. Deals known only by their total once broke this: spread evenly,
    Giannis Antetokounmpo's 2021 deal started at 41%."""
    from riskcard import nba, signings
    from riskcard.nba_names import norm_name
    df, salaries = value.add_value(nba.load()), pd.read_csv("data/salaries_by_season.csv")
    paid = salaries.drop_duplicates(["k", "season"]).set_index(["k", "season"]).salary
    for d in signings.load(df, salaries, "data/past_deals.csv", through=2026).itertuples():
        before = 100 * paid.get((norm_name(d.name), d.first_season - 1), 0) / 1e6 / signings.CAP[d.first_season]
        assert d.pay <= max(35, 1.05 * before) + 0.1, f"{d.name} {d.first_season}: {d.pay:.1f}% of the cap"
