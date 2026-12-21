# -*- coding: utf-8 -*-
"""
cycle129 / H134 - dispersion regime -> inverse-dispersion sizing -> log growth?
PRE-REGISTERED in data/c129_prereg.md. Read-only. Existing cache only. No scan. No MT5.
"""
import json, math, os, sys, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c129_dispersion_sizing.json")

# ---------- frozen parameters (prereg sec.2-4) ----------
K_MAIN   = 250
K_SWEEP  = [50, 100, 250, 500, 1000]
CLIP_LO, CLIP_HI = 0.25, 4.00
BURNIN   = 1000
F_RISK   = 0.01
IS_YEARS  = (2010, 2017)
OOS_YEARS = (2018, 2026)
N_MAXT   = 2000
SEED     = 20261222

rng = np.random.default_rng(SEED)
res = {"meta": {"prereg": "data/c129_prereg.md", "frozen": {
    "K_MAIN": K_MAIN, "K_SWEEP": K_SWEEP, "clip": [CLIP_LO, CLIP_HI],
    "burnin": BURNIN, "f": F_RISK, "IS": IS_YEARS, "OOS": OOS_YEARS,
    "n_maxT": N_MAXT, "seed": SEED}}}

# ---------- load ----------
d = json.load(open(CACHE, "r", encoding="utf-8"))
tr = d["trades"]
tr.sort(key=lambda t: t["entry_time"])
R    = np.array([t["R"] for t in tr], dtype=float)
year = np.array([t["year"] for t in tr], dtype=int)
risk = np.array([t["risk"] for t in tr], dtype=float)
jh   = np.array([t["jh"] for t in tr], dtype=int)
n = len(R)
a = np.abs(R)
res["meta"]["n_trades"] = int(n)
res["meta"]["R_mean"] = float(R.mean())
res["meta"]["absR_mean"] = float(a.mean())
print(f"[load] n={n} meanR={R.mean():+.4f} mean|R|={a.mean():.4f} t={time.time()-T0:.1f}s")

# ---------- causal forecast + weights (prereg sec.2) ----------
cum  = np.concatenate([[0.0], np.cumsum(a)])          # cum[i] = sum a[0..i-1]
def s_hat(K):
    """s[i] = mean(a[i-K .. i-1]); NaN where not enough history. STRICTLY past."""
    s = np.full(n, np.nan)
    idx = np.arange(K, n)
    s[idx] = (cum[idx] - cum[idx - K]) / K
    return s

def weights(K):
    s = s_hat(K)
    # b[i] = expanding mean of s over indices < i  (also strictly past)
    sv = np.nan_to_num(s, nan=0.0)
    valid = (~np.isnan(s)).astype(float)
    csum = np.concatenate([[0.0], np.cumsum(sv)])
    ccnt = np.concatenate([[0.0], np.cumsum(valid)])
    b = np.full(n, np.nan)
    i = np.arange(1, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        b[i] = np.where(ccnt[i] > 0, csum[i] / np.maximum(ccnt[i], 1), np.nan)
    w = np.ones(n)
    ok = (~np.isnan(s)) & (~np.isnan(b)) & (s > 0)
    w[ok] = np.clip(b[ok] / s[ok], CLIP_LO, CLIP_HI)
    w[:BURNIN] = 1.0
    return w, s

# --- look-ahead assert (prereg sec.8): recompute s[i] by brute force on a sample
_s = s_hat(K_MAIN)
for i in rng.choice(np.arange(K_MAIN, n), size=200, replace=False):
    assert abs(_s[i] - a[i - K_MAIN:i].mean()) < 1e-9, "look-ahead in s_hat"
res["meta"]["lookahead_assert"] = "PASS (200 random indices, s[i] uses a[i-K..i-1] only)"

W = {K: weights(K)[0] for K in K_SWEEP}
S_MAIN = _s

# ---------- windows ----------
ev = np.arange(n) >= BURNIN
is_m  = ev & (year >= IS_YEARS[0])  & (year <= IS_YEARS[1])
oos_m = ev & (year >= OOS_YEARS[0]) & (year <= OOS_YEARS[1])
res["meta"]["n_eval"] = {"IS": int(is_m.sum()), "OOS": int(oos_m.sum()),
                         "burnin_dropped": int((~ev).sum())}
print(f"[split] IS={is_m.sum()} OOS={oos_m.sum()} dropped(burnin)={(~ev).sum()}")

def G(w, r):
    return float(np.mean(np.log1p(F_RISK * w * r)))

def stats(mask, K):
    w, r = W[K][mask], R[mask]
    g_dyn, g_con = G(w, r), G(np.ones_like(r), r)
    sh_d = float(np.mean(w * r) / np.std(w * r, ddof=1))
    sh_c = float(np.mean(r) / np.std(r, ddof=1))
    return {"n": int(mask.sum()), "K": K,
            "G_dyn": g_dyn, "G_const": g_con, "dG": g_dyn - g_con,
            "mean_wR": float(np.mean(w * r)), "mean_R": float(np.mean(r)),
            "sd_wR": float(np.std(w * r, ddof=1)), "sd_R": float(np.std(r, ddof=1)),
            "sharpe_dyn": sh_d, "sharpe_const": sh_c,
            "w_mean": float(w.mean()), "w_sd": float(w.std(ddof=1)),
            "w_p05": float(np.percentile(w, 5)), "w_p95": float(np.percentile(w, 95)),
            "clip_lo_frac": float(np.mean(w <= CLIP_LO + 1e-12)),
            "clip_hi_frac": float(np.mean(w >= CLIP_HI - 1e-12))}

# ================= T0 : mechanism gate =================
def lag1(x):
    x = x - x.mean()
    return float(np.dot(x[:-1], x[1:]) / np.dot(x, x))

a_is = a[is_m]
ac_obs = lag1(a_is)
null_ac = np.array([lag1(rng.permutation(a_is)) for _ in range(N_MAXT)])
p_ac = float((np.sum(null_ac >= ac_obs) + 1) / (N_MAXT + 1))
# also: does s_hat(K_MAIN) actually predict |R| out of its own window?
m_ok = is_m & ~np.isnan(S_MAIN)
cc = float(np.corrcoef(S_MAIN[m_ok], a[m_ok])[0, 1])
res["T0"] = {"lag1_autocorr_absR_IS": ac_obs, "perm_p": p_ac,
             "null_mean": float(null_ac.mean()), "null_p95": float(np.percentile(null_ac, 95)),
             "corr_shat250_absR_IS": cc, "n": int(m_ok.sum()),
             "PASS": bool(ac_obs > 0 and p_ac <= 0.05)}
print(f"[T0] lag1|R| IS={ac_obs:+.5f} p={p_ac:.4f} corr(s250,|R|)={cc:+.4f} "
      f"PASS={res['T0']['PASS']}  t={time.time()-T0:.1f}s")

# ================= T1 / T2 =================
res["T1_IS"] = stats(is_m, K_MAIN)
res["T2_OOS"] = stats(oos_m, K_MAIN)
print(f"[T1] IS  dG={res['T1_IS']['dG']:+.3e}  sharpe {res['T1_IS']['sharpe_const']:+.4f}->{res['T1_IS']['sharpe_dyn']:+.4f}")
print(f"[T2] OOS dG={res['T2_OOS']['dG']:+.3e} sharpe {res['T2_OOS']['sharpe_const']:+.4f}->{res['T2_OOS']['sharpe_dyn']:+.4f}")

# exhaustive circular-shift null of w inside OOS (prereg sec.5)
w_o, r_o = W[K_MAIN][oos_m], R[oos_m]
m = len(r_o)
g_con_o = G(np.ones(m), r_o)
dg_obs = G(w_o, r_o) - g_con_o
null = np.empty(m - 1)
for k in range(1, m):
    null[k - 1] = np.mean(np.log1p(F_RISK * np.roll(w_o, k) * r_o)) - g_con_o
p_t2 = float((np.sum(null >= dg_obs) + 1) / (m))
res["T2_OOS"].update({"shift_null_exhaustive": int(m - 1), "p_shift": p_t2,
                      "null_mean": float(null.mean()), "null_sd": float(null.std(ddof=1)),
                      "null_p95": float(np.percentile(null, 95)),
                      "z_vs_null": float((dg_obs - null.mean()) / null.std(ddof=1)),
                      "PASS": bool(dg_obs > 0 and p_t2 <= 0.05)})
print(f"[T2] exhaustive shifts={m-1} p={p_t2:.4f} nullmean={null.mean():+.3e} "
      f"z={res['T2_OOS']['z_vs_null']:+.3f} PASS={res['T2_OOS']['PASS']} t={time.time()-T0:.1f}s")

# ================= T3 : selection-corrected max-T over K sweep =================
shifts = rng.integers(1, m, size=N_MAXT)
obs_by_K, null_by_K = {}, {}
for K in K_SWEEP:
    wk = W[K][oos_m]
    obs_by_K[K] = G(wk, r_o) - g_con_o
    nk = np.empty(N_MAXT)
    for j, sft in enumerate(shifts):
        nk[j] = np.mean(np.log1p(F_RISK * np.roll(wk, int(sft)) * r_o)) - g_con_o
    null_by_K[K] = nk
obs_max = max(obs_by_K.values())
best_K = max(obs_by_K, key=obs_by_K.get)
null_max = np.max(np.vstack([null_by_K[K] for K in K_SWEEP]), axis=0)
p_t3 = float((np.sum(null_max >= obs_max) + 1) / (N_MAXT + 1))
res["T3_sweep"] = {"obs_dG_by_K": {str(K): obs_by_K[K] for K in K_SWEEP},
                   "raw_p_by_K": {str(K): float((np.sum(null_by_K[K] >= obs_by_K[K]) + 1) / (N_MAXT + 1))
                                  for K in K_SWEEP},
                   "best_K": int(best_K), "obs_max": obs_max,
                   "null_max_mean": float(null_max.mean()),
                   "null_max_p95": float(np.percentile(null_max, 95)),
                   "p_selection_corrected": p_t3, "PASS": bool(p_t3 <= 0.05)}
print(f"[T3] bestK={best_K} obsmax={obs_max:+.3e} nullmax_mean={null_max.mean():+.3e} "
      f"p_sel={p_t3:.4f} PASS={res['T3_sweep']['PASS']} t={time.time()-T0:.1f}s")

# ================= T4 : value test - fat tail (prereg sec.7) =================
thr = np.percentile(np.abs(r_o), 99.0)
keep = np.abs(r_o) < thr
dg_trim = G(w_o[keep], r_o[keep]) - G(np.ones(keep.sum()), r_o[keep])
# where does the edge live?
top = ~keep
res["T4_fattail"] = {
    "abs_R_p99_OOS": float(thr), "n_top1pct": int(top.sum()),
    "dG_OOS_trimmed": float(dg_trim), "dG_OOS_full": float(dg_obs),
    "share_dG_from_top1pct": float((dg_obs - dg_trim * keep.mean()) / dg_obs) if dg_obs != 0 else None,
    "corr_w_absR_OOS": float(np.corrcoef(w_o, np.abs(r_o))[0, 1]),
    "mean_w_on_top1pct": float(w_o[top].mean()), "mean_w_rest": float(w_o[keep].mean()),
    "sumR_top1pct": float(r_o[top].sum()), "sumR_all": float(r_o.sum()),
    "sum_wR_top1pct": float((w_o * r_o)[top].sum()), "sum_wR_all": float((w_o * r_o).sum()),
    "PASS": bool(dg_trim > 0)}
print(f"[T4] dG_trimmed={dg_trim:+.3e} (full {dg_obs:+.3e}) corr(w,|R|)={res['T4_fattail']['corr_w_absR_OOS']:+.4f} "
      f"w_on_top1%={w_o[top].mean():.3f} vs rest {w_o[keep].mean():.3f} PASS={res['T4_fattail']['PASS']}")

# ================= T5 : arithmetic R invariance =================
res["T5_arith"] = {"IS_mean_R": res["T1_IS"]["mean_R"], "IS_mean_wR": res["T1_IS"]["mean_wR"],
                   "OOS_mean_R": res["T2_OOS"]["mean_R"], "OOS_mean_wR": res["T2_OOS"]["mean_wR"],
                   "OOS_sd_ratio": res["T2_OOS"]["sd_wR"] / res["T2_OOS"]["sd_R"]}
print(f"[T5] OOS meanR {res['T2_OOS']['mean_R']:+.4f} -> mean wR {res['T2_OOS']['mean_wR']:+.4f} "
      f"(sd ratio {res['T5_arith']['OOS_sd_ratio']:.4f})")

# ================= T6 : overlap with production `risk` =================
mm = is_m & ~np.isnan(S_MAIN) & (risk > 0)
y = a[mm]
lr = np.log(risk[mm]); ls = np.log(S_MAIN[mm])
def ols(X, y):
    X = np.column_stack([np.ones(len(y))] + X)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    yh = X @ beta
    ss = 1 - np.sum((y - yh) ** 2) / np.sum((y - y.mean()) ** 2)
    return beta.tolist(), float(ss)
b1, r2_risk = ols([lr], y)
b2, r2_s    = ols([ls], y)
b3, r2_both = ols([lr, ls], y)
res["T6_overlap"] = {"n": int(mm.sum()), "R2_log_risk": r2_risk, "R2_log_shat": r2_s,
                     "R2_both": r2_both, "incremental_R2_of_shat": r2_both - r2_risk,
                     "beta_both": b3, "corr_logrisk_logshat": float(np.corrcoef(lr, ls)[0, 1])}
print(f"[T6] R2(|R|): risk={r2_risk:.5f} shat={r2_s:.5f} both={r2_both:.5f} "
      f"incr={r2_both - r2_risk:+.5f}")

# ================= supplementary: where does dispersion predictability live =================
# per-trade |R| predictability by horizon + a session-clock check (rf128 lesson 427)
sup = {}
for K in K_SWEEP:
    s = s_hat(K); mk = is_m & ~np.isnan(s)
    sup[f"corr_shat{K}_absR_IS"] = float(np.corrcoef(s[mk], a[mk])[0, 1])
    mk2 = oos_m & ~np.isnan(s)
    sup[f"corr_shat{K}_absR_OOS"] = float(np.corrcoef(s[mk2], a[mk2])[0, 1])
# is the ex-ante dispersion signal just the session clock?
jh_grp = {"jh0_6": (jh >= 0) & (jh <= 6), "jh7_15": (jh >= 7) & (jh <= 15), "jh16_23": jh >= 16}
sup["by_jh"] = {k: {"n": int((oos_m & v).sum()),
                    "mean_absR": float(a[oos_m & v].mean()),
                    "mean_w": float(W[K_MAIN][oos_m & v].mean()),
                    "mean_R": float(R[oos_m & v].mean())} for k, v in jh_grp.items()}
# control: weights built from risk instead of past |R| (does production normalization already do it?)
cumr = np.concatenate([[0.0], np.cumsum(risk)])
sr = np.full(n, np.nan); idx = np.arange(K_MAIN, n)
sr[idx] = (cumr[idx] - cumr[idx - K_MAIN]) / K_MAIN
wr = np.ones(n); ok = ~np.isnan(sr) & (risk > 0)
wr[ok] = np.clip(sr[ok] / risk[ok], CLIP_LO, CLIP_HI); wr[:BURNIN] = 1.0
sup["risk_based_sizing_OOS"] = {"dG": G(wr[oos_m], r_o) - g_con_o,
                                "w_mean": float(wr[oos_m].mean()),
                                "corr_with_absR_weight": float(np.corrcoef(wr[oos_m], w_o)[0, 1])}
res["supplementary"] = sup
print(f"[sup] corr(s250,|R|) OOS={sup['corr_shat250_absR_OOS']:+.4f} | "
      f"risk-based sizing dG_OOS={sup['risk_based_sizing_OOS']['dG']:+.3e}")

# ================= verdict (frozen rule, prereg sec.6) =================
cond = {"T0": res["T0"]["PASS"], "T2": res["T2_OOS"]["PASS"],
        "T3": res["T3_sweep"]["PASS"], "T4": res["T4_fattail"]["PASS"],
        "T1_IS_dG_pos": bool(res["T1_IS"]["dG"] > 0)}
verdict = "CONFIRMED" if (cond["T0"] and cond["T2"] and cond["T3"] and cond["T4"]) else \
          ("INCONCLUSIVE" if cond["T0"] else "NULL (mechanism gate failed)")
res["verdict"] = {"conditions": cond, "verdict": verdict,
                  "hits": int(sum([cond["T0"], cond["T1_IS_dG_pos"], cond["T2"], cond["T3"], cond["T4"]])),
                  "of": 5}
print(f"\n=== VERDICT: {verdict}  (hits {res['verdict']['hits']}/5) ===")
res["meta"]["runtime_sec"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"[done] {OUT}  {res['meta']['runtime_sec']}s")
