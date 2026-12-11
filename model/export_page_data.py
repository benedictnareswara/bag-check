"""Write outputs/page/*.json ({rows, meta}) for the interactive risk-card page from outputs/results.json."""
import json, os
R = json.load(open("outputs/results.json"))
os.makedirs("outputs/page", exist_ok=True)
code = [{"label": f, "value": open(f).read(), "type": "code", "lang": "python"} for f in ("run_all.py", "export_page_data.py")]
src = [{"label": "Input", "value": "NBA.com stats 2010-11..2025-26 (public GitHub dumps); ESPN + HoopsHype salaries"}]
def clean(v):
    if isinstance(v, float) and v != v:
        return None
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, list):
        return [clean(x) for x in v]
    return v

def dump(name, rows):
    rows = clean(rows)
    for r in rows:
        if "option" in r and r["option"] is None:
            r["option"] = ""
    json.dump({"rows": rows, "meta": src + code}, open(f"outputs/page/{name}.json", "w"), default=float, allow_nan=False)

cards = sorted(R["cards"], key=lambda c: -c["p_worth_it"])
dump("cards", [{"player": c["player"], "team": c["team"], "featured": c.get("featured", True), "age": c["age_now"], "note": c["note"],
                "seasons": f"{c['years'][0]['season']} to {c['years'][-1]['season']}", "total_M": c["total_M"],
                "p_worth_it": round(c["p_worth_it"], 2), "surplus_p10_M": c["surplus_M"]["p10"],
                "surplus_p50_M": c["surplus_M"]["p50"], "surplus_p90_M": c["surplus_M"]["p90"],
                "banked_M": c["realized_surplus_M"], "projected_from": c["projected_from"] or "",
                "achilles_adjusted": c["injury"]} for c in cards])
dump("card_years", [{"player": c["player"], "season": y["season"], "option": y["option"] or "",
                     "salary_M": y["salary"], "actual_M": y["actual"], "p10_M": y["p10"], "p50_M": y["p50"],
                     "p90_M": y["p90"], "p_worth_salary": y["p_worth_salary"]} for c in cards for y in c["years"]])
dump("comps", [{"player": c["player"], "rank": i + 1, "comp": m["name"], "comp_season": m["season"],
                "comp_age": m["age"], "similarity": m["similarity"]} for c in cards for i, m in enumerate(c["comps"])])
dump("dots", [{"player": c["player"], "i": i + 1, "surplus_M": v} for c in cards for i, v in enumerate(c["surplus_q20"])])
dump("quotes", json.load(open("../content/quotes.json"))["quotes"])
B = R["backtest"]
dump("bt_summary", [{"deals": B["n_deals"], "contract_years": B["n_years"],
                     "inside_band": B["coverage_by_year"]["all"], "below_p10": B["below_p10"], "above_p90": B["above_p90"],
                     "base_rate": B["base_rate_worth_it"], "brier_model": B["brier"], "brier_base_rate": B["brier_base_rate"],
                     "brier_persistence": B["brier_persistence"], "brier_skill": B["brier_skill"],
                     "corr_surplus": B["corr_surplus"], "mae_model": B["mae_p50"], "mae_persistence": B["mae_persistence"]}])
dump("bt_coverage", [{"contract_year": k, "inside_band": v} for k, v in B["coverage_by_year"].items() if k != "all"])
dump("bt_calibration", [{"bin": r["bin"].replace("(-0.001", "(0.0"), "deals": r["n"], "predicted": r["predicted"], "actual": r["actual"]} for r in B["calibration"]])
dump("bt_deals", [{"deal": e["label"], "years": e["years"], "total_M": e["total_M"], "p_worth_it": e["p_worth_it"],
                   "projected_surplus_M": e["proj_surplus_p50"], "actual_surplus_M": e["actual_surplus"],
                   "worth_it": "yes" if e["worth_it"] else "no"} for e in B["examples"][:25]])
dump("fa2027", [{"player": f["player"], "team": f["team"], "age_2027_28": f["age_next_season"],
                 "salary_2026_27_M": f["salary_2026_27_M"], "y1_p50_M": f["y1_p50"],
                 "four_year_p10_M": f["four_year_p10"], "four_year_p50_M": f["four_year_p50"],
                 "four_year_p90_M": f["four_year_p90"]} for f in R["free_agents_2027"]])
dump("achilles", R["meta"]["achilles_cases"])
print(os.listdir("outputs/page"))
