# -*- coding: utf-8 -*-
"""
cycle130d - REPAIR two defective diagnostics in c130b/c130c (self-correction):
  (i)  the cost attack charged c on the SL branch, where rule B is the IDENTITY
       (P(exit=SL | mae>=1 in path)=1.0, min R = -1.0 exactly => R unchanged).
       Cost must be charged ONLY where R actually differs (the TP branch).
  (ii) the 5% trimmed mean is meaningless when D != 0 on only 5.5% of trades.
       The fat-tail question must be asked INSIDE the affected subpopulation.
Read-only, existing cache only.
"""
import json, os, time
import numpy as np
from math import comb

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c130d_fix_cost_and_tail.json")
SL_LVL, BURNIN, SEED = 1.00, 1000, 20261222
rng = np.random.default_rng(SEED)
res = {"meta": {"repairs": ["c130b A7 / c130c breakeven: cost charged on SL branch (identity) -> wrong",
                            "c130b A4 mean_D_trimmed5pct: invalid, D==0 on 94.5% of trades"]}}

d = json.load(open(CACHE, "r", encoding="utf-8")); tr = d["trades"]
tr.sort(key=lambda t: t["entry_time"]); n = len(tr)
R = np.array([t["R"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
risk = np.array([t["risk"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], int)
SPREAD = float(d["frozen"]["TRIG_SPREAD"]); spr_R = SPREAD / risk
INF = 10**9
b_SL = np.empty(n, np.int64); MFE = []
for i, t in enumerate(tr):
    mae = np.asarray(t["mae"], float); mfe = np.asarray(t["mfe"], float)
    np.maximum.accumulate(mae, out=mae); np.maximum.accumulate(mfe, out=mfe)
    k = np.searchsorted(mae, SL_LVL); b_SL[i] = k if k < len(mae) else INF
    MFE.append(mfe)
def rule_B(T):
    rb = R.copy(); htp = np.zeros(n, bool)
    for i, mfe in enumerate(MFE):
        k = np.searchsorted(mfe, T); tp = k if k < len(mfe) else INF
        if tp < b_SL[i] and tp < INF: rb[i] = T; htp[i] = True
        elif b_SL[i] <= tp and b_SL[i] < INF: rb[i] = -1.0
    return rb, htp
ok = np.arange(n) >= BURNIN
W = {"IS": ok & (year <= 2017), "OOS": ok & (year >= 2018), "RECENT": ok & (year >= 2022)}

out = {}
for T in (1.0, 2.0, 3.0):
    rb, htp = rule_B(T); D = rb - R
    chg = np.abs(D) > 1e-9
    assert np.all(chg <= htp), "R changed outside the TP branch - SL branch is not the identity"
    row = {}
    for lbl, m in W.items():
        g = float(D[m].mean()); fc = float(chg[m].mean()); s1 = float(spr_R[m].mean())
        sub = m & chg; ds = D[sub]
        tot = ds.sum()
        srt = np.sort(ds)[::-1]
        k10 = max(1, int(0.10 * len(ds)))
        # sign test on affected trades (does the production exit give back MORE often than not?)
        kpos = int((ds > 0).sum()); N = len(ds)
        p_sign = 2 * min(sum(comb(N, j) for j in range(kpos, N + 1)),
                         sum(comb(N, j) for j in range(0, kpos + 1))) / 2 ** N if N < 2000 else None
        row[lbl] = {
            "mean_D_per_trade": g, "frac_R_actually_changed": fc,
            "n_affected": N,
            "breakeven_cost_R_per_changed_exit": float(g / fc) if fc else None,
            "breakeven_in_spreads_CORRECTED": float(g / fc / s1) if fc else None,
            "net_after_1_spread_on_changed": float(g - s1 * fc),
            "net_after_2_spreads_on_changed": float(g - 2 * s1 * fc),
            # inside the affected subpopulation:
            "mean_giveback_R": float(ds.mean()), "median_giveback_R": float(np.median(ds)),
            "frac_giveback_positive": float((ds > 0).mean()),
            "p_sign_test": float(p_sign) if p_sign is not None else None,
            "share_of_total_from_top10pct": float(srt[:k10].sum() / tot) if tot else None,
            "mean_giveback_in_spreads": float(ds.mean() / s1)}
    out[f"T{T}"] = row
    r = row["OOS"]
    print(f"[T={T}] OOS per-trade {r['mean_D_per_trade']:+.4f}R | affected {r['n_affected']} "
          f"({r['frac_R_actually_changed']:.3f}) | giveback {r['mean_giveback_R']:+.4f}R "
          f"= {r['mean_giveback_in_spreads']:.2f} spreads | median {r['median_giveback_R']:+.4f} | "
          f"frac>0 {r['frac_giveback_positive']:.3f} | top10% share {r['share_of_total_from_top10pct']:.3f} | "
          f"breakeven {r['breakeven_in_spreads_CORRECTED']:.2f} spreads | "
          f"net after 1 spread {r['net_after_1_spread_on_changed']:+.4f}")
res["corrected"] = out

# ---- how far does the production exit travel past the touched level? ----
rb2, htp2 = rule_B(2.0); m = W["OOS"] & htp2
res["detail_T2_OOS"] = {
    "mean_actual_R_given_touched_2R": float(R[m].mean()),
    "frac_ending_below_1R_after_touching_2R": float((R[m] < 1.0).mean()),
    "frac_ending_at_SL_after_touching_2R": float((R[m] <= -0.999).mean()),
    "frac_ending_above_2R": float((R[m] > 2.0).mean()),
    "mean_R_when_above_2R": float(R[m][R[m] > 2.0].mean()) if (R[m] > 2.0).any() else None,
    "median_hold_affected": float(np.median(hold[m]))}
print("[detail]", json.dumps(res["detail_T2_OOS"], ensure_ascii=False))

res["meta"]["runtime_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"[done] {res['meta']['runtime_s']}s -> {OUT}")
