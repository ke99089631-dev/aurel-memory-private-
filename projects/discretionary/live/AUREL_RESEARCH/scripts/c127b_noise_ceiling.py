# -*- coding: utf-8 -*-
"""c127b — POST-HOC addendum to c127 (explicitly marked post-hoc; not a pre-registered test).

(b1) Exact noise ceiling of the "sort cells by realised mean, read T3-T1" procedure,
     by size-preserving label shuffle. This is the procedure every tercile result in
     cycles 121-126 used.
(b2) psi (= mfe_R*risk/sigma_entry) is the only rung of the ladder that is NOT flat
     (day 0.102 vs week 0.023). c127's C1 knife was not run on it. Run it.
READ-ONLY. No scan, no MT5, no orders.
"""
import json, os, sys
import numpy as np
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf126_common import ROOT, qkey, entry_sigma

RNG = np.random.default_rng(20261221)
L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et   = np.array([t["entry_time"] for t in tr], np.int64)
risk = np.array([t["risk"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], float)
Rv   = np.array([t["R"] for t in tr], float)
mxK  = np.array([max(t["mfe"][:49]) for t in tr], float)
sig, ok = entry_sigma(et, win=288)
psi  = mxK * risk / np.where(ok, sig, np.nan)
q    = np.array([qkey(t) for t in et])
day  = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).toordinal() for t in et])

Y = {"Y_R": Rv, "Y_M": mxK, "Y_P": (mxK >= 1.5).astype(float), "Y_H": hold, "Y_psi": psi}

def icc_of(y, g, minn=2):
    m = np.isfinite(y); yy, gg = y[m], g[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]
    keep = np.isin(inv, sel); yy, inv = yy[keep], inv[keep]
    if len(yy) < 10: return np.nan, 0, np.nan
    u2, inv = np.unique(inv, return_inverse=True)
    n = np.bincount(inv).astype(float)
    s1 = np.bincount(inv, weights=yy); s2 = np.bincount(inv, weights=yy * yy)
    k = len(n); N = n.sum()
    cm = (s1 * s1 / n).sum()
    MSB = (cm - s1.sum() ** 2 / N) / (k - 1); MSW = (s2.sum() - cm) / (N - k)
    n0 = (N - (n * n).sum() / N) / (k - 1)
    return float((MSB - MSW) / (MSB + (n0 - 1) * MSW)), int(k), float(n0)

def oracle_gain(y, inv, k):
    """sort cells by realised mean, T3 - T1 at trade level."""
    s1 = np.bincount(inv, weights=y, minlength=k); n = np.bincount(inv, minlength=k).astype(float)
    cm = s1 / n
    o = np.argsort(cm); t = k // 3
    lo, hi = o[:t], o[-t:]
    return y[np.isin(inv, hi)].mean() - y[np.isin(inv, lo)].mean()

say("# c127b — POST-HOC addendum (not pre-registered)")
say()
say("## b1. Exact noise ceiling of 'sort quarters by realised mean -> read T3-T1'")
say("     null = size-preserving label shuffle (B=400). This is the EXACT procedure used by c125 T1.")
say("%-7s | %8s | %9s | %9s | %9s | %7s | %9s" %
    ("outcome", "sd_trade", "observed", "null mean", "null p95", "p", "obs/p95"))
b1 = {}
for name, y in Y.items():
    m = np.isfinite(y); yy, gg = y[m], q[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= 30)[0]
    keep = np.isin(inv, sel); yy, inv = yy[keep], inv[keep]
    u2, inv = np.unique(inv, return_inverse=True); k = len(u2)
    obs = oracle_gain(yy, inv, k)
    B = 400; nul = np.empty(B)
    for b in range(B):
        nul[b] = oracle_gain(yy[RNG.permutation(len(yy))], inv, k)
    p95 = float(np.percentile(nul, 95)); pv = float((nul >= obs).mean())
    b1[name] = dict(sd=float(yy.std(ddof=1)), obs=float(obs), null_mean=float(nul.mean()),
                    null_p95=p95, p=pv, ratio=float(obs / p95) if p95 > 0 else None, k=k)
    say("%-7s | %8.4f | %+9.4f | %+9.4f | %+9.4f | %7.3f | %9.2f"
        % (name, yy.std(ddof=1), obs, nul.mean(), p95, pv, obs / p95 if p95 > 0 else np.nan))
OUT["b1"] = b1
say()
say("  => read: for Y_R the 'perfect oracle' gain is INSIDE its own noise band (p=%.3f)."
    % b1["Y_R"]["p"])
say("     c125 T1 reported +0.0351 R for a REAL (kappa) tercile; the pure-noise ceiling of the same")
say("     procedure on the same cells is %+.4f (null mean) / %+.4f (null p95)."
    % (b1["Y_R"]["null_mean"], b1["Y_R"]["null_p95"]))
say()

say("## b2. psi — the only non-flat rung (day 0.1023 vs week 0.0226). C1 overlap knife + placebo.")
say("%-26s | %9s | %6s | %6s | %9s | %7s" % ("subset", "ICC_day", "k", "n0", "null p95", "p"))
b2 = {}
order = np.argsort(et)
for tag, sep in (("all trades", None), ("sep>4h", 4 * 3600), ("sep>12h", 12 * 3600)):
    if sep is None:
        km = np.ones(len(et), bool)
    else:
        km = np.zeros(len(et), bool); last_d, last_t = None, -1
        for i in order:
            if day[i] != last_d: km[i] = True; last_d = day[i]; last_t = et[i]
            elif et[i] - last_t > sep: km[i] = True; last_t = et[i]
    for nm in ("Y_psi", "Y_M"):
        y = Y[nm][km]; g = day[km]
        icc, k, n0 = icc_of(y, g, minn=2)
        mfin = np.isfinite(y); yy, gg = y[mfin], g[mfin]
        u, inv = np.unique(gg, return_inverse=True)
        n = np.bincount(inv).astype(float); sel = np.where(n >= 2)[0]
        keep = np.isin(inv, sel); yy2, inv2 = yy[keep], inv[keep]
        u2, inv2 = np.unique(inv2, return_inverse=True)
        nn = np.bincount(inv2).astype(float); kk = len(u2); NN = nn.sum()
        nul = np.empty(200)
        for b in range(200):
            ys = yy2[RNG.permutation(len(yy2))]
            s1 = np.bincount(inv2, weights=ys); s2 = np.bincount(inv2, weights=ys * ys)
            cm = (s1 * s1 / nn).sum()
            MSB = (cm - s1.sum() ** 2 / NN) / (kk - 1); MSW = (s2.sum() - cm) / (NN - kk)
            n0b = (NN - (nn * nn).sum() / NN) / (kk - 1)
            nul[b] = (MSB - MSW) / (MSB + (n0b - 1) * MSW)
        p95 = float(np.percentile(nul, 95)); pv = float((nul >= icc).mean())
        b2["%s|%s" % (tag, nm)] = dict(icc=icc, k=k, n0=n0, null_p95=p95, p=pv)
        say("%-26s | %+9.4f | %6d | %6.2f | %+9.4f | %7.3f" % (tag + " / " + nm, icc, k, n0, p95, pv))
OUT["b2"] = b2
say()

say("## b3. What a PERFECT quarter call is worth per trade (sd of the true cell effect = sqrt(ICC)*sd)")
icc_q = {nm: icc_of(Y[nm], q, minn=30)[0] for nm in Y}
say("%-7s | %8s | %8s | %-s" % ("outcome", "ICC_q", "sqrt*sd", "meaning"))
b3 = {}
for nm, y in Y.items():
    s = float(np.nanstd(y, ddof=1)); i = icc_q[nm]
    v = np.sqrt(max(0.0, i)) * s
    b3[nm] = dict(icc=i, sd=s, true_cell_sd=v)
    say("%-7s | %+8.4f | %8.4f | 1sd better quarter shifts the mean outcome by %.4f (= %.1f%% of a trade sd)"
        % (nm, i, v, v, 100 * v / s))
OUT["b3"] = b3
OUT["icc_q"] = icc_q

json.dump(OUT, open(os.path.join(ROOT, "data", "c127b_noise_ceiling.json"), "w"),
          indent=1, default=lambda o: None if (isinstance(o, float) and not np.isfinite(o)) else float(o))
open(os.path.join(ROOT, "data", "c127b_noise_ceiling_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/c127b_noise_ceiling.json + _log.txt")
