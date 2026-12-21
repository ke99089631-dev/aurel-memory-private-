# -*- coding: utf-8 -*-
"""rf127c — T3 (overlap knife c127 admitted it never applied to the dispersion
functionals, §6-2) and T6 (can the 'dispersion regime' be KNOWN at the start of a
quarter -- the unstated premise of c127 §8-2 'switch exits by a quarterly dispersion
instrument').  Plus the Holm table over rf127's primary tests.

READ-ONLY, existing caches only, no scan/MT5/orders.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf127_common import (ROOT, load, icc, icc_vs_blocks, spearman, qlabel, null_blocks)
from rf126_common import entry_sigma

L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = load(); R = d["R"]; q = d["q"]; et = d["et"]; aR = np.abs(R)
N = len(R)
say("# rf127c — T3 overlap knife / T6 usability.  n=%d" % N)

# ---------------------------------------------------------------- T3 knife
def thin(et, gap):
    keep = np.zeros(len(et), bool); last = -10 ** 18
    for i, t in enumerate(et):
        if t - last >= gap:
            keep[i] = True; last = t
    return keep

say()
say("## T3. overlap knife applied to the DISPERSION functionals (c127 §6-2 omitted them)")
say("%-14s | %-12s | %7s | %9s | %9s | %7s | %6s | %5s"
    % ("knife", "target", "k(n0)", "obs ICC", "blk_p95", "p_blk", "o/blk", "n"))
knives = [("none", 0), (">4h", 4 * 3600), (">12h", 12 * 3600), (">24h", 24 * 3600)]
tg = [("|R|", aR), ("1[R>=1]", (R >= 1).astype(float)),
      ("1[R<=-0.9]", (R <= -0.9).astype(float)), ("mean R", R)]
for kn, gp in knives:
    kp = np.ones(N, bool) if gp == 0 else thin(et, gp)
    for nm, y in tg:
        yy = np.where(kp, y, np.nan)
        minn = 30 if gp == 0 else 8
        o = icc_vs_blocks(yy, q, minn, 200, 3000 + gp // 3600)
        say("%-14s | %-12s | %3d(%4.0f) | %+9.5f | %+9.5f | %7.3f | %6.2f | %5d"
            % (kn, nm, o["k"], o["n0"], o["obs"], o["blk_p95"], o["p_blk"], o["ratio"], o["n"]))
        OUT.setdefault("T3", {})["%s|%s" % (kn, nm)] = o
    say("-" * 92)

# ---------------------------------------------------------------- T6 usability
say()
say("## T6. is the dispersion regime KNOWABLE at the quarter's open?  (premise of §8-2)")
qs = np.array([k for k in np.unique(q) if (q == k).sum() >= 30])
mq = np.array([aR[q == k].mean() for k in qs])
pq = np.array([(R[q == k] >= 1).mean() for k in qs])
rq = np.array([R[q == k].mean() for k in qs])
sig, ok = entry_sigma(et)
sq = np.array([np.nanmedian(sig[q == k]) for k in qs])
cons = qs[1:] == qs[:-1] + 1
OOS = 2019 * 4

def lag1(x, y, nm):
    xx, yy, kk = np.asarray(x)[:-1][cons], np.asarray(y)[1:][cons], qs[1:][cons]
    out = {}
    for lab, sel in (("all", np.ones(len(kk), bool)), ("IS", kk < OOS), ("OOS", kk >= OOS)):
        r, p, n = spearman(xx[sel], yy[sel])
        out[lab] = dict(r=r, p=p, n=n)
    say("  %-44s all=%+.3f(p=%.4f,n=%d)  IS=%+.3f(p=%.3f,n=%d)  OOS=%+.3f(p=%.3f,n=%d)"
        % (nm, out["all"]["r"], out["all"]["p"], out["all"]["n"],
           out["IS"]["r"], out["IS"]["p"], out["IS"]["n"],
           out["OOS"]["r"], out["OOS"]["p"], out["OOS"]["n"]))
    return out

say("  (consecutive quarters only, n_pairs=%d, OOS = quarters >= 2019Q1)" % cons.sum())
OUT["T6_lag1"] = {
    "prevQ mean|R| -> thisQ mean|R|": lag1(mq, mq, "prevQ mean|R|  -> thisQ mean|R|"),
    "prevQ sigma -> thisQ mean|R|": lag1(sq, mq, "prevQ median sigma -> thisQ mean|R|"),
    "prevQ mean|R| -> thisQ P(R>=1)": lag1(mq, pq, "prevQ mean|R|  -> thisQ P(R>=1)"),
    "prevQ mean|R| -> thisQ mean R": lag1(mq, rq, "prevQ mean|R|  -> thisQ mean R  (THE payoff test)"),
    "prevQ sigma -> thisQ mean R": lag1(sq, rq, "prevQ sigma    -> thisQ mean R  (THE payoff test)"),
}
# incremental value over volatility, which is free and already known
xa = np.column_stack([np.ones(cons.sum()), sq[:-1][cons]])
ya = mq[1:][cons]
b, *_ = np.linalg.lstsq(xa, ya, rcond=None)
res = ya - xa @ b
r, p, n = spearman(mq[:-1][cons], res)
say("  partial: prevQ mean|R| -> thisQ mean|R| GIVEN prevQ sigma : rho=%+.3f (p=%.4f, n=%d)"
    % (r, p, n))
OUT["T6_partial_given_sigma"] = dict(r=r, p=p, n=n)

say()
say("## T6b. §8-2's actual premise: does a LAGGED dispersion instrument move anything?")
say("   (tercile spread T3-T1 on the following quarter, vs the block-preserving null)")


def tercile(inst, tgt):
    x, y = np.asarray(inst)[:-1][cons], np.asarray(tgt)[1:][cons]
    g = np.isfinite(x) & np.isfinite(y); x, y = x[g], y[g]
    o = np.argsort(x, kind="mergesort"); t = len(x) // 3
    return float(y[o[-t:]].mean() - y[o[:t]].mean()), len(x)


rng = np.random.default_rng(4242)
for tn, tgt in (("thisQ mean R", rq), ("thisQ mean|R|", mq), ("thisQ P(R>=1)", pq)):
    obs, nn = tercile(mq, tgt)
    nul = np.array([tercile(rng.permutation(mq), tgt)[0] for _ in range(2000)])
    say("   inst=prevQ mean|R| -> %-14s : T3-T1 = %+.5f  null mu %+.5f p95 %+.5f  p=%.3f (n=%d)"
        % (tn, obs, nul.mean(), np.percentile(nul, 95), float((nul >= obs).mean()), nn))
    OUT.setdefault("T6b", {})[tn] = dict(obs=obs, null_mean=float(nul.mean()),
                                         null_p95=float(np.percentile(nul, 95)),
                                         p=float((nul >= obs).mean()), n=nn)

# ---------------------------------------------------------------- Holm
say()
say("## Holm over rf127's primary tests (alpha=0.05)  -- p from the FAIR (block) null")
prim = []
for nm, y in (("ICC_q(|R|)", aR), ("ICC_q(R^2)", R * R),
              ("ICC_q(1[R>=1])", (R >= 1).astype(float)),
              ("ICC_q(1[R<=-0.9])", (R <= -0.9).astype(float))):
    o = icc_vs_blocks(y, q, 30, 400, 5000)
    prim.append((nm, o["p_blk"], o["obs"], o["blk_mean"]))
prim.sort(key=lambda z: z[1])
m = len(prim)
say("%-20s | %9s | %9s | %8s | %10s | %s"
    % ("test", "obs", "blk_mu", "p_blk", "Holm alpha", "verdict"))
rej = True
for i, (nm, p, obs, bm) in enumerate(prim):
    a = 0.05 / (m - i)
    ok = (p <= a) and rej
    rej = rej and ok
    say("%-20s | %+9.5f | %+9.5f | %8.3f | %10.4f | %s"
        % (nm, obs, bm, p, a, "significant" if ok else "NOT significant"))
    OUT.setdefault("holm", []).append(dict(test=nm, obs=obs, blk_mean=bm, p=p,
                                           alpha=a, significant=bool(ok)))

json.dump(OUT, open(os.path.join(ROOT, "data", "rf127c_overlap_use.json"), "w"),
          indent=1, default=float)
open(os.path.join(ROOT, "data", "rf127c_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/rf127c_overlap_use.json + rf127c_log.txt")
