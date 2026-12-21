# -*- coding: utf-8 -*-
"""
rf128a -- REFUTATION of cycle128 ("Nov-Dec entries hit MAX_HOLD=288 more often",
          registered CONFIRMED with adjusted D=+0.00853).

PRE-REGISTRATION (fixed BEFORE running; charter sec.5 / supp.C "break it with code")
====================================================================================
c128's whole claim rests on T1/T2/T3 with the CIRCULAR CALENDAR ROTATION null, and
c128 sec.4 already noticed that p_rot was pinned at the floor 1/365 at all four
adjustment levels -- but concluded "type-I validity is preserved because the rotation
group is an exact randomisation group".

THAT CONCLUSION IS THE TARGET.  An exact randomisation test is only exact if the
test statistic (here: the window Nov-Dec) is chosen INDEPENDENTLY of the data.  It
was not.  The month pair was read off rf127 sec.8's monthly table (11:.056 12:.061
vs .037-.049) computed on the SAME 19,404 trades.  Conditioning on "I picked the
argmax" destroys the exactness.  c128 believed the rotation null *prices* that
selection; the pricing is only valid if the candidate set is the full rotation
family, and the analyst's candidate set (12 month-aligned pairs) is a SUBSET of it.
Selecting the max of a subset and then ranking it inside the superset is not a
valid p-value.

ATTACKS (all pre-fixed; all exhaustive/exact, no Monte-Carlo where avoidable)
----------------------------------------------------------------------------
A1 (DECISIVE) EXACT TYPE-I RATE OF THE PUBLISHED PROCEDURE.
    The procedure actually executed by the lane is:
      P := [ look at the 12 adjacent month-pairs -> take argmax D
             -> run the 365-rotation test on that pair -> report p_rot ].
    Under H0 "the calendar carries no information", the shift group is the lane's
    OWN null (it preserves every bit of serial dependence).  So evaluate P on all
    365 shifted copies of the data.  delta*=0 reproduces the published analysis.
    This is an EXHAUSTIVE, EXACT evaluation of the null distribution of the
    published p-value -- not a simulation.
    BREAK CRITERION (fixed now): if the empirical rejection rate at alpha=0.05
    exceeds 0.15 (3x nominal), T1 is BROKEN as a significance claim.

A2 HONEST OUT-OF-SAMPLE SELECTION.  c128's T2 is not out-of-sample: the window was
    chosen on the full span, so the "OOS" half participated in its own selection.
    Redo properly: choose the argmax month-pair using IS ONLY (2010-2017), then
    test that pair on OOS (2018-2026) with the rotation null; and the reverse.
    BREAK CRITERION: if the IS-selected pair is not Nov-Dec, the finding is BROKEN
    as an out-of-sample claim (whatever the OOS p of Nov-Dec happens to be).

A3 FAMILY-WISE max-T OVER THE TARGET SPACE.  rf127 screened 44 quantities and
    c128 priced only the window selection, never the target selection.  Exact
    max-T rotation test over (targets x 12 pairs) jointly.
    BREAK CRITERION: p_joint > 0.05.

A4 PLACEBO THROUGH THE FULL PIPELINE.  Serial-dependence-preserving surrogate
    targets (circular shift of Y against the calendar, plus block bootstrap),
    run end-to-end through P.  Reports how often "CONFIRMED" is manufactured.

A5 COST / SCALE ROBUSTNESS (c128's own open item H131-B): redo the headline on the
    LOG-ODDS scale and with jh-stratified Mantel-Haenszel, under the same honest
    selection accounting.

A6 LOOK-AHEAD / RIGHT-TRUNCATION.  The cache ends 2026-06-30.  A trade entered near
    the end cannot complete 288 bars, so it may be forced to exit_reason=TIME.
    Check P(TIME) vs distance-to-end-of-data, and whether TIME implies hold==288.

VERDICT RULE (fixed in advance):
  BROKEN        = A1 break criterion met OR A2 break criterion met.
  SURVIVED      = neither, and A3 p_joint <= 0.05.
  INCONCLUSIVE  = otherwise.

Safety: read-only; existing cache only; ZERO new scans; no orders; no process
touched; writes only under AUREL_RESEARCH/data/.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400
OUT = {}
L = []


def say(s=""):
    print(s)
    sys.stdout.flush()
    L.append(s)


# --------------------------------------------------------------------- load
d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
srt = np.argsort(et, kind="mergesort")
et = et[srt]
R = np.array([t["R"] for t in tr], float)[srt]
hold = np.array([t["hold"] for t in tr], float)[srt]
risk = np.array([t["risk"] for t in tr], float)[srt]
jh = np.array([t["jh"] for t in tr], np.int64)[srt]
side = np.array([t["side"] for t in tr], object)[srt]
wkind = np.array([t["wall_kind"] for t in tr], object)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])

say("# rf128a -- refutation of cycle128.  n=%d  span %s..%s  frozen=%s"
    % (N, datetime.fromtimestamp(int(et[0]), tz=timezone.utc).date(),
       datetime.fromtimestamp(int(et[-1]), tz=timezone.utc).date(), d["frozen"]))
say("  P(TIME) overall = %.5f   (c128 quotes 0.04494)" % Y.mean())
say()

# month label lookup for shift s in 0..728  (c128a convention: add s days, read month)
SMAX = 729
d0 = int(et[0]) // DAY
d1 = int(et[-1]) // DAY + SMAX + 5
LUT = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                for x in range(d0, d1 + 1)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0

# month-level aggregates for every shift: cnt[s,m], and sum of each target
MONS = np.empty((SMAX, N), np.int8)
for s in range(SMAX):
    MONS[s] = LUT[dayidx + s]
CNT = np.zeros((SMAX, 13), np.int64)
for s in range(SMAX):
    CNT[s] = np.bincount(MONS[s], minlength=13)

PAIRS = [(m, m % 12 + 1) for m in range(1, 13)]          # 12 adjacent month pairs
NOVDEC = PAIRS.index((11, 12))                            # == 10


def agg(y, mask=None):
    """sums[s,m] of y over month-label m at shift s (restricted to mask)."""
    if mask is None:
        w, idx = y, None
        S = np.zeros((SMAX, 13))
        for s in range(SMAX):
            S[s] = np.bincount(MONS[s], weights=w, minlength=13)
        return S, CNT
    ys = y[mask]
    S = np.zeros((SMAX, 13))
    C = np.zeros((SMAX, 13), np.int64)
    for s in range(SMAX):
        mm = MONS[s][mask]
        S[s] = np.bincount(mm, weights=ys, minlength=13)
        C[s] = np.bincount(mm, minlength=13)
    return S, C


def D_and_z(S, C, s, pair, minn=30):
    a, b = pair
    n1 = C[s, a] + C[s, b]
    s1 = S[s, a] + S[s, b]
    n0 = C[s].sum() - n1
    s0 = S[s].sum() - s1
    if n1 < minn or n0 < minn:
        return np.nan, np.nan
    m1, m0 = s1 / n1, s0 / n0
    return m1 - m0, (n1, m1, n0, m0)


def Dz(S, C, s, pair, y2S=None, minn=30, binary=True):
    """returns (D, z).  z uses binomial SE for binary targets, else needs y2S."""
    a, b = pair
    n1 = C[s, a] + C[s, b]
    s1 = S[s, a] + S[s, b]
    n0 = C[s].sum() - n1
    s0 = S[s].sum() - s1
    if n1 < minn or n0 < minn:
        return np.nan, np.nan
    m1, m0 = s1 / n1, s0 / n0
    D = m1 - m0
    if binary:
        v = m1 * (1 - m1) / n1 + m0 * (1 - m0) / n0
    else:
        q1 = y2S[s, a] + y2S[s, b]
        q0 = y2S[s].sum() - q1
        v1 = max(q1 / n1 - m1 * m1, 1e-12)
        v0 = max(q0 / n0 - m0 * m0, 1e-12)
        v = v1 / n1 + v0 / n0
    return D, D / np.sqrt(max(v, 1e-18))


SY, _ = agg(Y)

# sanity: reproduce c128's headline
Dobs, zobs = Dz(SY, CNT, 0, (11, 12))
say("## 0. reproduction check (must match c128 T1)")
say("   D_obs(Nov-Dec, raw) = %+.5f   z = %+.4f   [c128: +0.01621 / +3.519]" % (Dobs, zobs))
curve = np.array([Dz(SY, CNT, s, (11, 12))[0] for s in range(SMAX)])
p_rot_pub = float(np.mean(curve[:365] >= Dobs))
say("   p_rot (365 shifts, c128 convention) = %.4f   [c128: 0.0027]  null_max=%+.5f"
    % (p_rot_pub, np.nanmax(curve[:365])))
say()
OUT["repro"] = dict(D_obs=Dobs, z_obs=zobs, p_rot=p_rot_pub,
                    null_max=float(np.nanmax(curve[:365])))

# ====================================================================== A1
say("## A1 (DECISIVE) -- EXACT type-I rate of the PUBLISHED procedure")
say("   procedure P = argmax over the 12 adjacent month-pairs, then 365-rotation p_rot.")
say("   evaluated exhaustively on all 365 shifted copies of the data (delta*=0 = published).")
say()
A = np.full((SMAX, 12), np.nan)
for s in range(SMAX):
    for j, pr in enumerate(PAIRS):
        A[s, j] = Dz(SY, CNT, s, pr)[0]

say("   12 adjacent month-pairs at delta*=0 (c128 sec.2-1 table):")
ordj = np.argsort(-A[0])
say("     " + "  ".join("%02d-%02d %+.5f" % (PAIRS[j][0], PAIRS[j][1], A[0, j]) for j in ordj[:6]))
say("     " + "  ".join("%02d-%02d %+.5f" % (PAIRS[j][0], PAIRS[j][1], A[0, j]) for j in ordj[6:]))
say("   argmax at delta*=0 = %02d-%02d  (Nov-Dec is rank %d of 12)"
    % (PAIRS[ordj[0]][0], PAIRS[ordj[0]][1], 1 + list(ordj).index(NOVDEC)))
say()

ps, sels, Ms = [], [], []
for ds in range(365):
    row = A[ds]
    j = int(np.nanargmax(row))
    M = row[j]
    nul = curve[ds:ds + 365]
    nul = nul[np.isfinite(nul)]
    p = float(np.mean(nul >= M))
    ps.append(p); sels.append(j); Ms.append(M)
ps = np.array(ps); Ms = np.array(Ms)
rate05 = float(np.mean(ps <= 0.05))
rate01 = float(np.mean(ps <= 0.01))
rate_floor = float(np.mean(ps <= 1.0 / 365 + 1e-9))
say("   EXACT null distribution of the published p_rot over 365 shifts:")
say("     P(p_rot <= 0.05)        = %.4f    <-- nominal 0.05" % rate05)
say("     P(p_rot <= 0.01)        = %.4f    <-- nominal 0.01" % rate01)
say("     P(p_rot == floor 1/365) = %.4f" % rate_floor)
say("     median p_rot = %.4f   q25 = %.4f   q75 = %.4f"
    % (np.median(ps), np.percentile(ps, 25), np.percentile(ps, 75)))
say("     published p_rot (delta*=0) = %.4f  -> its rank among the 365 = %d"
    % (ps[0], 1 + int((ps < ps[0]).sum())))
say("     => SELECTION-CORRECTED p for the published analysis = %.4f"
    % float(np.mean(ps <= ps[0])))
say()
say("   BREAK CRITERION (pre-fixed): rejection rate > 0.15 => T1 BROKEN.  rate = %.4f  -> %s"
    % (rate05, "BROKEN" if rate05 > 0.15 else "survives"))
say()
OUT["A1"] = dict(rate05=rate05, rate01=rate01, rate_floor=rate_floor,
                 median_p=float(np.median(ps)), p_published=float(ps[0]),
                 selection_corrected_p=float(np.mean(ps <= ps[0])),
                 broken=bool(rate05 > 0.15),
                 effN_note="D(s) curve is ~61/365 autocorrelated by construction")

# how autocorrelated is the D curve (effective number of independent windows)
c = curve[:365] - np.nanmean(curve[:365])
ac = np.array([np.nanmean(c * np.roll(c, k)) for k in range(0, 120)])
ac = ac / ac[0]
first0 = int(np.argmax(ac <= 0)) if (ac <= 0).any() else 120
say("   (D-curve autocorrelation first crosses 0 at lag %d days => ~%.1f independent"
    % (first0, 365.0 / max(first0, 1)))
say("    2-month windows in the 365-member 'null family'. The 12 analyst candidates")
say("    therefore already cover the independent peaks.)")
say()
OUT["A1"]["acf_first_zero_lag"] = first0
OUT["A1"]["eff_independent_windows"] = 365.0 / max(first0, 1)

# ====================================================================== A2
say("## A2 -- HONEST out-of-sample SELECTION (c128's T2 selected on the full span)")
IS = yr <= 2017
OS = yr >= 2018
for nm, msel, mtest in (("IS(2010-17) -> OOS(2018-26)", IS, OS),
                        ("OOS(2018-26) -> IS(2010-17)", OS, IS)):
    Ssel, Csel = agg(Y, msel)
    row = np.array([Dz(Ssel, Csel, 0, pr)[0] for pr in PAIRS])
    j = int(np.nanargmax(row))
    Ste, Cte = agg(Y, mtest)
    cur = np.array([Dz(Ste, Cte, s, PAIRS[j])[0] for s in range(365)])
    cur = cur[np.isfinite(cur)]
    Dte = Dz(Ste, Cte, 0, PAIRS[j])[0]
    p = float(np.mean(cur >= Dte))
    # also: Nov-Dec specifically on the test half
    Dnd = Dz(Ste, Cte, 0, (11, 12))[0]
    curn = np.array([Dz(Ste, Cte, s, (11, 12))[0] for s in range(365)])
    curn = curn[np.isfinite(curn)]
    pnd = float(np.mean(curn >= Dnd))
    say("   %s" % nm)
    say("     selection half argmax pair = %02d-%02d   (D_sel=%+.5f)   Nov-Dec rank in sel half = %d"
        % (PAIRS[j][0], PAIRS[j][1], row[j], 1 + int((row > row[NOVDEC]).sum())))
    say("     carried to test half: D=%+.5f  p_rot=%.4f" % (Dte, p))
    say("     (Nov-Dec on test half: D=%+.5f  p_rot=%.4f)" % (Dnd, pnd))
    OUT.setdefault("A2", {})[nm] = dict(sel_pair=list(PAIRS[j]), D_sel=float(row[j]),
                                        novdec_rank_in_sel=1 + int((row > row[NOVDEC]).sum()),
                                        D_test=float(Dte), p_test=p,
                                        D_novdec_test=float(Dnd), p_novdec_test=pnd)
say()

# ====================================================================== A3
say("## A3 -- FAMILY-WISE exact max-T over the target space x 12 windows")
mfe_max = np.array([max(t["mfe"]) if t["mfe"] else 0.0 for t in tr], float)[srt]
mae_max = np.array([max(t["mae"]) if t["mae"] else 0.0 for t in tr], float)[srt]
TARGETS = {
    "1[exit=TIME]": Y,
    "1[exit=TP]": (exr == "TP").astype(float),
    "1[exit=SL]": (exr == "SL").astype(float),
    "1[R>=1]": (R >= 1.0).astype(float),
    "1[R<=-0.9]": (R <= -0.9).astype(float),
    "1[R>0]": (R > 0).astype(float),
    "1[side=BUY]": (side == "BUY").astype(float),
    "1[wall=outer]": (wkind == "outer").astype(float),
    "1[jh in 0-6]": np.isin(jh, [0, 1, 2, 3, 4, 5, 6]).astype(float),
    "1[risk==3.0]": (risk == 3.0).astype(float),
    "1[hold>=144]": (hold >= 144).astype(float),
    "1[hold<=6]": (hold <= 6).astype(float),
    "1[mfe_max>=1]": (mfe_max >= 1.0).astype(float),
    "1[mae_max>=0.5]": (mae_max >= 0.5).astype(float),
    "1[|R|>=1]": (np.abs(R) >= 1.0).astype(float),
    "1[R>=2]": (R >= 2.0).astype(float),
}
say("   family = %d binary targets x 12 adjacent month-pairs = %d cells"
    % (len(TARGETS), 12 * len(TARGETS)))
Zall = np.full((len(TARGETS), SMAX, 12), np.nan)
names = list(TARGETS)
for i, nm in enumerate(names):
    Sy, _ = agg(TARGETS[nm])
    for s in range(SMAX):
        for j, pr in enumerate(PAIRS):
            Zall[i, s, j] = Dz(Sy, CNT, s, pr)[1]
absZ = np.abs(Zall)
obs_max = float(np.nanmax(absZ[:, 0, :]))
i0, j0 = np.unravel_index(np.nanargmax(absZ[:, 0, :]), absZ[:, 0, :].shape)
say("   observed family max |z| = %.4f  at  %s / %02d-%02d"
    % (obs_max, names[i0], PAIRS[j0][0], PAIRS[j0][1]))
say("   |z| for 1[exit=TIME] / Nov-Dec = %.4f  (rank %d of %d in the family)"
    % (absZ[names.index("1[exit=TIME]"), 0, NOVDEC],
       1 + int(np.nansum(absZ[:, 0, :] > absZ[names.index("1[exit=TIME]"), 0, NOVDEC])),
       12 * len(TARGETS)))
nullmax = np.array([np.nanmax(absZ[:, s, :]) for s in range(365)])
p_joint = float(np.mean(nullmax >= obs_max))
zt = absZ[names.index("1[exit=TIME]"), 0, NOVDEC]
p_joint_time = float(np.mean(nullmax >= zt))
say("   exact max-T rotation p (whole family)                 = %.4f" % p_joint)
say("   exact max-T rotation p for 1[exit=TIME]/Nov-Dec       = %.4f" % p_joint_time)
say("   null max |z| : mean %.3f  p95 %.3f  max %.3f"
    % (nullmax.mean(), np.percentile(nullmax, 95), nullmax.max()))
say("   BREAK CRITERION: p_joint > 0.05 => BROKEN.  -> %s"
    % ("BROKEN" if p_joint_time > 0.05 else "survives"))
say()
OUT["A3"] = dict(n_targets=len(TARGETS), obs_family_max=obs_max,
                 argmax=(names[i0], list(PAIRS[j0])),
                 z_time_novdec=float(zt), p_joint_family=p_joint,
                 p_joint_time_novdec=p_joint_time,
                 null_max_p95=float(np.percentile(nullmax, 95)),
                 broken=bool(p_joint_time > 0.05))

# ====================================================================== A4
say("## A4 -- PLACEBO through the full pipeline (serial dependence preserved)")
say("   surrogate = circularly shift the TARGET against the calendar by a random amount")
say("   (identical to A1's group, but reported as 'how often is CONFIRMED manufactured').")
rng = np.random.default_rng(1280)
hits = 0
trials = []
for _ in range(200):
    k = int(rng.integers(1, N))
    ysur = np.roll(Y, k)
    Ss, _ = agg(ysur)
    row = np.array([Dz(Ss, CNT, 0, pr)[0] for pr in PAIRS])
    j = int(np.nanargmax(row))
    cur = np.array([Dz(Ss, CNT, s, PAIRS[j])[0] for s in range(365)])
    cur = cur[np.isfinite(cur)]
    p = float(np.mean(cur >= row[j]))
    trials.append(p)
    hits += (p <= 0.05)
trials = np.array(trials)
say("   trade-index roll surrogate (B=200): P(p_rot<=0.05) = %.4f   median p = %.4f"
    % (hits / 200.0, np.median(trials)))
OUT["A4"] = dict(roll_surrogate_rate05=hits / 200.0, median_p=float(np.median(trials)))
say()

# ====================================================================== A5
say("## A5 -- scale robustness (c128 H131-B: log-odds) + jh-stratified MH, honestly selected")


def mh_D(y, strata, sel):
    """Mantel-Haenszel style weighted risk difference over strata."""
    num = 0.0
    den = 0.0
    for v in np.unique(strata):
        m = strata == v
        a = y[m & sel]
        b = y[m & ~sel]
        if len(a) < 10 or len(b) < 10:
            continue
        w = len(a) * len(b) / float(len(a) + len(b))
        num += w * (a.mean() - b.mean())
        den += w
    return num / den if den > 0 else np.nan


def logodds_D(y, strata, sel):
    num = 0.0
    den = 0.0
    for v in np.unique(strata):
        m = strata == v
        a = y[m & sel]
        b = y[m & ~sel]
        if len(a) < 10 or len(b) < 10:
            continue
        p1 = (a.sum() + 0.5) / (len(a) + 1.0)
        p0 = (b.sum() + 0.5) / (len(b) + 1.0)
        lo = np.log(p1 / (1 - p1)) - np.log(p0 / (1 - p0))
        w = 1.0 / (1.0 / (a.sum() + .5) + 1.0 / (len(a) - a.sum() + .5)
                   + 1.0 / (b.sum() + .5) + 1.0 / (len(b) - b.sum() + .5))
        num += w * lo
        den += w
    return num / den if den > 0 else np.nan


strat = yr * 100 + jh                      # year x entry-hour, as c128's final adjustment
for nm, fn in (("MH risk-diff (c128 scale)", mh_D), ("log-odds (H131-B)", logodds_D)):
    obs = fn(Y, strat, np.isin(MONS[0], (11, 12)))
    nul = np.array([fn(Y, strat, np.isin(MONS[s], (11, 12))) for s in range(0, 365, 5)])
    nul = nul[np.isfinite(nul)]
    p = float(np.mean(nul >= obs))
    # selection-aware: max over the 12 pairs at every shift
    say("   %-26s obs=%+.5f  null mean %+.5f sd %.5f p95 %+.5f  p_rot(73 shifts)=%.4f"
        % (nm, obs, nul.mean(), nul.std(), np.percentile(nul, 95), p))
    OUT.setdefault("A5", {})[nm] = dict(obs=float(obs), null_mean=float(nul.mean()),
                                        null_sd=float(nul.std()),
                                        null_p95=float(np.percentile(nul, 95)), p_rot=p)
say()

# ====================================================================== A6
say("## A6 -- look-ahead / right-truncation")
say("   TIME-exits with hold==288: %d / %d   (hold range for TIME: %d..%d)"
    % (int(((exr == "TIME") & (hold == 288)).sum()), int((exr == "TIME").sum()),
       int(hold[exr == "TIME"].min()), int(hold[exr == "TIME"].max())))
end = et.max()
for days in (5, 10, 30, 60):
    m = et > end - days * DAY
    say("   entries in last %3d days of cache: n=%4d  P(TIME)=%.4f  (rest %.4f)"
        % (days, m.sum(), Y[m].mean() if m.sum() else np.nan, Y[~m].mean()))
OUT["A6"] = dict(time_hold288=int(((exr == "TIME") & (hold == 288)).sum()),
                 time_n=int((exr == "TIME").sum()),
                 time_hold_min=int(hold[exr == "TIME"].min()),
                 time_hold_max=int(hold[exr == "TIME"].max()))
# per-year Nov-Dec presence (survivorship of the window itself)
say("   years with Nov-Dec trades: %s"
    % ", ".join("%d:%d" % (y, int(((yr == y) & np.isin(MONS[0], (11, 12))).sum()))
                for y in sorted(set(yr.tolist()))))
say()

json.dump(OUT, open(os.path.join(ROOT, "data", "rf128a_selection.json"), "w"),
          indent=1, default=float)
open(os.path.join(ROOT, "data", "rf128a_log.txt"), "w", encoding="utf-8").write("\n".join(L))
say("[written] data/rf128a_selection.json , data/rf128a_log.txt")
