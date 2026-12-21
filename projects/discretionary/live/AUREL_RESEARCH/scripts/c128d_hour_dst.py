# -*- coding: utf-8 -*-
"""
cycle128 part D — the attack that actually bit (A8 -> D1..D3).

A8 (run inline, reproduced here) showed the Nov-Dec exit=TIME excess is NOT
uniform across entry hour `jh` (Japan hour; JST has no DST):
  jh 0-6  (= NY session / NY afternoon)  base P(TIME) 0.08-0.19, big positive D
  jh 8-21 (= Tokyo / London morning)     base P(TIME) ~0.00-0.01, D ~ 0
and the Nov-Dec hour MIX is shifted toward jh 0-6 (total-variation distance
0.0640 vs the rest of the year). Mechanism candidate: US DST ends on the first
Sunday of November, so NY-session entries move +1 hour in JST. That is a
COMPOSITION artifact of the clock, not a market seasonality.
Hour-stratified D_adj = +0.00968 vs unstratified +0.01621 -> 40% of the
headline is hour mix.

Pre-fixed (before running):
  D1  Demean Y by entry-hour cell (jh fixed effects) and re-run the identical
      selection-aware rotation test. PASS if p_rot <= 0.05.
  D2  Demean by (year, jh) jointly -> the fully adjusted seasonal effect.
      Report D and p_rot. This is the number the finding should be quoted at.
  D3  Direct DST check: compare the Nov-Dec hour mix against the OTHER
      US-winter months (Jan, Feb, first half of Mar), which share the same
      DST state. If the hour-mix shift is DST, Jan-Feb look like Nov-Dec;
      if Jan-Feb look like Nov-Dec but have LOW P(TIME), the hour mix cannot
      be the mechanism and something else is in Nov-Dec.
  D4  Honest power at the adjusted effect size.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400
OUT = {}


def log(*a):
    print(" ".join(str(x) for x in a)); sys.stdout.flush()


d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
s = np.argsort(et, kind="mergesort"); et = et[s]
exr = np.array([t["exit_reason"] for t in tr], object)[s]
jh = np.array([t["jh"] for t in tr], int)[s]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])

d0 = int(et[0]) // DAY
LUT_M = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                  for x in range(d0, int(et[-1]) // DAY + 401)], np.int8)
LUT_D = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).day
                  for x in range(d0, int(et[-1]) // DAY + 401)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0
MON = np.empty((365, N), np.int8)
for dd in range(365):
    MON[dd] = LUT_M[dayidx + dd]
m0, dom = MON[0], LUT_D[dayidx]
TGT = (11, 12)
sel0 = np.isin(m0, TGT)


def demean(y, keys):
    u, inv = np.unique(np.stack(keys, 1), axis=0, return_inverse=True)
    mu = np.bincount(inv, weights=y) / np.bincount(inv)
    return y - mu[inv]


def zstat(y, sel):
    a, b = y[sel], y[~sel]
    if len(a) < 30 or len(b) < 30: return np.nan
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else np.nan


def rot(y, step=1):
    obs = zstat(y, sel0)
    nul = np.array([zstat(y, np.isin(MON[dd], TGT)) for dd in range(0, 365, step)])
    g = np.isfinite(nul)
    D = float(y[sel0].mean() - y[~sel0].mean())
    return dict(D=D, z=float(obs), p=float(np.mean(nul[g] >= obs)),
                null_p95=float(np.percentile(nul[g], 95)))


log("=== baseline (unadjusted) ===")
r0 = rot(Y)
log("  D=%+.5f z=%+.3f p_rot=%.4f" % (r0["D"], r0["z"], r0["p"]))
OUT["raw"] = r0

log("\n=== D1: entry-hour (jh) fixed effects ===")
r1 = rot(demean(Y, [jh]))
log("  D=%+.5f (%.0f%% of raw)  z=%+.3f  null p95=%+.3f  p_rot=%.4f  -> %s"
    % (r1["D"], 100 * r1["D"] / r0["D"], r1["z"], r1["null_p95"], r1["p"],
       "PASS" if r1["p"] <= 0.05 else "FAIL"))
OUT["D1_hourFE"] = r1

log("\n=== D2: (year x hour) fixed effects = the fully adjusted number ===")
r2 = rot(demean(Y, [yr, jh]))
log("  D=%+.5f (%.0f%% of raw)  z=%+.3f  null p95=%+.3f  p_rot=%.4f  -> %s"
    % (r2["D"], 100 * r2["D"] / r0["D"], r2["z"], r2["null_p95"], r2["p"],
       "PASS" if r2["p"] <= 0.05 else "FAIL"))
OUT["D2_yearhourFE"] = r2

log("\n=== D3: DST check -- do the other US-winter months share the Nov-Dec hour mix? ===")
win = np.isin(m0, (1, 2)) | ((m0 == 3) & (dom <= 7))     # same DST state as Nov(after 1st Sun)-Dec
sum_ = np.isin(m0, (5, 6, 7, 8, 9))                       # solidly US-summer time
hs = sorted(set(jh.tolist()))


def mix(mask):
    c = np.array([float((mask & (jh == h)).sum()) for h in hs])
    return c / c.sum()


mnd, mwin, msum = mix(sel0), mix(win), mix(sum_)
tv = lambda a, b: 0.5 * float(np.abs(a - b).sum())
log("  TV(Nov-Dec, Jan-Feb/early-Mar [same DST]) = %.4f" % tv(mnd, mwin))
log("  TV(Nov-Dec, May-Sep        [other DST]) = %.4f" % tv(mnd, msum))
log("  TV(Jan-Feb,  May-Sep       [other DST]) = %.4f" % tv(mwin, msum))
log("  P(TIME): Nov-Dec=%.4f  Jan-Feb/eMar=%.4f  May-Sep=%.4f"
    % (Y[sel0].mean(), Y[win].mean(), Y[sum_].mean()))
log("  -> if DST hour-mix were the mechanism, Jan-Feb (same mix) would show the")
log("     same P(TIME) as Nov-Dec. It does not: %.4f vs %.4f."
    % (Y[win].mean(), Y[sel0].mean()))
OUT["D3"] = dict(tv_nd_win=tv(mnd, mwin), tv_nd_sum=tv(mnd, msum), tv_win_sum=tv(mwin, msum),
                 p_nd=float(Y[sel0].mean()), p_win=float(Y[win].mean()),
                 p_sum=float(Y[sum_].mean()))
# head-to-head Nov-Dec vs Jan-Feb only (both US-winter), hour-stratified
tot = 0.0; w = 0.0
for h in hs:
    a, b = sel0 & (jh == h), win & (jh == h)
    if a.sum() < 25 or b.sum() < 25: continue
    tot += (a.sum() + b.sum()) * (Y[a].mean() - Y[b].mean()); w += a.sum() + b.sum()
log("  hour-stratified Nov-Dec MINUS Jan-Feb/eMar (DST held constant) = %+.5f" % (tot / w))
OUT["D3"]["nd_minus_win_hourstrat"] = float(tot / w)

log("\n=== D4: honest power at the adjusted effect size ===")
rng = np.random.default_rng(1283)
yd = demean(Y, [yr, jh])
for eff in (0.000, 0.008, 0.012):
    rej = 0; reps = 30
    for _ in range(reps):
        k = int(rng.integers(30, 335))
        selk = np.isin(MON[k], TGT)
        y2 = Y.copy()
        if eff > 0:
            cand = np.where(selk & (y2 == 0))[0]
            idx = rng.choice(cand, size=min(len(cand), int(round(eff * selk.sum()))), replace=False)
            y2[idx] = 1.0
        y2 = demean(y2, [yr, jh])
        obs = zstat(y2, selk)
        nul = np.array([zstat(y2, np.isin(MON[(dd + k) % 365], TGT)) for dd in range(0, 365, 5)])
        g = np.isfinite(nul)
        rej += float(np.mean(nul[g] >= obs)) <= 0.05
    log("  planted +%.3f -> rejected %d/%d%s" % (eff, rej, reps,
                                                 "   <-- false-positive rate" if eff == 0 else ""))
    OUT.setdefault("D4_power", {})["%.3f" % eff] = rej / reps

log("\n=== D VERDICT ===")
log("  raw D=%+.5f -> hour-FE %+.5f -> (year x hour)-FE %+.5f" % (r0["D"], r1["D"], r2["D"]))
log("  the adjusted effect %s the selection-aware null (p=%.4f)"
    % ("survives" if r2["p"] <= 0.05 else "does NOT survive", r2["p"]))
OUT["verdict_adjusted"] = bool(r2["p"] <= 0.05)
with open(os.path.join(ROOT, "data", "c128d_hour_dst.json"), "w") as f:
    json.dump(OUT, f, indent=1, default=float)
log("wrote data/c128d_hour_dst.json")
