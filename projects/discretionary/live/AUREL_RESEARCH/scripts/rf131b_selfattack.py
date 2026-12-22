# -*- coding: utf-8 -*-
"""rf131b - attack rf131a's OWN result (charter supplement C: record the gravest counter-argument).

rf131a used D0 = cl[0] + mae[0] (bar 0 down-wick) to calibrate the invisible break-even touch.
Two biases run AGAINST rf131a:
  (i)  bar 0 is the ENTRY bar and the cache has TRIG_SPREAD=0.22 frozen in it -> D0 inflated
  (ii) post-trigger bars sit in an up-move; their down-wick is smaller than an unconditional bar's
So: how much does the wick have to shrink before UPPER's +0.0483R comes back?

  S1  wick-scale sensitivity (incl. spread-deflated wick) -> where does the sign flip
  S2  both known corrections at once (invisible channel + 49-bar censoring)
  S3  year-by-year sign under the conservative estimator (c131: UPPER 17/17 positive)
  S4  PLACEBO TRIGGER - arm the break-even stop at a RANDOM bar instead of the +X reaccel
      trigger.  if the content-free rule scores the same, the number measures the detector.

PRE-REGISTERED in data/rf131_prereg.md (sec.4 self-refutation list).  READ-ONLY.  No orders.
"""
import json, time
import numpy as np
import rf130_common as C

T0 = time.time()
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, exitr, fp = d["R"], d["risk"], d["year"], d["exit_reason"], d["full_path"]
MFE, MAE, CL = C.paths(d["tr"])
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))
EPS = 1e-12
X = 0.5
res = {"prereg": "data/rf131_prereg.md", "role": "self-attack on rf131a"}

rank = np.empty(n, np.int64); rank[np.argsort(risk, kind="stable")] = np.arange(n)
rbin = np.minimum(rank * 5 // n, 4)
cl0 = np.array([c[0] for c in CL]); mae0 = np.array([m[0] for m in MAE])
D0 = cl0 + mae0
D0_defl = np.maximum(D0 - C.TRIG_SPREAD / risk, 0.0)      # bias (i): remove the frozen spread
say(f"[load] n={n}  D0 median {np.median(D0):.4f}R -> spread-deflated {np.median(D0_defl):.4f}R "
    f"(spread is {np.median(C.TRIG_SPREAD/risk):.4f}R at the median risk)")

# ---- UPPER (c131 / rf130 A6), plus the pieces CAL needs
rU = R.copy(); chgU = np.zeros(n, bool); trigU = np.zeros(n, bool)
kU = np.full(n, -1, np.int64); maekU = np.full(n, np.nan)
for i in range(n):
    mfe, mae, cl = MFE[i], MAE[i], CL[i]
    k = C.first_cross(mfe, X)
    if k >= len(mfe) or b_SL[i] <= k:
        continue
    trigU[i] = True; kU[i] = k; maekU[i] = mae[k]; base = mae[k]
    for j in range(k + 1, len(cl)):
        if (cl[j] <= 0.0) or (mae[j] > base + EPS):
            rU[i] = 0.0; chgU[i] = True; break
DU = rU - R
nc = trigU & ~chgU
gU = float(DU[d["m_oos"]].mean())
say(f"[UPPER] OOS {gU:+.5f}  triggered {int(trigU.sum())}  not converted {int(nc.sum())}")


def make_cal(Dsrc, scale):
    """empirical P(down-wick >= c) per risk quintile, wick multiplied by `scale`."""
    tab = {b: np.sort(Dsrc[rbin == b] * scale) for b in range(5)}
    def p(c, b):
        v = tab[b]
        return float(1.0 - np.searchsorted(v, c, side="left") / v.size)
    return p


def cal_gain(p, mode):
    pt = np.zeros(n)
    for i in np.where(nc)[0]:
        cl = CL[i]; k = kU[i]; b = rbin[i]
        if k + 1 >= len(cl):
            continue
        ps = np.array([p(float(cl[j]), b) for j in range(k + 1, len(cl))])
        if not ps.size:
            continue
        pt[i] = (1.0 - float(np.prod(1.0 - ps))) if mode == "INDEP" else float(ps.max())
    D = DU.copy(); D[nc] = pt[nc] * (0.0 - R[nc])
    return D, pt


# ================================================================ S1 wick-scale sensitivity
say("\n=== S1  how much must the wick shrink before UPPER's +0.0483R survives? ===")
S1 = {}
for tag, src in (("raw", D0), ("spread_deflated", D0_defl)):
    for s in (1.00, 0.75, 0.50, 0.33, 0.25, 0.10):
        p = make_cal(src, s)
        Dm, ptm = cal_gain(p, "MAXDEP")
        Di, pti = cal_gain(p, "INDEP")
        row = {"OOS_MAXDEP": float(Dm[d["m_oos"]].mean()), "OOS_INDEP": float(Di[d["m_oos"]].mean()),
               "RECENT_MAXDEP": float(Dm[d["m_rec"]].mean()),
               "median_wick": float(np.median(src) * s), "mean_p_max": float(ptm[nc].mean())}
        S1[f"{tag}_s{s}"] = row
        say(f"  {tag:16s} scale {s:4.2f} (median wick {row['median_wick']:.4f}R) | "
            f"MAXDEP OOS {row['OOS_MAXDEP']:+.5f}  RECENT {row['RECENT_MAXDEP']:+.5f} | "
            f"INDEP OOS {row['OOS_INDEP']:+.5f} | mean p {row['mean_p_max']:.3f}")
res["S1_wick_scale"] = S1
say("  => the number of interest is the wick scale at which MAXDEP crosses back above 0.")

# ================================================================ S2 both corrections at once
say("\n=== S2  both known corrections applied together (invisible channel + 49-bar censoring) ===")
cens = ~fp
tgt = trigU & ~chgU & cens & (exitr == "SL") & (R == -1.0)
p_raw = make_cal(D0, 1.0); p_def = make_cal(D0_defl, 1.0)
S2 = {}
for tag, p in (("raw_wick", p_raw), ("spread_deflated_wick", p_def)):
    for mode in ("MAXDEP", "INDEP"):
        D, _ = cal_gain(p, mode)
        D2 = D.copy(); D2[tgt] = 1.0                       # deductive censoring repair
        Lb = C.acf_block_len(D2[d["m_oos"]])
        bb = C.block_boot_mean(D2[d["m_oos"]], n_boot=2000, L=Lb)
        S2[f"{tag}_{mode}"] = {lbl: float(D2[m].mean()) for lbl, m in WIN} | {"boot_OOS": bb}
        r = S2[f"{tag}_{mode}"]
        say(f"  {tag:21s} {mode:7s} | IS {r['IS']:+.5f}  OOS {r['OOS']:+.5f}  "
            f"RECENT {r['RECENT']:+.5f} | z={bb['z']:+.2f} p={bb['p_two']:.4f}")
res["S2_both_corrections"] = S2

# ================================================================ S3 year-by-year
say("\n=== S3  year-by-year sign (c131 reported UPPER 17/17 years positive) ===")
p = make_cal(D0_defl, 1.0)
Dm, _ = cal_gain(p, "MAXDEP")
S3 = {}
pos_u = pos_m = tot = 0
for y in range(2010, 2027):
    m = d["ok"] & (year == y)
    if m.sum() < 30:
        continue
    a, b = float(DU[m].mean()), float(Dm[m].mean())
    S3[str(y)] = {"n": int(m.sum()), "UPPER": a, "MAXDEP_defl": b}
    pos_u += a > 0; pos_m += b > 0; tot += 1
say(f"  years with n>=30: {tot} | UPPER positive in {pos_u}/{tot} | "
    f"conservative estimator positive in {pos_m}/{tot}")
say("  " + "  ".join(f"{y}:{v['UPPER']:+.3f}/{v['MAXDEP_defl']:+.3f}" for y, v in list(S3.items())[:9]))
say("  " + "  ".join(f"{y}:{v['UPPER']:+.3f}/{v['MAXDEP_defl']:+.3f}" for y, v in list(S3.items())[9:]))
res["S3_by_year"] = {"by_year": S3, "n_years": tot, "pos_UPPER": pos_u, "pos_conservative": pos_m}

# ================================================================ S4 placebo trigger
say("\n=== S4  PLACEBO TRIGGER: arm the break-even stop at a RANDOM bar (no economic content) ===")
rng = np.random.default_rng(20261222)
DR = 20
gains = []; fracs = []
for r_ in range(DR):
    rr = R.copy(); chg = np.zeros(n, bool); trg = np.zeros(n, bool)
    for i in range(n):
        mae, cl = MAE[i], CL[i]
        hi = len(cl) - 1
        if hi < 1:
            continue
        k = int(rng.integers(0, hi))
        if b_SL[i] <= k:
            continue
        trg[i] = True; base = mae[k]
        for j in range(k + 1, len(cl)):
            if (cl[j] <= 0.0) or (mae[j] > base + EPS):
                rr[i] = 0.0; chg[i] = True; break
    D = rr - R
    gains.append(float(D[d["m_oos"]].mean())); fracs.append(float(chg[d["ok"]].mean()))
g = np.array(gains)
say(f"  {DR} draws | placebo OOS gain mean {g.mean():+.5f}  sd {g.std(ddof=1):.5f}  "
    f"range [{g.min():+.5f},{g.max():+.5f}] | mean frac changed {np.mean(fracs):.3f}")
say(f"  real rule E (armed at the +{X}R reaccel trigger) OOS {gU:+.5f}")
share = float(g.mean() / gU) if gU else float("nan")
say(f"  => a content-free arming time reproduces {100*share:.1f}% of rule E's measured gain.")
res["S4_placebo_trigger"] = {"n_draws": DR, "mean": float(g.mean()), "sd": float(g.std(ddof=1)),
                             "min": float(g.min()), "max": float(g.max()),
                             "real_UPPER": gU, "share_of_real": share,
                             "mean_frac_changed": float(np.mean(fracs))}

res["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "rf131b_selfattack", L)
say(f"[done] {res['runtime_s']}s")
