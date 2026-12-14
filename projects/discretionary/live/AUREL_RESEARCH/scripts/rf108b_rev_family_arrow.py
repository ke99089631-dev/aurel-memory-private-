# -*- coding: utf-8 -*-
"""
rf108b - attack on cycle108 1-3's COROLLARY and 1-4's corollary (= T2 / T4 in data/rf108_prereg.md):

    c108 1-3 : rev(h) is EXACTLY time-reversal invariant (16/16 cells, 0.0e+00).      <- not attacked
    c108 T2  : "therefore c107's multi-horizon fingerprint is PRINCIPALLY blind to the arrow"
    c108 T4  : "the 26-34% arrow component cannot IN PRINCIPLE be caught by rev(h) or by the
                sign-permutation null"  -- proposed in 9 as a PERMANENT note on the cycle104-107
                search space.

The attack: the rev(h) whose invariance c108 measured (c108c lines 122-126) is the UNCONDITIONAL
    rev(h) = P[sign(r_t) != sign(r_{t+h})]
which is a function of the UNORDERED pair, so its invariance is an identity -- true before any data
is loaded.  But the statistic that actually carries cycle105's headline ("94% of the zeta gap closes
on the top quintile's sign") is c104e lines 61-67, which conditions on the quintile of |r_t|, i.e.
on the PAST element only, and whose `ar` has the past element alone in the denominator:
    rev_k = P[sign(x) != sign(xn) |  |x| in quintile k ],     ar_k = sum(x*xn) / sum(x^2)
A conditioning set built from one end of the pair is NOT symmetric under reversal.  So the lane's
rev FAMILY is not blind to the arrow; only its unconditional member is.

Measured here, on identical bars, per year (year = unit of inference, lane standard):
  fwd  = condition on the EARLIER bar's size        (= c104e exactly, h generalised)
  bwd  = condition on the LATER bar's size          (= the same statistic under pure reversal T)
and, as a self-check that `bwd` really is T, the same numbers recomputed with c108c's own operator
    r_T[i] = r_re[n-i],  masks mirrored  (c108c lines 108-112, verbatim).

Pre-fixed break condition K-3: if the Q5 cell or the Q5-Q1 gradient of rev or ar moves under T by
more than 2 se (paired across years), T4 is BROKEN and T2 is demoted to "unconditional rev only".

Read-only.  Existing npz only.  NO new M5 scan, NO path cache, NO MT5, no orders, no R.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
out = []
def P(s=""):
    out.append(str(s)); print(s)

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c_re = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c_re)
dow = ((ts // 86400 + 4) % 7).astype(np.int64)
yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
dayb = (ts // 86400).astype(np.int64)
r_re = np.r_[np.nan, np.diff(np.log(np.where(c_re > 0, c_re, np.nan)))] * 1e4

# c108c's operator, verbatim
r_T = np.r_[np.nan, r_re[::-1][:n - 1]]
def mirror_mask(a):
    return np.r_[a[0:1], a[::-1][:n - 1]]
dow_T, yr_T = mirror_mask(dow), mirror_mask(yrb)

P("# rf108b - is the lane's rev FAMILY really blind to the arrow?  (attacks c108 T2 / T4)")
P("")
P("Statistic = cycle104e lines 61-67 verbatim, generalised to horizon h.  Quintiles are cut inside")
P("each year on the conditioning bar.  `fwd` conditions on the EARLIER bar (what c104e/c105 did);")
P("`bwd` conditions on the LATER bar (= the identical statistic under pure time reversal T).")
P("")

def pairs(r, dowx, yrx, y, h):
    m = (yrx == y) & (dowx >= 1) & (dowx <= 5) & np.isfinite(r)
    m[:-h] &= np.isfinite(r[h:]) & (dowx[h:] >= 1) & (dowx[h:] <= 5)
    m &= np.abs(r) > 0
    i = np.flatnonzero(m[:-h])
    if len(i) < 2000:
        return None
    x, xn = r[i], r[i + h]
    keep = np.abs(xn) > 0
    x, xn = x[keep], xn[keep]
    return (x, xn) if len(x) >= 2000 else None

def cells(x, xn, cond):
    """rev and ar per quintile of |cond|; ar denominator is the conditioning bar (c104e's form)."""
    qs = np.quantile(np.abs(cond), [.2, .4, .6, .8])
    lab = np.searchsorted(qs, np.abs(cond), side="right")
    rv, ar = {}, {}
    for k in range(5):
        s = lab == k
        if s.sum() < 100:
            return None
        rv[k] = float(np.mean(np.sign(x[s]) != np.sign(xn[s])))
        ar[k] = float(np.sum(x[s] * xn[s]) / np.sum(cond[s] ** 2))
    return rv, ar

YEARS = [y for y in range(int(yrb.min()), int(yrb.max()) + 1) if (yrb == y).sum() > 20000]
WIN = (("IS 2010-17", 1990, 2017), ("OOS 2018-26H1", 2018, 2099), ("ALL 2010-26H1", 1990, 2099))

# ---------------- 1. the unconditional member: confirm c108 1-3 ----------------
def rev_uncond(r, dowx, yrx, y, h):
    pr = pairs(r, dowx, yrx, y, h)
    return None if pr is None else float(np.mean(np.sign(pr[0]) != np.sign(pr[1])))

P("## 1. the UNCONDITIONAL member - c108 1-3 reproduced (this is an identity, not a finding)")
P("")
P("| h | rev fwd (all years) | rev bwd (= under T) | max |diff| over years |")
P("|---|---|---|---|")
U = {}
for h in (1, 2, 3, 4, 6, 12):
    a, b_, dmax = [], [], 0.0
    for y in YEARS:
        pr = pairs(r_re, dow, yrb, y, h)
        if pr is None: continue
        x, xn = pr
        f = float(np.mean(np.sign(x) != np.sign(xn)))
        # bwd of the unconditional statistic = same unordered event
        bb = float(np.mean(np.sign(xn) != np.sign(x)))
        a.append(f); b_.append(bb); dmax = max(dmax, abs(f - bb))
    U[h] = dict(fwd=float(np.mean(a)), bwd=float(np.mean(b_)), maxdiff=dmax)
    P(f"| {h} | {np.mean(a):.8f} | {np.mean(b_):.8f} | {dmax:.1e} |")
P("")
P("-> reproduced: the unconditional rev(h) cannot move under T **by construction** (it is a function")
P("   of the unordered pair).  c108 1-3 is an algebraic identity and is **not** attacked here.")
P("")

# ---------------- 2. the conditional members: K-3 ----------------
P("## 2. K-3 - the SIZE-CONDITIONED members (cycle105's headline statistic) under the same T")
P("")
P("Paired by year: d_y = fwd_y - bwd_y.  t = mean(d)/se(d), se across years.  |t| > 2 breaks T4.")
P("")
K3 = {}
for stat in ("rev", "ar"):
    P(f"### 2.{1 if stat=='rev' else 2}  `{stat}`  (h = 1)")
    P("")
    P("| window | years | cell | fwd (c104e) | bwd (under T) | **fwd - bwd** | se | **t** |")
    P("|---|---|---|---|---|---|---|---|")
    for wn, lo, hi in WIN:
        rows = {k: [] for k in list(range(5)) + ["grad"]}
        for y in YEARS:
            if not (lo <= y <= hi): continue
            pr = pairs(r_re, dow, yrb, y, 1)
            if pr is None: continue
            x, xn = pr
            cf = cells(x, xn, x)      # condition on the earlier bar
            cb = cells(x, xn, xn)     # condition on the later bar  == T
            if cf is None or cb is None: continue
            F, B = (cf[0], cb[0]) if stat == "rev" else (cf[1], cb[1])
            for k in range(5):
                rows[k].append((F[k], B[k]))
            rows["grad"].append((F[4] - F[0], B[4] - B[0]))
        ny = len(rows[0])
        for k in list(range(5)) + ["grad"]:
            v = np.array(rows[k]); d = v[:, 0] - v[:, 1]
            se = float(np.std(d, ddof=1) / np.sqrt(len(d)))
            t = float(np.mean(d) / se) if se > 0 else float("nan")
            K3[(stat, wn, str(k))] = dict(fwd=float(v[:, 0].mean()), bwd=float(v[:, 1].mean()),
                                          diff=float(np.mean(d)), se=se, t=t, years=ny)
            nm = "Q5-Q1" if k == "grad" else f"Q{k+1}" + (" (smallest)" if k == 0 else (" (LARGEST)" if k == 4 else ""))
            star = "**" if abs(t) > 2 else ""
            P(f"| {wn} | {ny} | {nm} | {v[:,0].mean():+.4f} | {v[:,1].mean():+.4f} | "
              f"{star}{np.mean(d):+.4f}{star} | {se:.4f} | {star}{t:+.1f}{star} |")
    P("")

# ---------------- 3. self-check: is `bwd` really c108c's operator T? ----------------
P("## 3. self-check - `bwd` recomputed with c108c's own operator (r_T + mirrored masks)")
P("")
P("| window | cell | bwd (this script) | same via c108c's r_T | |diff| |")
P("|---|---|---|---|---|")
for wn, lo, hi in WIN[:2]:
    accA = {k: [] for k in range(5)}
    accB = {k: [] for k in range(5)}
    for y in YEARS:
        if not (lo <= y <= hi): continue
        pr = pairs(r_re, dow, yrb, y, 1)
        if pr is not None:
            cb = cells(pr[0], pr[1], pr[1])
            if cb: [accA[k].append(cb[0][k]) for k in range(5)]
        prT = pairs(r_T, dow_T, yr_T, y, 1)
        if prT is not None:
            cf = cells(prT[0], prT[1], prT[0])
            if cf: [accB[k].append(cf[0][k]) for k in range(5)]
    for k in (0, 4):
        a, b_ = float(np.mean(accA[k])), float(np.mean(accB[k]))
        P(f"| {wn} | Q{k+1} | {a:.6f} | {b_:.6f} | {abs(a-b_):.1e} |")
P("")

# ---------------- 4. the algebraic link: Gamma IS the fwd/bwd asymmetry of a size-weighted sign ----
P("## 4. Gamma(1) is itself a member of this family (exact decomposition, not an analogy)")
P("")
P("With (x, xn) = (r_t-1, r_t):  Gamma*sigma^3 = E[xn^2 * x] - E[x^2 * xn]")
P("  = E[xn^2] * (size-weighted mean of the EARLIER return, weight = later size^2)")
P("  - E[x^2]  * (size-weighted mean of the LATER   return, weight = earlier size^2)")
P("i.e. exactly the fwd/bwd asymmetry of a magnitude-weighted signed statistic.")
P("")
P("| window | Gamma(1) direct | via the decomposition | |diff| |")
P("|---|---|---|---|")
GID = {}
for wn, lo, hi in WIN[:2]:
    g_dir, g_dec = [], []
    for y in YEARS:
        if not (lo <= y <= hi): continue
        m = (yrb == y) & (dow >= 1) & (dow <= 5) & np.isfinite(r_re)
        ok = np.zeros(n, bool); ok[1:] = m[1:] & m[:-1] & (dayb[1:] == dayb[:-1])
        i = np.flatnonzero(ok)
        if len(i) < 20000: continue
        xn, x = r_re[i], r_re[i - 1]
        s3 = float(np.std(r_re[i])) ** 3
        g_dir.append(float(np.mean(xn ** 2 * x - xn * x ** 2) / s3))
        w2, w1 = xn ** 2, x ** 2
        g_dec.append(float((np.mean(w2) * (np.sum(w2 * x) / np.sum(w2))
                            - np.mean(w1) * (np.sum(w1 * xn) / np.sum(w1))) / s3))
    a, b_ = float(np.mean(g_dir)), float(np.mean(g_dec))
    GID[wn] = dict(direct=a, decomposed=b_, diff=abs(a - b_))
    P(f"| {wn} | {a:+.6f} | {b_:+.6f} | {abs(a-b_):.1e} |")
P("")
P(f"runtime {time.time()-T0:.1f} s")

json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1)),
               uncond={str(k): v for k, v in U.items()},
               k3={f"{k[0]}|{k[1]}|{k[2]}": v for k, v in K3.items()}, gamma_identity=GID),
          open(os.path.join(D, "rf108b_rev_family_arrow.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf108b_rev_family_arrow_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf108b_rev_family_arrow_result.md / .json")
