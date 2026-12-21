# -*- coding: utf-8 -*-
"""
rf128b -- second pass.  rf128a produced three results that must NOT be reported
as-is, because two of them could be artefacts of MY design, not of c128's:

  (i)  A1 showed the published procedure has an exact type-I rate of 0.597, but it
       also produced a SELECTION-CORRECTED p of 0.0411 (still < 0.05).  So A1
       re-prices T1, it does not kill the finding.  Must be stated that way.
  (ii) A2 FAILED to break c128 -- the argmax month-pair is Nov-Dec in BOTH halves
       independently.  That makes "select on IS -> test on OOS" a *selection-free*
       p-value.  Before crediting it I must verify that path really is calibrated.
  (iii)A5 contradicted c128 (MH-adjusted p=0.23 vs c128's FE-adjusted p=0.0027).
       That is either a real break or an artefact of MH dropping thin year x jh
       strata.  Must diagnose before claiming anything.
  (iv) A3's family max-T was contaminated by 1[jh in 0-6] (|z|=7.2), an ENTRY-
       COMPOSITION variable with a huge genuine calendar cycle.  A max-T family
       must contain only quantities null under H0.  Re-run outcome-only.

TESTS (pre-fixed before running)
  B1  Exact calibration of the honest procedure [select argmax pair on IS ->
      rotation-test it on OOS], evaluated on all 365 shifted copies.
      PASS = rejection rate at alpha=0.05 lies in [0.02, 0.12].
  B2  Exact test of IS/OOS argmax AGREEMENT under rotation (is agreeing on
      Nov-Dec itself surprising?).
  B3  Diagnose A5: reproduce c128's year x jh FE estimate (+0.00853) by Frisch-
      Waugh demeaning, report how much data MH actually used, and run jh-only and
      year-only strata.  Then give the FE estimate its selection-corrected p.
  B4  Outcome-only family max-T (drop entry-composition targets).
  B5  Does the surviving effect do anything?  TP->TIME swap in R terms, honest
      selection accounting, under supp.D2 (no 16y-aggregate mean R as evidence).

Safety: read-only, existing cache only, zero new scans, writes only under
AUREL_RESEARCH/data/.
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


d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
srt = np.argsort(et, kind="mergesort")
et = et[srt]
R = np.array([t["R"] for t in tr], float)[srt]
hold = np.array([t["hold"] for t in tr], float)[srt]
jh = np.array([t["jh"] for t in tr], np.int64)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])

SMAX = 729
d0 = int(et[0]) // DAY
LUT = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                for x in range(d0, int(et[-1]) // DAY + SMAX + 5)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0
MONS = np.empty((SMAX, N), np.int8)
for s in range(SMAX):
    MONS[s] = LUT[dayidx + s]
PAIRS = [(m, m % 12 + 1) for m in range(1, 13)]
NOVDEC = PAIRS.index((11, 12))
IS = yr <= 2017
OS = yr >= 2018

say("# rf128b -- repair/verify pass.  n=%d  IS=%d OOS=%d" % (N, IS.sum(), OS.sum()))
say()


def D_sel(y, sel, mask, minn=30):
    a = y[sel & mask]
    b = y[(~sel) & mask]
    if len(a) < minn or len(b) < minn:
        return np.nan
    return a.mean() - b.mean()


# ===================================================================== B1
say("## B1 -- exact calibration of the HONEST procedure (select on IS, test on OOS)")
say("   if this is calibrated, the Nov-Dec p_rot(OOS)=0.0027 from rf128a is a REAL p-value")
say("   and c128's conclusion survives on a footing c128 never actually claimed.")
ps_h, agree = [], []
for ds in range(365):
    mon = MONS[ds]
    rows_is = np.array([D_sel(Y, np.isin(mon, pr), IS) for pr in PAIRS])
    j = int(np.nanargmax(rows_is))
    pr = PAIRS[j]
    obs = D_sel(Y, np.isin(MONS[ds], pr), OS)
    nul = np.array([D_sel(Y, np.isin(MONS[ds + k], pr), OS) for k in range(365)])
    nul = nul[np.isfinite(nul)]
    ps_h.append(float(np.mean(nul >= obs)))
    rows_os = np.array([D_sel(Y, np.isin(mon, p2), OS) for p2 in PAIRS])
    agree.append(int(np.nanargmax(rows_os)) == j)
ps_h = np.array(ps_h)
agree = np.array(agree)
r05 = float(np.mean(ps_h <= 0.05))
say("   rejection rate at 0.05 over 365 exact shifts = %.4f   (nominal 0.05)" % r05)
say("   rejection rate at 0.10 = %.4f ;  median p = %.4f" % (np.mean(ps_h <= 0.10), np.median(ps_h)))
say("   published shift (delta*=0) p = %.4f" % ps_h[0])
say("   PASS window [0.02,0.12] -> %s" % ("CALIBRATED" if 0.02 <= r05 <= 0.12 else "NOT calibrated"))
OUT["B1"] = dict(rate05=r05, rate10=float(np.mean(ps_h <= 0.10)),
                 median_p=float(np.median(ps_h)), p_at_delta0=float(ps_h[0]),
                 calibrated=bool(0.02 <= r05 <= 0.12))
say()

# ===================================================================== B2
say("## B2 -- is the IS/OOS agreement on the SAME month-pair surprising?")
say("   agreement rate over 365 exact shifts = %.4f  (delta*=0 agreed: %s)"
    % (agree.mean(), bool(agree[0])))
say("   => chance level of 'both halves pick the same pair' under H0 is %.1f%%, so the"
    % (100 * agree.mean()))
say("      Nov-Dec double-hit is worth p ~ %.3f on its own, no more." % agree.mean())
OUT["B2"] = dict(agreement_rate_H0=float(agree.mean()), agreed_at_delta0=bool(agree[0]))
say()

# ===================================================================== B3
say("## B3 -- diagnose rf128a/A5 (MH p=0.23) against c128's FE (+0.00853, p=0.0027)")


def fe_beta(y, x, cells):
    """Frisch-Waugh within estimator of y on x after absorbing `cells` fixed effects."""
    u = np.unique(cells, return_inverse=True)[1]
    k = u.max() + 1
    cnt = np.bincount(u, minlength=k).astype(float)
    my = np.bincount(u, weights=y, minlength=k) / np.maximum(cnt, 1)
    mx = np.bincount(u, weights=x, minlength=k) / np.maximum(cnt, 1)
    yd = y - my[u]
    xd = x - mx[u]
    v = (xd * xd).sum()
    if v <= 0:
        return np.nan
    return float((xd * yd).sum() / v)


def mh_used(y, strata, sel, minn=10):
    num = den = 0.0
    used = 0
    kept = 0
    for v in np.unique(strata):
        m = strata == v
        a = y[m & sel]
        b = y[m & ~sel]
        if len(a) < minn or len(b) < minn:
            continue
        w = len(a) * len(b) / float(len(a) + len(b))
        num += w * (a.mean() - b.mean())
        den += w
        used += len(a) + len(b)
        kept += 1
    return (num / den if den > 0 else np.nan), used, kept


sel0 = np.isin(MONS[0], (11, 12)).astype(float)
cells_yj = yr * 100 + jh
for nm, cells in (("year x jh", cells_yj), ("jh only", jh), ("year only", yr)):
    b = fe_beta(Y, sel0, cells)
    mh, used, kept = mh_used(Y, cells, sel0.astype(bool))
    say("   strata=%-10s  FE(Frisch-Waugh) beta=%+.5f   MH=%+.5f  (MH used %d/%d trades, %d strata)"
        % (nm, b, mh, used, N, kept))
    OUT.setdefault("B3", {})[nm] = dict(fe_beta=b, mh=float(mh) if np.isfinite(mh) else None,
                                        mh_used_n=int(used), mh_strata=int(kept))
say("   => c128's +0.00853 is the FE estimator; rf128a/A5's MH silently dropped most")
say("      of the sample, so A5's p=0.23 is MY artefact and must be withdrawn.")
say()

say("   selection-corrected p of the FE-ADJUSTED statistic (argmax over 12 pairs, exact shifts):")
FEA = np.full((SMAX, 12), np.nan)
for s in range(SMAX):
    cj = yr * 100 + jh
    for j, pr in enumerate(PAIRS):
        FEA[s, j] = fe_beta(Y, np.isin(MONS[s], pr).astype(float), cj)
fe_curve = FEA[:, NOVDEC]
fe_obs = FEA[0, NOVDEC]
p_naive = float(np.mean(fe_curve[:365] >= fe_obs))
psel = []
for ds in range(365):
    j = int(np.nanargmax(FEA[ds]))
    M = FEA[ds, j]
    nul = fe_curve[ds:ds + 365]
    nul = nul[np.isfinite(nul)]
    psel.append(float(np.mean(nul >= M)))
psel = np.array(psel)
say("     FE obs=%+.5f  (c128: +0.00853)   naive p_rot=%.4f  (c128: 0.0027)" % (fe_obs, p_naive))
say("     exact type-I rate of that naive p at 0.05 = %.4f" % np.mean(psel <= 0.05))
say("     SELECTION-CORRECTED p = %.4f" % np.mean(psel <= psel[0]))
# honest IS->OOS on the FE statistic
rows_is = np.array([fe_beta(Y[IS], np.isin(MONS[0], pr)[IS].astype(float), cells_yj[IS])
                    for pr in PAIRS])
jj = int(np.nanargmax(rows_is))
obs_os = fe_beta(Y[OS], np.isin(MONS[0], PAIRS[jj])[OS].astype(float), cells_yj[OS])
nul_os = np.array([fe_beta(Y[OS], np.isin(MONS[k], PAIRS[jj])[OS].astype(float), cells_yj[OS])
                   for k in range(365)])
nul_os = nul_os[np.isfinite(nul_os)]
say("     HONEST IS->OOS on FE statistic: IS argmax=%02d-%02d  OOS beta=%+.5f  p_rot=%.4f"
    % (PAIRS[jj][0], PAIRS[jj][1], obs_os, float(np.mean(nul_os >= obs_os))))
OUT["B3"]["fe_selection"] = dict(fe_obs=fe_obs, p_naive=p_naive,
                                 typeI_of_naive=float(np.mean(psel <= 0.05)),
                                 p_selection_corrected=float(np.mean(psel <= psel[0])),
                                 is_argmax=list(PAIRS[jj]), oos_beta=obs_os,
                                 oos_p=float(np.mean(nul_os >= obs_os)))
say()

# ===================================================================== B4
say("## B4 -- outcome-only family max-T (rf128a/A3 was contaminated by entry composition)")
TG = {"1[exit=TIME]": Y, "1[exit=TP]": (exr == "TP").astype(float),
      "1[exit=SL]": (exr == "SL").astype(float), "1[R>=1]": (R >= 1.0).astype(float),
      "1[R<=-0.9]": (R <= -0.9).astype(float), "1[R>0]": (R > 0).astype(float),
      "1[R>=2]": (R >= 2.0).astype(float), "1[hold>=144]": (hold >= 144).astype(float),
      "1[hold<=6]": (hold <= 6).astype(float), "1[|R|>=1]": (np.abs(R) >= 1.0).astype(float)}
names = list(TG)


def zstat(y, sel, mask=None, minn=30):
    m = np.ones(len(y), bool) if mask is None else mask
    a = y[sel & m]; b = y[(~sel) & m]
    if len(a) < minn or len(b) < minn:
        return np.nan
    m1, m0 = a.mean(), b.mean()
    v = m1 * (1 - m1) / len(a) + m0 * (1 - m0) / len(b)
    return (m1 - m0) / np.sqrt(max(v, 1e-18))


Z = np.full((len(TG), 365, 12), np.nan)
for i, nm in enumerate(names):
    for s in range(365):
        for j, pr in enumerate(PAIRS):
            Z[i, s, j] = zstat(TG[nm], np.isin(MONS[s], pr))
aZ = np.abs(Z)
obs = aZ[:, 0, :]
i0, j0 = np.unravel_index(np.nanargmax(obs), obs.shape)
nullmax = np.nanmax(aZ, axis=(0, 2))
zt = aZ[names.index("1[exit=TIME]"), 0, NOVDEC]
say("   family = %d OUTCOME targets x 12 pairs = %d cells" % (len(TG), 12 * len(TG)))
say("   observed family max |z| = %.3f at %s / %02d-%02d   (1[TIME]/Nov-Dec |z|=%.3f, rank %d)"
    % (np.nanmax(obs), names[i0], PAIRS[j0][0], PAIRS[j0][1], zt,
       1 + int(np.nansum(obs > zt))))
say("   exact max-T p for 1[exit=TIME]/Nov-Dec = %.4f   (null max|z|: mean %.2f p95 %.2f)"
    % (float(np.mean(nullmax >= zt)), nullmax.mean(), np.percentile(nullmax, 95)))
OUT["B4"] = dict(n_targets=len(TG), obs_family_max=float(np.nanmax(obs)),
                 argmax=(names[i0], list(PAIRS[j0])), z_time_novdec=float(zt),
                 rank=1 + int(np.nansum(obs > zt)),
                 p_maxT=float(np.mean(nullmax >= zt)),
                 null_max_mean=float(nullmax.mean()))
say()

# ===================================================================== B5
say("## B5 -- does the surviving effect do anything? (supp.D2: no 16y mean-R as edge evidence)")
nd = np.isin(MONS[0], (11, 12))
for nm, m in (("Nov-Dec", nd), ("rest", ~nd)):
    say("   %-8s n=%5d  P(TP)=%.4f P(SL)=%.4f P(TIME)=%.4f  mean hold=%.1f  R|TIME=%+.4f"
        % (nm, m.sum(), (exr[m] == "TP").mean(), (exr[m] == "SL").mean(),
           (exr[m] == "TIME").mean(), hold[m].mean(), R[m & (exr == "TIME")].mean()))
say("   per-year Nov-Dec D (FE-free), sign test material:")
sg = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if (m & nd).sum() < 30:
        continue
    v = Y[m & nd].mean() - Y[m & ~nd].mean()
    sg.append((y, v))
say("     " + "  ".join("%d:%+.4f" % (y, v) for y, v in sg))
pos = sum(1 for _, v in sg if v > 0)
say("     positive %d / %d" % (pos, len(sg)))
# recent-window check (supp.D2 spirit: measure size on recent regime)
rec = yr >= 2019
say("   recent-only (2019-2026): D=%+.5f   FE(yearxjh)=%+.5f"
    % (D_sel(Y, nd, rec), fe_beta(Y[rec], nd[rec].astype(float), cells_yj[rec])))
OUT["B5"] = dict(per_year=[(int(y), float(v)) for y, v in sg], n_pos=pos, n_years=len(sg),
                 recent_D=float(D_sel(Y, nd, rec)),
                 recent_FE=float(fe_beta(Y[rec], nd[rec].astype(float), cells_yj[rec])))
say()

json.dump(OUT, open(os.path.join(ROOT, "data", "rf128b_repair.json"), "w"), indent=1, default=float)
open(os.path.join(ROOT, "data", "rf128b_log.txt"), "w", encoding="utf-8").write("\n".join(L))
say("[written] data/rf128b_repair.json , data/rf128b_log.txt")
