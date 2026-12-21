# -*- coding: utf-8 -*-
"""
cycle128 part B — attacks on my own c128a result (charter supp.C: break it with CODE).

Pre-fixed attacks, written after seeing c128a's PASS 3/3 and BEFORE running:

A1 (the sharpest, structural): the Nov-Dec pair is the LOWEST-density 2-month
   window in the sample (n=2948 = min over the 12 pairs; Nov 1438 and Dec 1510
   are the two thinnest months). A difference-of-means statistic has larger
   variance for a smaller selected set, so the rotation null -- a MIXTURE over
   window sizes 2948..3454 -- is ANTI-CONSERVATIVE exactly at the window we
   picked. FIX: studentize. z = D / sqrt(pa(1-pa)/na + pb(1-pb)/nb), run the
   identical rotation test on z. BREAK if p_rot(z) > 0.05.

A2 (power of the null, redo of c128a T6 which was defective): c128a planted the
   extra effect ON TOP of the real one, so it only showed "the test rejects
   when D is already 0.016". Correct version: first DESTROY the alignment
   (rotate Y by a random offset), then plant, then test.

A3 (heterogeneity): inverse-variance meta over years + Cochran Q + leave-one-
   year-out on the pooled D. BREAK if any single year's removal kills it.

A4 (holiday-gap artifact): 288 M5 bars is a BAR clock, not a calendar clock.
   Around Dec 24 - Jan 2 bars are thin and near-flat, so a trade can burn the
   cap without the price moving. Drop entries from Dec 18 onward (and Jan 1-5)
   and re-test. BREAK if D collapses -> the finding is about the backtest's
   bar clock, not the market.

A5 (negative control for the machinery): run the identical rotation pipeline on
   outcomes that must have no year-end mechanism: 1[side=='BUY'],
   1[wall_kind=='outer']. BREAK if the machinery also "finds" those.

A6 (does it matter, follow-up to T4): decompose the Nov-Dec mean-R gap into
   composition (TP->TIME conversion) vs per-bucket R. And report mean R | TIME.

A7 (what is NOT testable here): report the cached path array length, i.e.
   whether "would a longer MAX_HOLD rescue the year-end TIME exits" can be
   answered from this cache at all.

Read-only. No orders. Writes only AUREL_RESEARCH/data.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400
OUT = {}


def log(*a):
    print(" ".join(str(x) for x in a)); sys.stdout.flush()


d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
srt = np.argsort(et, kind="mergesort"); et = et[srt]
R = np.array([t["R"] for t in tr], float)[srt]
hold = np.array([t["hold"] for t in tr], float)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
side = np.array([t["side"] for t in tr], object)[srt]
wk = np.array([t["wall_kind"] for t in tr], object)[srt]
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
ALL = np.ones(N, bool)


def stats(y, sel, msk):
    a, b = y[sel & msk], y[(~sel) & msk]
    if len(a) < 30 or len(b) < 30:
        return np.nan, np.nan
    D = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(D), float(D / se) if se > 0 else np.nan


def rot(y, msk=ALL, use_z=False, step=1):
    i = 1 if use_z else 0
    obs = stats(y, np.isin(m0, TGT), msk)[i]
    nul = np.array([stats(y, np.isin(MON[dd], TGT), msk)[i] for dd in range(0, 365, step)])
    g = np.isfinite(nul)
    return dict(obs=float(obs), p=float(np.mean(nul[g] >= obs)),
                null_mean=float(nul[g].mean()), null_p95=float(np.percentile(nul[g], 95)),
                nul=nul)


# --------------------------------------------------------------- A1
log("=== A1 (sharpest): studentize -- the Nov-Dec window is the thinnest pair ===")
ns = {}
for m in range(1, 13):
    a, b = m, m % 12 + 1
    ns["%02d-%02d" % (a, b)] = int(np.isin(m0, (a, b)).sum())
log("  pair sizes: " + " ".join("%s:%d" % (k, v) for k, v in ns.items()))
log("  Nov-Dec n=%d is rank %d of 12 (1=smallest)"
    % (ns["11-12"], 1 + sum(v < ns["11-12"] for v in ns.values())))
rD = rot(Y, use_z=False)
rZ = rot(Y, use_z=True)
log("  D-statistic : obs=%+.5f  null mean=%+.5f p95=%+.5f  p_rot=%.4f" %
    (rD["obs"], rD["null_mean"], rD["null_p95"], rD["p"]))
log("  z-statistic : obs=%+.4f   null mean=%+.4f p95=%+.4f   p_rot=%.4f" %
    (rZ["obs"], rZ["null_mean"], rZ["null_p95"], rZ["p"]))
a1_break = rZ["p"] > 0.05
log("  -> A1 %s (break if p_rot(z) > 0.05)" % ("BREAKS IT" if a1_break else "survives"))
OUT["A1"] = dict(pair_sizes=ns, D=rD["obs"], p_D=rD["p"], z=rZ["obs"], p_z=rZ["p"],
                 z_null_mean=rZ["null_mean"], z_null_p95=rZ["null_p95"], broke=bool(a1_break))

# --------------------------------------------------------------- A2
log("\n=== A2: honest power -- destroy the alignment first, THEN plant ===")
rng = np.random.default_rng(1281)
sel0 = np.isin(m0, TGT)
n_sel = int(sel0.sum())
pw = {}
for eff in (0.0, 0.005, 0.010, 0.020):
    rej = 0
    reps = 30
    for _ in range(reps):
        # destroy: re-label by a random rotation, i.e. use MON[k] as the "true" calendar
        k = int(rng.integers(30, 335))
        selk = np.isin(MON[k], TGT)
        y2 = Y.copy()
        if eff > 0:
            cand = np.where(selk & (y2 == 0))[0]
            idx = rng.choice(cand, size=min(len(cand), int(round(eff * selk.sum()))), replace=False)
            y2[idx] = 1.0
        # test at position k against all rotations (statistic = z)
        def zk(dd):
            s = np.isin(MON[(dd + k) % 365], TGT)
            return stats(y2, s, ALL)[1]
        obs = zk(0)
        nul = np.array([zk(dd) for dd in range(0, 365, 5)])
        g = np.isfinite(nul)
        rej += float(np.mean(nul[g] >= obs)) <= 0.05
    pw["%.3f" % eff] = rej / reps
    log("  planted +%.3f (into destroyed data) -> rejected %d/%d at 0.05%s"
        % (eff, rej, reps, "   <-- false-positive rate" if eff == 0 else ""))
OUT["A2_power"] = pw

# --------------------------------------------------------------- A3
log("\n=== A3: heterogeneity across years (inverse-variance meta + LOYO) ===")
rows = []
for y_ in sorted(set(yr.tolist())):
    msk = yr == y_
    a = Y[sel0 & msk]; b = Y[(~sel0) & msk]
    if len(a) < 20 or len(b) < 20:
        continue
    D = a.mean() - b.mean()
    v = a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)
    rows.append((y_, D, v, len(a)))
w = np.array([1 / r[2] for r in rows]); Ds = np.array([r[1] for r in rows])
Dm = float((w * Ds).sum() / w.sum()); sem = float(np.sqrt(1 / w.sum()))
Q = float((w * (Ds - Dm) ** 2).sum()); dfQ = len(rows) - 1
I2 = max(0.0, (Q - dfQ) / Q) if Q > 0 else 0.0
log("  inverse-variance pooled D = %+.5f +- %.5f  (z=%.2f)" % (Dm, sem, Dm / sem))
log("  Cochran Q=%.2f df=%d  I^2=%.3f  (heterogeneity)" % (Q, dfQ, I2))
loyo = []
for y_ in sorted(set(yr.tolist())):
    k = yr != y_
    a = Y[sel0 & k]; b = Y[(~sel0) & k]
    if len(a) < 30: continue
    loyo.append((y_, float(a.mean() - b.mean())))
lo = min(loyo, key=lambda z: z[1]); hi = max(loyo, key=lambda z: z[1])
log("  leave-one-year-out pooled D: min=%+.5f (drop %d)  max=%+.5f (drop %d)  all>0: %s"
    % (lo[1], lo[0], hi[1], hi[0], all(v > 0 for _, v in loyo)))
a3_break = not all(v > 0 for _, v in loyo)
log("  -> A3 %s" % ("BREAKS IT" if a3_break else "survives"))
OUT["A3"] = dict(pooled_iv=Dm, se=sem, Q=Q, df=dfQ, I2=I2,
                 loyo_min=lo, loyo_max=hi, broke=bool(a3_break))

# --------------------------------------------------------------- A4
log("\n=== A4: holiday bar-clock artifact (drop Dec18-31 and Jan1-5 entries) ===")
hol = ((m0 == 12) & (dom >= 18)) | ((m0 == 1) & (dom <= 5))
keep = ~hol
log("  dropped %d entries (%.1f%%)" % (hol.sum(), 100 * hol.mean()))
r4 = rot(Y, keep, use_z=True)
r4d = rot(Y, keep, use_z=False)
log("  after drop: D=%+.5f (was %+.5f)  z=%+.3f  p_rot(z)=%.4f"
    % (r4d["obs"], rD["obs"], r4["obs"], r4["p"]))
# and the complementary question: how big is the holiday block on its own
a = Y[hol]; b = Y[~np.isin(m0, TGT) & ~hol]
log("  holiday block itself: n=%d P(TIME)=%.4f vs non-ND-non-hol %.4f  D=%+.5f"
    % (hol.sum(), a.mean(), b.mean(), a.mean() - b.mean()))
a4_break = (r4["p"] > 0.05) or (abs(r4d["obs"]) < 0.5 * abs(rD["obs"]))
log("  -> A4 %s (break if p>0.05 or D halves)" % ("BREAKS IT" if a4_break else "survives"))
OUT["A4"] = dict(n_dropped=int(hol.sum()), D_after=r4d["obs"], z_after=r4["obs"],
                 p_after=r4["p"], hol_p_time=float(a.mean()), base=float(b.mean()),
                 broke=bool(a4_break))

# --------------------------------------------------------------- A5
log("\n=== A5: negative controls for the rotation machinery ===")
nc = {}
for nm, y_ in (("1[side=BUY]", (side == "BUY").astype(float)),
               ("1[wall=outer]", (wk == "outer").astype(float))):
    r = rot(y_, use_z=True)
    p_lo = float(np.mean(r["nul"][np.isfinite(r["nul"])] <= r["obs"]))
    log("  %-14s z=%+.3f  p_hi=%.4f p_lo=%.4f" % (nm, r["obs"], r["p"], p_lo))
    nc[nm] = dict(z=r["obs"], p_hi=r["p"], p_lo=p_lo)
OUT["A5"] = nc

# --------------------------------------------------------------- A6
log("\n=== A6: does it matter? decompose the Nov-Dec mean-R gap ===")
for nm, msk in (("Nov-Dec", sel0), ("rest", ~sel0)):
    parts = []
    for e in ("TP", "SL", "TIME"):
        s = msk & (exr == e)
        parts.append((e, s.sum() / msk.sum(), float(R[s].mean())))
    log("  %-8s meanR=%+.5f   " % (nm, R[msk].mean()) +
        "  ".join("%s w=%.4f R=%+.4f" % p for p in parts))
wA = np.array([float((sel0 & (exr == e)).sum()) / sel0.sum() for e in ("TP", "SL", "TIME")])
wB = np.array([float(((~sel0) & (exr == e)).sum()) / (~sel0).sum() for e in ("TP", "SL", "TIME")])
rA = np.array([float(R[sel0 & (exr == e)].mean()) for e in ("TP", "SL", "TIME")])
rB = np.array([float(R[(~sel0) & (exr == e)].mean()) for e in ("TP", "SL", "TIME")])
gap = float(R[sel0].mean() - R[~sel0].mean())
comp = float(((wA - wB) * rB).sum())
within = float((wA * (rA - rB)).sum())
log("  total gap=%+.5f  = composition(TP->TIME mix) %+.5f + within-bucket %+.5f"
    % (gap, comp, within))
rr = rot(R, use_z=True)
p_lo_R = float(np.mean(rr["nul"][np.isfinite(rr["nul"])] <= rr["obs"]))
log("  rotation test on mean R (studentized): z=%+.3f  p_hi=%.4f p_lo=%.4f" % (rr["obs"], rr["p"], p_lo_R))
OUT["A6"] = dict(gap=gap, composition=comp, within=within,
                 z_R=rr["obs"], p_hi_R=rr["p"], p_lo_R=p_lo_R,
                 w_nd=wA.tolist(), w_rest=wB.tolist(), r_nd=rA.tolist(), r_rest=rB.tolist())

# --------------------------------------------------------------- A7
log("\n=== A7: what this cache CANNOT answer ===")
L = [len(t["mfe"]) for t in tr[:200]]
log("  cached path array length: min=%d max=%d  (MAX_HOLD=%d)"
    % (min(L), max(L), d["frozen"]["MAX_HOLD"]))
cens = float((hold > min(L)).mean())
log("  share of trades whose hold exceeds the cached path length: %.3f" % cens)
log("  => 'would a longer MAX_HOLD rescue the year-end TIME exits' is NOT answerable here.")
OUT["A7"] = dict(path_len_min=int(min(L)), path_len_max=int(max(L)),
                 max_hold=int(d["frozen"]["MAX_HOLD"]), share_hold_gt_pathlen=cens)

# --------------------------------------------------------------- half-month SE
log("\n=== (precision of the T5b half-month decomposition) ===")
base = float(Y[~sel0].mean())
for nm, ms in (("Nov1-15", (m0 == 11) & (dom <= 15)), ("Nov16-30", (m0 == 11) & (dom > 15)),
               ("Dec1-15", (m0 == 12) & (dom <= 15)), ("Dec16-31", (m0 == 12) & (dom > 15))):
    p = float(Y[ms].mean()); n = int(ms.sum())
    se = np.sqrt(p * (1 - p) / n)
    log("  %-9s n=%4d P=%0.4f +- %0.4f  D=%+.5f (%.1f SE)" % (nm, n, p, se, p - base, (p - base) / se))

log("\n=== SUMMARY OF ATTACKS ===")
broke = dict(A1=a1_break, A3=a3_break, A4=a4_break)
log("  " + "  ".join("%s=%s" % (k, "BROKE" if v else "survived") for k, v in broke.items()))
OUT["attack_summary"] = {k: bool(v) for k, v in broke.items()}

with open(os.path.join(ROOT, "data", "c128b_attacks.json"), "w") as f:
    json.dump(OUT, f, indent=1, default=float)
log("wrote data/c128b_attacks.json")
