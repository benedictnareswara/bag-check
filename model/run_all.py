"""Run everything and write outputs/: risk cards, backtest, 2027 free-agent projections.

    python build_from_github.py ../NBA-Data-2010-2024   # once: 2010-11..2023-24 box scores
    python build_data.py                                # adds 2024-25, 2025-26 and salaries
    python run_all.py
"""
import json
import numpy as np, pandas as pd
from riskcard import nba, midseason, value, contracts as C, backtest as B
from riskcard.comps import CompModel, weighted_quantiles
from riskcard.card import risk_card, CAP, season_label
from riskcard.injuries import estimate_haircut
from riskcard.nba_names import norm_name

NOW = 2026                     # last complete season: 2025-26
STARTED = 2027                 # season being played: its options are settled
BACK = 300                     # minutes this season after which a player counts as back from an Achilles tear
current, teams = C.current(), C.current_teams()
history = nba.load()
df = value.add_value(history)  # complete seasons: the backtest, prices and injury cases use only these
model = CompModel(df)
curve = value.MarketCurve(df, CAP)
live = value.add_value(pd.concat([history, midseason.load(C.STATS_NOW, history, STARTED)], ignore_index=True))
live_model = CompModel(live)   # forecasts start from this season, finished
names = live.drop_duplicates("player_id", keep="last").set_index("player_id").name

# ---- injuries ----
ratios, inj_detail = estimate_haircut(model, df, nba.find)
inj_detail.to_csv("outputs/achilles_cases.csv", index=False)

def team_of(pid, player):
    """The team he plays for now, else his last season's team."""
    return teams.get(norm_name(player)) or live[live.player_id == pid].team.iloc[-1]


# ---- risk cards ----
cards = []
featured = C.load()
everyone = featured + C.auto(live, exclude=[c["player"] for c in featured])
print(f"risk cards: {len(featured)} featured + {len(everyone) - len(featured)} other current contracts")
this_season = live[live.season == STARTED].set_index("player_id")
rank_now = this_season.value_pct_cap.rank(ascending=False, method="min")
for c in everyone:
    pid = nba.find(live, c["player"])
    out = c["return_season"] and this_season.minutes_so_far.get(pid, 0) < BACK
    k = risk_card(live_model, curve, live, pid, c["salaries"], c["first_season"], c["options"], now=NOW,
                  base_season=c["base_season"] if out else None, injury=(ratios, c["return_season"]) if out else None,
                  decided_through=STARTED)
    comps = []
    if "comps" in k:
        top = live_model.closest(pid, k["base_season"], k["comps"])
        comps = [{"name": names.get(r.player_id, str(r.player_id)), "season": season_label(int(r.season)),
                  "age": int(r.age), "similarity": int(r.similarity)} for r in top.itertuples()]
    y = k["years"]
    cards.append({
        "player": c["player"], "note": c["note"], "featured": not c.get("auto", False), "team": team_of(pid, c["player"]),
        "age_now": int(live[live.player_id == pid].age.iloc[-1]),
        "total_M": round(float(sum(c["salaries"])), 1), "p_worth_it": round(k["p_worth_it"], 3),
        "surplus_M": {a: float(b) for a, b in k["surplus_M"].items()},
        "realized_surplus_M": float(k["realized_surplus_M"]),
        "surplus_q20": [float(v) for v in k["surplus_q20"]],
        "projected_from": season_label(k["base_season"]) if "base_season" in k else None,
        "injury": bool(out), "comps": comps,
        "now": {"season": season_label(STARTED), "gp": int(this_season.games_so_far[pid]),
                "team_games": int(this_season.team_games[pid]), "prod_rank": int(rank_now[pid])} if pid in this_season.index else None,
        "years": [{"season": r.season, "option": None if pd.isna(r.option) else r.option, "salary": r.salary_M,
                   "actual": None if pd.isna(r.actual_M) else r.actual_M,
                   "p10": None if pd.isna(r.p10_M) else r.p10_M, "p50": None if pd.isna(r.p50_M) else r.p50_M,
                   "p90": None if pd.isna(r.p90_M) else r.p90_M,
                   "p_worth_salary": None if pd.isna(r.p_worth_salary) else r.p_worth_salary}
                  for r in y.itertuples()]})
pd.DataFrame([{k: v for k, v in c.items() if k not in ("years", "comps")} for c in cards]).to_csv("outputs/risk_cards_summary.csv", index=False)

# ---- backtest ----
salaries = pd.read_csv("data/salaries_by_season.csv")
contracts = B.all_contracts(df, salaries, "data/past_deals.csv")
bt_years, bt_deals = B.run(model, df, contracts)
bt_years.to_csv("outputs/backtest_years.csv", index=False); bt_deals.to_csv("outputs/backtest_deals.csv", index=False)
big = bt_deals.pay_pct_cap >= C.MIN_PAY
big_deals = bt_deals[big].reset_index(drop=True)
rule = B.simple_rule(big_deals)
ruled = ~np.isnan(rule)
unlikely = big_deals.verified & (big_deals.p_worth_it < 0.2)
rounded = lambda d: {k: rounded(v) if isinstance(v, dict) else v if v is None else round(float(v), 3) for k, v in d.items()}
scores = lambda deals: rounded(B.skill(deals))
S = B.summarize(bt_years[bt_years.pay_pct_cap >= C.MIN_PAY], bt_deals[big])
backtest = {
    **{k: round(float(v), 3) for k, v in S.items() if np.isscalar(v)},
    "first": season_label(int(bt_deals.first_season.min())), "last": season_label(int(bt_deals.first_season.max())),
    "verified_deals": int(bt_deals[big].verified.sum()), "min_pay": C.MIN_PAY,
    # Splits the headline hides: by length, deals checked against news reports, seasons not used for settings, and
    # the simple rule on the deals where it has enough history.
    "by_length": [{"years": name, **scores(big_deals[big_deals.years.between(a, b)])}
                  for name, a, b in (("2", 2, 2), ("3", 3, 3), ("4 or 5", 4, 5))],
    "verified": scores(big_deals[big_deals.verified]),
    "verified_unlikely": {"deals": int(unlikely.sum()), "predicted": round(float(big_deals[unlikely].p_worth_it.mean()), 3),
                          "actual": round(float(big_deals[unlikely].worth_it.mean()), 3)},
    "held_out": scores(big_deals[big_deals.first_season % 2 == 0]),
    "rule": {**scores(big_deals[ruled]), "brier_rule": round(float(((rule - big_deals.worth_it)[ruled] ** 2).mean()), 3)},
    "regulars": rounded(B.against_lookup(model, df)),
    "by_price": [rounded(r) for r in B.by_price(big_deals)],
    "short_seasons": rounded(B.after_short_seasons(model, df, salaries)),
    "team_moves": rounded(B.team_moves(df)),
    "small": scores(bt_deals[bt_deals.pay_pct_cap < 3]),
    "coverage": [{"contract_year": int(k), "inside_band": round(float(r["mean"]), 3), "seasons": int(r["size"])}
                 for k, r in S["coverage"].iterrows()],
    "calibration": [{"deals": int(r.n), "predicted": round(float(r.predicted), 3), "actual": round(float(r.actual), 3)}
                    for r in S["calibration"].itertuples()],
    # the biggest deals whose terms were checked against a news report
    "examples": bt_deals[bt_deals.verified].nlargest(25, "total_M").assign(
        deal=lambda d: d.name + " " + d.first_season.map(season_label))
        [["deal", "years", "total_M", "p_worth_it", "proj_surplus_p50", "actual_surplus", "worth_it", "source"]]
        .round(2).to_dict("records"),
}

# ---- 2027 free agents: fair 4-year value, to grade after summer 2027 ----
# Players whose contract has nothing after 2026-27.
fa_keys = {k for k, c in current.items() if 2027 in c["salary"] and 2028 not in c["salary"]}
cur = live[(live.season == STARTED) & (live["min"] >= 1200)]
cur = cur[cur.name.map(norm_name).isin(fa_keys)]
fa_rows = []
yrs = np.arange(NOW + 2, NOW + 6)                    # 2027-28 .. 2030-31
for r in cur.itertuples():
    # five seasons, as on the offer page, so both show the same forecast
    t, comps, paths = live_model.project(r.player_id, STARTED, horizon=5, known_through=NOW)
    w = comps.weight.to_numpy()
    M = curve(paths[:, :4]) * np.array([CAP[s] for s in yrs])[None, :] / 100
    tot = M.sum(1)
    q = weighted_quantiles(tot[:, None], w, np.array([.1, .5, .9]))[0]
    yr1 = weighted_quantiles(M[:, [0]], w, np.array([.1, .5, .9]))[0]
    fa_rows.append({"player": r.name, "team": team_of(r.player_id, r.name), "age_next_season": int(r.age) + 1,
                    "salary_2026_27_M": round(current[norm_name(r.name)]["salary"][2027], 1),
                    "y1_p10": round(yr1[0], 1), "y1_p50": round(yr1[1], 1), "y1_p90": round(yr1[2], 1),
                    "four_year_p10": round(q[0]), "four_year_p50": round(q[1]), "four_year_p90": round(q[2])})
fa_df = pd.DataFrame(fa_rows).sort_values("four_year_p50", ascending=False).head(20)
fa_df.to_csv("outputs/free_agents_2027.csv", index=False)

meta = {"now": season_label(NOW), "cap": {season_label(k): v for k, v in CAP.items() if NOW - 1 <= k <= 2031},
        "achilles_cases": inj_detail.to_dict("records"),
        "market_curve": {"x": curve.x.round(2).tolist(), "y": curve.y.round(2).tolist()}}
json.dump({"meta": meta, "cards": cards, "backtest": backtest, "free_agents_2027": fa_df.to_dict("records")},
          open("outputs/results.json", "w"), indent=1, default=float)
print("cards:", len(cards), "| backtest:", {k: v for k, v in backtest.items() if k != "examples"})
print(fa_df.to_string(index=False))
