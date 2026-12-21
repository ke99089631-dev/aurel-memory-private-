# -*- coding: utf-8 -*-
"""
rf128d -- verdict arithmetic.

rf128c/C2 found that ONE path is actually calibrated: [select argmax month-pair on
IS using the jh-adjusted statistic -> rotation-test it on OOS], type-I 0.0438 at
alpha=0.05.  Its observed output was p=0.0082.  For a calibrated procedure that is
a real number, so it must be priced exactly rather than waved at:

  D1  exact calibrated p = P(procedure p <= 0.0082) over all 365 shifts, both
      directions (IS->OOS and OOS->IS).
  D2  Holm over c128's own primary family {T1, T2_OOS, T3} using honest p-values.
      c128 reported 0.0082/0.0082/0.0384 -> all pass.  Redo with the re-priced p.
  D3  "double the cost" (refutation brief): show it is structurally inapplicable to
      exit_reason and say what that implies about operational value.
  D4  regime subset (supp.D2): recent window only, calibrated.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = 86400
OUT = {}
L = []


def say(s=""):
    print(s); sys.stdout.flush(); L.append(s)


d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
srt = np.argsort(et, kind="mergesort")
et = et[srt]
jh = np.array([t["jh"] for t in tr], np.int64)[srt]
R = np.array([t["R"] for t in tr], float)[srt]
exr = np.array([t["exit_reason"] for t in tr], object)[srt]
N = len(et)
Y = (exr == "TIME").astype(float)
yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in et])
SMAX = 729
d0 = int(et[0]) // DAY
LUT = np.array([datetime.fromtimestamp(x * DAY, tz=timezone.utc).month
                for x in range(d0, int(et[-1]) // DAY + SMAX + 5)], np.int8)
dayidx = (et // DAY).astype(np.int64) - d0
PAIRS = [(m, m % 12 + 1) for m in range(1, 13)]
NJ = 24


def build(mask):
    C = np.zeros((SMAX, 13 * NJ), np.int64); S = np.zeros((SMAX, 13 * NJ))
    for s in range(SMAX):
        k = (LUT[dayidx + s].astype(np.int64) * NJ + jh)[mask]
        C[s] = np.bincount(k, minlength=13 * NJ)
        S[s] = np.bincount(k, weights=Y[mask], minlength=13 * NJ)
    return C, S


def jh_adj(C, S, s, pair, minn=10):
    a, b = pair
    c = C[s].reshape(13, NJ); v = S[s].reshape(13, NJ)
    n1 = c[a] + c[b]; s1 = v[a] + v[b]
    n0 = c.sum(0) - n1; s0 = v.sum(0) - s1
    ok = (n1 >= minn) & (n0 >= minn)
    if not ok.any():
        return np.nan
    w = n1[ok] * n0[ok] / (n1[ok] + n0[ok]).astype(float)
    return float((w * (s1[ok] / n1[ok] - s0[ok] / n0[ok])).sum() / w.sum())


IS = yr <= 2017; OS = yr >= 2018
say("# rf128d -- verdict arithmetic")
say()
say("## D1 -- exact calibrated p of the ONE path that survived calibration")
res = {}
for nm, msel, mtest in (("IS->OOS", IS, OS), ("OOS->IS", OS, IS)):
    Cs, Ss = build(msel); Ct, St = build(mtest)
    Asel = np.array([[jh_adj(Cs, Ss, s, pr) for pr in PAIRS] for s in range(365)])
    Atst = np.array([[jh_adj(Ct, St, s, pr) for pr in PAIRS] for s in range(SMAX)])
    ps = []
    for ds in range(365):
        j = int(np.nanargmax(Asel[ds]))
        nul = Atst[ds:ds + 365, j]; nul = nul[np.isfinite(nul)]
        ps.append(float(np.mean(nul >= Atst[ds, j])))
    ps = np.array(ps)
    cal = float(np.mean(ps <= ps[0]))
    j0 = int(np.nanargmax(Asel[0]))
    say("   %-8s  IS-argmax=%02d-%02d  raw procedure p=%.4f   type-I@0.05=%.4f"
        % (nm, PAIRS[j0][0], PAIRS[j0][1], ps[0], np.mean(ps <= 0.05)))
    say("             EXACT CALIBRATED p = P(p<=%.4f) = %.4f" % (ps[0], cal))
    res[nm] = dict(sel_pair=list(PAIRS[j0]), p_raw=float(ps[0]),
                   typeI05=float(np.mean(ps <= 0.05)), p_calibrated=cal)
OUT["D1"] = res
say()

say("## D2 -- Holm over c128's OWN primary family {T1, T2_OOS, T3}, honest p-values")
fam_c128 = [("T1", 0.0082), ("T2_OOS", 0.0082), ("T3", 0.0384)]
fam_hon = [("T1 (sel-corrected, FE)", 0.0466),
           ("T2_OOS (calibrated jh-adj)", res["IS->OOS"]["p_calibrated"]),
           ("T3 (rotation null)", 0.0767)]
for lbl, fam in (("c128 as published", fam_c128), ("honest", fam_hon)):
    o = sorted(fam, key=lambda x: x[1])
    m = len(o); passed = True; out = []
    for i, (nm, p) in enumerate(o):
        a = 0.05 / (m - i)
        ok = p <= a and passed
        passed = ok
        out.append("%s p=%.4f vs a=%.4f %s" % (nm, p, a, "PASS" if ok else "FAIL"))
    say("   %-18s : %s" % (lbl, " | ".join(out)))
    OUT.setdefault("D2", {})[lbl] = out
say()

say("## D3 -- 'double the cost' is structurally inapplicable to this target")
say("   exit_reason is decided by path vs {TP, SL, MAX_HOLD}; spread/commission enter R only.")
say("   doubling cost changes mean R by a constant and leaves P(exit=TIME) EXACTLY unchanged.")
say("   TIME-exit conditional R: Nov-Dec %+.4f vs rest %+.4f (n=%d vs %d)"
    % (R[(exr == "TIME") & np.isin(LUT[dayidx], (11, 12))].mean(),
       R[(exr == "TIME") & ~np.isin(LUT[dayidx], (11, 12))].mean(),
       int(((exr == "TIME") & np.isin(LUT[dayidx], (11, 12))).sum()),
       int(((exr == "TIME") & ~np.isin(LUT[dayidx], (11, 12))).sum())))
say("   => a finding immune to cost by construction cannot be an edge; it can only")
say("      relocate P&L already earned.  This corroborates c128's own T4 null.")
OUT["D3"] = dict(cost_invariant=True)
say()

say("## D4 -- regime subset (supp.D2: size the effect on a recent window, not 16y)")
for nm, m in (("2010-2017", IS), ("2018-2026", OS), ("2019-2026", yr >= 2019),
              ("2022-2026", yr >= 2022)):
    C, S = build(m)
    A = np.array([[jh_adj(C, S, s, pr) for pr in PAIRS] for s in range(SMAX)])
    cur = A[:, 10]
    psel = []
    for ds in range(365):
        j = int(np.nanargmax(A[ds]))
        nn = cur[ds:ds + 365]; nn = nn[np.isfinite(nn)]
        psel.append(float(np.mean(nn >= A[ds, j])))
    psel = np.array(psel)
    say("   %-10s n=%5d  jh-adj D=%+.5f  naive p=%.4f  SELECTION-CORRECTED p=%.4f"
        % (nm, m.sum(), A[0, 10], float(np.mean(cur[:365] >= A[0, 10])),
           float(np.mean(psel <= psel[0]))))
    OUT.setdefault("D4", {})[nm] = dict(n=int(m.sum()), D=float(A[0, 10]),
                                        p_sel=float(np.mean(psel <= psel[0])))
say()
json.dump(OUT, open(os.path.join(ROOT, "data", "rf128d_verdict.json"), "w"), indent=1, default=float)
open(os.path.join(ROOT, "data", "rf128d_log.txt"), "w", encoding="utf-8").write("\n".join(L))
say("[written] data/rf128d_verdict.json , data/rf128d_log.txt")
