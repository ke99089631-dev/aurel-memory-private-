# -*- coding: utf-8 -*-
"""
REFUTE cycle106 / attack D -- I have to check my OWN attack before I file it.

rf106b B2 claimed c106's 1-6 (first-passage derivation of the hold gap) was BROKEN:
"rescale M5 hold by the predicted 0.588 -> KS still rejects, best-fit c=0.380 CI [0.22,0.48]".
rf106c C1 then showed that result lives ENTIRELY in the hold==0 bin: on hold>=1 and hold>=2
the best-fit c is 0.64-0.68 with 0.588 INSIDE the CI and p(c=0.588) up to 0.91.
Rounding round(hold*c) dumps the dense 1-2 bar mass into the 0 bin, so my own c-scan was
mis-specified -- the mirror image of c106's own candidate 318 (zero is not missing).

So the fair question is the one my scan could not ask: is the zero bin ITSELF predicted?
Under the stated mechanism the barrier measured in per-bar sigma shrinks by k/sqrt(3)=0.767,
so P(resolve inside the entry bar) must RISE. Does it rise by the predicted amount?
  D1  invert P(hold=0) into an implied barrier b (one-sided Brownian), compress it by k/sqrt3,
      predict M15's P(hold=0), compare with a bootstrap CI. Propagate k's own CI too.
  D2  same with a two-sided (TP and SL) absorbing pair.
  D3  verdict arithmetic for the write-up.
Read-only. Writes only AUREL_RESEARCH/data.
"""
import json, os, math
import numpy as np
from collections import defaultdict
from scipy import stats

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")
res = {"attack": "rf106d", "purpose": "fair test of c106 1-6; audits rf106b B2"}


def load(fn):
    setups, upd = {}, defaultdict(dict)
    for line in open(os.path.join(LIVE, fn), encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "setup":
            setups[d["id"]] = d
        elif d.get("kind") == "update" and d.get("target"):
            for k, v in d.items():
                if k not in ("kind", "target", "logged_at"):
                    upd[d["target"]][k] = v
    out = []
    for sid, s in setups.items():
        u = upd.get(sid, {})
        if u.get("status") != "closed" or "R" not in u:
            continue
        entry, sl = u.get("entry", s.get("entry")), s.get("sl")
        if entry is None or sl is None:
            continue
        risk = abs(float(entry) - float(sl))
        if risk <= 0:
            continue
        out.append(dict(entry_time=int(u.get("entry_time") or 0),
                        hold_bars=float(u.get("hold_bars", np.nan)),
                        exit_reason=u.get("exit_reason")))
    return out


m5, m15 = load("setup_ledger.jsonl"), load("setup_ledger_15m.jsonl")
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
h5 = np.array([r["hold_bars"] for r in m5 if r["entry_time"] >= t0 and np.isfinite(r["hold_bars"])])
h15 = np.array([r["hold_bars"] for r in m15 if r["entry_time"] >= t0 and np.isfinite(r["hold_bars"])])
p0_5, p0_15 = float(np.mean(h5 == 0)), float(np.mean(h15 == 0))
n5, n15 = len(h5), len(h15)
K, KLO, KHI = 1.329, 1.072, 1.651
SQ3 = math.sqrt(3.0)
print(f"P(hold=0): M5={p0_5:.4f} (n={n5})  M15={p0_15:.4f} (n={n15})")

# ------------------------------------------------------------------ D1 one-sided
print("\n" + "=" * 78)
print("D1 -- one-sided Brownian inversion: P(max over 1 bar > b*sigma) = 2*Phi(-b)")


def invert_one(p):
    return -stats.norm.ppf(p / 2.0)


def pred_one(p_src, comp):
    return float(2 * stats.norm.cdf(-invert_one(p_src) * comp))


b5 = invert_one(p0_5)
res["D1"] = {}
for lab, comp in (("k=1.329 (point)", K / SQ3), ("k=1.072 (CI lo)", KLO / SQ3), ("k=1.651 (CI hi)", KHI / SQ3)):
    pr = pred_one(p0_5, comp)
    se = math.sqrt(p0_15 * (1 - p0_15) / n15)
    zz = (p0_15 - pr) / se
    print(f"  implied b(M5)={b5:.3f} -> compressed by {comp:.3f} -> predicted P(hold=0|M15)={pr:.4f} "
          f"vs measured {p0_15:.4f}  ({zz:+.2f} se, p={2*(1-stats.norm.cdf(abs(zz))):.3f})   [{lab}]")
    res["D1"][lab] = dict(compression=comp, predicted=pr, measured=p0_15, z=float(zz),
                          p=float(2 * (1 - stats.norm.cdf(abs(zz)))))
res["D1"]["implied_b_M5"] = float(b5)

# bootstrap CI of the measured zero rate, and of the prediction (through p0_5's own sampling error)
rng = np.random.default_rng(99)
NB = 8000
meas = np.array([np.mean(rng.choice(h15, n15, True) == 0) for _ in range(NB)])
pr_bs = np.array([pred_one(max(np.mean(rng.choice(h5, n5, True) == 0), 1e-6), K / SQ3) for _ in range(NB)])
mlo, mhi = np.percentile(meas, [2.5, 97.5])
plo_, phi_ = np.percentile(pr_bs, [2.5, 97.5])
print(f"  measured  CI95=[{mlo:.4f},{mhi:.4f}]")
print(f"  predicted CI95=[{plo_:.4f},{phi_:.4f}]  -> intervals "
      f"{'OVERLAP (mechanism not rejected)' if not (mhi < plo_ or mlo > phi_) else 'DISJOINT (mechanism rejected)'}")
res["D1"]["measured_ci95"] = [float(mlo), float(mhi)]
res["D1"]["predicted_ci95"] = [float(plo_), float(phi_)]
res["D1"]["overlap"] = bool(not (mhi < plo_ or mlo > phi_))

# ------------------------------------------------------------------ D2 two-sided
print("\n" + "=" * 78)
print("D2 -- two-sided absorbing pair (TP above, SL below), symmetric at +/- b*sigma")


def p_two(b, nterm=40):
    """P(|W| hits b within t=1) = 1 - sum of the reflection series"""
    s = 0.0
    for kk in range(-nterm, nterm + 1):
        s += (-1) ** kk * (stats.norm.cdf((2 * kk + 1) * b) - stats.norm.cdf((2 * kk - 1) * b))
    return float(1.0 - s)


lo, hi = 0.05, 8.0
for _ in range(80):
    mid = (lo + hi) / 2
    if p_two(mid) > p0_5:
        lo = mid
    else:
        hi = mid
b5_two = (lo + hi) / 2
res["D2"] = {}
for lab, comp in (("k=1.329", K / SQ3), ("k=1.072", KLO / SQ3), ("k=1.651", KHI / SQ3)):
    pr = p_two(b5_two * comp)
    se = math.sqrt(p0_15 * (1 - p0_15) / n15)
    zz = (p0_15 - pr) / se
    print(f"  implied b(M5)={b5_two:.3f} -> x{comp:.3f} -> predicted={pr:.4f} vs measured {p0_15:.4f} "
          f"({zz:+.2f} se, p={2*(1-stats.norm.cdf(abs(zz))):.3f})  [{lab}]")
    res["D2"][lab] = dict(compression=comp, predicted=pr, measured=p0_15, z=float(zz),
                          p=float(2 * (1 - stats.norm.cdf(abs(zz)))))
res["D2"]["implied_b_M5"] = float(b5_two)

# ------------------------------------------------------------------ D3 verdict arithmetic
print("\n" + "=" * 78)
print("D3 -- verdict arithmetic")
g1 = h5[h5 >= 1]
g2 = h15[h15 >= 1]
print(f"  conditional mean ratio (hold>=1) = {g2.mean()/g1.mean():.3f} vs prediction {(K/SQ3)**2:.3f}")
rng = np.random.default_rng(1234)
cr = np.array([rng.choice(g2, len(g2), True).mean() / rng.choice(g1, len(g1), True).mean()
               for _ in range(NB)])
crlo, crhi = np.percentile(cr, [2.5, 97.5])
print(f"  bootstrap CI95 = [{crlo:.3f},{crhi:.3f}]  -> prediction "
      f"{'INSIDE' if crlo <= (K/SQ3)**2 <= crhi else 'OUTSIDE'}")
res["D3"] = dict(cond_mean_ratio=float(g2.mean() / g1.mean()), ci95=[float(crlo), float(crhi)],
                 pred=(K / SQ3) ** 2, inside=bool(crlo <= (K / SQ3) ** 2 <= crhi))
# how wide is the band in which ANY prediction would have been accepted?
print(f"  NOTE: the acceptance band is [{crlo:.3f},{crhi:.3f}] = {crhi/crlo:.1f}x wide, so '1-6 agrees'")
print(f"        is a weak confirmation: everything from {crlo:.2f} to {crhi:.2f} would also have 'agreed'.")

with open(os.path.join(OUT, "rf106d_zerobin_fairtest.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
print("\nsaved -> data/rf106d_zerobin_fairtest.json")
