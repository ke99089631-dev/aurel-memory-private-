# -*- coding: utf-8 -*-
"""
cycle130c - price the by-product in the only currency that matters: spreads.
How large is the fixed-TP gain relative to ONE spread, and what is breakeven cost?
Also: does the gain survive a sign test across years, and is it just the fat tail?
Read-only, existing cache only. Cheap (no bootstrap).
"""
import json, os, time
import numpy as np
from math import comb

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c130c_price_the_gain.json")
SL_LVL, BURNIN = 1.00, 1000
res = {"meta": {}}

d = json.load(open(CACHE, "r", encoding="utf-8")); tr = d["trades"]
tr.sort(key=lambda t: t["entry_time"]); n = len(tr)
R = np.array([t["R"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
risk = np.array([t["risk"] for t in tr], float)
frozen = d.get("frozen", {})
SPREAD = float(frozen.get("TRIG_SPREAD", 0.22))      # price units, frozen in the cache
res["meta"]["frozen_spread_price_units"] = SPREAD
INF = 10**9

# ---- spread expressed in R units (one spread / stop width) ----
spr_R = SPREAD / risk
res["spread_in_R"] = {"mean": float(spr_R.mean()), "median": float(np.median(spr_R)),
                      "p10": float(np.percentile(spr_R, 10)), "p90": float(np.percentile(spr_R, 90)),
                      "risk_median_price": float(np.median(risk))}
print("[spread]", json.dumps(res["spread_in_R"]))

b_SL = np.empty(n, np.int64); MFE = []
for i, t in enumerate(tr):
    mae = np.asarray(t["mae"], float); mfe = np.asarray(t["mfe"], float)
    np.maximum.accumulate(mae, out=mae); np.maximum.accumulate(mfe, out=mfe)
    k = np.searchsorted(mae, SL_LVL); b_SL[i] = k if k < len(mae) else INF
    MFE.append(mfe)
def rule_B(T):
    rb = R.copy(); htp = np.zeros(n, bool); hsl = np.zeros(n, bool)
    for i, mfe in enumerate(MFE):
        k = np.searchsorted(mfe, T); tp = k if k < len(mfe) else INF
        if tp < b_SL[i] and tp < INF: rb[i] = T; htp[i] = True
        elif b_SL[i] <= tp and b_SL[i] < INF: rb[i] = -1.0; hsl[i] = True
    return rb, htp, hsl

ok = np.arange(n) >= BURNIN
W = {"IS": ok & (year <= 2017), "OOS": ok & (year >= 2018), "RECENT": ok & (year >= 2022)}

out = {}
for T in (1.0, 2.0, 3.0):
    rb, htp, hsl = rule_B(T); D = rb - R; changed = htp | hsl
    row = {}
    for lbl, m in W.items():
        g = D[m].mean(); fc = changed[m].mean()
        # breakeven extra cost charged on every CHANGED exit, in R units
        be = g / fc if fc > 0 else float("nan")
        row[lbl] = {"mean_D": float(g), "frac_changed": float(fc),
                    "breakeven_cost_R_per_changed_exit": float(be),
                    "breakeven_in_spreads": float(be / spr_R[m].mean()),
                    "gain_in_spreads_per_trade": float(g / spr_R[m].mean())}
        # fat tail: share of gain carried by the k% largest |D|
        dm = D[m]; tot = dm.sum()
        for k in (1, 5, 10):
            thr = np.percentile(np.abs(dm), 100 - k)
            row[lbl][f"share_top{k}pct_absD"] = float(dm[np.abs(dm) >= thr].sum() / tot) if tot else None
    out[f"T{T}"] = row
    print(f"[T={T}] OOS gain={row['OOS']['mean_D']:+.4f}R = "
          f"{row['OOS']['gain_in_spreads_per_trade']:.2f} spreads/trade | "
          f"breakeven={row['OOS']['breakeven_in_spreads']:.2f} spreads per changed exit | "
          f"top5%share={row['OOS']['share_top5pct_absD']:.2f}")
res["pricing"] = out

# ---- year sign test (T=2) ----
rb2, _, _ = rule_B(2.0); D2 = rb2 - R
yrs = sorted(set(year[ok].tolist()))
signs = [float(D2[(year == y) & ok].mean()) > 0 for y in yrs]
k, N = sum(signs), len(signs)
p_bin = sum(comb(N, j) for j in range(k, N + 1)) / 2 ** N
res["year_sign_test_T2"] = {"pos": k, "n_years": N, "p_one_sided_binom": float(p_bin),
                            "by_year": {int(y): float(D2[(year == y) & ok].mean()) for y in yrs}}
print(f"[years T=2] {k}/{N} positive, binom p={p_bin:.4f}")

# ---- the decisive statement: is the gain bigger than one spread? ----
g_oos = out["T2.0"]["OOS"]["mean_D"]; g_rec = out["T2.0"]["RECENT"]["mean_D"]
res["verdict_by_product"] = {
    "gain_OOS_R": g_oos, "gain_RECENT_R": g_rec,
    "one_spread_in_R_mean": float(spr_R.mean()),
    "gain_OOS_as_fraction_of_one_spread": float(g_oos / spr_R.mean()),
    "survives_half_spread_extra_cost": bool(g_oos - 0.5 * spr_R.mean() * out["T2.0"]["OOS"]["frac_changed"] > 0),
    "survives_one_spread_extra_cost": bool(g_oos - spr_R.mean() * out["T2.0"]["OOS"]["frac_changed"] > 0)}
print("[verdict]", json.dumps(res["verdict_by_product"], ensure_ascii=False))

res["meta"]["runtime_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"[done] {res['meta']['runtime_s']}s -> {OUT}")
