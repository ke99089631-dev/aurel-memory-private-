# -*- coding: utf-8 -*-
"""rf127b — T2/T4/T5: is c127's "dispersion regime" market or BOOKKEEPING?

R = PnL_price / risk, risk = SL width with floor MIN_SL_W=3.0 (25.7% pinned).
rf127a already showed ICC_q(log risk) = +0.393 -- the DENOMINATOR alone carries 14x
more quarter-scale persistence than |R| does. So the kernel to attack is:
does |R|'s dispersion survive once the denominator is controlled, and is it there in a
floor-free market-space normalisation?

Plus T4 (tails: rank/winsor/log) and T5 (exit-reason composition; SL exits have
R == -1.000 exactly, sd=0 -- half the sample carries ZERO |R| information).

Every ICC is scored against the FAIR null from rf127a (block-preserving), not against
c127's iid shuffle. READ-ONLY, existing caches only, no scan/MT5/orders.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf127_common import (ROOT, load, icc, icc_vs_blocks, icc_perm_null, rankdata,
                          spearman, se_strata)
from rf126_common import entry_sigma

L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = load(); R = d["R"]; q = d["q"]; risk = d["risk"]; exr = d["exr"]
aR = np.abs(R)
N = len(R)

def row(nm, o, extra=""):
    say("%-34s | %+9.5f | %+9.5f | %+9.5f | %7.3f | %6.2f | %5d %s"
        % (nm, o["obs"], o["blk_mean"], o["blk_p95"], o["p_blk"], o["ratio"], o["n"], extra))

HDR = ("%-34s | %9s | %9s | %9s | %7s | %6s | %5s"
       % ("target", "obs ICC", "blk_mu", "blk_p95", "p_blk", "o/blk", "n"))

say("# rf127b — T2 denominator / T4 tails / T5 composition.  n=%d" % N)
say("# scoring null = rf127a block-preserving (c127's iid null is shown once for scale)")

# ---------------------------------------------------------------- T5 first: structure
say()
say("## T5-0. STRUCTURAL FACT c127 never stated: |R| is a constant for half the sample")
for er in ("SL", "TP", "TIME"):
    m = exr == er
    say("  %-5s n=%5d (%.1f%%)  R mean=%+.4f sd=%.4f  |R| mean=%.4f sd=%.4f"
        % (er, m.sum(), 100 * m.mean(), R[m].mean(), R[m].std(ddof=1),
           aR[m].mean(), aR[m].std(ddof=1)))
say("  => SL exits are R = -1.000 EXACTLY (sd 0.000). All of |R|'s variance lives in")
say("     (a) the SL/TP/TIME mix and (b) the TP-side magnitude. 'Dispersion' is not a")
say("     property of R's distribution shape -- it is the exit-reason mix + reach size.")
OUT["exit_structure"] = {er: dict(n=int((exr == er).sum()), Rmean=float(R[exr == er].mean()),
                                  Rsd=float(R[exr == er].std(ddof=1)))
                         for er in ("SL", "TP", "TIME")}

# ---------------------------------------------------------------- T2a denominator
say()
say("## T2a. the denominator's own quarter structure (and era breakdown)")
o = icc_vs_blocks(np.log(risk), q, 30, 200, 2001)
say("  ICC_q(log risk) = %+.5f   blk_mu %+.5f  p_blk %.3f" % (o["obs"], o["blk_mean"], o["p_blk"]))
say("  risk: min %.2f  median %.2f  max %.2f   frac pinned at floor 3.0 = %.4f"
    % (risk.min(), np.median(risk), risk.max(), (risk == 3.0).mean()))
yr = np.array([2010 + (k // 4 - 2010) for k in q])
for e0, e1 in ((2010, 2013), (2014, 2017), (2018, 2021), (2022, 2026)):
    m = (yr >= e0) & (yr <= e1)
    say("    %d-%d: n=%5d  pinned=%.3f  median risk=%.2f"
        % (e0, e1, m.sum(), (risk[m] == 3.0).mean(), np.median(risk[m])))
OUT["T2a_logrisk"] = o

# ---------------------------------------------------------------- T2b residualise
say()
say("## T2b. |R| with the denominator partialled out  (log|R| ~ log risk [, log sigma])")
sig, ok = entry_sigma(d["et"])
say("  entry_sigma available for %.3f of trades" % ok.mean())
lg = np.log(np.maximum(aR, 1e-6))

def resid(y, cols, mask):
    X = np.column_stack([np.ones(mask.sum())] + [c[mask] for c in cols])
    b, *_ = np.linalg.lstsq(X, y[mask], rcond=None)
    r = np.full(len(y), np.nan); r[mask] = y[mask] - X @ b
    ss = 1 - np.nansum((y[mask] - X @ b) ** 2) / np.sum((y[mask] - y[mask].mean()) ** 2)
    return r, float(ss)

mok = np.isfinite(sig) & ok & np.isfinite(lg)
r1, s1 = resid(lg, [np.log(risk)], np.isfinite(lg))
r2, s2 = resid(lg, [np.log(sig)], mok)
r3, s3 = resid(lg, [np.log(risk), np.log(sig)], mok)
say(HDR)
row("log|R| raw", icc_vs_blocks(lg, q, 30, 200, 2002))
row("log|R| ~ log risk  (R2=%.3f)" % s1, icc_vs_blocks(r1, q, 30, 200, 2003))
row("log|R| ~ log sigma (R2=%.3f)" % s2, icc_vs_blocks(r2, q, 30, 200, 2004))
row("log|R| ~ risk+sigma(R2=%.3f)" % s3, icc_vs_blocks(r3, q, 30, 200, 2005))
OUT["T2b"] = dict(raw=icc_vs_blocks(lg, q, 30, 200, 2002),
                  res_risk=icc_vs_blocks(r1, q, 30, 200, 2003),
                  res_sigma=icc_vs_blocks(r2, q, 30, 200, 2004),
                  res_both=icc_vs_blocks(r3, q, 30, 200, 2005),
                  r2=dict(risk=s1, sigma=s2, both=s3))

# ---------------------------------------------------------------- T2c floor subsets
say()
say("## T2c. c127 §8-1's own proposed test (risk==3.0 subset) + complement + era confound")
say(HDR)
pin = risk == 3.0
for nm, m in (("risk==3.0 (floor pinned)", pin), ("risk>3.0 (floor free)", ~pin)):
    for tgt, yy in (("|R|", aR), ("1[R>=1]", (R >= 1).astype(float)),
                    ("1[R<=-0.9]", (R <= -0.9).astype(float))):
        y = np.where(m, yy, np.nan)
        row("%s  %s" % (nm, tgt), icc_vs_blocks(y, q, 30, 200, 2010))
        OUT.setdefault("T2c", {})["%s|%s" % (nm, tgt)] = icc_vs_blocks(y, q, 30, 200, 2010)
say("  era share of floor-pinned trades (c127 did not state this confound):")
for e0, e1 in ((2010, 2013), (2014, 2017), (2018, 2021), (2022, 2026)):
    m = (yr >= e0) & (yr <= e1)
    say("    %d-%d holds %.1f%% of all pinned trades" % (e0, e1, 100 * (pin & m).sum() / pin.sum()))

# ---------------------------------------------------------------- T2d market space
say()
say("## T2d. FLOOR-FREE market-space dispersion:  |PnL_price| / sigma_entry")
mkt = np.where(mok, aR * risk / np.where(sig > 0, sig, np.nan), np.nan)
say(HDR)
row("|R|  (c127, SL-normalised)", icc_vs_blocks(np.where(mok, aR, np.nan), q, 30, 200, 2020))
row("|R|*risk  (price space)", icc_vs_blocks(np.where(mok, aR * risk, np.nan), q, 30, 200, 2021))
row("|R|*risk/sigma (vol-norm)", icc_vs_blocks(mkt, q, 30, 200, 2022))
row("log(|R|*risk/sigma)", icc_vs_blocks(np.log(np.maximum(mkt, 1e-9)), q, 30, 200, 2023))
OUT["T2d"] = dict(absR=icc_vs_blocks(np.where(mok, aR, np.nan), q, 30, 200, 2020),
                  price=icc_vs_blocks(np.where(mok, aR * risk, np.nan), q, 30, 200, 2021),
                  volnorm=icc_vs_blocks(mkt, q, 30, 200, 2022),
                  logvolnorm=icc_vs_blocks(np.log(np.maximum(mkt, 1e-9)), q, 30, 200, 2023))

# ---------------------------------------------------------------- T4 tails
say()
say("## T4. tails: c127 reported rank(R)=0 but never rank(|R|)")
say(HDR)
w99 = np.minimum(aR, np.percentile(aR, 99)); w95 = np.minimum(aR, np.percentile(aR, 95))
row("|R| (c127 star)", icc_vs_blocks(aR, q, 30, 200, 2030))
row("rank(|R|)", icc_vs_blocks(rankdata(aR) / N, q, 30, 200, 2031))
row("winsor p99 (%.2f)" % np.percentile(aR, 99), icc_vs_blocks(w99, q, 30, 200, 2032))
row("winsor p95 (%.2f)" % np.percentile(aR, 95), icc_vs_blocks(w95, q, 30, 200, 2033))
row("log|R|", icc_vs_blocks(lg, q, 30, 200, 2034))
OUT["T4"] = dict(absR=icc_vs_blocks(aR, q, 30, 200, 2030),
                 rank=icc_vs_blocks(rankdata(aR) / N, q, 30, 200, 2031),
                 w99=icc_vs_blocks(w99, q, 30, 200, 2032),
                 w95=icc_vs_blocks(w95, q, 30, 200, 2033))

# ---------------------------------------------------------------- T5 composition
say()
say("## T5. exit-reason composition vs within-stratum dispersion")
say(HDR)
row("1[exit=TP] (the mix itself)", icc_vs_blocks((exr == "TP").astype(float), q, 30, 200, 2040))
row("1[exit=TIME] (rule artifact)", icc_vs_blocks((exr == "TIME").astype(float), q, 30, 200, 2041))
row("|R| | TP only", icc_vs_blocks(np.where(exr == "TP", aR, np.nan), q, 30, 200, 2042))
row("|R| | exclude TIME", icc_vs_blocks(np.where(exr != "TIME", aR, np.nan), q, 30, 200, 2043))
row("hold | TP only", icc_vs_blocks(np.where(exr == "TP", d["hold"], np.nan), q, 30, 200, 2044))
OUT["T5"] = dict(mixTP=icc_vs_blocks((exr == "TP").astype(float), q, 30, 200, 2040),
                 mixTIME=icc_vs_blocks((exr == "TIME").astype(float), q, 30, 200, 2041),
                 absR_TP=icc_vs_blocks(np.where(exr == "TP", aR, np.nan), q, 30, 200, 2042),
                 absR_noTIME=icc_vs_blocks(np.where(exr != "TIME", aR, np.nan), q, 30, 200, 2043))

json.dump(OUT, open(os.path.join(ROOT, "data", "rf127b_denominator.json"), "w"),
          indent=1, default=float)
open(os.path.join(ROOT, "data", "rf127b_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/rf127b_denominator.json + rf127b_log.txt")
