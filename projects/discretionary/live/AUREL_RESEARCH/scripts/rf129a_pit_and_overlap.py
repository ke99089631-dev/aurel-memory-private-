# -*- coding: utf-8 -*-
"""rf129a: (0) self-check vs c129d  (R1) point-in-time availability  (R2) overlap/episodes."""
import os, sys, time, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf129_common import (load, windows, w_from_s, s_index, s_pointintime,
                          allshift_var, cell, table, fmt, save, KS, ROOT, BURNIN)

T0 = time.time(); L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

d = load(); n = d["n"]; R = d["R"]; a = np.abs(R)
wins = windows(d["year"], n)
res = {}

# ---------- 0. self-check: FFT null == brute force, and reproduce c129d ----------
rng = np.random.default_rng(7)
w_idx = {K: w_from_s(s_index(a, K)) for K in KS}
m_mask = wins["recent_2022_26"]
wq = w_idx[50][m_mask]; rq = R[m_mask]; mq = len(rq); wbq = float(wq.mean())
v0, null0 = allshift_var(wq, rq)
bf = np.array([np.var((np.roll(wq, k) / wbq) * rq, ddof=1) for k in rng.integers(1, mq, 40)])
ff = np.array([null0[k - 1] for k in rng.integers(1, mq, 40)])
rng = np.random.default_rng(7); ks = rng.integers(1, mq, 40)
bf = np.array([np.var((np.roll(wq, int(k)) / wbq) * rq, ddof=1) for k in ks])
ff = null0[ks - 1]
p(f"[0] FFT-vs-bruteforce max abs diff = {np.max(np.abs(bf - ff)):.3e}  "
  f"(aligned var {v0:.9f} vs {np.var((wq/wbq)*rq, ddof=1):.9f})")
res["selfcheck_fft_maxdiff"] = float(np.max(np.abs(bf - ff)))

base = table(w_idx, R, wins)
p("[0] REPRODUCTION of c129d D1 (index-based s, exhaustive shift null):")
p(fmt(base))
res["A0_reproduce_c129d"] = base
c129d = json.load(open(os.path.join(ROOT, "data", "c129d_reproduce.json"), encoding="utf-8"))["D1_second_moment_reproducibility"]
dd = max(abs(base[w][f"K{K}"]["align_pct"] - c129d[w][f"K{K}"]["align_pct"])
         for w in base for K in KS)
p(f"[0] max |align% - c129d align%| = {dd:.4f} pp  -> reproduction {'OK' if dd < 0.01 else 'MISMATCH'}")
res["selfcheck_vs_c129d_max_align_pp"] = float(dd)

# mechanism gate T0 as c129 states it
def lag1(x):
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])
p(f"[0] lag-1 autocorr(|R|) full = {lag1(a):+.5f}  (c129 T0 = +0.06315)")
res["lag1_full"] = lag1(a)

# ---------- R1: point-in-time availability ----------
p("\n[R1] availability-time leak size (|R_j| is only known at exit_time_j):")
lk = {}
for K in KS:
    c = np.array([np.sum(d["exit"][i - K:i] > d["entry"][i]) for i in range(K, n)], float)
    lk[f"K{K}"] = {"mean_unavailable_of_K": float(c.mean()), "frac_i_with_leak": float(np.mean(c > 0))}
    p(f"   K={K:4d}: mean {c.mean():.3f}/{K} unavailable, {100*np.mean(c>0):.1f}% of entries use >=1 unclosed trade")
lk["lag1_pair_overlap_frac"] = float(np.mean(d["exit"][:-1] > d["entry"][1:]))
p(f"   adjacent pair (i-1,i) still open at entry i: {100*lk['lag1_pair_overlap_frac']:.2f}%")
res["R1_leak_size"] = lk

w_pit = {K: w_from_s(s_pointintime(a, d["entry"], d["exit"], K)) for K in KS}
pit = table(w_pit, R, wins)
p("[R1] POINT-IN-TIME rebuilt s (only trades closed before entry):")
p(fmt(pit))
res["R1_pointintime"] = pit
p("[R1] delta vs c129 (align%, pp):")
for wn in base:
    p("   " + wn + " " + " ".join(f"K{K}:{pit[wn][f'K{K}']['align_pct']-base[wn][f'K{K}']['align_pct']:+.3f}" for K in KS))

# ---------- R2a: autocorr by time-gap band ----------
p("\n[R2a] lag-1 autocorr(|R|) of ADJACENT pairs, split by wall-clock gap entry_i - exit_(i-1):")
gap = d["entry"][1:] - d["exit"][:-1]
x, y = a[:-1], a[1:]
bands = [("overlap (<0)", gap < 0), ("0-1h", (gap >= 0) & (gap < 3600)),
         ("1-6h", (gap >= 3600) & (gap < 21600)), ("6-24h", (gap >= 21600) & (gap < 86400)),
         (">24h", gap >= 86400)]
r2a = {}
for nm, msk in bands:
    k = int(msk.sum())
    c = float(np.corrcoef(x[msk], y[msk])[0, 1]) if k > 30 else float("nan")
    r2a[nm] = {"n_pairs": k, "corr": c}
    p(f"   {nm:14s} n={k:6d}  corr(|R_i-1|,|R_i|) = {c:+.5f}")
res["R2a_autocorr_by_gap"] = r2a

# ---------- R2b: episodes (merge overlapping [entry,exit]) ----------
ep = np.zeros(n, int); cur = 0; cmax = d["exit"][0]
for i in range(1, n):
    if d["entry"][i] > cmax:
        cur += 1; cmax = d["exit"][i]
    else:
        cmax = max(cmax, d["exit"][i])
    ep[i] = cur
nep = ep[-1] + 1
p(f"\n[R2b] episodes (time-disjoint clusters of overlapping trades): {nep} for {n} trades "
  f"(mean {n/nep:.2f} trades/episode, max {np.bincount(ep).max()})")
same = ep[:-1] == ep[1:]
p(f"   adjacent pairs inside the same episode: {100*same.mean():.2f}%")
p(f"   lag-1 autocorr WITHIN same episode : {np.corrcoef(x[same], y[same])[0,1]:+.5f} (n={int(same.sum())})")
p(f"   lag-1 autocorr ACROSS episodes     : {np.corrcoef(x[~same], y[~same])[0,1]:+.5f} (n={int((~same).sum())})")
res["R2b_episodes"] = {"n_episodes": int(nep), "trades_per_episode": float(n / nep),
                       "frac_adjacent_same_episode": float(same.mean()),
                       "lag1_within": float(np.corrcoef(x[same], y[same])[0, 1]),
                       "lag1_across": float(np.corrcoef(x[~same], y[~same])[0, 1])}

# one trade per episode (first), re-run the whole statistic on the thinned series
first = np.zeros(n, bool); first[0] = True
first[1:] = ep[1:] != ep[:-1]
p(f"[R2b] thinned series (1 trade per episode): n={int(first.sum())}  lag-1 autocorr(|R|) = "
  f"{lag1(a[first]):+.5f}")
res["R2b_thinned_lag1"] = float(lag1(a[first]))
aT = a[first]; RT = R[first]; yT = d["year"][first]; nT = len(RT)
winsT = windows(yT, nT)
wT = {K: w_from_s(s_index(aT, K)) for K in KS}
thin = table(wT, RT, winsT)
p("[R2b] statistic on the time-disjoint (thinned) series:")
p(fmt(thin))
res["R2b_thinned_table"] = thin

res["meta"] = {"runtime_sec": round(time.time() - T0, 1)}
save(res, "rf129a_pit_overlap", L)
p(f"[done] {res['meta']['runtime_sec']}s")
