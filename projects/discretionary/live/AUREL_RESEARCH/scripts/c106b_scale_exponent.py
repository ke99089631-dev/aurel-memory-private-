# -*- coding: utf-8 -*-
"""
cycle106b -- post-hoc diagnostics of the c106 hold_bars flag (labelled post-hoc, NOT in the prereg family):
 (1) hold in SECONDS from entry_time/exit_time (removes the 15-min quantisation of hold_bars)
 (2) the MECHANICAL first-passage prediction implied by k: E[bars] ~ (b/sigma)^2 -> ratio (k/sqrt(3))^2
 (3) bootstrap CI on the scale factor k and on the implied exponent H = ln k / ln 3
 (4) k measured on `pool` (the detector's own width) as well as on risk
Read-only.
"""
import json, os, math
import numpy as np
from collections import defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
exec(open(os.path.join(LIVE, "AUREL_RESEARCH", "scripts", "c106_scale_invariance.py"),
          encoding="utf-8").read().split("res = {")[0])  # reuse load()/arr()

m5 = [r for r in load("setup_ledger.jsonl")]
m15 = [r for r in load("setup_ledger_15m.jsonl")]
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
# NOTE: exit_time == entry_time means "resolved inside the entry bar" (hold 0), NOT a missing field.
# Filtering on exit_time > entry_time drops 22% of M5 and 41% of M15 and inflates k 1.33 -> 1.61
# (a survivorship cut inside the hold dimension). Keep hold >= 0; report the cut effect separately.
m5o = [r for r in m5 if r["entry_time"] >= t0 and r["exit_time"] >= r["entry_time"]]
m15o = [r for r in m15 if r["entry_time"] >= t0 and r["exit_time"] >= r["entry_time"]]
m5p = [r for r in m5o if r["exit_time"] > r["entry_time"]]
m15p = [r for r in m15o if r["exit_time"] > r["entry_time"]]
res = {"note": "POST-HOC diagnostics, not part of the c106 pre-registered family of 4"}
res["survivorship_cut"] = dict(
    n5_all=len(m5o), n15_all=len(m15o), n5_hold_gt0=len(m5p), n15_hold_gt0=len(m15p),
    k_all=float(np.median(arr(m15o, "risk")) / np.median(arr(m5o, "risk"))),
    k_hold_gt0=float(np.median(arr(m15p, "risk")) / np.median(arr(m5p, "risk"))))
print("(0) survivorship cut: dropping hold==0 removes %d/%d (M5) and %d/%d (M15) and moves "
      "k from %.3f to %.3f -> the pre-registered sample is the ALL one"
      % (len(m5o) - len(m5p), len(m5o), len(m15o) - len(m15p), len(m15o),
         res["survivorship_cut"]["k_all"], res["survivorship_cut"]["k_hold_gt0"]))

# ---- (1) hold in seconds
s5 = np.array([r["exit_time"] - r["entry_time"] for r in m5o], float)
s15 = np.array([r["exit_time"] - r["entry_time"] for r in m15o], float)
ks, pks = stats.ks_2samp(s5, s15)
u, pu = stats.mannwhitneyu(s5, s15, alternative="two-sided")
print(f"(1) hold SECONDS  n={len(s5)}/{len(s15)}  median M5={np.median(s5)/60:.1f} min  "
      f"M15={np.median(s15)/60:.1f} min  mean {np.mean(s5)/60:.1f}/{np.mean(s15)/60:.1f}")
print(f"    KS stat={ks:.3f} p={pks:.4g}   MWU p={pu:.4g}   median ratio={np.median(s15)/np.median(s5):.3f}")
res["hold_seconds"] = dict(n5=len(s5), n15=len(s15),
                           med_min_M5=float(np.median(s5) / 60), med_min_M15=float(np.median(s15) / 60),
                           mean_min_M5=float(np.mean(s5) / 60), mean_min_M15=float(np.mean(s15) / 60),
                           ks=float(ks), ks_p=float(pks), mwu_p=float(pu),
                           median_ratio=float(np.median(s15) / np.median(s5)))
# quantisation check: share of M15 trades with hold_bars<=1
q = np.mean([r["hold_bars"] <= 1 for r in m15o])
q5 = np.mean([r["hold_bars"] <= 1 for r in m5o])
print(f"    quantisation: share hold_bars<=1  M5={q5:.3f}  M15={q:.3f}  "
      f"(if M15 is large, 'median 1 bar' carries almost no information)")
res["hold_seconds"]["share_bars_le1_M5"] = float(q5)
res["hold_seconds"]["share_bars_le1_M15"] = float(q)

# ---- (3) bootstrap k and exponent H
def boot_k(a, b, nd=2000, seed=7):
    rng = np.random.default_rng(seed)
    out = np.empty(nd)
    for i in range(nd):
        out[i] = np.median(rng.choice(b, len(b))) / np.median(rng.choice(a, len(a)))
    return out

for lab, f in (("risk_usd", "risk"), ("pool_usd", "pool")):
    a = np.array([r[f] for r in m5o if r.get(f)], float) if f != "risk" else arr(m5o, "risk")
    b = np.array([r[f] for r in m15o if r.get(f)], float) if f != "risk" else arr(m15o, "risk")
    if len(a) < 10 or len(b) < 10:
        print(f"(4) {lab}: unavailable (n={len(a)}/{len(b)})")
        continue
    kk = np.median(b) / np.median(a)
    bs = boot_k(a, b)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    H = math.log(kk) / math.log(3)
    Hlo, Hhi = math.log(lo) / math.log(3), math.log(hi) / math.log(3)
    print(f"({'3' if f=='risk' else '4'}) k[{lab}]={kk:.3f} 95%CI [{lo:.3f},{hi:.3f}] -> "
          f"H=ln k/ln3 = {H:.3f} CI [{Hlo:.3f},{Hhi:.3f}]  (Brownian H=0.5 -> k=1.732; "
          f"scale-free-in-bars H=0 -> k=1)")
    res[f"k_{lab}"] = dict(k=float(kk), ci=[float(lo), float(hi)], H=H, H_ci=[Hlo, Hhi],
                           excludes_brownian=bool(hi < 1.732), excludes_unity=bool(lo > 1.0))

# ---- (2) mechanical first-passage prediction
k = float(np.median(arr(m15o, "risk")) / np.median(arr(m5o, "risk")))
mech = (k / math.sqrt(3)) ** 2
h5 = np.array([r["hold_bars"] for r in m5o], float)
h15 = np.array([r["hold_bars"] for r in m15o], float)
obs_mean = np.mean(h15) / np.mean(h5)
obs_med = np.median(h15) / max(np.median(h5), 1e-9)
print(f"(2) mechanical E[bars] ratio implied by k and Brownian per-bar vol = (k/sqrt3)^2 = {mech:.3f}")
print(f"    observed hold_bars ratio: mean {obs_mean:.3f}  median {obs_med:.3f}  "
      f"-> {'CONSISTENT with mechanics (hold flag is NOT independent evidence)' if abs(obs_mean-mech)<0.25 else 'NOT explained by mechanics'}")
res["mechanical_hold"] = dict(k=k, predicted_bar_ratio=mech, obs_mean_ratio=float(obs_mean),
                              obs_median_ratio=float(obs_med))

# ---- window stability of k
print("(5) window stability of k[risk]:")
med_t = int(np.median([r["entry_time"] for r in m15o]))
for w, f in (("IS", lambda r: r["entry_time"] < med_t), ("OOS", lambda r: r["entry_time"] >= med_t)):
    a = np.array([r["risk"] for r in m5o if f(r)], float)
    b = np.array([r["risk"] for r in m15o if f(r)], float)
    kk = np.median(b) / np.median(a)
    print(f"    [{w}] n={len(a)}/{len(b)}  k={kk:.3f}  H={math.log(kk)/math.log(3):.3f}")
    res.setdefault("k_by_window", {})[w] = dict(n5=len(a), n15=len(b), k=float(kk),
                                                H=math.log(kk) / math.log(3))

with open(os.path.join(OUT, "c106b_scale_exponent.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("saved -> data/c106b_scale_exponent.json")
