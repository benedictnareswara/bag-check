"""Achilles-tear adjustment, estimated from past NBA cases in the data.

For each case we project the player from his last healthy season with comps (as if nothing had
happened) and compare with what he actually produced after returning. The ratio actual/projected
(production share, summed over cases) gives a multiplier for return year 1 and for later years.
Small sample (about 10 players): treat it as a rough correction, not a precise estimate.
"""
import numpy as np
import pandas as pd

# player, last healthy season, first season back (end-year labels: 2019 = 2018-19)
ACHILLES_CASES = [
    ("Chauncey Billups", 2011, 2013), ("Kobe Bryant", 2013, 2015), ("Wesley Matthews", 2015, 2016),
    ("Brandon Jennings", 2014, 2016), ("Rudy Gay", 2016, 2018), ("DeMarcus Cousins", 2017, 2019),
    ("John Wall", 2018, 2021), ("Kevin Durant", 2019, 2021), ("Rodney Hood", 2019, 2021),
    ("Klay Thompson", 2019, 2022),
]


def estimate_haircut(model, df, find, cases=ACHILLES_CASES):
    """Returns (ratios, detail). ratios: array (n_cases, 2) of actual/projected production for
    return year 1 and year 2. Cards multiply each comp path by a randomly drawn case, so the
    spread of real recoveries (Durant/Klay vs Cousins/Matthews) widens the band."""
    from .comps import weighted_quantiles
    act = df.set_index(["player_id", "season"]).value_pct_cap
    ratios, detail = [], []
    for name, healthy, back in cases:
        pid = find(df, name)
        t, comps, paths = model.project(pid, healthy, horizon=min(back - healthy + 1, model.horizon, df.season.max() - healthy))
        w = comps.weight.to_numpy()
        r = []
        for yb, k in ((1, back - healthy), (2, back - healthy + 1)):
            if k > model.horizon or healthy + k > df.season.max():
                r.append(np.nan); continue
            proj = weighted_quantiles(paths[:, [k - 1]], w, np.array([.5]))[0, 0]
            a = act.get((pid, healthy + k), 0.0)
            r.append(np.clip(a / max(proj, 1e-6), 0, 2))
            detail.append({"player": name, "season": healthy + k, "years_back": yb,
                           "projected": round(proj, 1), "actual": round(a, 1), "ratio": round(r[-1], 2)})
        if np.isnan(r[1]):
            r[1] = r[0]
        ratios.append(r)
    return np.array(ratios), pd.DataFrame(detail)
