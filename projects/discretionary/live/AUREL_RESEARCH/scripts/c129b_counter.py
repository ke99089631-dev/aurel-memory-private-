# -*- coding: utf-8 -*-
"""
cycle129b - the strongest counter-argument AGAINST my own null (prereg sec.7 / charter supp.C).

Claim to attack: "inverse-dispersion sizing yields no log-growth gain" (c129 T2/T3).
Attack 1 (B1): I measured dG at f=0.01, where log1p is ~linear -> the Kelly/variance term is
               numerically crushed by the mean term. The RIGHT statistic for a dispersion
               regime is the SECOND moment. Test Var(wR) directly against the misalignment null.
Attack 2 (B2): f and K were both possibly mis-chosen. Sweep the full grid and pay the
               selection correction (methodology 428) instead of cherry-picking.
Attack 3 (B3): supp.D2 - 16y aggregate dilutes regime. Re-run on the recent window.
Attack 4 (B4): decompose dG into mean-term vs variance-term to show which one the test saw.

POST-HOC by construction. Does NOT change the frozen c129 verdict. Read-only, existing cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c129b_counter.json")

CLIP_LO, CLIP_HI = 0.25, 4.00
BURNIN = 1000
K_GRID = [10, 25, 50, 100, 250, 500, 1000]
F_GRID = [0.01, 0.05, 0.10, 0.25, 0.50]
N_MAXT = 2000
rng = np.random.default_rng(20261222)

d = json.load(open(CACHE, "r", encoding="utf-8"))
tr = sorted(d["trades"], key=lambda t: t["entry_time"])
R = np.array([t["R"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
n = len(R); a = np.abs(R)
cum = np.concatenate([[0.0], np.cumsum(a)])

def weights(K):
    s = np.full(n, np.nan); idx = np.arange(K, n)
    s[idx] = (cum[idx] - cum[idx - K]) / K
    sv = np.nan_to_num(s); vl = (~np.isnan(s)).astype(float)
    cs = np.concatenate([[0.0], np.cumsum(sv)]); cc = np.concatenate([[0.0], np.cumsum(vl)])
    b = np.full(n, np.nan); i = np.arange(1, n)
    b[i] = np.where(cc[i] > 0, cs[i] / np.maximum(cc[i], 1), np.nan)
    w = np.ones(n); ok = (~np.isnan(s)) & (~np.isnan(b)) & (s > 0)
    w[ok] = np.clip(b[ok] / s[ok], CLIP_LO, CLIP_HI); w[:BURNIN] = 1.0
    return w

W = {K: weights(K) for K in K_GRID}
ev = np.arange(n) >= BURNIN
oos = ev & (year >= 2018)
rec = ev & (year >= 2022)
res = {"meta": {"note": "POST-HOC counter-attack on c129's own null. Verdict of c129 unchanged.",
                "n_oos": int(oos.sum()), "n_recent": int(rec.sum()),
                "K_GRID": K_GRID, "F_GRID": F_GRID, "n_maxT": N_MAXT}}

# ---------- B1: pure second-moment test (exhaustive shift null) ----------
def b1(mask, K):
    w, r = W[K][mask], R[mask]; m = len(r)
    v_con = float(np.var(r, ddof=1)); v_obs = float(np.var(w * r, ddof=1))
    null = np.empty(m - 1)
    for k in range(1, m):
        null[k - 1] = np.var(np.roll(w, k) * r, ddof=1)
    # lower variance is "better" -> p = P(null <= obs)
    p = float((np.sum(null <= v_obs) + 1) / m)
    return {"n": m, "K": K, "var_const": v_con, "var_aligned": v_obs,
            "var_null_mean": float(null.mean()), "var_null_p05": float(np.percentile(null, 5)),
            "ratio_aligned_vs_const": v_obs / v_con,
            "ratio_aligned_vs_nullmean": v_obs / float(null.mean()),
            "p_shift_exhaustive": p, "shifts": m - 1,
            "z": float((v_obs - null.mean()) / null.std(ddof=1)),
            "BEATS_MISALIGNED": bool(p <= 0.05)}
res["B1_variance_OOS_K250"] = b1(oos, 250)
res["B1_variance_OOS_K50"] = b1(oos, 50)
print(f"[B1] K250 OOS var: const={res['B1_variance_OOS_K250']['var_const']:.4f} "
      f"aligned={res['B1_variance_OOS_K250']['var_aligned']:.4f} "
      f"nullmean={res['B1_variance_OOS_K250']['var_null_mean']:.4f} "
      f"p={res['B1_variance_OOS_K250']['p_shift_exhaustive']:.4f} "
      f"z={res['B1_variance_OOS_K250']['z']:+.2f}  t={time.time()-T0:.1f}s")
print(f"[B1] K50  OOS p={res['B1_variance_OOS_K50']['p_shift_exhaustive']:.4f} "
      f"z={res['B1_variance_OOS_K50']['z']:+.2f} ratio_vs_null={res['B1_variance_OOS_K50']['ratio_aligned_vs_nullmean']:.4f}")

# ---------- B2: full (K x f) grid with ONE shared max-T null ----------
r_o = R[oos]; m = len(r_o)
shifts = rng.integers(1, m, size=N_MAXT)
obs = {}; nulls = {}
for K in K_GRID:
    wk = W[K][oos]
    rolled = None
    for f in F_GRID:
        obs[(K, f)] = float(np.mean(np.log1p(f * wk * r_o)) - np.mean(np.log1p(f * r_o)))
    nk = {f: np.empty(N_MAXT) for f in F_GRID}
    for j, s in enumerate(shifts):
        ws = np.roll(wk, int(s))
        for f in F_GRID:
            nk[f][j] = np.mean(np.log1p(f * ws * r_o)) - np.mean(np.log1p(f * r_o))
    for f in F_GRID:
        nulls[(K, f)] = nk[f]
cells = list(obs.keys())
obs_max = max(obs.values()); best = max(obs, key=obs.get)
null_max = np.max(np.vstack([nulls[c] for c in cells]), axis=0)
p_sel = float((np.sum(null_max >= obs_max) + 1) / (N_MAXT + 1))
res["B2_grid"] = {
    "obs_dG": {f"K{K}_f{f}": obs[(K, f)] for (K, f) in cells},
    "raw_p": {f"K{K}_f{f}": float((np.sum(nulls[(K, f)] >= obs[(K, f)]) + 1) / (N_MAXT + 1))
              for (K, f) in cells},
    "n_cells": len(cells), "best_cell": f"K{best[0]}_f{best[1]}", "obs_max": obs_max,
    "null_max_mean": float(null_max.mean()), "null_max_p95": float(np.percentile(null_max, 95)),
    "p_selection_corrected": p_sel,
    "n_cells_with_dG_above_own_null_mean": int(sum(
        1 for c in cells if obs[c] > nulls[c].mean())),
    "SURVIVES": bool(p_sel <= 0.05)}
print(f"[B2] grid {len(cells)} cells best={res['B2_grid']['best_cell']} obsmax={obs_max:+.4e} "
      f"nullmax_mean={null_max.mean():+.4e} p_sel={p_sel:.4f} "
      f"cells_above_own_nullmean={res['B2_grid']['n_cells_with_dG_above_own_null_mean']}/{len(cells)} "
      f"t={time.time()-T0:.1f}s")

# ---------- B3: recent regime (supp. D2) ----------
def b3(mask, K, f):
    w, r = W[K][mask], R[mask]; mm = len(r)
    g = float(np.mean(np.log1p(f * w * r)) - np.mean(np.log1p(f * r)))
    null = np.empty(mm - 1)
    for k in range(1, mm):
        null[k - 1] = np.mean(np.log1p(f * np.roll(w, k) * r)) - np.mean(np.log1p(f * r))
    return {"n": mm, "K": K, "f": f, "dG": g, "null_mean": float(null.mean()),
            "p": float((np.sum(null >= g) + 1) / mm),
            "z": float((g - null.mean()) / null.std(ddof=1)),
            "mean_R": float(r.mean()), "var_ratio": float(np.var(w * r, ddof=1) / np.var(r, ddof=1))}
res["B3_recent_2022_26"] = {"f0.01": b3(rec, 250, 0.01), "f0.25": b3(rec, 250, 0.25)}
for k, v in res["B3_recent_2022_26"].items():
    print(f"[B3] 2022-26 {k}: n={v['n']} meanR={v['mean_R']:+.4f} dG={v['dG']:+.4e} "
          f"nullmean={v['null_mean']:+.4e} z={v['z']:+.2f} p={v['p']:.4f}")

# ---------- B4: which term did the test actually see? ----------
w_o = W[250][oos]
dec = {}
for f in F_GRID:
    mean_term = f * (float(np.mean(w_o * r_o)) - float(np.mean(r_o)))
    var_term = -(f ** 2 / 2.0) * (float(np.mean((w_o * r_o) ** 2)) - float(np.mean(r_o ** 2)))
    dec[str(f)] = {"mean_term": mean_term, "var_term": var_term,
                   "exact_dG": obs[(250, f)],
                   "abs_ratio_mean_over_var": abs(mean_term) / abs(var_term) if var_term else None}
res["B4_decomposition_K250_OOS"] = dec
for f in F_GRID:
    v = dec[str(f)]
    print(f"[B4] f={f}: mean_term={v['mean_term']:+.4e} var_term={v['var_term']:+.4e} "
          f"|mean/var|={v['abs_ratio_mean_over_var']:.2f} exact_dG={v['exact_dG']:+.4e}")

res["meta"]["runtime_sec"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"[done] {OUT} {res['meta']['runtime_sec']}s")
