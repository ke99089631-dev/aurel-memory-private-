# -*- coding: utf-8 -*-
"""rf129b: (R3) family-wise max-T over the 12-cell table with SHARED shifts
          (R4) double the cost
          (R5) placebos that contain no realised-R information
          (R6) is the 'dispersion regime' just exit-reason composition?"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf129_common import (load, windows, w_from_s, s_index, cell, table, fmt,
                          save, KS, TRIG_SPREAD)

T0 = time.time(); L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

d = load(); n = d["n"]; R = d["R"]; a = np.abs(R)
wins = windows(d["year"], n)
w_idx = {K: w_from_s(s_index(a, K)) for K in KS}
res = {}

# ---------- R3: family-wise max-T, shared RELATIVE shifts across the 12 cells ----------
p("[R3] family-wise max-T over all 12 cells (4 windows x 3 K), shared relative shifts.")
cells = {}
for wn, mask in wins.items():
    for K in KS:
        cells[(wn, K)] = cell(w_idx[K], R, mask)
t_obs = {k: c["t"] for k, c in cells.items()}
T_obs = max(t_obs.values())
arg = max(t_obs, key=t_obs.get)
B = 20000
rng = np.random.default_rng(20261222)
frac = rng.random(B)
Tmax = np.full(B, -np.inf)
for k, c in cells.items():
    nullt = c["_null_t"]; mm = len(nullt)          # nullt[j] is shift k=j+1
    idx = np.clip((frac * mm).astype(int), 0, mm - 1)
    Tmax = np.maximum(Tmax, nullt[idx])
p_fw = float((np.sum(Tmax >= T_obs) + 1) / (B + 1))
p(f"   observed max-t = {T_obs:.3f} at {arg}  (per-cell t: "
  + ", ".join(f"{w[:3]}/{K}:{v:.2f}" for (w, K), v in t_obs.items()) + ")")
p(f"   family null mean max-t = {Tmax.mean():.3f}, p95 = {np.percentile(Tmax,95):.3f}")
p(f"   >>> FAMILY-WISE p = {p_fw:.4f}   (c129 quoted per-cell p=0.0052 for the best cell)")
# how dependent are the cells? correlation of their standardised null curves on a common grid
G = 4000
grid = np.linspace(0, 1, G, endpoint=False)
M = np.vstack([c["_null_t"][np.clip((grid * len(c["_null_t"])).astype(int), 0, len(c["_null_t"]) - 1)]
               for c in cells.values()])
C = np.corrcoef(M)
ev = np.linalg.eigvalsh(C)
m_eff = (ev.sum() ** 2) / np.sum(ev ** 2)
p(f"   mean off-diagonal cell correlation = {(C.sum()-12)/(12*11):.3f}; effective independent cells = {m_eff:.2f} of 12")
res["R3_family"] = {"T_obs": float(T_obs), "best_cell": f"{arg[0]}_K{arg[1]}", "p_familywise": p_fw,
                    "B": B, "effective_independent_cells": float(m_eff),
                    "mean_cell_corr": float((C.sum() - 12) / (12 * 11)),
                    "per_cell_t": {f"{w}_K{K}": float(v) for (w, K), v in t_obs.items()}}

# ---------- R4: double the cost ----------
p("\n[R4] double the transaction cost: R' = R - TRIG_SPREAD/risk (one extra spread per trade).")
cost = TRIG_SPREAD / d["risk"]
p(f"   extra cost in R units: mean {cost.mean():.4f}, p10 {np.percentile(cost,10):.4f}, p90 {np.percentile(cost,90):.4f}")
p(f"   corr(cost_i, cost_(i-1)) = {np.corrcoef(cost[:-1], cost[1:])[0,1]:+.4f}  "
  f"(an autocorrelated deterministic component injected straight into R)")
R2x = R - cost
a2x = np.abs(R2x)
w2x = {K: w_from_s(s_index(a2x, K)) for K in KS}
t_cost = table(w2x, R2x, wins)
p(fmt(t_cost))
res["R4_double_cost"] = t_cost
res["R4_cost_stats"] = {"mean_cost_R": float(cost.mean()), "lag1_corr_cost": float(np.corrcoef(cost[:-1], cost[1:])[0, 1])}

# ---------- R5: placebos with NO realised-R information ----------
p("\n[R5] placebos. P1/P2 use only `risk` (known at entry, contains zero realised R).")
p("     P3 uses only the SIGN of past R (specificity probe - it is NOT realised-R-free).")
plac = {}
# P1: risk itself
plac["P1_risk_self"] = {K: w_from_s(d["risk"].copy()) for K in KS}
# P2: trailing mean of risk over the previous K trades
plac["P2_risk_trailK"] = {K: w_from_s(s_index(d["risk"], K)) for K in KS}
# P3: trailing loss-rate (sign only)
loss = (R < 0).astype(float)
plac["P3_sign_only"] = {K: w_from_s(s_index(loss, K) + 1e-9) for K in KS}
ref = {}
for wn in wins:
    for K in KS:
        ref[(wn, K)] = cell(w_idx[K], R, wins[wn])["align_pct"]
r5 = {}
for nm, wp in plac.items():
    tb = table(wp, R, wins)
    r5[nm] = tb
    p(f"   --- {nm} ---")
    p(fmt(tb))
    sh = []
    for wn in wins:
        for K in KS:
            if abs(ref[(wn, K)]) > 1e-9:
                sh.append(100.0 * tb[wn][f"K{K}"]["align_pct"] / ref[(wn, K)])
    p(f"   share of s-hat's alignment reduction reproduced: median {np.median(sh):+.1f}% , "
      f"OOS_2018_26 K25 {100*tb['OOS_2018_26']['K25']['align_pct']/ref[('OOS_2018_26',25)]:+.1f}%")
    r5[nm + "_share_pct"] = {"median": float(np.median(sh)),
                             "OOS_K25": float(100 * tb["OOS_2018_26"]["K25"]["align_pct"] / ref[("OOS_2018_26", 25)])}
res["R5_placebo"] = r5

# ---------- R6: is it exit-reason composition? ----------
p("\n[R6] |R| by exit_reason:  SL is a POINT MASS at exactly 1.0 (sd 0) and is 49.8% of trades.")
er = d["exit_reason"]
gm_R = np.zeros(n); gm_a = np.zeros(n)
for k in ("TP", "SL", "TIME"):
    msk = er == k
    gm_R[msk] = R[msk].mean(); gm_a[msk] = a[msk].mean()
    p(f"   {k:5s} n={int(msk.sum()):5d}  mean R {R[msk].mean():+.4f}  mean|R| {a[msk].mean():.4f}  sd|R| {a[msk].std():.4f}")
R_comp = gm_R                 # composition only: every trade replaced by its exit-reason mean R
R_mag = R - gm_R              # magnitude only: within-exit-reason deviation
p(f"   var(R)={np.var(R,ddof=1):.4f} = var(comp){np.var(R_comp,ddof=1):.4f} + var(mag){np.var(R_mag,ddof=1):.4f} "
  f"(sum {np.var(R_comp,ddof=1)+np.var(R_mag,ddof=1):.4f})")
r6 = {}
for nm, rr in (("R6a_composition_only", R_comp), ("R6b_magnitude_only", R_mag)):
    tb = table(w_idx, rr, wins)
    r6[nm] = tb
    p(f"   --- target = {nm} ---")
    p(fmt(tb))
# absolute variance removed, so the two parts can be compared on the same scale
p("   absolute variance removed by alignment (var_null_mean - var_aligned):")
abs_rem = {}
for wn in wins:
    row = []
    for K in KS:
        tot = cell(w_idx[K], R, wins[wn]); co = r6["R6a_composition_only"][wn][f"K{K}"]; mg = r6["R6b_magnitude_only"][wn][f"K{K}"]
        dt = tot["var_null_mean"] - tot["var_aligned"]
        dc = co["var_null_mean"] - co["var_aligned"]
        dm = mg["var_null_mean"] - mg["var_aligned"]
        abs_rem[f"{wn}_K{K}"] = {"total": dt, "composition": dc, "magnitude": dm,
                                 "composition_share_pct": 100 * dc / dt if dt else float("nan")}
        row.append(f"K{K}: tot {dt:.5f} comp {dc:.5f} ({100*dc/dt:.0f}%) mag {dm:.5f} ({100*dm/dt:.0f}%)")
    p(f"   {wn:16s} " + " | ".join(row))
r6["abs_removed"] = abs_rem
# R6c: build the predictor from composition only (group-mean |R|), apply to the real R
w_comp = {K: w_from_s(s_index(gm_a, K)) for K in KS}
tb = table(w_comp, R, wins)
r6["R6c_predictor_from_composition_only"] = tb
p("   --- predictor built from exit-reason group-mean |R| only, applied to real R ---")
p(fmt(tb))
sh = [100 * tb[wn][f"K{K}"]["align_pct"] / ref[(wn, K)] for wn in wins for K in KS]
p(f"   share of s-hat reproduced by composition-only predictor: median {np.median(sh):+.1f}%")
r6["R6c_share_median_pct"] = float(np.median(sh))
res["R6_decomposition"] = r6

res["meta"] = {"runtime_sec": round(time.time() - T0, 1)}
save(res, "rf129b_family_cost_placebo", L)
p(f"[done] {res['meta']['runtime_sec']}s")
