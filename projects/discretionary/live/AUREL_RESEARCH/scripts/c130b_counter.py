# -*- coding: utf-8 -*-
"""
cycle130b - attack the BY-PRODUCT of c130: "fixed TP cap (rule B) beats the production
exit (rule A) in mean R in every window". Before writing that down, break it.
Also: audit the backlog claim "hold>49 is 92.1% of trades" (c130 measured 23.4%).
Read-only, existing cache only.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
OUT = os.path.join(ROOT, "data", "c130b_counter.json")
SL_LVL, BURNIN, SEED = 1.00, 1000, 20261222
rng = np.random.default_rng(SEED)
res = {"meta": {"prereg": "data/c130_prereg.md (sec.7 counter-argument)"}}

d = json.load(open(CACHE, "r", encoding="utf-8")); tr = d["trades"]
tr.sort(key=lambda t: t["entry_time"]); n = len(tr)
R = np.array([t["R"] for t in tr], float)
year = np.array([t["year"] for t in tr], int)
hold = np.array([t["hold"] for t in tr], int)
exr = np.array([t["exit_reason"] for t in tr])
plen = np.array([len(t["mfe"]) for t in tr], int)
INF = 10**9

# ---------- A0: cache-coverage audit (backlog said hold>49 = 92.1%) ----------
res["A0_cache_coverage"] = {
    "n": n, "path_cap": int(plen.max()),
    "frac_hold_gt_49": float((hold > 49).mean()),
    "frac_plen_lt_hold": float((plen < hold).mean()),
    "plen_equals_min_hold_49": float((plen == np.minimum(hold, 49)).mean()),
    "frac_hold_gt_49_among_TIME": float((hold[exr == "TIME"] > 49).mean()),
    "frac_hold_gt_49_among_TP": float((hold[exr == "TP"] > 49).mean()),
    "frac_hold_gt_49_among_SL": float((hold[exr == "SL"] > 49).mean()),
    "mean_hold": float(hold.mean()), "median_hold": float(np.median(hold)),
    "backlog_claim": "92.1% (cycle128 needs-cache item) -> CHECK"}
print("[A0]", json.dumps(res["A0_cache_coverage"], ensure_ascii=False))

# ---------- rebuild crossing bars ----------
b_SL = np.empty(n, np.int64)
MFE = []
for i, t in enumerate(tr):
    mae = np.asarray(t["mae"], float); mfe = np.asarray(t["mfe"], float)
    np.maximum.accumulate(mae, out=mae); np.maximum.accumulate(mfe, out=mfe)
    k = np.searchsorted(mae, SL_LVL); b_SL[i] = k if k < len(mae) else INF
    MFE.append(mfe)
def b_tp(T):
    out = np.empty(n, np.int64)
    for i, mfe in enumerate(MFE):
        k = np.searchsorted(mfe, T); out[i] = k if k < len(mfe) else INF
    return out
def rule_B(T):
    tp = b_tp(T); rb = R.copy()
    htp = (tp < b_SL) & (tp < INF); hsl = (b_SL <= tp) & (b_SL < INF)
    rb[htp] = T; rb[hsl] = -1.0
    return rb, htp, hsl

ok = np.arange(n) >= BURNIN
W = {"IS": ok & (year <= 2017), "OOS": ok & (year >= 2018),
     "RECENT": ok & (year >= 2022), "ALL": ok}

# ---------- A1: is the SL branch an artifact? (does mae>=1 mean the engine stopped?) ----------
sl_in_path = b_SL < INF
res["A1_SL_branch_consistency"] = {
    "frac_mae_ge_1_in_path": float(sl_in_path.mean()),
    "P(exit=SL | mae>=1 in path)": float((exr[sl_in_path] == "SL").mean()),
    "P(mae>=1 in path | exit=SL)": float(sl_in_path[exr == "SL"].mean()),
    "mean_actual_R_when_mae_ge_1": float(R[sl_in_path].mean()),
    "frac_actual_R_gt0_when_mae_ge_1": float((R[sl_in_path] > 0).mean()),
    "min_R_in_ledger": float(R.min()),
    "n_winners_killed_by_B": int(((R > 0) & sl_in_path).sum())}
print("[A1]", json.dumps(res["A1_SL_branch_consistency"], ensure_ascii=False))

# ---------- A2: fine T sweep, IS vs OOS -> is "B beats A" just T-selection? ----------
TS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0]
sweep = []
for T in TS:
    rb, htp, hsl = rule_B(T)
    row = {"T": T, "frac_TP": float(htp[ok].mean()), "frac_SL": float(hsl[ok].mean())}
    for lbl, m in W.items():
        row[f"meanB_{lbl}"] = float(rb[m].mean())
        row[f"dmean_{lbl}"] = float((rb - R)[m].mean())
    sweep.append(row)
    print(f"[A2 T={T:4}] IS d={row['dmean_IS']:+.4f} OOS d={row['dmean_OOS']:+.4f} "
          f"REC d={row['dmean_RECENT']:+.4f} fracTP={row['frac_TP']:.3f}")
res["A2_T_sweep"] = sweep
is_arg = max(sweep, key=lambda r: r["dmean_IS"])["T"]
oos_arg = max(sweep, key=lambda r: r["dmean_OOS"])["T"]
res["A2_argmax"] = {"IS": is_arg, "OOS": oos_arg, "agree": bool(is_arg == oos_arg)}

# ---------- A3: paired significance of D = R_B - R_A (stationary block bootstrap) ----
def block_boot(x, nboot=4000, mean_block=50):
    m = len(x); p = 1.0 / mean_block; out = np.empty(nboot)
    for b in range(nboot):
        idx = np.empty(m, np.int64); i = rng.integers(0, m)
        for j in range(m):
            idx[j] = i
            i = rng.integers(0, m) if rng.random() < p else (i + 1) % m
        out[b] = x[idx].mean()
    return out
A3 = {}
for T in (1.0, 2.0):
    rb, _, _ = rule_B(T); D = rb - R
    for lbl in ("IS", "OOS", "RECENT"):
        x = D[W[lbl]]
        bs = block_boot(x, nboot=1500)
        A3[f"T{T}_{lbl}"] = {"mean_D": float(x.mean()), "boot_sd": float(bs.std(ddof=1)),
                             "z": float(x.mean() / bs.std(ddof=1)),
                             "p_two_sided": float(2 * min((bs <= 0).mean(), (bs >= 0).mean())),
                             "n": int(len(x))}
        print(f"[A3 T={T} {lbl}] mean_D={x.mean():+.4f} z={x.mean()/bs.std(ddof=1):+.2f} "
              f"p={A3[f'T{T}_{lbl}']['p_two_sided']:.4f}")
res["A3_paired_bootstrap"] = A3

# ---------- A4: where does the gain come from? decomposition + fat-tail dependence ----
A4 = {}
for T in (1.0, 2.0):
    rb, htp, hsl = rule_B(T); D = rb - R; m = W["OOS"]
    fb = ~(htp | hsl)
    A4[f"T{T}"] = {
        "contrib_TPbranch": float((D * htp)[m].sum() / m.sum()),
        "contrib_SLbranch": float((D * hsl)[m].sum() / m.sum()),
        "contrib_fallback": float((D * fb)[m].sum() / m.sum()),
        "n_TP": int(htp[m].sum()), "n_SL": int(hsl[m].sum()),
        "mean_actualR_on_TPbranch": float(R[m & htp].mean()),
        "mean_actualR_on_SLbranch": float(R[m & hsl].mean()),
        "top1pct_share_of_gain": None}
    dm = D[m]; thr = np.percentile(np.abs(dm), 99)
    A4[f"T{T}"]["top1pct_share_of_gain"] = float(dm[np.abs(dm) >= thr].sum() / dm.sum()) if dm.sum() != 0 else None
    A4[f"T{T}"]["mean_D_trimmed5pct"] = float(np.mean(np.sort(dm)[int(.05*len(dm)):int(.95*len(dm))]))
    print(f"[A4 T={T}] TP={A4[f'T{T}']['contrib_TPbranch']:+.4f} "
          f"SL={A4[f'T{T}']['contrib_SLbranch']:+.4f} fb={A4[f'T{T}']['contrib_fallback']:+.4f} "
          f"top1%share={A4[f'T{T}']['top1pct_share_of_gain']:.3f} "
          f"trimmed={A4[f'T{T}']['mean_D_trimmed5pct']:+.4f}")
res["A4_decomposition"] = A4

# ---------- A5: year-by-year stability of mean D (T=2) ----------
rb2, _, _ = rule_B(2.0); D2 = rb2 - R
yrs = sorted(set(year[ok].tolist()))
res["A5_by_year"] = [{"year": int(y), "n": int(((year == y) & ok).sum()),
                      "mean_D": float(D2[(year == y) & ok].mean()),
                      "mean_A": float(R[(year == y) & ok].mean()),
                      "mean_B": float(rb2[(year == y) & ok].mean())} for y in yrs]
pos = sum(1 for r in res["A5_by_year"] if r["mean_D"] > 0)
res["A5_frac_years_positive"] = pos / len(yrs)
print(f"[A5] years with mean_D>0: {pos}/{len(yrs)}")

# ---------- A6: the censoring attack - redo on hold<=49 only (full path known) ----
sub = ok & (hold <= 49)
A6 = {}
for T in (1.0, 2.0):
    rb, _, _ = rule_B(T); D = rb - R
    for lbl in ("OOS", "RECENT"):
        m = W[lbl] & sub
        A6[f"T{T}_{lbl}"] = {"n": int(m.sum()), "mean_D": float(D[m].mean()),
                             "mean_A": float(R[m].mean()), "mean_B": float(rb[m].mean())}
    print(f"[A6 T={T}] OOS-full n={A6[f'T{T}_OOS']['n']} mean_D={A6[f'T{T}_OOS']['mean_D']:+.4f}")
res["A6_fullpath_only"] = A6

# ---------- A7: cost attack - charge spread on the new TP fill ----------
# production exit already pays its own cost inside R; rule B replaces it with a limit at T.
# charge an extra c (in R units) on EVERY trade whose exit rule B changed.
rb2, htp2, hsl2 = rule_B(2.0); D2 = rb2 - R
changed = (htp2 | hsl2)
A7 = {}
for c in (0.0, 0.02, 0.05, 0.10):
    for lbl in ("OOS", "RECENT"):
        m = W[lbl]
        A7[f"c{c}_{lbl}"] = float((D2 - c * changed)[m].mean())
res["A7_cost"] = A7
print("[A7]", json.dumps(A7))

res["meta"]["runtime_s"] = round(time.time() - T0, 1)
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"[done] {res['meta']['runtime_s']}s -> {OUT}")
