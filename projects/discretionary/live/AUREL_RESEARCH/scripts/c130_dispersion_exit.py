# -*- coding: utf-8 -*-
"""
cycle130 / H135 - does the dispersion channel s_hat predict EXIT-side quantities,
and does the optimal exit rule switch on it? (first-order value, unlike c129 sizing)
PRE-REGISTERED in data/c130_prereg.md. Read-only. Existing cache only. No scan. No MT5.
"""
import json, os, time, bisect
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c130_dispersion_exit.json")

# ---------- frozen (prereg sec.2) ----------
K_MAIN, K_SWEEP = 250, [50, 100, 250, 500, 1000]
Q_MAIN, Q_SWEEP = 0.50, [0.30, 0.50, 0.70]
T_MAIN, T_SWEEP = 2.00, [1.00, 1.50, 2.00, 3.00]
BURNIN = 1000
IS_Y, OOS_Y, REC_Y = (2010, 2017), (2018, 2026), (2022, 2026)
SL_LVL = 1.00
N_PERM = 2000
SEED = 20261222
rng = np.random.default_rng(SEED)

res = {"meta": {"prereg": "data/c130_prereg.md", "frozen": {
    "K_MAIN": K_MAIN, "K_SWEEP": K_SWEEP, "Q_MAIN": Q_MAIN, "Q_SWEEP": Q_SWEEP,
    "T_MAIN": T_MAIN, "T_SWEEP": T_SWEEP, "BURNIN": BURNIN, "IS": IS_Y,
    "OOS": OOS_Y, "RECENT": REC_Y, "SL_LVL": SL_LVL, "n_perm": N_PERM, "seed": SEED}}}

# ---------- load ----------
d = json.load(open(CACHE, "r", encoding="utf-8"))
tr = d["trades"]; tr.sort(key=lambda t: t["entry_time"])
n = len(tr)
R = np.array([t["R"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
risk = np.array([t["risk"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], int)
a = np.abs(R)
plen = np.array([len(t["mfe"]) for t in tr], int)
res["meta"]["n_trades"] = n
res["meta"]["path_len"] = {"min": int(plen.min()), "max": int(plen.max()), "mean": float(plen.mean())}
res["meta"]["frac_hold_gt_pathcap"] = float((hold > plen.max()).mean())
print(f"[load] n={n} meanR={R.mean():+.4f} mean|R|={a.mean():.4f} "
      f"pathlen<= {plen.max()} frac(hold>cap)={(hold>plen.max()).mean():.3f} t={time.time()-T0:.1f}s")

# ---------- causal dispersion forecast (identical construction to c129) ----------
cum = np.concatenate([[0.0], np.cumsum(a)])
def s_hat(K):
    s = np.full(n, np.nan); idx = np.arange(K, n)
    s[idx] = (cum[idx] - cum[idx - K]) / K
    return s
S = {K: s_hat(K) for K in K_SWEEP}
# look-ahead assert (prereg sec.8)
_s = S[K_MAIN]
for i in rng.choice(np.arange(K_MAIN, n), size=200, replace=False):
    assert abs(_s[i] - a[i - K_MAIN:i].mean()) < 1e-9, "look-ahead in s_hat"
res["meta"]["lookahead_assert"] = "PASS (200 idx, s[i] uses a[i-K..i-1] only)"

def expanding_regime(x, qs):
    """g[i]=1 iff x[i] >= expanding q-quantile of x[<i] (strictly past). NaN-safe."""
    out = {q: np.zeros(n, np.int8) for q in qs}
    seen = []
    for i in range(n):
        xi = x[i]
        if seen and np.isfinite(xi):
            m = len(seen)
            for q in qs:
                j = min(int(q * m), m - 1)
                out[q][i] = 1 if xi >= seen[j] else 0
        if np.isfinite(xi):
            bisect.insort(seen, float(xi))
    return out
G = {K: expanding_regime(S[K], Q_SWEEP) for K in K_SWEEP}
print(f"[regime] built {len(K_SWEEP)}x{len(Q_SWEEP)} t={time.time()-T0:.1f}s")

# ---------- alternative exit rules from cached paths (prereg sec.3) ----------
def first_cross(arr, lvl):
    k = np.searchsorted(arr, lvl)        # running maxima => monotone non-decreasing
    return k if k < len(arr) else 10**9
b_SL = np.empty(n, np.int64); b_TP = {T: np.empty(n, np.int64) for T in T_SWEEP}
for i, t in enumerate(tr):
    mae = np.asarray(t["mae"], float); mfe = np.asarray(t["mfe"], float)
    np.maximum.accumulate(mae, out=mae); np.maximum.accumulate(mfe, out=mfe)
    b_SL[i] = first_cross(mae, SL_LVL)
    for T in T_SWEEP:
        b_TP[T][i] = first_cross(mfe, T)
INF = 10**9
def rule_B(T):
    rb = R.copy()
    tp, sl = b_TP[T], b_SL
    hit_tp = (tp < sl) & (tp < INF)           # TP strictly first  -> +T
    hit_sl = (sl <= tp) & (sl < INF)          # tie -> SL (pessimistic)
    rb[hit_tp] = T; rb[hit_sl] = -1.0
    return rb, hit_tp, hit_sl
RB = {T: rule_B(T)[0] for T in T_SWEEP}
_, _htp, _hsl = rule_B(T_MAIN)
res["rule_B_main"] = {"T": T_MAIN, "frac_TP": float(_htp.mean()), "frac_SL": float(_hsl.mean()),
                      "frac_fallback_to_A": float(1 - _htp.mean() - _hsl.mean()),
                      "frac_differs_from_A": float((np.abs(RB[T_MAIN] - R) > 1e-9).mean())}
print(f"[ruleB] T={T_MAIN} TP={_htp.mean():.3f} SL={_hsl.mean():.3f} "
      f"fallback={1-_htp.mean()-_hsl.mean():.3f} t={time.time()-T0:.1f}s")

# ---------- windows ----------
ok = np.arange(n) >= BURNIN
m_is  = ok & (year >= IS_Y[0])  & (year <= IS_Y[1])
m_oos = ok & (year >= OOS_Y[0]) & (year <= OOS_Y[1])
m_rec = ok & (year >= REC_Y[0]) & (year <= REC_Y[1])
res["meta"]["n_IS"], res["meta"]["n_OOS"], res["meta"]["n_REC"] = \
    int(m_is.sum()), int(m_oos.sum()), int(m_rec.sum())

# ================= T0 / T1 / T2 : does s_hat predict Y = 1[max mfe >= T] ? ==========
Y_ALL = {T: (b_TP[T] < INF).astype(float) for T in T_SWEEP}
lrisk = np.log(risk)

def inc_r2(mask, y, s):
    """R2(risk), R2(risk+s), incremental, and sign of s coefficient."""
    X1 = np.column_stack([np.ones(mask.sum()), lrisk[mask]])
    X2 = np.column_stack([X1, np.log(s[mask])])
    yy = y[mask]; sst = ((yy - yy.mean()) ** 2).sum()
    def ssr(X):
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        r = yy - X @ beta
        return (r * r).sum(), beta
    s1, _ = ssr(X1); s2, b2 = ssr(X2)
    return 1 - s1 / sst, 1 - s2 / sst, (s1 - s2) / sst, float(b2[-1])

def shift_null_inc_r2(mask, y, s, nperm):
    """circular shift of log s within the window (preserves its autocorrelation)."""
    idx = np.where(mask)[0]; m = len(idx)
    yy = y[idx]; ls = np.log(s[idx]); X1 = np.column_stack([np.ones(m), lrisk[idx]])
    sst = ((yy - yy.mean()) ** 2).sum()
    b1, *_ = np.linalg.lstsq(X1, yy, rcond=None); s1 = ((yy - X1 @ b1) ** 2).sum()
    shifts = np.linspace(1, m - 1, min(nperm, m - 1)).astype(int)
    out = np.empty(len(shifts))
    for j, k in enumerate(shifts):
        X2 = np.column_stack([X1, np.roll(ls, k)])
        b2, *_ = np.linalg.lstsq(X2, yy, rcond=None)
        out[j] = (s1 - ((yy - X2 @ b2) ** 2).sum()) / sst
    return out

t_res = {}
for lbl, mask in (("IS", m_is), ("OOS", m_oos)):
    r2a, r2b, inc, coef = inc_r2(mask, Y_ALL[T_MAIN], S[K_MAIN])
    nulls = shift_null_inc_r2(mask, Y_ALL[T_MAIN], S[K_MAIN], N_PERM)
    p = float((nulls >= inc).mean())
    t_res[lbl] = {"R2_risk": r2a, "R2_both": r2b, "inc_R2_s": inc, "coef_log_s": coef,
                  "null_mean": float(nulls.mean()), "null_p95": float(np.percentile(nulls, 95)),
                  "p_shift": p, "n": int(mask.sum())}
    print(f"[T0/T1 {lbl}] R2risk={r2a:.5f} inc_s={inc:+.5f} coef={coef:+.4f} "
          f"p_shift={p:.4f} nullmean={nulls.mean():.5f}")
res["T0_T1_T2_predict_Y"] = t_res
res["T2_verdict"] = bool(t_res["IS"]["inc_R2_s"] > t_res["IS"]["R2_risk"])
res["corr_logrisk_logs_IS"] = float(np.corrcoef(lrisk[m_is], np.log(S[K_MAIN][m_is]))[0, 1])

# ================= T3a : interaction  delta = E[D|low] - E[D|high], shift null ======
def delta_and_null(mask, Dv, g):
    """exhaustive circular shift of the regime indicator within the window (FFT)."""
    idx = np.where(mask)[0]; D = Dv[idx]; gg = g[idx].astype(float); m = len(D)
    n1 = gg.sum(); n0 = m - n1
    if n1 < 50 or n0 < 50:
        return None
    SD = D.sum()
    F = np.fft.rfft(D); Gf = np.fft.rfft(gg)
    corr = np.fft.irfft(F * np.conj(Gf), n=m)      # corr[k] = sum_i D[i]*g[(i+k)%m]
    assert abs(corr[0] - float(D @ gg)) < 1e-6 * max(1.0, abs(float(D @ gg)))
    dist = (SD - corr) / n0 - corr / n1
    obs = dist[0]
    null = dist[1:]
    z = (obs - null.mean()) / null.std(ddof=1)
    return {"delta": float(obs), "null_mean": float(null.mean()), "null_sd": float(null.std(ddof=1)),
            "z": float(z), "p_one_sided": float((null >= obs).mean()), "n": m,
            "n_high": int(n1), "n_low": int(n0), "dist": dist}

D_MAIN = RB[T_MAIN] - R
res["D_desc"] = {"mean_D_all": float(D_MAIN[ok].mean()), "frac_nonzero": float((np.abs(D_MAIN[ok]) > 1e-9).mean())}
g_main = G[K_MAIN][Q_MAIN]
T3a = {}
for lbl, mask in (("IS", m_is), ("OOS", m_oos), ("RECENT", m_rec)):
    r = delta_and_null(mask, D_MAIN, g_main)
    if r: r.pop("dist"); T3a[lbl] = r
    print(f"[T3a {lbl}] delta={T3a[lbl]['delta']:+.4f} nullmean={T3a[lbl]['null_mean']:+.5f} "
          f"z={T3a[lbl]['z']:+.3f} p={T3a[lbl]['p_one_sided']:.4f}")
res["T3a_interaction"] = T3a

# ================= T3b : does rule C beat BOTH fixed rules in mean R ? =============
def rule_C(K, q, T):
    g = G[K][q]
    return np.where(g == 1, R, RB[T])        # high dispersion -> let it run (A); low -> cap (B)
RC_MAIN = rule_C(K_MAIN, Q_MAIN, T_MAIN)
T3b = {}
for lbl, mask in (("IS", m_is), ("OOS", m_oos), ("RECENT", m_rec)):
    mA, mB, mC = R[mask].mean(), RB[T_MAIN][mask].mean(), RC_MAIN[mask].mean()
    sdC = RC_MAIN[mask].std(ddof=1); nn = int(mask.sum())
    T3b[lbl] = {"meanR_A": float(mA), "meanR_B": float(mB), "meanR_C": float(mC),
                "C_minus_best_fixed": float(mC - max(mA, mB)), "n": nn,
                "se_C": float(sdC / np.sqrt(nn)),
                "winrate_A": float((R[mask] > 0).mean()), "winrate_C": float((RC_MAIN[mask] > 0).mean())}
    print(f"[T3b {lbl}] A={mA:+.4f} B={mB:+.4f} C={mC:+.4f} "
          f"C-best={mC-max(mA,mB):+.4f} (seC={sdC/np.sqrt(nn):.4f})")
res["T3b_value"] = T3b

# ================= T4 : selection correction over K x q grid (max-T, OOS) =========
idx_o = np.where(m_oos)[0]; Do = D_MAIN[idx_o]; mo = len(Do); SDo = Do.sum()
Fd = np.fft.rfft(Do)
cells, zmat = [], []
for K in K_SWEEP:
    for q in Q_SWEEP:
        gg = G[K][q][idx_o].astype(float); n1 = gg.sum(); n0 = mo - n1
        if n1 < 50 or n0 < 50: continue
        corr = np.fft.irfft(Fd * np.conj(np.fft.rfft(gg)), n=mo)
        dist = (SDo - corr) / n0 - corr / n1
        null = dist[1:]
        zmat.append((dist - null.mean()) / null.std(ddof=1))
        cells.append({"K": K, "q": q, "delta": float(dist[0]),
                      "z": float((dist[0] - null.mean()) / null.std(ddof=1))})
Z = np.vstack(zmat)                      # cells x shifts (col 0 = observed alignment)
zmax_obs = Z[:, 0].max(); zmax_null = Z[:, 1:].max(axis=0)
res["T4_selection"] = {"cells": cells, "z_max_obs": float(zmax_obs),
                       "p_sel_maxT": float((zmax_null >= zmax_obs).mean()),
                       "best_cell": cells[int(np.argmax(Z[:, 0]))], "n_cells": len(cells)}
print(f"[T4] zmax_obs={zmax_obs:+.3f} p_sel={(zmax_null>=zmax_obs).mean():.4f} "
      f"best={res['T4_selection']['best_cell']}")

# ================= T5 : same interaction conditioned on `risk` (engine channel) ====
G_RISK = expanding_regime(risk, Q_SWEEP)
r5 = delta_and_null(m_oos, D_MAIN, G_RISK[Q_MAIN]); r5.pop("dist")
res["T5_risk_conditioned"] = r5
RC_RISK = np.where(G_RISK[Q_MAIN] == 1, R, RB[T_MAIN])
res["T5_risk_conditioned"]["meanR_C_risk_OOS"] = float(RC_RISK[m_oos].mean())
print(f"[T5 risk-cond OOS] delta={r5['delta']:+.4f} z={r5['z']:+.3f} p={r5['p_one_sided']:.4f}")

# ================= T6 : full-path subset (hold <= path cap) =======================
m_full = m_oos & (hold <= plen.max())
r6 = delta_and_null(m_full, D_MAIN, g_main)
if r6: r6.pop("dist")
res["T6_fullpath_subset"] = r6
res["T6_fullpath_subset"]["frac_of_OOS"] = float(m_full.sum() / m_oos.sum())
print(f"[T6 full-path OOS] n={r6['n']} delta={r6['delta']:+.4f} z={r6['z']:+.3f} p={r6['p_one_sided']:.4f}")

# ================= secondary: T sweep (reported with max-T correction) =============
sec = []
for T in T_SWEEP:
    Dt = RB[T] - R
    r = delta_and_null(m_oos, Dt, g_main)
    if r:
        r.pop("dist")
        RCt = np.where(g_main == 1, R, RB[T])
        r.update({"T": T, "meanR_B_OOS": float(RB[T][m_oos].mean()),
                  "meanR_C_OOS": float(RCt[m_oos].mean())})
        sec.append(r)
        print(f"[sec T={T}] delta={r['delta']:+.4f} z={r['z']:+.3f} "
              f"meanB={r['meanR_B_OOS']:+.4f} meanC={r['meanR_C_OOS']:+.4f}")
res["secondary_T_sweep"] = sec

# ================= verdict (prereg sec.4, frozen) =================================
v = {
 "T0_pass": bool(t_res["IS"]["inc_R2_s"] > 0 and t_res["IS"]["p_shift"] < 0.05),
 "T1_pass": bool(np.sign(t_res["OOS"]["inc_R2_s"]) == np.sign(t_res["IS"]["inc_R2_s"])
                 and t_res["OOS"]["p_shift"] < 0.05),
 "T2_pass": bool(t_res["IS"]["inc_R2_s"] > t_res["IS"]["R2_risk"]),
 "T3a_pass": bool(T3a["OOS"]["z"] > 1.96 and T3a["OOS"]["delta"] > 0),
 "T3b_pass": bool(T3b["OOS"]["C_minus_best_fixed"] > 0 and T3b["RECENT"]["C_minus_best_fixed"] > 0),
 "T4_pass": bool(res["T4_selection"]["p_sel_maxT"] < 0.05),
 "T5_pass": bool(abs(r5["z"]) < abs(T3a["OOS"]["z"])),
 "T6_pass": bool(np.sign(r6["delta"]) == np.sign(T3a["OOS"]["delta"])),
}
v["CONFIRMED"] = bool(v["T0_pass"] and v["T1_pass"] and v["T3a_pass"] and v["T4_pass"] and v["T6_pass"])
v["promotion_candidate"] = bool(v["CONFIRMED"] and v["T3b_pass"] and v["T5_pass"])
v["hits"] = int(sum(v[k] for k in v if k.endswith("_pass")))
res["verdict"] = v
res["meta"]["runtime_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n=== VERDICT ===")
for k, val in v.items(): print(f"  {k}: {val}")
print(f"[done] {res['meta']['runtime_s']}s -> {OUT}")
