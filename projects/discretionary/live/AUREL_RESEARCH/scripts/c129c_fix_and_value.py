# -*- coding: utf-8 -*-
"""
cycle129c - (1) repair the NaN artifact in c129b/B2, (2) the sharpest form of the test,
            (3) translate the surviving effect into an operational number.

C0  bankruptcy bound: min(R) = -1.0 exactly and CLIP_HI = 4 => 1 + f*w*R > 0 requires f < 0.25.
    c129b used f=0.5 -> log1p(<-1) = NaN -> np.max propagated NaN -> p_sel=0.0005 was an ARTIFACT.
    RETRACTED. Re-run on the safe grid.
C1  (K x f) grid, f < 0.25 only, shared max-T null, selection-corrected p (methodology 428).
C2  THE SHARP TEST: aligned w vs a LEVERAGE-MATCHED constant (w == mean(w_aligned)).
    c129b/B1 showed aligned w cuts OOS variance 1.258 -> 1.117, but the misalignment null also
    cuts it to 1.153 -- because mean(w) < 1 is just DELEVERAGING, not information.
    Matching leverage isolates the part that is actually information.
C3  value: alignment-attributable log-growth per YEAR at sane risk fractions.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "c129c_fix_and_value.json")
CLIP_LO, CLIP_HI, BURNIN = 0.25, 4.00, 1000
K_GRID = [10, 25, 50, 100, 250, 500, 1000]
F_SAFE = [0.01, 0.02, 0.05, 0.10, 0.15, 0.20]
N_MAXT = 2000
rng = np.random.default_rng(20261222)

d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json"), "r", encoding="utf-8"))
tr = sorted(d["trades"], key=lambda t: t["entry_time"])
R = np.array([t["R"] for t in tr], float)
et = np.array([t["entry_time"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
n = len(R); a = np.abs(R); cum = np.concatenate([[0.0], np.cumsum(a)])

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
oos = (np.arange(n) >= BURNIN) & (year >= 2018)
r_o = R[oos]; m = len(r_o)
res = {"C0_bankruptcy_bound": {
    "min_R": float(R.min()), "clip_hi": CLIP_HI,
    "f_must_be_below": float(1.0 / (CLIP_HI * abs(R.min()))),
    "c129b_B2_RETRACTED": "f=0.5 produced log1p(1+f*w*R)=NaN at K10; np.max propagated NaN so "
                          "p_sel=0.0005 was an artifact, NOT a result. Superseded by C1 below.",
    "note": "the Kelly/variance term only outweighs the mean term for f>=~0.05 (c129b/B4), "
            "but f<0.25 is forced by the stop. The testable window is f in [0.05,0.25)."}}
print(f"[C0] minR={R.min()} -> f must be < {1.0/(CLIP_HI*abs(R.min())):.3f}; c129b B2 RETRACTED (NaN)")

# ---------- C1: safe grid, shared max-T ----------
shifts = rng.integers(1, m, size=N_MAXT)
obs, nulls = {}, {}
for K in K_GRID:
    wk = W[K][oos]
    base = {f: float(np.mean(np.log1p(f * r_o))) for f in F_SAFE}
    for f in F_SAFE:
        obs[(K, f)] = float(np.mean(np.log1p(f * wk * r_o))) - base[f]
    nk = {f: np.empty(N_MAXT) for f in F_SAFE}
    for j, s in enumerate(shifts):
        ws = np.roll(wk, int(s))
        for f in F_SAFE:
            nk[f][j] = float(np.mean(np.log1p(f * ws * r_o))) - base[f]
    for f in F_SAFE:
        nulls[(K, f)] = nk[f]
cells = list(obs.keys())
assert all(np.isfinite(obs[c]) and np.isfinite(nulls[c]).all() for c in cells), "non-finite survived"
obs_max = max(obs.values()); best = max(obs, key=obs.get)
null_max = np.max(np.vstack([nulls[c] for c in cells]), axis=0)
p_sel = float((np.sum(null_max >= obs_max) + 1) / (N_MAXT + 1))
raw_p = {c: float((np.sum(nulls[c] >= obs[c]) + 1) / (N_MAXT + 1)) for c in cells}
n_raw_sig = sum(1 for c in cells if raw_p[c] <= 0.05)
res["C1_safe_grid"] = {
    "n_cells": len(cells), "all_finite": True,
    "best_cell": f"K{best[0]}_f{best[1]}", "obs_max": obs_max,
    "null_max_mean": float(null_max.mean()), "null_max_p95": float(np.percentile(null_max, 95)),
    "p_selection_corrected": p_sel,
    "n_cells_raw_p_le_05": n_raw_sig, "expected_by_chance": round(0.05 * len(cells), 2),
    "raw_p": {f"K{K}_f{f}": raw_p[(K, f)] for (K, f) in cells},
    "obs_dG": {f"K{K}_f{f}": obs[(K, f)] for (K, f) in cells},
    "SURVIVES": bool(p_sel <= 0.05)}
print(f"[C1] {len(cells)} cells best={res['C1_safe_grid']['best_cell']} obsmax={obs_max:+.4e} "
      f"nullmax_mean={null_max.mean():+.4e} p_sel={p_sel:.4f} "
      f"raw_sig={n_raw_sig} (chance {0.05*len(cells):.1f})  t={time.time()-T0:.1f}s")

# ---------- C2: THE SHARP TEST - leverage-matched baseline ----------
def sharp(K):
    w = W[K][oos]; wbar = float(w.mean())
    wn = w / wbar                       # unit-mean aligned weights: pure information, zero leverage
    v_flat = float(np.var(r_o, ddof=1))
    v_al = float(np.var(wn * r_o, ddof=1))
    null = np.empty(m - 1)
    for k in range(1, m):
        null[k - 1] = np.var((np.roll(w, k) / wbar) * r_o, ddof=1)
    p = float((np.sum(null <= v_al) + 1) / m)
    out = {"K": K, "w_mean_raw": wbar, "var_flat": v_flat, "var_aligned_levmatched": v_al,
           "var_null_mean": float(null.mean()), "var_null_p05": float(np.percentile(null, 5)),
           "var_reduction_vs_flat_pct": 100 * (1 - v_al / v_flat),
           "var_reduction_attributable_to_ALIGNMENT_pct": 100 * (1 - v_al / float(null.mean())),
           "p_shift_exhaustive": p, "z": float((v_al - null.mean()) / null.std(ddof=1)),
           "shifts": m - 1}
    # log-growth at sane f, leverage matched (mean weight == 1 both sides)
    for f in (0.01, 0.02):
        g_al = float(np.mean(np.log1p(f * wn * r_o)))
        g_flat = float(np.mean(np.log1p(f * r_o)))
        gn = np.array([float(np.mean(np.log1p(f * (np.roll(w, int(s)) / wbar) * r_o)))
                       for s in shifts])
        out[f"f{f}"] = {"dG_vs_flat": g_al - g_flat,
                        "dG_vs_misaligned_mean": g_al - float(gn.mean()),
                        "p_vs_misaligned": float((np.sum(gn >= g_al) + 1) / (N_MAXT + 1))}
    return out
res["C2_sharp_levmatched"] = {f"K{K}": sharp(K) for K in (25, 50, 250)}
for k, v in res["C2_sharp_levmatched"].items():
    print(f"[C2] {k} lev-matched: var {v['var_flat']:.4f}->{v['var_aligned_levmatched']:.4f} "
          f"(null {v['var_null_mean']:.4f}) alignment-attributable {v['var_reduction_attributable_to_ALIGNMENT_pct']:+.2f}% "
          f"p={v['p_shift_exhaustive']:.4f} z={v['z']:+.2f} | f=0.01 dG_vs_misal="
          f"{v['f0.01']['dG_vs_misaligned_mean']:+.2e} p={v['f0.01']['p_vs_misaligned']:.4f}")

# ---------- C3: operational value ----------
yrs = (et[oos].max() - et[oos].min()) / (365.25 * 86400)
tpy = m / yrs
best_c2 = max(res["C2_sharp_levmatched"].values(),
              key=lambda v: v["var_reduction_attributable_to_ALIGNMENT_pct"])
res["C3_value"] = {"oos_years": float(yrs), "trades_per_year": float(tpy),
                   "basis": f"K{best_c2['K']} leverage-matched"}
for f in (0.01, 0.02):
    dvar_align = best_c2["var_null_mean"] - best_c2["var_aligned_levmatched"]
    res["C3_value"][f"f{f}"] = {
        "logG_gain_per_trade_from_alignment_2ndorder": (f ** 2 / 2) * dvar_align,
        "logG_gain_per_YEAR_pct": 100 * (f ** 2 / 2) * dvar_align * tpy,
        "exact_dG_vs_misaligned_per_trade": best_c2[f"f{f}"]["dG_vs_misaligned_mean"],
        "exact_per_YEAR_pct": 100 * best_c2[f"f{f}"]["dG_vs_misaligned_mean"] * tpy}
    v = res["C3_value"][f"f{f}"]
    print(f"[C3] f={f}: alignment-attributable log-growth {v['exact_per_YEAR_pct']:+.3f}%/yr "
          f"(2nd-order approx {v['logG_gain_per_YEAR_pct']:+.3f}%/yr), {tpy:.0f} trades/yr")

res["meta"] = {"runtime_sec": round(time.time() - T0, 1), "n_oos": int(m)}
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"[done] {OUT} {res['meta']['runtime_sec']}s")
