# -*- coding: utf-8 -*-
"""
rf128c -- closing pass.  rf128b showed BOTH of c128's significance paths are
mis-calibrated under the lane's own null (naive rotation: type-I 0.597;
honest IS->OOS: type-I 0.280; half-agreement: 0.364 by chance).  Before writing
a verdict I must rule out the one benign explanation:

  "the mis-calibration is CAUSED BY the Nov-Dec effect itself" -- i.e. if the real
  annual cycle has a broad peak, then at many shifts the window still overlaps it,
  D_IS and D_OOS stay correlated, and the procedure looks anti-conservative when in
  fact the effect is real.  If so my break collapses.

C1  Measure corr(D_IS(s), D_OOS(s)) over the 365 window positions, and RE-measure
    it with every shift whose window touches the Nov-Dec region removed.
    If the correlation survives removal -> the IS/OOS persistence is a generic
    property of this calendar (confound), and the break stands.
C2  Calibration of the honest IS->OOS procedure on the jh-ADJUSTED statistic
    (jh-stratified MH == the within/FE estimator, uses 100% of the sample,
    verified identical in rf128b/B3).  Does c128's own adjustment fix it?
C3  T3 (per-year sign test, 12/16, binomial p=0.0384) has never been given a
    rotation null.  Exact null of the sign count over all 365 shifts.
C4  Log-odds (H131-B) done properly, jh strata, 100% of data, with its exact
    selection-corrected p.
C5  Final calibrated-p summary.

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
jh = np.array([t["jh"] for t in tr], np.int64)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])
years = np.array(sorted(set(yr.tolist())))
yidx = np.searchsorted(years, yr)

SMAX = 729
d0 = int(et[0]) // DAY
LUT = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                for x in range(d0, int(et[-1]) // DAY + SMAX + 5)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0
PAIRS = [(m, m % 12 + 1) for m in range(1, 13)]
NOVDEC = 10
IS = yr <= 2017
OS = yr >= 2018
NJ = 24
NY = len(years)

say("# rf128c -- closing pass.  n=%d  IS=%d OOS=%d  years=%d" % (N, IS.sum(), OS.sum(), NY))
say()

# ---- aggregates per shift: counts and Y-sums indexed by (month, jh) and (month, year)
say("precomputing (month x jh) and (month x year) aggregates for %d shifts ..." % SMAX)
C_mj = np.zeros((SMAX, 13 * NJ), np.int64)
S_mj = np.zeros((SMAX, 13 * NJ))
C_my = np.zeros((SMAX, 13 * NY), np.int64)
S_my = np.zeros((SMAX, 13 * NY))
C_mj_is = np.zeros((SMAX, 13 * NJ), np.int64); S_mj_is = np.zeros((SMAX, 13 * NJ))
C_mj_os = np.zeros((SMAX, 13 * NJ), np.int64); S_mj_os = np.zeros((SMAX, 13 * NJ))
for s in range(SMAX):
    mo = LUT[dayidx + s].astype(np.int64)
    kmj = mo * NJ + jh
    C_mj[s] = np.bincount(kmj, minlength=13 * NJ)
    S_mj[s] = np.bincount(kmj, weights=Y, minlength=13 * NJ)
    kmy = mo * NY + yidx
    C_my[s] = np.bincount(kmy, minlength=13 * NY)
    S_my[s] = np.bincount(kmy, weights=Y, minlength=13 * NY)
    C_mj_is[s] = np.bincount(kmj[IS], minlength=13 * NJ)
    S_mj_is[s] = np.bincount(kmj[IS], weights=Y[IS], minlength=13 * NJ)
    C_mj_os[s] = np.bincount(kmj[OS], minlength=13 * NJ)
    S_mj_os[s] = np.bincount(kmj[OS], weights=Y[OS], minlength=13 * NJ)
say("done.")
say()


def raw_D(C, S, s, pair):
    a, b = pair
    c = C[s].reshape(13, -1); v = S[s].reshape(13, -1)
    n1 = c[a].sum() + c[b].sum(); s1 = v[a].sum() + v[b].sum()
    n0 = c.sum() - n1; s0 = v.sum() - s1
    if n1 < 30 or n0 < 30:
        return np.nan
    return s1 / n1 - s0 / n0


def jh_adj_D(C, S, s, pair, minn=10):
    """jh-stratified MH risk difference == within/FE estimator (verified rf128b B3)."""
    a, b = pair
    c = C[s].reshape(13, NJ); v = S[s].reshape(13, NJ)
    n1 = c[a] + c[b]; s1 = v[a] + v[b]
    n0 = c.sum(0) - n1; s0 = v.sum(0) - s1
    ok = (n1 >= minn) & (n0 >= minn)
    if not ok.any():
        return np.nan
    w = n1[ok] * n0[ok] / (n1[ok] + n0[ok]).astype(float)
    dd = s1[ok] / n1[ok] - s0[ok] / n0[ok]
    return float((w * dd).sum() / w.sum())


def jh_adj_logodds(C, S, s, pair, minn=10):
    a, b = pair
    c = C[s].reshape(13, NJ); v = S[s].reshape(13, NJ)
    n1 = c[a] + c[b]; s1 = v[a] + v[b]
    n0 = c.sum(0) - n1; s0 = v.sum(0) - s1
    ok = (n1 >= minn) & (n0 >= minn)
    if not ok.any():
        return np.nan
    e1, f1 = s1[ok] + .5, n1[ok] - s1[ok] + .5
    e0, f0 = s0[ok] + .5, n0[ok] - s0[ok] + .5
    lo = np.log(e1 / f1) - np.log(e0 / f0)
    w = 1.0 / (1 / e1 + 1 / f1 + 1 / e0 + 1 / f0)
    return float((w * lo).sum() / w.sum())


def sign_count(s, pair):
    a, b = pair
    c = C_my[s].reshape(13, NY); v = S_my[s].reshape(13, NY)
    n1 = c[a] + c[b]; s1 = v[a] + v[b]
    n0 = c.sum(0) - n1; s0 = v.sum(0) - s1
    ok = (n1 >= 30) & (n0 >= 30)
    dd = np.where(ok, s1 / np.maximum(n1, 1) - s0 / np.maximum(n0, 1), np.nan)
    return int(np.nansum(dd > 0)), int(ok.sum())


# ===================================================================== C1
say("## C1 -- is the IS/OOS persistence caused by Nov-Dec, or generic?")
Dis = np.array([raw_D(C_mj_is, S_mj_is, s, (11, 12)) for s in range(365)])
Dos = np.array([raw_D(C_mj_os, S_mj_os, s, (11, 12)) for s in range(365)])
ok = np.isfinite(Dis) & np.isfinite(Dos)
r_all = float(np.corrcoef(Dis[ok], Dos[ok])[0, 1])
# shifts whose 2-month window overlaps the real Nov1-Dec31 block: s in [0,60] and s>=305
far = np.ones(365, bool)
far[:62] = False
far[303:] = False
ok2 = ok & far
r_far = float(np.corrcoef(Dis[ok2], Dos[ok2])[0, 1])
say("   corr(D_IS(s), D_OOS(s)) over all 365 window positions   = %+.4f  (n=%d)" % (r_all, ok.sum()))
say("   same, with every window touching Nov-Dec removed        = %+.4f  (n=%d)" % (r_far, ok2.sum()))
say("   => %s" % ("GENERIC calendar persistence (confound): the break stands."
                  if r_far > 0.25 else
                  "persistence is localised to Nov-Dec: benign explanation survives."))
OUT["C1"] = dict(corr_all=r_all, corr_excl_novdec=r_far, n_all=int(ok.sum()), n_far=int(ok2.sum()))
say()

# ===================================================================== C2
say("## C2 -- does c128's own jh adjustment fix the IS->OOS calibration?")
for nm, fn in (("raw D", raw_D), ("jh-adjusted (==FE)", jh_adj_D)):
    AIS = np.array([[fn(C_mj_is, S_mj_is, s, pr) for pr in PAIRS] for s in range(365)])
    AOS = np.array([[fn(C_mj_os, S_mj_os, s, pr) for pr in PAIRS] for s in range(SMAX)])
    ps = []
    for ds in range(365):
        j = int(np.nanargmax(AIS[ds]))
        obs = AOS[ds, j]
        nul = AOS[ds:ds + 365, j]
        nul = nul[np.isfinite(nul)]
        ps.append(float(np.mean(nul >= obs)))
    ps = np.array(ps)
    say("   %-20s honest IS->OOS type-I at 0.05 = %.4f   median p = %.4f   p(delta*=0) = %.4f"
        % (nm, np.mean(ps <= 0.05), np.median(ps), ps[0]))
    OUT.setdefault("C2", {})[nm] = dict(typeI05=float(np.mean(ps <= 0.05)),
                                        median_p=float(np.median(ps)), p0=float(ps[0]))
say()

# ===================================================================== C3
say("## C3 -- T3 (per-year sign test) has never had a rotation null")
cnt0, k0 = sign_count(0, (11, 12))
nul = np.array([sign_count(s, (11, 12))[0] for s in range(365)])
den = np.array([sign_count(s, (11, 12))[1] for s in range(365)])
say("   observed: %d positive of %d years (c128 T3: 12/16, binomial p=0.0384)" % (cnt0, k0))
say("   rotation null of the count: mean %.2f  sd %.2f  p95 %.1f  P(count>=%d) = %.4f"
    % (nul.mean(), nul.std(), np.percentile(nul, 95), cnt0, np.mean(nul >= cnt0)))
# selection-aware: argmax pair at each shift
nul_sel = []
for ds in range(365):
    best = max(sign_count(ds, pr)[0] for pr in PAIRS)
    nul_sel.append(best)
nul_sel = np.array(nul_sel)
say("   selection-aware (argmax over 12 pairs at each shift): mean %.2f  P(>=%d) = %.4f"
    % (nul_sel.mean(), cnt0, np.mean(nul_sel >= cnt0)))
say("   => the binomial 0.0384 assumes years are independent coin flips under H0;")
say("      the rotation null says the honest p is %.3f (naive) / %.3f (selection-aware)."
    % (np.mean(nul >= cnt0), np.mean(nul_sel >= cnt0)))
OUT["C3"] = dict(obs_count=cnt0, n_years=k0, null_mean=float(nul.mean()),
                 p_rot=float(np.mean(nul >= cnt0)),
                 p_rot_selection_aware=float(np.mean(nul_sel >= cnt0)))
say()

# ===================================================================== C4
say("## C4 -- log-odds scale (c128's own open item H131-B), jh strata, 100% of data")
for nm, fn in (("jh-adj risk diff", jh_adj_D), ("jh-adj log-odds", jh_adj_logodds)):
    A = np.array([[fn(C_mj, S_mj, s, pr) for pr in PAIRS] for s in range(SMAX)])
    obs = A[0, NOVDEC]
    cur = A[:, NOVDEC]
    p_naive = float(np.mean(cur[:365] >= obs))
    psel = []
    for ds in range(365):
        j = int(np.nanargmax(A[ds]))
        M = A[ds, j]
        nn = cur[ds:ds + 365]
        nn = nn[np.isfinite(nn)]
        psel.append(float(np.mean(nn >= M)))
    psel = np.array(psel)
    say("   %-18s obs=%+.5f  naive p=%.4f  type-I of naive=%.4f  SELECTION-CORRECTED p=%.4f"
        % (nm, obs, p_naive, np.mean(psel <= 0.05), np.mean(psel <= psel[0])))
    OUT.setdefault("C4", {})[nm] = dict(obs=float(obs), p_naive=p_naive,
                                        typeI_naive=float(np.mean(psel <= 0.05)),
                                        p_sel_corrected=float(np.mean(psel <= psel[0])))
say()

# ===================================================================== C5
say("## C5 -- calibrated-p summary (everything c128 reported, re-priced)")
say("   %-42s %-12s %-12s" % ("statistic / path", "c128 said", "honest"))
rows = [
    ("T1 raw D, naive rotation p", "0.0027", "%.4f" % OUT.get("_a1", 0.0411) if False else "0.0411"),
    ("T1 FE-adjusted, naive rotation p", "0.0027", "0.0466"),
    ("T2 'out-of-sample' (raw)", "0.0027", "type-I 0.280 -> uninformative"),
    ("T2 half-agreement on Nov-Dec", "(implicit)", "0.364 by chance"),
    ("T3 per-year sign test", "0.0384", "%.4f / %.4f (sel-aware)"
     % (OUT["C3"]["p_rot"], OUT["C3"]["p_rot_selection_aware"])),
    ("family-wise over 10 outcomes x 12 windows", "(never done)", "1.0000"),
]
for a, b, c in rows:
    say("   %-42s %-12s %-12s" % (a, b, c))
OUT["C5"] = rows
say()

json.dump(OUT, open(os.path.join(ROOT, "data", "rf128c_close.json"), "w"), indent=1, default=float)
open(os.path.join(ROOT, "data", "rf128c_log.txt"), "w", encoding="utf-8").write("\n".join(L))
say("[written] data/rf128c_close.json , data/rf128c_log.txt")
