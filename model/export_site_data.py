"""Write site data for the Bag Check website: outputs/site/*.json.

Copies the risk-card outputs (outputs/page/*.json rows) and adds per-player stat context for the
"Why" panel: the last 4 seasons of box-score rates, league percentiles and production vs pay ranks.
Run after run_all.py and export_page_data.py.
"""
import json, os, glob
import numpy as np, pandas as pd
from riskcard import nba, value
from riskcard.card import CAP, season_label

OUT = "../src/data"
os.makedirs(OUT, exist_ok=True)
for f in glob.glob("outputs/page/*.json"):
    rows = json.load(open(f))["rows"]
    json.dump(rows, open(os.path.join(OUT, os.path.basename(f)), "w"), allow_nan=False)

df = value.add_value(nba.load())
curve = value.MarketCurve(df, CAP)
cards = json.load(open("outputs/page/cards.json"))["rows"]

def pct(series, x):
    s = series.dropna()
    return int(round(100 * (s < x).mean())) if len(s) else None

out = []
for c in cards:
    pid = nba.find(df, c["player"])
    mine = df[df.player_id == pid].sort_values("season").tail(4)
    for r in mine.itertuples():
        lg = df[(df.season == r.season)]
        qual = lg[lg["min"] >= 1000]
        cap = CAP.get(int(r.season))
        stl_blk36 = 36 * (r.stl + r.blk) / r.min if r.min else None
        out.append({
            "player": c["player"], "season": season_label(int(r.season)), "team": r.team,
            "gp": int(r.gp), "mpg": round(r.min / r.gp, 1) if r.gp else 0,
            "ppg": round(r.pts / r.gp, 1) if r.gp else 0,
            "rpg": round((r.oreb + r.dreb) / r.gp, 1) if r.gp else 0,
            "apg": round(r.ast / r.gp, 1) if r.gp else 0,
            "ts": round(float(r.ts), 3) if r.ts == r.ts else None,
            "usg": round(float(r.usg), 1) if r.usg == r.usg else None,
            "ts_pct": pct(qual.ts, r.ts), "usg_pct": pct(qual.usg, r.usg),
            "stocks36": round(stl_blk36, 1) if stl_blk36 else None,
            "stocks36_pct": pct(36 * (qual.stl + qual.blk) / qual["min"], stl_blk36) if stl_blk36 else None,
            "prod_rank": int((lg.value_pct_cap > r.value_pct_cap).sum() + 1),
            "worth_M": round(float(curve(r.value_pct_cap)) * cap / 100, 1) if cap else None,
            "salary_M": round(r.salary / 1e6, 1) if r.salary == r.salary else None,
            "pay_rank": int((lg.salary > r.salary).sum() + 1) if r.salary == r.salary else None,
        })
json.dump(out, open(f"{OUT}/player_stats.json", "w"), allow_nan=False)
print(len(out), "stat rows;", sorted(os.listdir(OUT)))
