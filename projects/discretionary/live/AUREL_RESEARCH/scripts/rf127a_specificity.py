# -*- coding: utf-8 -*-
"""rf127a — T1: is "QUARTER" doing any work in c127's dispersion claim?

c127 §3 declared "the quarter is a dispersion regime" on ICC_q(|R|)=+0.0274 etc with
p=0.000 against ONE null: a full iid shuffle of y (c127c line 37). That null destroys
ALL time structure, so any serially-dependent y gives p=0.000 for ANY chunking.
Here: (a) the ladder for the dispersion functionals (c127 never ran it for them),
(b) a BLOCK-STRUCTURE-PRESERVING null -- same cell sizes, same contiguity, calendar
boundaries destroyed. If observed ICC_q sits inside that null, "quarter" is a container,
not a regime.

READ-ONLY. Existing caches only. No scan, no MT5, no orders.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf127_common import ROOT, load, icc, icc_perm_null, icc_se, se_strata, prep, _icc_core

RNG = np.random.default_rng(127)
L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = load()
R = d["R"]; N = len(R)
TARGETS = {
    "|R| (c127 star)":   np.abs(R),
    "R^2":               R * R,
    "1[R>=1] win":       (R >= 1.0).astype(float),
    "1[R<=-0.9] stop":   (R <= -0.9).astype(float),
    "mean R (neg ctrl)": R.copy(),
    "log risk (pos ctl)": np.log(d["risk"]),
    "hold (pos ctl)":    d["hold"].astype(float),
}
STR = se_strata(d)

# ---------------------------------------------------------------- MDE FIRST
say("# rf127a — T1 specificity.  n=%d  frozen=%s" % (N, d["frozen"]))
say()
say("## 1-0. MDE printed BEFORE results (methodology 408/420)")
q = STR["quarter"]
_, kq, n0q, Nq = icc(np.abs(R), q, 30)
say("quarter cells k=%d  n0=%.1f  N=%d" % (kq, n0q, Nq))
for rho in (0.005, 0.0274, 0.05):
    say("  SE(ICC | rho=%.4f) = %.5f   -> 1.645*SE = %.5f"
        % (rho, icc_se(rho, n0q, kq), 1.645 * icc_se(rho, n0q, kq)))
say("  => c127's +0.0274 is ~%.1f SE from 0 under the iid null. The question is NOT"
    % (0.0274 / icc_se(0.0274, n0q, kq)))
say("     'is it > 0' but 'is it > what an ARBITRARY contiguous chunking already gives'.")
OUT["mde"] = dict(k=kq, n0=n0q, N=Nq,
                  se_at={str(r): icc_se(r, n0q, kq) for r in (0.005, 0.0274, 0.05)})

# ---------------------------------------------------------------- T1a ladder
say()
say("## T1a. LADDER for the dispersion functionals (c127 §1-5 ran it only for R/M/P/H/psi)")
order = ["day", "week", "month", "quarter", "half", "year", "era4y"]
say("%-20s | %s" % ("target (minn=2)", " | ".join("%-9s" % s for s in order)))
lad = {}
for nm, y in TARGETS.items():
    row = []
    for s in order:
        v, k, n0, nn = icc(y, STR[s], 2)
        row.append(v); lad.setdefault(nm, {})[s] = dict(icc=v, k=k, n0=n0, n=nn)
    say("%-20s | %s" % (nm, " | ".join("%+9.5f" % v for v in row)))
say()
say("%-20s | %s" % ("cells k", " | ".join("%-9d" % lad["|R| (c127 star)"][s]["k"] for s in order)))
say("%-20s | %s" % ("n0", " | ".join("%-9.1f" % lad["|R| (c127 star)"][s]["n0"] for s in order)))
OUT["ladder_minn2"] = lad

# ---------------------------------------------- block-structure-preserving nulls
def runs_of(lab):
    """run lengths of a (time-ordered) label vector"""
    chg = np.concatenate(([True], lab[1:] != lab[:-1]))
    idx = np.where(chg)[0]
    return np.diff(np.concatenate((idx, [len(lab)])))


def make_blocks(N, lengths, off):
    lab = np.zeros(N, int); i = int(off); j = 1
    lab[:i] = 0
    while i < N:
        Lb = int(lengths[(j - 1) % len(lengths)])
        lab[i:i + Lb] = j; i += Lb; j += 1
    return lab


def null_shift(y, lab, minn, B, rng):
    """circular roll of the label vector: run lengths + contiguity preserved exactly,
    calendar alignment destroyed (one run wraps -> split; conservative, favours null low)."""
    out = []
    for _ in range(B):
        s = int(rng.integers(1, len(lab)))
        v, _k, _n0, _n = icc(y, np.roll(lab, s), minn)
        out.append(v)
    return np.array(out, float)


def null_blocks(y, lab, minn, B, rng):
    """re-cut the time-ordered sample into contiguous blocks with the SAME size multiset,
    shuffled order + random offset. No calendar boundary survives."""
    ln = runs_of(lab); out = []
    med = max(2, int(np.median(ln)))
    for _ in range(B):
        v, _k, _n0, _n = icc(y, make_blocks(len(y), rng.permutation(ln),
                                            int(rng.integers(0, med))), minn)
        out.append(v)
    return np.array(out, float)


say()
say("## T1b/T1c. BLOCK-PRESERVING nulls at the QUARTER scale (minn=30, B=400)")
say("   iid-null = c127's own null (all time structure destroyed)")
say("%-20s | %9s | %9s | %9s | %9s | %7s | %9s | %7s | %6s"
    % ("target", "obs ICC", "iid p95", "shift_mu", "shift_p95", "p_shift",
       "blk_mu", "p_blk", "obs/blk"))
B = 400
spec = {}
for nm, y in TARGETS.items():
    obs, k, n0, nn = icc(y, q, 30)
    _, iid95, _ = icc_perm_null(y, q, 30, B=200, seed=7)
    ns = null_shift(y, q, 30, B, np.random.default_rng(1270))
    nb = null_blocks(y, q, 30, B, np.random.default_rng(1271))
    p_s = float(np.nanmean(ns >= obs)); p_b = float(np.nanmean(nb >= obs))
    ratio = obs / np.nanmean(nb) if np.nanmean(nb) not in (0.0,) else np.nan
    spec[nm] = dict(obs=obs, k=k, n0=n0, iid_p95=iid95,
                    shift_mean=float(np.nanmean(ns)), shift_p95=float(np.nanpercentile(ns, 95)),
                    p_shift=p_s, blk_mean=float(np.nanmean(nb)),
                    blk_p95=float(np.nanpercentile(nb, 95)), p_blk=p_b, ratio=float(ratio))
    say("%-20s | %+9.5f | %+9.5f | %+9.5f | %+9.5f | %7.3f | %+9.5f | %7.3f | %6.2f"
        % (nm, obs, iid95, np.nanmean(ns), np.nanpercentile(ns, 95), p_s,
           np.nanmean(nb), p_b, ratio))
OUT["specificity_quarter"] = spec

# ------------------------------------------------- same nulls at month / year
say()
say("## T1b2. same block-preserving null at month and year scale (|R| only)")
for s in ("month", "year", "half"):
    lab = STR[s]
    mn = 30 if s != "month" else 30
    obs, k, n0, nn = icc(np.abs(R), lab, mn)
    nb = null_blocks(np.abs(R), lab, mn, 200, np.random.default_rng(1272))
    say("  %-7s k=%-4d n0=%6.1f  obs=%+.5f  blk_mu=%+.5f  blk_p95=%+.5f  p=%.3f"
        % (s, k, n0, obs, np.nanmean(nb), np.nanpercentile(nb, 95), float(np.nanmean(nb >= obs))))
    OUT.setdefault("specificity_other", {})[s] = dict(
        obs=obs, k=k, n0=n0, blk_mean=float(np.nanmean(nb)),
        blk_p95=float(np.nanpercentile(nb, 95)), p=float(np.nanmean(nb >= obs)))

# -------------------------------------------- how fast does |R| decorrelate?
say()
say("## T1d. diagnostic: autocorrelation of |R| in TRADE index space (why blocks work)")
a = np.abs(R) - np.abs(R).mean()
ac = [float((a[:-l] * a[l:]).sum() / (a * a).sum() * len(a) / (len(a) - l)) for l in
      (1, 2, 5, 10, 25, 50, 100, 294, 600, 1200)]
say("  lag:   " + "  ".join("%6d" % l for l in (1, 2, 5, 10, 25, 50, 100, 294, 600, 1200)))
say("  rho:   " + "  ".join("%+6.3f" % v for v in ac))
OUT["acf_absR"] = dict(zip([str(l) for l in (1, 2, 5, 10, 25, 50, 100, 294, 600, 1200)], ac))

json.dump(OUT, open(os.path.join(ROOT, "data", "rf127a_specificity.json"), "w"), indent=1,
          default=float)
open(os.path.join(ROOT, "data", "rf127a_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/rf127a_specificity.json + rf127a_log.txt")
