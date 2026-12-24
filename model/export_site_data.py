"""Write the site's forecast data, ../src/data/*.json, from outputs/results.json. Run after run_all.py.

player_stats.json is computed here: each carded player's last four seasons, with league percentiles, for the
"Why" panel.
"""
import json
from pathlib import Path
import pandas as pd
from riskcard import midseason, nba, value
from riskcard.card import CAP, season_label
from riskcard.comps import FEATURES, CompModel
from riskcard.contracts import MIN_PAY, STATS_NOW

OUT = Path("../src/data")
R = json.load(open("outputs/results.json"))
cards = sorted(R["cards"], key=lambda c: -c["p_worth_it"])


def write(name, rows):
    (OUT / f"{name}.json").write_text(json.dumps(rows, allow_nan=False))


site_cards = [{"player": c["player"], "team": c["team"], "featured": c["featured"], "age": c["age_now"], "note": c["note"],
                 "seasons": f"{c['years'][0]['season']} to {c['years'][-1]['season']}", "total_M": c["total_M"],
                 "p_worth_it": round(c["p_worth_it"], 2), "surplus_p10_M": c["surplus_M"]["p10"],
                 "surplus_p50_M": c["surplus_M"]["p50"], "surplus_p90_M": c["surplus_M"]["p90"],
                 "banked_M": c["realized_surplus_M"], "projected_from": c["projected_from"] or "",
                 "achilles_adjusted": c["injury"], "now": None} for c in cards]
write("card_years", [{"player": c["player"], "season": y["season"], "option": y["option"] or "",
                      "salary_M": y["salary"], "actual_M": y["actual"], "p10_M": y["p10"], "p50_M": y["p50"],
                      "p90_M": y["p90"], "p_worth_salary": y["p_worth_salary"]} for c in cards for y in c["years"]])
write("comps", [{"player": c["player"], "rank": i, "comp": m["name"], "comp_season": m["season"],
                 "comp_age": m["age"], "similarity": m["similarity"]} for c in cards for i, m in enumerate(c["comps"], 1)])
write("dots", [{"player": c["player"], "i": i, "surplus_M": v} for c in cards for i, v in enumerate(c["surplus_q20"], 1)])
write("quotes", json.load(open("../content/quotes.json"))["quotes"])
write("fa2027", [{"player": f["player"], "team": f["team"], "age_2027_28": f["age_next_season"],
                  "salary_2026_27_M": f["salary_2026_27_M"], "y1_p50_M": f["y1_p50"],
                  "four_year_p10_M": f["four_year_p10"], "four_year_p50_M": f["four_year_p50"],
                  "four_year_p90_M": f["four_year_p90"]} for f in R["free_agents_2027"]])
write("achilles", R["meta"]["achilles_cases"])

B = R["backtest"]
write("bt_summary", [{k: v for k, v in B.items() if k not in ("coverage", "calibration", "examples")}])
write("bt_coverage", B["coverage"])
write("bt_calibration", B["calibration"])
write("bt_deals", [{"deal": e["deal"], "years": e["years"], "total_M": e["total_M"], "p_worth_it": e["p_worth_it"],
                    "projected_surplus_M": e["proj_surplus_p50"], "actual_surplus_M": e["actual_surplus"],
                    "worth_it": "yes" if e["worth_it"] else "no", "source": e["source"]} for e in B["examples"]])

df = value.add_value(nba.load())
mid = json.loads(midseason.FIT.read_text())
write("bt_midseason", {k: mid[k] for k in ("share_tested", "seasons", "brier", "next_season", "running")})
impact = json.loads(value.WEIGHTS.read_text())
write("model", {"comps": CompModel(df).k, "min_pay": MIN_PAY, "features": FEATURES, "impact_weights": impact["weights"],
                "impact_games": impact["games"], "impact_seasons": impact["seasons"],
                "impact_margin_weight": impact["margin_weight"],
                "impact_seasons_better": impact["seasons_better"], "impact_seasons_tested": len(impact["held_out"]["impact"]["by_season"]),
                "impact_test": {k: {"r2": v["r2"], "winner_picked": v["winner_picked"]} for k, v in impact["held_out"].items()}})

curve = value.MarketCurve(df, CAP)


def percentile(series, x):
    s = series.dropna()
    return int(round(100 * (s < x).mean())) if len(s) and pd.notna(x) else None


def number(x, digits=1):
    return round(float(x), digits) if pd.notna(x) else None


def against_league(r, regulars):
    """Three rates the reader can check, each with his rank among regular players."""
    stocks = lambda d: 36 * (d.stl + d.blk) / d["min"]
    mine = stocks(r)
    return {"ts": number(r.ts, 3), "usg": number(r.usg), "ts_pct": percentile(regulars.ts, r.ts),
            "usg_pct": percentile(regulars.usg, r.usg), "stocks36": number(mine),
            "stocks36_pct": percentile(stocks(regulars), mine)}


# This season so far. Under 300 minutes his rates say little, so they stay out.
now = midseason.add_rates(midseason.so_far(STATS_NOW)).set_index("player_id")
regulars_now = now[now["min"] >= 1000 * now.gp.max() / 82]
for c, card in zip(cards, site_cards):
    pid = nba.find(now.reset_index(), c["player"]) if nba.norm_name(c["player"]) in set(now.name.map(nba.norm_name)) else None
    if c["now"]:
        card["now"] = c["now"] | (against_league(now.loc[pid], regulars_now) if pid and now["min"][pid] >= 300 else {"ts": None})
write("cards", site_cards)

out = []
for c in cards:
    ids = df.name.map(nba.norm_name) == nba.norm_name(c["player"])
    for _, r in df[ids].sort_values("season").tail(4).iterrows():
        league = df[df.season == r.season]
        out.append({
            "player": c["player"], "season": season_label(int(r.season)), "team": r.team,
            "gp": int(r.gp), "mpg": number(r["min"] / r.gp), "ppg": number(r.pts / r.gp),
            "rpg": number((r.oreb + r.dreb) / r.gp), "apg": number(r.ast / r.gp),
            **against_league(r, league[league["min"] >= 1000]),
            "prod_rank": int((league.value_pct_cap > r.value_pct_cap).sum() + 1),
            "worth_M": number(curve(r.value_pct_cap) * CAP[r.season] / 100),
            "salary_M": number(r.salary / 1e6),
            "pay_rank": int((league.salary > r.salary).sum() + 1) if pd.notna(r.salary) else None,
        })
write("player_stats", out)
print(f"{len(cards)} cards, {len(out)} stat rows, {len(B['examples'])} example deals")
