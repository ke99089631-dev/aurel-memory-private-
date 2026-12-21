# -*- coding: utf-8 -*-
"""
cycle128 part C — the decisive follow-up that A3 forced.

A3 found: trade-pooled D(Nov-Dec) = +0.01621, but the inverse-variance
WITHIN-YEAR pooled estimate is only +0.00801 +- 0.00416. Half the headline is
therefore a BETWEEN-year composition term (years with a high base rate of
exit=TIME also contribute a different share of Nov-Dec trades), not seasonality.

Pre-fixed (before running):
  C1  Year fixed effects: Y_dm = Y - mean(Y | entry year). Run the IDENTICAL
      rotation test (studentized) on Y_dm. This is the selection-aware p for
      the within-year seasonal effect. PASS if p_rot <= 0.05.
  C2  Same with month-count-balanced weights is not needed; instead report the
      decomposition D_pooled = D_within + D_between explicitly.
  C3  Honest power for the within-year effect size: plant +0.008 into destroyed
      year-demeaned data; report rejection rate. (A2 showed only 4/30 at +0.010,
      so C1 is expected to be at the edge of detectability -- say so either way.)
  C4  Concentration: A4 showed that dropping 4.3% of entries (Dec18-Jan5) cut D
      by 35%. Quantify the influence curve: sort half-month bins by |contribution|
      and report how much of D the top bin carries.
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
srt = np.argsort(et, kind="mergesort"); et = et[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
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

# year fixed effects
uy, invy = np.unique(yr, return_inverse=True)
ybar = np.bincount(invy, weights=Y) / np.bincount(invy)
Ydm = Y - ybar[invy]


def zstat(y, sel):
    a, b = y[sel], y[~sel]
    if len(a) < 30 or len(b) < 30: return np.nan
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else np.nan


def dstat(y, sel):
    return float(y[sel].mean() - y[~sel].mean())


def rot(y, fn=zstat, step=1, monmat=None):
    M = MON if monmat is None else monmat
    obs = fn(y, np.isin(M[0], TGT))
    nul = np.array([fn(y, np.isin(M[dd], TGT)) for dd in range(0, 365, step)])
    g = np.isfinite(nul)
    return float(obs), float(np.mean(nul[g] >= obs)), float(np.percentile(nul[g], 95))


# ------------------------------------------------------------ C1 + C2
log("=== C1: year fixed effects (within-year seasonal effect) ===")
D_pool = dstat(Y, sel0)
D_within = dstat(Ydm, sel0)
log("  D_pooled           = %+.5f" % D_pool)
log("  D_within-year (FE) = %+.5f   (between-year share = %.1f%%)"
    % (D_within, 100 * (1 - D_within / D_pool)))
zo, pz, p95 = rot(Ydm, zstat)
do, pd_, _ = rot(Ydm, dstat)
log("  rotation test on year-demeaned Y: z=%+.4f  null p95=%+.4f  p_rot=%.4f" % (zo, p95, pz))
log("  (same on raw D of demeaned Y: D=%+.5f p_rot=%.4f)" % (do, pd_))
c1_pass = pz <= 0.05
log("  -> C1 %s (criterion p_rot <= 0.05)" % ("PASS" if c1_pass else "FAIL"))
OUT["C1"] = dict(D_pooled=D_pool, D_within=D_within,
                 between_share=float(1 - D_within / D_pool),
                 z=zo, p_rot=pz, null_p95=p95, D_dm=do, p_rot_D=pd_,
                 **{"pass": bool(c1_pass)})

# why does pooling inflate it? show the year composition term
log("\n=== C2: where the between-year term comes from ===")
rows = []
for i, y_ in enumerate(uy):
    k = yr == y_
    share_nd = float((sel0 & k).sum()) / max(1, int(k.sum()))
    rows.append((int(y_), int(k.sum()), share_nd, float(Y[k].mean())))
sh = np.array([r[2] for r in rows]); bs = np.array([r[3] for r in rows])
cc = float(np.corrcoef(sh, bs)[0, 1])
log("  per-year: Nov-Dec share of trades vs that year's base P(TIME)")
for a, b, c, e in rows:
    log("    %d  n=%4d  share_ND=%.3f  base P(TIME)=%.4f" % (a, b, c, e))
log("  corr(share_ND, base rate) = %+.3f  -> %s" %
    (cc, "years with more Nov-Dec trades also had more time-outs overall"
     if cc > 0 else "no positive composition link"))
OUT["C2"] = dict(corr_share_base=cc, rows=rows)

# ------------------------------------------------------------ C3
log("\n=== C3: honest power at the WITHIN-YEAR effect size (+0.008) ===")
rng = np.random.default_rng(1282)
pw = {}
for eff in (0.000, 0.008, 0.016):
    rej = 0; reps = 30
    for _ in range(reps):
        k = int(rng.integers(30, 335))
        selk = np.isin(MON[k], TGT)
        y2 = Y.copy()
        if eff > 0:
            cand = np.where(selk & (y2 == 0))[0]
            idx = rng.choice(cand, size=min(len(cand), int(round(eff * selk.sum()))), replace=False)
            y2[idx] = 1.0
        yb = np.bincount(invy, weights=y2) / np.bincount(invy)
        y2dm = y2 - yb[invy]
        obs = zstat(y2dm, np.isin(MON[k], TGT))
        nul = np.array([zstat(y2dm, np.isin(MON[(dd + k) % 365], TGT)) for dd in range(0, 365, 5)])
        g = np.isfinite(nul)
        rej += float(np.mean(nul[g] >= obs)) <= 0.05
    pw["%.3f" % eff] = rej / reps
    log("  planted +%.3f -> rejected %d/%d at 0.05%s" %
        (eff, rej, reps, "   <-- false-positive rate" if eff == 0 else ""))
OUT["C3_power"] = pw

# ------------------------------------------------------------ C4
log("\n=== C4: concentration -- which calendar slice carries the pooled D? ===")
base = float(Y[~sel0].mean())
bins = [("Nov1-15", (m0 == 11) & (dom <= 15)), ("Nov16-30", (m0 == 11) & (dom > 15)),
        ("Dec1-15", (m0 == 12) & (dom <= 15)), ("Dec16-31", (m0 == 12) & (dom > 15))]
tot = 0.0; contr = []
for nm, ms in bins:
    w = float(ms.sum()) / float(sel0.sum())
    c = w * (float(Y[ms].mean()) - base)
    contr.append((nm, int(ms.sum()), w, c))
    tot += c
for nm, n, w, c in sorted(contr, key=lambda z: -z[3]):
    log("  %-9s n=%4d  weight=%.3f  contribution to D = %+.5f  (%.0f%% of %.5f)"
        % (nm, n, w, c, 100 * c / tot, tot))
top = max(contr, key=lambda z: z[3])
log("  top slice %s carries %.0f%% of the pooled D while holding %.0f%% of Nov-Dec trades"
    % (top[0], 100 * top[3] / tot, 100 * top[2]))
OUT["C4"] = dict(total=tot, bins=[dict(name=a, n=b, w=c, contrib=e) for a, b, c, e in contr])

log("\n=== C VERDICT ===")
log("  within-year seasonal effect: D=%+.5f  p_rot=%.4f  -> %s"
    % (D_within, pz, "SURVIVES selection-aware null" if c1_pass else "DOES NOT survive"))
log("  detection power at that size (destroyed-data plant): %s" % pw.get("0.008"))
OUT["verdict_within"] = bool(c1_pass)

with open(os.path.join(ROOT, "data", "c128c_withinyear.json"), "w") as f:
    json.dump(OUT, f, indent=1, default=float)
log("wrote data/c128c_withinyear.json")
