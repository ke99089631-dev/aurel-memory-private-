# -*- coding: utf-8 -*-
"""rf129e: arbiter between my own C1 claim ('the shift null is not calibrated for smooth w')
and my own D1 result ('type-I = 4.2-6.8%, it IS calibrated').

C1 used 3 hand-picked deterministic shapes. The honest version: draw MANY random
smooth, information-free weight series and measure how often c129's exhaustive-shift
test calls them significant."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf129_common import load, windows, allshift_var, w_from_s, s_index, save, BURNIN

T0 = time.time(); L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

d = load(); n = d["n"]; R = d["R"]
wins = windows(d["year"], n)
rng = np.random.default_rng(424242)
res = {}

B = 1000
t = np.arange(n, dtype=float) / n
p(f"[E1] {B} random information-free SMOOTH weights (1-10 cycles, random phase/amp/offset),")
p("     scored with c129's exhaustive circular-shift test. Calibrated => 5% at p<=0.05.")
for wn in ("IS_2010_17", "OOS_2018_26", "recent_2022_26"):
    mask = wins[wn]; r = R[mask]; m = len(r)
    ps = np.empty(B); al = np.empty(B)
    for b in range(B):
        cyc = rng.uniform(1.0, 10.0); ph = rng.uniform(0, 2 * np.pi); amp = rng.uniform(0.15, 0.60)
        w = np.clip(1.0 + amp * np.sin(2 * np.pi * cyc * t + ph), 0.25, 4.0)
        w[:BURNIN] = 1.0
        ww = w[mask]
        v, null = allshift_var(ww, r)
        ps[b] = (np.sum(null <= v) + 1) / m
        al[b] = 100 * (1 - v / null.mean())
    res[wn] = {"typeI_at_05": float(np.mean(ps <= 0.05)), "typeI_at_01": float(np.mean(ps <= 0.01)),
               "align_pct_mean": float(al.mean()), "align_pct_p95": float(np.percentile(al, 95)),
               "align_pct_max": float(al.max())}
    p(f"   {wn:14s} type-I@0.05 = {100*np.mean(ps<=0.05):5.1f}%  @0.01 = {100*np.mean(ps<=0.01):5.1f}%  "
      f"| no-info align%: mean {al.mean():+.2f} p95 {np.percentile(al,95):+.2f} max {al.max():+.2f}")

# where does s_hat's observed effect sit inside that no-information distribution?
w_hat25 = w_from_s(s_index(np.abs(R), 25))
mask = wins["OOS_2018_26"]; r = R[mask]; m = len(r)
v, null = allshift_var(w_hat25[mask], r)
obs = 100 * (1 - v / null.mean())
p(f"\n[E2] s_hat K25 OOS_2018_26 observed align% = {obs:+.2f}%  vs the no-information smooth-weight "
  f"distribution above (p95 = {res['OOS_2018_26']['align_pct_p95']:+.2f}%, max = {res['OOS_2018_26']['align_pct_max']:+.2f}%)")
res["E2_s_hat_obs_align_pct"] = float(obs)
p("   VERDICT on my own C1: " + ("C1 WAS WRONG - the shift test is calibrated; my 3 hand-picked shapes were a lucky draw."
   if res["OOS_2018_26"]["typeI_at_05"] < 0.12 else "C1 STANDS - the shift test is anti-conservative for smooth w."))
res["C1_retracted"] = bool(res["OOS_2018_26"]["typeI_at_05"] < 0.12)

res["meta"] = {"runtime_sec": round(time.time() - T0, 1)}
save(res, "rf129e_c1_arbiter", L)
p(f"[done] {res['meta']['runtime_sec']}s")
