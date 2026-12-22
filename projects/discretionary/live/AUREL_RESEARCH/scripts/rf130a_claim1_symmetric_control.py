# -*- coding: utf-8 -*-
"""rf130 / CLAIM-1 attacks A1-A4 (+ censoring of the target).
Target: c130 sec.11 "registered (survived)" = "s_hat predicts P(mfe>=2R) with 25-94x the
incremental R2 of `risk`".  c130 controlled for RAW same-bar log risk_i only, which is exactly
the asymmetric-preprocessing error rf129 (methodology 434, written 3h earlier) flagged.
PRE-REGISTERED in data/rf130_prereg.md.  READ-ONLY.  No orders.  No MT5.  No new scan.
"""
import os, time, json
import numpy as np
import rf130_common as C

T0 = time.time()
rng = np.random.default_rng(C.SEED)
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year = d["R"], d["risk"], d["year"]
MFE, MAE, CL = C.paths(d["tr"])
say(f"[load] n={n} t={time.time()-T0:.1f}s")

K_MAIN, T_MAIN = 250, 2.00
KS = [25, 50, 250]

# ---------- target Y = 1[path reaches T_MAIN]  (exactly c130's construction) ----------
b_TP = np.array([C.first_cross(m, T_MAIN) for m in MFE], np.int64)
Y = (b_TP < C.INF).astype(float)
say(f"[target] Y=1[mfe>={T_MAIN}R] rate={Y[d['ok']].mean():.4f}")

# ---------- predictors ----------
a = np.abs(R)
S = {K: C.trailing_mean(a, K) for K in KS}                 # c130's s_hat
TR = {K: C.trailing_mean(risk, K) for K in KS}             # SAME smoothing applied to `risk`
ma1000 = C.causal_ma(risk, 1000)
risk_dt = risk / ma1000                                    # price-level-detrended risk
TRD = {K: C.trailing_mean(np.nan_to_num(risk_dt, nan=1.0), K) for K in KS}

# ---------- look-ahead asserts (prereg sec.3) ----------
for name, arr, src in (("s_hat", S[K_MAIN], a), ("trail_risk", TR[K_MAIN], risk)):
    for i in rng.choice(np.arange(K_MAIN + 1, n), size=200, replace=False):
        assert abs(arr[i] - src[i - K_MAIN:i].mean()) < 1e-9, f"look-ahead in {name}"
for i in rng.choice(np.arange(2, n), size=200, replace=False):
    assert abs(ma1000[i] - risk[max(0, i - 1000):i].mean()) < 1e-9, "look-ahead in causal_ma"
say("[assert] look-ahead PASS (s_hat / trailing risk / causal MA1000, 200 idx each)")

res = {"meta": {"prereg": "data/rf130_prereg.md", "n": n, "K_MAIN": K_MAIN, "T_MAIN": T_MAIN,
                "target_rate": float(Y[d["ok"]].mean())}}

lrisk = np.log(risk)
lS  = {K: np.log(S[K])  for K in KS}
lTR = {K: np.log(TR[K]) for K in KS}
lTRD = {K: np.log(TRD[K]) for K in KS}

WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))

# ================= 0. SELF-CHECK: reproduce c130 T0/T1/T2 =========================
repro = {}
for lbl, mask in WIN[:2]:
    r = C.inc_r2(Y, [lrisk], lS[K_MAIN], mask)
    repro[lbl] = r
    say(f"[repro c130 {lbl}] R2_risk={r['R2_ctrl']:.5f} inc_s={r['inc_R2']:+.5f} "
        f"coef={r['coef']:+.4f} n={r['n']}")
repro["corr_logrisk_logs_IS"] = float(np.corrcoef(lrisk[d["m_is"]], lS[K_MAIN][d["m_is"]])[0, 1])
say(f"[repro c130] corr(log risk_i, log s_250) IS = {repro['corr_logrisk_logs_IS']:+.4f}")

c130 = json.load(open(os.path.join(C.ROOT, "data", "c130_dispersion_exit.json"), encoding="utf-8"))
ref = c130["T0_T1_T2_predict_Y"]
chk = {k: {"c130_inc": ref[k]["inc_R2_s"], "rf130_inc": repro[k]["inc_R2"],
           "abs_diff": abs(ref[k]["inc_R2_s"] - repro[k]["inc_R2"]),
           "c130_R2risk": ref[k]["R2_risk"], "rf130_R2risk": repro[k]["R2_ctrl"],
           "abs_diff_R2risk": abs(ref[k]["R2_risk"] - repro[k]["R2_ctrl"])} for k in ("IS", "OOS")}
chk["corr"] = {"c130": c130["corr_logrisk_logs_IS"], "rf130": repro["corr_logrisk_logs_IS"],
               "abs_diff": abs(c130["corr_logrisk_logs_IS"] - repro["corr_logrisk_logs_IS"])}
chk["PASS"] = bool(max(chk["IS"]["abs_diff"], chk["OOS"]["abs_diff"],
                       chk["IS"]["abs_diff_R2risk"], chk["OOS"]["abs_diff_R2risk"],
                       chk["corr"]["abs_diff"]) < 1e-4)
res["selfcheck_repro_c130"] = chk
say(f"[selfcheck] reproduces c130 within 1e-4: {chk['PASS']}  "
    f"(max|diff| = {max(chk['IS']['abs_diff'], chk['OOS']['abs_diff'], chk['corr']['abs_diff']):.2e})")

# ================= A1: symmetric preprocessing ====================================
say("\n=== A1  control = trailing risk (SAME K smoothing as s_hat) ===")
A1 = {}
for K in KS:
    A1[f"K{K}"] = {}
    for lbl, mask in WIN:
        raw  = C.inc_r2(Y, [lrisk],   lS[K], mask)       # c130's asymmetric control
        sym  = C.inc_r2(Y, [lTR[K]],  lS[K], mask)       # symmetric control
        rev  = C.inc_r2(Y, [lS[K]],   lTR[K], mask)      # the other direction
        trisk_alone = C.inc_r2(Y, [], lTR[K], mask)
        A1[f"K{K}"][lbl] = {
            "c130_style_inc_s_over_rawrisk": raw["inc_R2"],
            "c130_style_R2_rawrisk": raw["R2_ctrl"],
            "c130_style_ratio": raw["inc_R2"] / raw["R2_ctrl"] if raw["R2_ctrl"] > 0 else None,
            "R2_trailrisk_alone": trisk_alone["inc_R2"],
            "inc_s_over_trailrisk": sym["inc_R2"],
            "coef_s_over_trailrisk": sym["coef"],
            "ratio_sym": sym["inc_R2"] / trisk_alone["inc_R2"] if trisk_alone["inc_R2"] > 0 else None,
            "inc_trailrisk_over_s": rev["inc_R2"],
            "corr_logs_lograwrisk": float(np.corrcoef(lrisk[mask], lS[K][mask])[0, 1]),
            "corr_logs_logtrailrisk": float(np.corrcoef(lTR[K][mask], lS[K][mask])[0, 1]),
            "n": sym["n"]}
        v = A1[f"K{K}"][lbl]
        say(f"  K={K:3d} {lbl:7s} | c130-style: inc_s={v['c130_style_inc_s_over_rawrisk']:+.5f} "
            f"vs R2(raw risk)={v['c130_style_R2_rawrisk']:.5f} (ratio {v['c130_style_ratio']:.1f}x)"
            f" || symmetric: R2(trail risk)={v['R2_trailrisk_alone']:.5f} "
            f"inc_s={v['inc_s_over_trailrisk']:+.5f} (ratio {v['ratio_sym'] if v['ratio_sym'] is None else round(v['ratio_sym'],2)}) "
            f"| rev inc_trailrisk|s={v['inc_trailrisk_over_s']:+.5f} "
            f"| corr raw={v['corr_logs_lograwrisk']:+.3f} trail={v['corr_logs_logtrailrisk']:+.3f}")
res["A1_symmetric_control"] = A1

# ================= A2: detrended risk ============================================
say("\n=== A2  same, but risk detrended by causal MA1000 (price-level trend removed) ===")
A2 = {}
for K in KS:
    A2[f"K{K}"] = {}
    for lbl, mask in WIN:
        symd = C.inc_r2(Y, [lTRD[K]], lS[K], mask)
        alone = C.inc_r2(Y, [], lTRD[K], mask)
        both = C.inc_r2(Y, [lTR[K], lTRD[K]], lS[K], mask)
        A2[f"K{K}"][lbl] = {"R2_trailrisk_dt_alone": alone["inc_R2"],
                            "inc_s_over_trailrisk_dt": symd["inc_R2"],
                            "inc_s_over_both_risk_terms": both["inc_R2"],
                            "ratio": symd["inc_R2"] / alone["inc_R2"] if alone["inc_R2"] > 0 else None}
        v = A2[f"K{K}"][lbl]
        say(f"  K={K:3d} {lbl:7s} | R2(detrended trail risk)={v['R2_trailrisk_dt_alone']:.5f} "
            f"inc_s={v['inc_s_over_trailrisk_dt']:+.5f} | inc_s over BOTH risk terms="
            f"{v['inc_s_over_both_risk_terms']:+.5f}")
res["A2_detrended"] = A2

# ================= A3: shift-null p for the symmetric test =======================
say("\n=== A3  circular-shift null p of inc_R2(s | trailing risk)  [prereg BROKEN trigger 2] ===")
A3 = {}
for K in (25, 250):
    A3[f"K{K}"] = {}
    for lbl, mask in WIN:
        obs_sym = C.inc_r2(Y, [lTR[K]], lS[K], mask)["inc_R2"]
        nulls = C.shift_null_inc_r2(Y, [lTR[K]], lS[K], mask, nperm=600)
        obs_raw = C.inc_r2(Y, [lrisk], lS[K], mask)["inc_R2"]
        nulls_raw = C.shift_null_inc_r2(Y, [lrisk], lS[K], mask, nperm=600)
        A3[f"K{K}"][lbl] = {
            "inc_sym": obs_sym, "p_sym": float((nulls >= obs_sym).mean()),
            "null_mean_sym": float(nulls.mean()),
            "inc_raw": obs_raw, "p_raw": float((nulls_raw >= obs_raw).mean()),
            "null_mean_raw": float(nulls_raw.mean())}
        v = A3[f"K{K}"][lbl]
        say(f"  K={K:3d} {lbl:7s} | c130-style inc={v['inc_raw']:+.5f} p={v['p_raw']:.4f}   ->   "
            f"symmetric inc={v['inc_sym']:+.5f} p={v['p_sym']:.4f} (null mean {v['null_mean_sym']:.5f})")
res["A3_shift_null"] = A3

# ================= A4: placebo containing ZERO realised-R information =============
say("\n=== A4  placebo: swap s_hat for trailing `risk` (no realised R at all), c130's own control ===")
A4 = {}
for K in KS:
    A4[f"K{K}"] = {}
    for lbl, mask in WIN:
        pl = C.inc_r2(Y, [lrisk], lTR[K], mask)     # placebo in c130's exact setup
        sh = C.inc_r2(Y, [lrisk], lS[K], mask)
        A4[f"K{K}"][lbl] = {"inc_placebo_trailrisk": pl["inc_R2"], "inc_s_hat": sh["inc_R2"],
                            "placebo_pct_of_s": 100.0 * pl["inc_R2"] / sh["inc_R2"] if sh["inc_R2"] > 0 else None,
                            "coef_placebo": pl["coef"]}
        v = A4[f"K{K}"][lbl]
        say(f"  K={K:3d} {lbl:7s} | s_hat inc={v['inc_s_hat']:+.5f}  placebo(trail risk) inc="
            f"{v['inc_placebo_trailrisk']:+.5f}  = {v['placebo_pct_of_s']:.1f}% of s_hat")
res["A4_placebo"] = A4

# ================= A1c: the TARGET itself is censored at 49 bars ==================
say("\n=== A1c  target censoring: Y=0 is forced for paths truncated at 49 bars ===")
fp = d["full_path"]
cens = {"frac_hold_gt_cap": float((~fp)[d["ok"]].mean()),
        "Y_rate_fullpath": float(Y[d["ok"] & fp].mean()),
        "Y_rate_truncated": float(Y[d["ok"] & ~fp].mean())}
A1c = {}
for K in (25, 250):
    A1c[f"K{K}"] = {}
    for lbl, mask in WIN:
        m2 = mask & fp
        raw = C.inc_r2(Y, [lrisk], lS[K], m2)
        sym = C.inc_r2(Y, [lTR[K]], lS[K], m2)
        alone = C.inc_r2(Y, [], lTR[K], m2)
        A1c[f"K{K}"][lbl] = {"n": raw["n"], "c130_style_inc": raw["inc_R2"],
                             "c130_style_R2_rawrisk": raw["R2_ctrl"],
                             "R2_trailrisk_alone": alone["inc_R2"],
                             "inc_s_over_trailrisk": sym["inc_R2"]}
        v = A1c[f"K{K}"][lbl]
        say(f"  K={K:3d} {lbl:7s} full-path n={v['n']:5d} | c130-style inc={v['c130_style_inc']:+.5f} "
            f"(R2 raw risk {v['c130_style_R2_rawrisk']:.5f}) | symmetric inc={v['inc_s_over_trailrisk']:+.5f} "
            f"(R2 trail risk {v['R2_trailrisk_alone']:.5f})")
res["A1c_target_censoring"] = dict(cens, cells=A1c)
say(f"  [censoring] frac truncated={cens['frac_hold_gt_cap']:.4f} "
    f"Y rate full-path={cens['Y_rate_fullpath']:.4f} truncated={cens['Y_rate_truncated']:.4f}")

# ================= prereg verdict for CLAIM-1 ====================================
trig1 = bool(A1["K250"]["IS"]["ratio_sym"] is not None and A1["K250"]["IS"]["ratio_sym"] < 1.0)
trig2 = bool(A3["K250"]["OOS"]["p_sym"] >= 0.05)
trig3 = bool(A4["K250"]["OOS"]["placebo_pct_of_s"] is not None
             and A4["K250"]["OOS"]["placebo_pct_of_s"] >= 70.0)
res["CLAIM1_verdict"] = {
    "trigger1_ratio_below_1_IS": trig1,
    "trigger2_OOS_shift_p_ge_05": trig2,
    "trigger3_placebo_ge_70pct": trig3,
    "verdict": "BROKEN" if (trig1 or trig2 or trig3) else "SURVIVED"}
say(f"\n=== CLAIM-1 VERDICT: {res['CLAIM1_verdict']['verdict']} "
    f"(triggers: ratio<1 {trig1} / OOS p>=.05 {trig2} / placebo>=70% {trig3}) ===")

res["meta"]["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "rf130a_claim1", L)
say(f"[done] {res['meta']['runtime_s']}s")
