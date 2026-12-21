# -*- coding: utf-8 -*-
"""rf129c: follow-ups forced by rf129b.
C1  is the circular-shift null CALIBRATED for smooth/trending weights? (deterministic placebos)
C2  trailing `risk` vs s-hat: correlation, incremental R^2, nesting  -> c129 section 4 re-test
C3  is the trailing-risk effect just the 16y gold price-level trend? (detrend)
C4  control for R4: does doubling cost help because of the RISK channel or anything else?"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf129_common import (load, windows, w_from_s, s_index, cell, table, fmt,
                          save, KS, TRIG_SPREAD, CLIP_LO, CLIP_HI, BURNIN)

T0 = time.time(); L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

d = load(); n = d["n"]; R = d["R"]; a = np.abs(R); risk = d["risk"]
wins = windows(d["year"], n)
w_hat = {K: w_from_s(s_index(a, K)) for K in KS}
w_p2 = {K: w_from_s(s_index(risk, K)) for K in KS}
ref = {(wn, K): cell(w_hat[K], R, wins[wn])["align_pct"] for wn in wins for K in KS}
res = {}

# ---------- C1: is the null calibrated for smooth weights? ----------
p("[C1] deterministic weights (ZERO market information) vs the SAME exhaustive-shift null.")
p("     If these 'reduce variance significantly', the null is not calibrated for smooth w.")
t = np.arange(n, dtype=float) / n
det = {
    "ramp_down": np.clip(1.6 - 1.2 * t, CLIP_LO, CLIP_HI),
    "ramp_up":   np.clip(0.4 + 1.2 * t, CLIP_LO, CLIP_HI),
    "sine_3cyc": np.clip(1.0 + 0.45 * np.sin(2 * np.pi * 3 * t), CLIP_LO, CLIP_HI),
}
c1 = {}
for nm, wd in det.items():
    wd = wd.copy(); wd[:BURNIN] = 1.0
    tb = {}
    for wn, mask in wins.items():
        c = cell(wd, R, mask); c.pop("_null_t"); tb[wn] = {"K-": c}
    c1[nm] = tb
    p(f"   {nm:10s} " + " | ".join(
        f"{wn[:12]}: {tb[wn]['K-']['align_pct']:+.2f}% p={tb[wn]['K-']['p']:.4f}" for wn in wins))
res["C1_deterministic_placebo"] = c1
p(f"   corr(w_hat_K50, trade index)   = {np.corrcoef(w_hat[50], t)[0,1]:+.4f}")
p(f"   corr(w_P2risk_K50, trade index)= {np.corrcoef(w_p2[50], t)[0,1]:+.4f}")
res["C1_w_trend_corr"] = {"w_hat_K50": float(np.corrcoef(w_hat[50], t)[0, 1]),
                          "w_P2_K50": float(np.corrcoef(w_p2[50], t)[0, 1])}

# ---------- C2: trailing risk vs s-hat ----------
p("\n[C2] c129 section 4 compared |R| against the CONTEMPORANEOUS risk_i only.")
p("     The fair comparison is the same K-window smoothing applied to risk.")
ev = np.arange(n) >= BURNIN
for K in KS:
    sh = s_index(a, K); sr = s_index(risk, K)
    m = ev & ~np.isnan(sh) & ~np.isnan(sr)
    p(f"   K={K:4d}: corr(log s_hat, log risk_i)      = {np.corrcoef(np.log(sh[m]), np.log(risk[m]))[0,1]:+.4f}  "
      f"(c129 reported +0.228 for K=250)")
    p(f"            corr(log s_hat, log trailing risk)= {np.corrcoef(np.log(sh[m]), np.log(sr[m]))[0,1]:+.4f}")
def r2(y, X):
    X = np.column_stack([np.ones(len(y))] + list(X))
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    return 1 - e.var() / y.var()
K = 250
sh = s_index(a, K); sr = s_index(risk, K)
m = ev & ~np.isnan(sh) & ~np.isnan(sr) & (d["year"] <= 2017)
y = a[m]; lr = np.log(risk[m]); ls = np.log(sh[m]); lt = np.log(sr[m])
tbl = {"log risk_i": r2(y, [lr]), "log s_hat": r2(y, [ls]), "log trailing risk": r2(y, [lt]),
       "risk_i + s_hat": r2(y, [lr, ls]), "trailing risk + s_hat": r2(y, [lt, ls]),
       "risk_i + trailing risk": r2(y, [lr, lt]), "all three": r2(y, [lr, lt, ls])}
p(f"   IS 2010-17 regression of |R| (n={int(m.sum())}), K={K}:")
for k, v in tbl.items():
    p(f"      R^2 {k:24s} = {v:.5f}")
p(f"      incremental R^2 of s_hat OVER trailing risk = {tbl['trailing risk + s_hat']-tbl['log trailing risk']:+.5f}")
p(f"      incremental R^2 of trailing risk OVER s_hat = {tbl['trailing risk + s_hat']-tbl['log s_hat']:+.5f}")
p(f"      (c129 claimed s_hat's incremental R^2 over risk_i = +0.01275 = 8.8x risk_i alone)")
res["C2_regression_IS"] = tbl
res["C2_incremental"] = {"s_hat_over_trailing_risk": float(tbl["trailing risk + s_hat"] - tbl["log trailing risk"]),
                         "trailing_risk_over_s_hat": float(tbl["trailing risk + s_hat"] - tbl["log s_hat"])}

# does s_hat add anything to the VARIANCE statistic once trailing risk is used?
p("\n[C2b] orthogonalise: s_hat regressed on trailing risk, weights rebuilt from the RESIDUAL.")
w_res = {}
for K in KS:
    sh = s_index(a, K); sr = s_index(risk, K)
    mm = ~np.isnan(sh) & ~np.isnan(sr) & (sh > 0) & (sr > 0)
    ls = np.log(sh[mm]); lt = np.log(sr[mm])
    X = np.column_stack([np.ones(mm.sum()), lt])
    b, *_ = np.linalg.lstsq(X, ls, rcond=None)
    resid = np.full(n, np.nan); resid[mm] = np.exp(ls - X @ b)
    w_res[K] = w_from_s(resid)
tb = table(w_res, R, wins)
p(fmt(tb))
sh_pct = [100 * tb[wn][f"K{K}"]["align_pct"] / ref[(wn, K)] for wn in wins for K in KS]
p(f"   share of s-hat's reduction left in the risk-orthogonal residual: median {np.median(sh_pct):+.1f}%")
res["C2b_orthogonal_residual"] = tb
res["C2b_share_median_pct"] = float(np.median(sh_pct))

# ---------- C3: is trailing-risk just the gold price-level trend? ----------
p("\n[C3] gold price level trend: risk is a PRICE-unit stop width over 2010-2026.")
for yr in (2010, 2013, 2016, 2019, 2022, 2025):
    mm = d["year"] == yr
    if mm.sum(): p(f"   {yr}: median risk = {np.median(risk[mm]):7.3f}  (n={int(mm.sum())})")
# detrend: divide risk by a long causal rolling median (K=1000 trades)
KL = 1000
cumr = np.concatenate([[0.0], np.cumsum(risk)])
lvl = np.full(n, np.nan); idx = np.arange(KL, n); lvl[idx] = (cumr[idx] - cumr[idx - KL]) / KL
risk_dt = np.where(np.isnan(lvl), np.nan, risk / lvl)
w_p2dt = {K: w_from_s(s_index(np.nan_to_num(risk_dt, nan=1.0), K)) for K in KS}
tb = table(w_p2dt, R, wins)
p("   trailing DETRENDED risk (risk / causal 1000-trade mean):")
p(fmt(tb))
sh_pct = [100 * tb[wn][f"K{K}"]["align_pct"] / ref[(wn, K)] for wn in wins for K in KS]
p(f"   share of s-hat's reduction reproduced by DETRENDED trailing risk: median {np.median(sh_pct):+.1f}%")
res["C3_detrended_trailing_risk"] = tb
res["C3_share_median_pct"] = float(np.median(sh_pct))

# ---------- C4: control for the cost-doubling result ----------
p("\n[C4] R4 made the effect slightly STRONGER. Is that the risk channel, or anything autocorrelated?")
rng = np.random.default_rng(99)
cost = TRIG_SPREAD / risk
variants = {"real_cost_per_trade": cost, "shuffled_cost": rng.permutation(cost),
            "flat_cost(mean)": np.full(n, cost.mean())}
c4 = {}
for nm, cc in variants.items():
    Rp = R - cc; ap = np.abs(Rp)
    wv = {K: w_from_s(s_index(ap, K)) for K in KS}
    c = cell(wv[25], Rp, wins["OOS_2018_26"]); c.pop("_null_t")
    c4[nm] = c
    p(f"   {nm:22s} OOS_2018_26 K25: {c['align_pct']:+.2f}% p={c['p']:.4f}  (baseline no extra cost: {ref[('OOS_2018_26',25)]:+.2f}%)")
res["C4_cost_control"] = c4

res["meta"] = {"runtime_sec": round(time.time() - T0, 1)}
save(res, "rf129c_null_calibration_risk", L)
p(f"[done] {res['meta']['runtime_sec']}s")
