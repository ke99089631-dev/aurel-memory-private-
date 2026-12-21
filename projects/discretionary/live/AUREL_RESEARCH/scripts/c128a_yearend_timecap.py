# -*- coding: utf-8 -*-
"""
cycle128 / H130 — "year-end (Nov-Dec) hold-cap reach rate"

PRE-REGISTRATION (fixed BEFORE running; charter sec.5)
======================================================
Origin: rf127 sec.8 reported that of 44 ICC quantities, the ONLY one where the
calendar quarter beat the block-preserving null was 1[exit_reason=='TIME'] (the
MAX_HOLD=288 cap), ICC_q=+0.00555, p=0.0010 vs Bonferroni alpha(44)=0.00114
(= borderline). Monthly rates were 11:.056 12:.061 vs others .037-.049.
That month pair was chosen AFTER seeing the table -> the whole point of this
cycle is to price that selection honestly and to ask whether it matters.

H130: Entries in Nov-Dec hit the MAX_HOLD=288 time cap more often than entries
in other months, and this is a *calendar* effect (survives a selection-aware
null and an out-of-sample split), not (a) an artifact of picking 2 months out
of 12, nor (b) a restatement of entry volatility (which this lane has already
re-discovered three times: c126 sec.1-7, rf126, rf127 sec.4).

Data (read-only, existing cache, ZERO new scans):
  AUREL_RESEARCH/data/c1_reaccel_paths_2010_2026.json  (n=19,404 trades,
  frozen recipe MIN_SL_W=3.0 FEED_TOL=0.1 TRIG_SPREAD=0.22 MAX_HOLD=288)

Primary outcome Y = 1[exit_reason == 'TIME'].
Statistic  D(delta) = P(Y | month(t+delta d) in {Nov,Dec}) - P(Y | else).
Observed   D_obs = D(0).

NULL (methodology 422: serial dependence must be preserved; methodology 420:
the threshold must be located inside the null before running):
  CIRCULAR CALENDAR ROTATION. Shift every entry timestamp by delta in
  {0..364} days and recompute D. Trade order, clustering and all serial
  dependence are untouched; only the alignment between the calendar and the
  outcome rotates. The null is therefore exactly "is the Nov-Dec *position*
  special among all 2-month calendar positions", i.e. it prices the post-hoc
  choice of the month pair. p_rot = mean(D(delta) >= D_obs) over delta=0..364.

PRE-FIXED TESTS AND PASS CRITERIA
  T1 (primary, in-sample, whole span): p_rot <= 0.05.
  T2 (out-of-sample): split IS = entries 2010-2017, OOS = 2018-2026.
      PASS if D_oos > 0 AND p_rot(OOS) <= 0.10.
  T3 (robustness, not driven by 1-2 years): per-year sign test on
      D_y = P(Y|NovDec,y) - P(Y|rest,y). PASS if #positive >= 12 of 17
      (one-sided binomial p <= 0.05).
  T4 (VALUE TEST - does it touch anything that matters): same rotation test
      applied to mean R, P(R>=1), mean hold. PRE-STATED EXPECTATION: null,
      because ICC_quarter(mean R) = -0.00015 (cycle127) is a calendar-
      independent ceiling. PASS = "no effect on mean R" is CONFIRMED if
      p_rot(meanR) > 0.10 in both directions.
  T5 (STRONGEST COUNTER-ARGUMENT, supp.C - run as code, not prose):
      "the Nov-Dec time-cap excess is just low year-end volatility".
      Control rvol = risk / (trailing median risk of previous 200 trades)
      (strictly causal, no look-ahead; absorbs the known price-level drift
      of `risk`, rf126 T2a). Stratify into 5 rvol bins, Mantel-Haenszel style
      D_adj = sum_s w_s * D_s with w_s = n_s/N.
      BREAK criterion fixed in advance: if |D_adj| < 0.5 * D_obs the calendar
      claim is DOWNGRADED to "4th re-discovery of volatility".
  T5b (mechanism): half-month bins Nov1-15 / Nov16-30 / Dec1-15 / Dec16-31 /
      Jan1-15 / Jan16-31. If the excess sits only in Dec16-31 the unit is the
      exchange holiday window, not "year end".
  T6 (power of the null, methodology 423): plant known excesses
      (+0.005/+0.010/+0.020 absolute in P(TIME) on Nov-Dec trades) and report
      how often the rotation test rejects at 0.05. Without this, "inside the
      null" cannot be told apart from INCONCLUSIVE.
  Multiplicity: Holm over the primary family {T1, T2, T3}.

OVERALL VERDICT RULE (fixed in advance):
  CONFIRMED  = T1 and T2 and T3 all PASS and T5 does not break it.
  PARTIAL    = T1 passes but T2 or T3 fails.
  NULL       = T1 fails.
  In every case T4 decides whether the finding is worth anything operationally.

Safety: read-only; no orders; no process touched; writes only under
AUREL_RESEARCH/data/.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400
OUT = {}


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    sys.stdout.flush()


# ----------------------------------------------------------------- load
d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
srt = np.argsort(et, kind="mergesort")
et = et[srt]
R = np.array([t["R"] for t in tr], float)[srt]
hold = np.array([t["hold"] for t in tr], float)[srt]
risk = np.array([t["risk"] for t in tr], float)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])

log("n=%d  span %s .. %s  frozen=%s" % (
    N, datetime.fromtimestamp(int(et[0]), tz=timezone.utc).date(),
    datetime.fromtimestamp(int(et[-1]), tz=timezone.utc).date(), d["frozen"]))
log("exit_reason counts: " + ", ".join(
    "%s=%d" % (k, int((exr == k).sum())) for k in sorted(set(exr.tolist()))))
log("P(TIME) overall = %.5f" % Y.mean())
OUT["n"] = N
OUT["p_time_overall"] = float(Y.mean())
OUT["exit_counts"] = {k: int((exr == k).sum()) for k in sorted(set(exr.tolist()))}

# month index for every rotation, precomputed via a day-number -> month lookup
log("precomputing 365 rotated month labels ...")
d0 = int(et[0]) // DAY
d1 = int(et[-1]) // DAY + 400
LUT = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                for x in range(d0, d1 + 1)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0
MON = np.empty((365, N), np.int8)
for dd in range(365):
    MON[dd] = LUT[dayidx + dd]
log("done. (lut span %d days)" % len(LUT))


def D_stat(y, mask_in, sel):
    """difference of means: selected minus rest, within mask_in"""
    a = y[sel & mask_in]
    b = y[(~sel) & mask_in]
    if len(a) < 30 or len(b) < 30:
        return np.nan
    return float(a.mean() - b.mean())


def rotation_test(y, mask_in, target=(11, 12)):
    sel0 = np.isin(MON[0], target) & mask_in
    obs = D_stat(y, mask_in, np.isin(MON[0], target))
    nul = np.empty(365)
    for dd in range(365):
        nul[dd] = D_stat(y, mask_in, np.isin(MON[dd], target))
    ok = np.isfinite(nul)
    p = float(np.mean(nul[ok] >= obs))
    return dict(obs=obs, n_sel=int(sel0.sum()), n_rest=int((mask_in & ~sel0).sum()),
                null_mean=float(np.nanmean(nul)), null_sd=float(np.nanstd(nul)),
                null_p95=float(np.nanpercentile(nul[ok], 95)),
                null_max=float(np.nanmax(nul[ok])), p_rot=p, nul=nul)


ALL = np.ones(N, bool)

# ------------------------------------------------- descriptive: month table
log("\n=== 0. month table (reproduce rf127 sec.8) ===")
m0 = MON[0]
mt = {}
for m in range(1, 13):
    s = m0 == m
    mt[m] = dict(n=int(s.sum()), p_time=float(Y[s].mean()), meanR=float(R[s].mean()),
                 meanhold=float(hold[s].mean()))
    log("  %02d: n=%5d  P(TIME)=%.4f  meanR=%+.4f  meanhold=%.1f"
        % (m, mt[m]["n"], mt[m]["p_time"], mt[m]["meanR"], mt[m]["meanhold"]))
OUT["month_table"] = mt

# all 12 wraparound 2-month windows, by D
log("\n  all 12 consecutive-month-pair windows, D = P(TIME|win)-P(TIME|rest):")
pairs = [(m, m % 12 + 1) for m in range(1, 13)]
pd_ = []
for (a, b) in pairs:
    sel = np.isin(m0, (a, b))
    pd_.append((a, b, float(Y[sel].mean() - Y[~sel].mean()), int(sel.sum())))
for a, b, v, n in sorted(pd_, key=lambda z: -z[2]):
    log("    %02d-%02d  D=%+.5f  n=%d%s" % (a, b, v, n, "   <-- H130" if (a, b) == (11, 12) else ""))
OUT["pair_windows"] = [dict(a=a, b=b, D=v, n=n) for a, b, v, n in pd_]

# ------------------------------------------------------------- T1
log("\n=== T1 (primary): circular-calendar-rotation test, whole span ===")
t1 = rotation_test(Y, ALL)
log("  D_obs=%+.5f (n_sel=%d, n_rest=%d)" % (t1["obs"], t1["n_sel"], t1["n_rest"]))
log("  rotation null: mean=%+.5f sd=%.5f p95=%+.5f max=%+.5f" %
    (t1["null_mean"], t1["null_sd"], t1["null_p95"], t1["null_max"]))
log("  p_rot = %.4f   -> T1 %s (criterion p<=0.05)" % (t1["p_rot"], "PASS" if t1["p_rot"] <= 0.05 else "FAIL"))
OUT["T1"] = {k: v for k, v in t1.items() if k != "nul"}
OUT["T1"]["pass"] = bool(t1["p_rot"] <= 0.05)

# ------------------------------------------------------------- T2
log("\n=== T2: out-of-sample split (IS 2010-2017 / OOS 2018-2026) ===")
IS = yr <= 2017
OS = yr >= 2018
for nm, msk in (("IS", IS), ("OOS", OS)):
    r = rotation_test(Y, msk)
    log("  %-3s n=%5d  D=%+.5f  null mean=%+.5f p95=%+.5f  p_rot=%.4f"
        % (nm, int(msk.sum()), r["obs"], r["null_mean"], r["null_p95"], r["p_rot"]))
    OUT["T2_" + nm] = {k: v for k, v in r.items() if k != "nul"}
t2ok = (OUT["T2_OOS"]["obs"] > 0) and (OUT["T2_OOS"]["p_rot"] <= 0.10)
log("  -> T2 %s (criterion D_oos>0 and p_rot(OOS)<=0.10)" % ("PASS" if t2ok else "FAIL"))
OUT["T2_pass"] = bool(t2ok)

# ------------------------------------------------------------- T3
log("\n=== T3: per-year sign test ===")
years = sorted(set(yr.tolist()))
pos = 0
tot = 0
rows = []
for y_ in years:
    msk = yr == y_
    sel = np.isin(m0, (11, 12)) & msk
    rest = (~np.isin(m0, (11, 12))) & msk
    if sel.sum() < 20 or rest.sum() < 20:
        rows.append((y_, int(sel.sum()), int(rest.sum()), np.nan))
        continue
    dv = float(Y[sel].mean() - Y[rest].mean())
    rows.append((y_, int(sel.sum()), int(rest.sum()), dv))
    tot += 1
    pos += dv > 0
for y_, a, b, dv in rows:
    log("  %d  n_nd=%4d n_rest=%4d  D=%s" % (y_, a, b, "   n/a" if not np.isfinite(dv) else "%+.4f" % dv))
from math import comb
p_sign = sum(comb(tot, k) for k in range(pos, tot + 1)) / 2.0 ** tot if tot else np.nan
log("  positive %d / %d  one-sided binomial p=%.4f" % (pos, tot, p_sign))
t3ok = (pos >= 12) and (p_sign <= 0.05)
log("  -> T3 %s (criterion >=12/17 positive and p<=0.05)" % ("PASS" if t3ok else "FAIL"))
OUT["T3"] = dict(years=[dict(y=int(a), n_nd=b, n_rest=c, D=(None if not np.isfinite(dv) else dv))
                        for a, b, c, dv in rows], pos=int(pos), tot=int(tot),
                 p_sign=float(p_sign), **{"pass": bool(t3ok)})

# ------------------------------------------------------------- T4 (value)
log("\n=== T4 (VALUE): does the Nov-Dec window touch anything that matters? ===")
val = {}
for nm, y_ in (("meanR", R), ("P(R>=1)", (R >= 1).astype(float)),
               ("meanhold", hold), ("P(exit=TP)", (exr == "TP").astype(float)),
               ("P(exit=SL)", (exr == "SL").astype(float))):
    r = rotation_test(y_, ALL)
    # two-sided-ish: also lower-tail p
    p_lo = float(np.mean(r["nul"][np.isfinite(r["nul"])] <= r["obs"]))
    log("  %-11s D=%+.5f  null mean=%+.5f sd=%.5f  p_hi=%.4f p_lo=%.4f"
        % (nm, r["obs"], r["null_mean"], r["null_sd"], r["p_rot"], p_lo))
    val[nm] = dict(D=r["obs"], null_mean=r["null_mean"], null_sd=r["null_sd"],
                   p_hi=r["p_rot"], p_lo=p_lo)
OUT["T4"] = val
t4_null_on_R = (val["meanR"]["p_hi"] > 0.10) and (val["meanR"]["p_lo"] > 0.10)
log("  -> mean R unaffected: %s (pre-stated expectation)" % ("CONFIRMED" if t4_null_on_R else "NOT CONFIRMED"))
OUT["T4_meanR_null_confirmed"] = bool(t4_null_on_R)

# ------------------------------------------------- T5 counter-argument
log("\n=== T5 (counter-argument): is it just entry volatility? ===")
# strictly causal trailing median of risk over previous 200 trades
W = 200
tm = np.full(N, np.nan)
for i in range(W, N):
    tm[i] = np.median(risk[i - W:i])
rvol = risk / tm
ok = np.isfinite(rvol)
log("  usable trades with causal rvol: %d / %d" % (ok.sum(), N))
log("  rho(log risk, year) check: median risk 2010=%.2f  2026=%.2f"
    % (np.median(risk[yr == 2010]), np.median(risk[yr == max(years)])))
# raw D on the T5 subsample (so strata and raw are comparable)
sel = np.isin(m0, (11, 12))
D_sub = float(Y[ok & sel].mean() - Y[ok & ~sel].mean())
qs = np.nanpercentile(rvol[ok], [20, 40, 60, 80])
bins = np.digitize(rvol, qs)
D_adj = 0.0
wsum = 0.0
log("  rvol quintile strata (D within stratum):")
for s in range(5):
    ms = ok & (bins == s)
    a = ms & sel
    b = ms & ~sel
    if a.sum() < 30 or b.sum() < 30:
        log("    q%d: too small (n_nd=%d)" % (s + 1, a.sum()))
        continue
    ds = float(Y[a].mean() - Y[b].mean())
    w = float(ms.sum())
    D_adj += w * ds
    wsum += w
    log("    q%d  rvol<=%s  n_nd=%4d n_rest=%5d  P(TIME) %0.4f vs %0.4f  D=%+.5f"
        % (s + 1, ("%.2f" % qs[s]) if s < 4 else " inf", a.sum(), b.sum(),
           Y[a].mean(), Y[b].mean(), ds))
D_adj = D_adj / wsum if wsum else np.nan
log("  D_raw(same subsample) = %+.5f    D_adj(rvol-stratified) = %+.5f   ratio=%.3f"
    % (D_sub, D_adj, D_adj / D_sub if D_sub else np.nan))
broke = abs(D_adj) < 0.5 * abs(D_sub)
log("  -> pre-fixed BREAK criterion |D_adj| < 0.5*|D_raw|: %s" % ("BROKEN" if broke else "SURVIVES"))
# also: is rvol itself seasonal?
rv = rotation_test(np.nan_to_num(rvol, nan=float(np.nanmean(rvol[ok]))), ok)
log("  (seasonality of the control itself) D(rvol) = %+.5f  p_hi=%.4f p_lo=%.4f"
    % (rv["obs"], rv["p_rot"], float(np.mean(rv["nul"][np.isfinite(rv["nul"])] <= rv["obs"]))))
OUT["T5"] = dict(D_raw_subsample=D_sub, D_adj=D_adj,
                 ratio=(D_adj / D_sub if D_sub else None), broken=bool(broke),
                 D_rvol=rv["obs"], p_hi_rvol=rv["p_rot"], n_used=int(ok.sum()))

# ------------------------------------------------- T5b mechanism (half-months)
log("\n=== T5b (mechanism): half-month bins around year end ===")
dom = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).day for t in et])
halves = [("Nov1-15", (m0 == 11) & (dom <= 15)), ("Nov16-30", (m0 == 11) & (dom > 15)),
          ("Dec1-15", (m0 == 12) & (dom <= 15)), ("Dec16-31", (m0 == 12) & (dom > 15)),
          ("Jan1-15", (m0 == 1) & (dom <= 15)), ("Jan16-31", (m0 == 1) & (dom > 15))]
base = float(Y[~np.isin(m0, (11, 12))].mean())
hb = {}
for nm, ms in halves:
    hb[nm] = dict(n=int(ms.sum()), p_time=float(Y[ms].mean()), meanR=float(R[ms].mean()))
    log("  %-9s n=%4d  P(TIME)=%.4f  (base non-ND %.4f, D=%+.5f)  meanR=%+.4f"
        % (nm, ms.sum(), Y[ms].mean(), base, Y[ms].mean() - base, R[ms].mean()))
OUT["T5b"] = dict(base_non_nd=base, bins=hb)
# trade density per month (is the engine simply quieter?)
log("  trades per calendar month (density check):")
dens = {m: int((m0 == m).sum()) for m in range(1, 13)}
log("   " + " ".join("%02d:%d" % (m, dens[m]) for m in range(1, 13)))
OUT["density"] = dens

# ------------------------------------------------- T6 power of the null
log("\n=== T6 (power, methodology 423): plant a known excess, does rotation reject? ===")
rng = np.random.default_rng(1280)
powr = {}
sel = np.isin(m0, (11, 12))
n_sel = int(sel.sum())
for eff in (0.005, 0.010, 0.020):
    rej = 0
    reps = 40
    for _ in range(reps):
        y2 = Y.copy()
        # flip a random set of non-TIME Nov-Dec trades to TIME to add `eff` absolute
        cand = np.where(sel & (Y == 0))[0]
        k = int(round(eff * n_sel))
        if k > len(cand):
            k = len(cand)
        idx = rng.choice(cand, size=k, replace=False)
        y2[idx] = 1.0
        obs = float(y2[sel].mean() - y2[~sel].mean())
        nul = np.array([D_stat(y2, ALL, np.isin(MON[dd], (11, 12))) for dd in range(0, 365, 5)])
        p = float(np.mean(nul[np.isfinite(nul)] >= obs))
        rej += p <= 0.05
    powr["%+.3f" % eff] = rej / reps
    log("  planted +%.3f absolute P(TIME) on Nov-Dec -> rejected %d/%d at 0.05" % (eff, rej, reps))
OUT["T6_power"] = powr

# ------------------------------------------------- Holm over primary family
log("\n=== multiplicity: Holm over {T1, T2(OOS), T3} ===")
fam = [("T1", OUT["T1"]["p_rot"]), ("T2_OOS", OUT["T2_OOS"]["p_rot"]), ("T3", OUT["T3"]["p_sign"])]
fam_s = sorted(fam, key=lambda z: z[1])
k = len(fam_s)
holm = {}
prev = 0.0
for i, (nm, p) in enumerate(fam_s):
    adj = min(1.0, max(prev, (k - i) * p))
    prev = adj
    holm[nm] = adj
    log("  %-7s raw p=%.4f  Holm-adj=%.4f  %s" % (nm, p, adj, "pass@0.05" if adj <= 0.05 else "fail@0.05"))
OUT["holm"] = holm

# ------------------------------------------------- verdict
log("\n=== VERDICT (rule fixed before running) ===")
if OUT["T1"]["pass"] and t2ok and t3ok and not broke:
    v = "CONFIRMED"
elif OUT["T1"]["pass"]:
    v = "PARTIAL"
else:
    v = "NULL"
if broke and v != "NULL":
    v += " / DOWNGRADED-TO-VOLATILITY"
log("  T1=%s T2=%s T3=%s T5broken=%s  -> %s" %
    (OUT["T1"]["pass"], t2ok, t3ok, broke, v))
log("  T4 (does it matter): mean R unaffected = %s" % t4_null_on_R)
OUT["verdict"] = v

with open(os.path.join(ROOT, "data", "c128a_yearend_timecap.json"), "w") as f:
    json.dump(OUT, f, indent=1, default=float)
log("\nwrote data/c128a_yearend_timecap.json")
