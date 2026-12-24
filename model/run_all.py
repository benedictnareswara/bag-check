"""Run everything and write outputs/: risk cards, backtest, 2027 free-agent projections.

    python build_from_github.py ../NBA-Data-2010-2024   # once: 2010-11..2023-24 box scores
    python build_data.py                                # adds 2024-25, 2025-26 and salaries
    python run_all.py
"""
import json
import numpy as np, pandas as pd
from riskcard import nba, value, contracts as C, backtest as B
from riskcard.comps import CompModel, weighted_quantiles
from riskcard.card import risk_card, CAP, season_label
from riskcard.injuries import estimate_haircut
from riskcard.nba_names import norm_name

NOW = 2026                     # last complete season: 2025-26
STARTED = 2027                 # season being played: its options are settled
current, teams = C.current(), C.current_teams()
df = value.add_value(nba.load())
model = CompModel(df, horizon=6, k=60)
curve = value.MarketCurve(df, CAP)
names = df.drop_duplicates("player_id", keep="last").set_index("player_id").name

# ---- injuries ----
ratios, inj_detail = estimate_haircut(model, df, nba.find)
inj_detail.to_csv("outputs/achilles_cases.csv", index=False)

def team_of(pid, player):
    """The team he plays for now, else his last season's team."""
    return teams.get(norm_name(player)) or df[df.player_id == pid].team.iloc[-1]


# ---- risk cards ----
cards = []
featured = C.load()
everyone = featured + C.auto(df, exclude=[c["player"] for c in featured])
print(f"risk cards: {len(featured)} featured + {len(everyone) - len(featured)} other current contracts")
for c in everyone:
    pid = nba.find(df, c["player"])
    inj = (ratios, c["return_season"]) if c["return_season"] else None
    k = risk_card(model, curve, df, pid, c["salaries"], c["first_season"], c["options"], now=NOW,
                  base_season=c["base_season"], injury=inj, decided_through=STARTED)
    comps = []
    if "comps" in k:
        top = k["comps"].sort_values("weight", ascending=False).head(8)
        comps = [{"name": names.get(r.player_id, str(r.player_id)), "season": season_label(int(r.season)),
                  "age": int(r.age), "similarity": int(r.similarity)} for r in top.itertuples()]
    y = k["years"]
    cards.append({
        "player": c["player"], "note": c["note"], "featured": not c.get("auto", False), "team": team_of(pid, c["player"]),
        "age_now": int(df[(df.player_id == pid)].age.iloc[-1]),
        "total_M": round(float(sum(c["salaries"])), 1), "p_worth_it": round(k["p_worth_it"], 3),
        "surplus_M": {a: float(b) for a, b in k["surplus_M"].items()},
        "realized_surplus_M": float(k["realized_surplus_M"]),
        "surplus_q20": [float(v) for v in k["surplus_q20"]],
        "projected_from": season_label(k["base_season"]) if "base_season" in k else None,
        "injury": bool(inj), "comps": comps,
        "years": [{"season": r.season, "option": r.option, "salary": r.salary_M,
                   "actual": None if pd.isna(r.actual_M) else r.actual_M,
                   "p10": None if pd.isna(r.p10_M) else r.p10_M, "p50": None if pd.isna(r.p50_M) else r.p50_M,
                   "p90": None if pd.isna(r.p90_M) else r.p90_M,
                   "p_worth_salary": None if pd.isna(r.p_worth_salary) else r.p_worth_salary}
                  for r in y.itertuples()]})
pd.DataFrame([{k: v for k, v in c.items() if k not in ("years", "comps")} for c in cards]).to_csv("outputs/risk_cards_summary.csv", index=False)

# ---- backtest ----
con = B.detect_contracts(df, pd.read_csv("data/salaries_by_season.csv"))
bt_years, bt_deals = B.run(model, curve, df, con)
S = B.summarize(bt_years, bt_deals)
bt_years.to_csv("outputs/backtest_years.csv", index=False); bt_deals.to_csv("outputs/backtest_deals.csv", index=False)
backtest = {
    "n_deals": int(S["n_deals"]), "n_years": int(len(bt_years)),
    "coverage_by_year": {str(k): round(float(v), 3) for k, v in S["coverage"].inside_10_90.items()},
    "below_p10": round(float(S["below_p10"]), 3), "above_p90": round(float(S["above_p90"]), 3),
    "base_rate_worth_it": round(float(S["base_rate_worth_it"]), 3),
    "brier": round(float(S["brier"]), 3), "brier_base_rate": round(float(S["brier_base_rate"]), 3),
    "brier_persistence": round(float(S["brier_persistence"]), 3),
    "brier_skill": round(float(S["brier_skill_vs_base"]), 3),
    "mae_p50": round(float(S["mae_p50"]), 2), "mae_persistence": round(float(S["mae_persistence"]), 2),
    "corr_surplus": round(float(S["corr_surplus"]), 3),
    "calibration": [{"bin": str(i), "n": int(r.n), "predicted": round(float(r.predicted), 3),
                     "actual": round(float(r.actual), 3)} for i, r in S["calibration"].iterrows()],
    "examples": bt_deals.assign(label=lambda d: d.name + " " + d.first_season.map(lambda s: season_label(s)))
        .sort_values("total_M", ascending=False).head(40)
        [["label", "years", "total_M", "p_worth_it", "proj_surplus_p50", "actual_surplus", "worth_it"]]
        .round(2).to_dict("records"),
}

# ---- 2027 free agents: fair 4-year value, to grade after summer 2027 ----
# Players whose contract has nothing after 2026-27.
fa_keys = {k for k, c in current.items() if 2027 in c["salary"] and 2028 not in c["salary"]}
cur = df[(df.season == NOW) & (df["min"] >= 1200)]
cur = cur[cur.name.map(norm_name).isin(fa_keys)]
fa_rows = []
yrs = np.arange(NOW + 2, NOW + 6)                    # 2027-28 .. 2030-31
for r in cur.itertuples():
    t, comps, paths = model.project(r.player_id, NOW, max_comp_season=NOW - 5)
    w = comps.weight.to_numpy()
    M = curve(paths[:, 1:5]) * np.array([CAP[s] for s in yrs])[None, :] / 100
    tot = M.sum(1)
    q = weighted_quantiles(tot[:, None], w, np.array([.1, .5, .9]))[0]
    yr1 = weighted_quantiles(M[:, [0]], w, np.array([.1, .5, .9]))[0]
    fa_rows.append({"player": r.name, "team": team_of(r.player_id, r.name), "age_next_season": int(r.age) + 2,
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
print("cards:", len(cards), "| backtest deals:", backtest["n_deals"], "coverage:", backtest["coverage_by_year"]["all"],
      "| FA rows:", len(fa_df))
print(fa_df.to_string(index=False))
