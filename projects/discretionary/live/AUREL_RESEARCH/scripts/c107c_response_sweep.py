# -*- coding: utf-8 -*-
"""
c107c - P5 (estimator response) + a constructive existence probe + a post-hoc confound check.

Pre-registered: section 4 P5 / K-P5 (the amplitude sweep) and section 5 (diagnostics).
POST-HOC and labelled as such: part C (year-internal state quintiles) and part D (block-balanced
signs). Part D is NOT pre-registered; it is an existence probe asked only because K-P4 fired.

A. uniform-p sweep (replication of rf105 1-7's ceiling: size-blind, state-blind lag-1 reversal).
B. state-gradient sweep: p_v = clip(0.5 + A*(2-v)/2) over the state quintile of the previous bar,
   SIZE-BLIND, amplitude A swept far beyond anything observed. => how far can lag-1 state
   conditioning push zeta at all?
C. post-hoc: the c107a state gradient recomputed with YEAR-INTERNAL state quintiles, to separate a
   within-year state effect from a between-year confound.
D. post-hoc existence probe: block-balanced signs (within each block of B non-zero bars, exactly half
   the signs are +1). This has almost no lag-1 structure (excess reversal ~ 1/(2(B-1))) but forces
   the path to mean-revert at scale B. If this moves zeta by the required amount, the gap's class is
   long-memory sign balancing, not lag-1.

prep / rng_of / fit / ols_cluster verbatim from scripts/c105b_targeted_sign_null.py.
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1070203)
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def demean(x, g):
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); c = np.bincount(inv, minlength=len(u))
    return x - (s / c)[inv]

def ols_cluster(Y, X, cl):
    A = np.column_stack([np.ones(len(Y)), X])
    XtX_i = np.linalg.pinv(A.T @ A); b = XtX_i @ (A.T @ Y); u = Y - A @ b
    o = np.argsort(cl, kind="stable"); c = cl[o]
    chg = np.flatnonzero(np.r_[True, c[1:] != c[:-1]]); G = len(chg)
    Au = A[o] * u[o][:, None]
    cs = np.cumsum(np.r_[np.zeros((1, Au.shape[1])), Au], axis=0)
    S = cs[np.r_[chg[1:], len(c)]] - cs[chg]
    V = XtX_i @ (S.T @ S) @ XtX_i * (G / max(G - 1, 1))
    return b, V, G

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, ts=ts, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, Vbar=S / LW,
                yrb=ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970,
                wkend=(dow == 0) | (dow == 6))

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

def fit(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    return float(1.0 + b[2] / b[1])

d = prep()
mag, dc = d["mag"], d["dc"]
nz = mag > 0; nzi = np.flatnonzero(nz)
FP = json.load(open(os.path.join(D, "c107a_state_footprint.json")))["windows"]
TR = json.load(open(os.path.join(D, "c107b_state_transplant.json")))

WN, LO, HI = "OOS 2018-2026H1", 2018, 2026
m = d["base"] & (d["yr"] >= LO) & (d["yr"] <= HI)
sel = nz & (d["yrb"] >= LO) & (d["yrb"] <= HI) & np.isfinite(d["Vbar"]) & (~d["wkend"])
qv = np.array(FP[WN]["state_cuts"])
lv = np.searchsorted(qv, np.nan_to_num(d["Vbar"], nan=-1.0), side="right")
lv_nz = lv[nzi]
MU_IID = TR["windows"][WN]["mu_iid"]; Z_REAL = TR["windows"][WN]["zeta_real"]; GAP = TR["windows"][WN]["gap_real"]

P("# c107c - what can move zeta at all? (P5) + existence probe")
P("")
P(f"All arms on **{WN}** (windows n={int(m.sum()):,}), |step| bit-identical, seed 1070203.")
P(f"Reference points from c107b: iid null **{MU_IID:+.4f}**, REAL **{Z_REAL:+.4f}**, "
  f"**required displacement = {GAP:.4f}**.")
P("")

def lag1_rev(s):
    ok = np.zeros(len(mag), bool); ok[:-1] = sel[:-1] & nz[1:]
    i = np.flatnonzero(ok)
    return float((s[i] != s[i + 1]).mean())

def markov(pvec_by_state, r):
    pr = np.empty(len(nzi)); pr[0] = 0.0; pr[1:] = pvec_by_state[lv_nz[:-1]]
    mult = np.where(r.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mag)); s[nzi] = np.cumprod(mult)
    return s

ND = 3
RES = {"A": {}, "B": {}, "D": {}}

P("## A. uniform-p lag-1 sweep (size-blind AND state-blind) - replication of rf105 1-7")
P("")
P("| p (flip prob) | realised lag-1 rev | zeta (3 draws) | displacement from iid |")
P("|---|---|---|---|")
for p in (0.50, 0.60, 0.75, 0.90, 0.98):
    zz, rr = [], []
    for _ in range(ND):
        s = markov(np.full(5, p), rng); rr.append(lag1_rev(s))
        zz.append(fit(d, m, rng_of(np.cumsum(mag * s), d["pos"])))
    zm = float(np.mean(zz))
    RES["A"][f"{p:.2f}"] = dict(rev=float(np.mean(rr)), zeta=zm, disp=float(MU_IID - zm),
                                draws=[float(x) for x in zz])
    P(f"| {p:.2f} | {np.mean(rr):.4f} | {zm:+.4f} | **{MU_IID-zm:+.4f}** |")
P("")
bestA = max(RES["A"].values(), key=lambda v: v["disp"])
P(f"- max displacement reachable by uniform lag-1 reversal = **{bestA['disp']:+.4f}** "
  f"({100*bestA['disp']/GAP:.0f}% of what is required) [{time.time()-T0:.1f}s]")
P("")

P("## B. P5 - SIZE-BLIND state-gradient sweep (p_v = clip(0.5 + A*(2-v)/2))")
P("")
P("A=0.02 is about twice the observed marginal state gradient; A=1.0 is the physical maximum.")
P("")
P("| A | p by state quintile V1..V5 | realised lag-1 rev | realised state grad | zeta (3 draws) | displacement |")
P("|---|---|---|---|---|---|")
def state_grad(s):
    ok = np.zeros(len(mag), bool); ok[:-1] = sel[:-1] & nz[1:]
    i = np.flatnonzero(ok); rv = (s[i] != s[i + 1]).astype(float); lb = lv[i]
    return float(rv[lb == 4].mean() - rv[lb == 0].mean())
for A in (0.02, 0.10, 0.25, 0.50, 1.00):
    pv = np.clip(0.5 + A * (2 - np.arange(5)) / 2.0, 0.01, 0.99)
    zz, rr, gg = [], [], []
    for _ in range(ND):
        s = markov(pv, rng); rr.append(lag1_rev(s)); gg.append(state_grad(s))
        zz.append(fit(d, m, rng_of(np.cumsum(mag * s), d["pos"])))
    zm = float(np.mean(zz))
    RES["B"][f"{A:.2f}"] = dict(pv=[float(x) for x in pv], rev=float(np.mean(rr)),
                                state_grad=float(np.mean(gg)), zeta=zm, disp=float(MU_IID - zm),
                                draws=[float(x) for x in zz])
    P(f"| {A:.2f} | {', '.join(f'{x:.2f}' for x in pv)} | {np.mean(rr):.4f} | {np.mean(gg):+.4f} | "
      f"{zm:+.4f} | **{MU_IID-zm:+.4f}** |")
P("")
bestB = max(RES["B"].values(), key=lambda v: v["disp"])
kp5 = bestB["disp"] < 0.05
P(f"- max displacement reachable by SIZE-BLIND lag-1 state conditioning = **{bestB['disp']:+.4f}** "
  f"({100*bestB['disp']/GAP:.0f}% of required)")
P(f"- **K-P5 check**: max |displacement| {bestB['disp']:+.4f} "
  f"{'< 0.05 => **FIRES** (rf105 1-7s conjecture that V-interaction can move zeta is itself wrong)' if kp5 else '>= 0.05 => does not fire'}")
P(f"[{time.time()-T0:.1f}s]")
P("")

P("## C. POST-HOC - is the c107a state gradient a between-year confound?")
P("")
P("State quintiles recut **inside each year** (so the bin cannot proxy for the calendar).")
P("")
P("| window | pooled grad (window-global cuts, c107a) | **pooled grad (year-internal cuts)** | annual mean | annual se | t | years neg |")
P("|---|---|---|---|---|---|---|")
RES["C"] = {}
for wn, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    s2 = nz & (d["yrb"] >= lo) & (d["yrb"] <= hi) & np.isfinite(d["Vbar"]) & (~d["wkend"])
    lvy = np.full(len(mag), -1)
    for Y in range(lo, hi + 1):
        mk = s2 & (d["yrb"] == Y)
        if mk.sum() < 1000:
            continue
        q = np.quantile(d["Vbar"][mk], [.2, .4, .6, .8])
        lvy[mk] = np.searchsorted(q, d["Vbar"][mk], side="right")
    ok = np.zeros(len(mag), bool); ok[:-1] = s2[:-1] & nz[1:]
    i = np.flatnonzero(ok); rv = (np.sign(dc[i]) != np.sign(dc[i + 1])).astype(float)
    lb, yy = lvy[i], d["yrb"][i]
    pooled = float(rv[lb == 4].mean() - rv[lb == 0].mean())
    g = []
    for Y in np.unique(yy):
        a = (yy == Y) & (lb == 0); b_ = (yy == Y) & (lb == 4)
        if a.sum() > 50 and b_.sum() > 50:
            g.append(float(rv[b_].mean() - rv[a].mean()))
    g = np.array(g); mu = float(g.mean()); se = float(g.std(ddof=1) / np.sqrt(len(g)))
    RES["C"][wn] = dict(pooled_yearinternal=pooled, annual_mean=mu, annual_se=se, t=float(mu / se),
                        nyears=len(g), neg=int((g < 0).sum()), series=[float(x) for x in g])
    P(f"| {wn} | {FP[wn]['state_marg_grad']['pooled']:+.4f} | **{pooled:+.4f}** | {mu:+.4f} | {se:.4f} | "
      f"**{mu/se:+.2f}** | {int((g<0).sum())}/{len(g)} |")
P("")

P("## D. POST-HOC existence probe - block-balanced signs (long memory, almost no lag-1)")
P("")
P("Within each block of B consecutive non-zero bars, exactly half the signs are +1 (random order).")
P("Excess lag-1 reversal is only ~1/(2(B-1)); the path is forced to mean-revert at scale B.")
P("")
def block_signs(B, r):
    n = len(nzi)
    blk = (np.arange(n) // B)
    key = blk.astype(np.float64) + r.random(n)
    o = np.argsort(key, kind="stable")
    cnt = np.bincount(blk)
    start = np.r_[0, np.cumsum(cnt)[:-1]]
    rank = np.arange(n) - start[blk]          # rank within block in the SORTED order
    half = (cnt[blk] // 2)
    v = np.where(rank < half, 1.0, -1.0)
    s = np.zeros(len(mag)); s[nzi[o]] = v
    return s
P("| block B (non-zero bars) | approx. bars of memory | realised lag-1 rev | zeta (3 draws) | displacement | **% of required** |")
P("|---|---|---|---|---|---|")
for B in (8, 32, 137, 274, 1096):
    zz, rr = [], []
    for _ in range(ND):
        s = block_signs(B, rng); rr.append(lag1_rev(s))
        zz.append(fit(d, m, rng_of(np.cumsum(mag * s), d["pos"])))
    zm = float(np.mean(zz))
    RES["D"][str(B)] = dict(rev=float(np.mean(rr)), zeta=zm, disp=float(MU_IID - zm),
                            sd=float(np.std(zz, ddof=1)), draws=[float(x) for x in zz])
    P(f"| {B} | ~{B} | {np.mean(rr):.4f} | {zm:+.4f} | **{MU_IID-zm:+.4f}** | "
      f"**{100*(MU_IID-zm)/GAP:.0f}%** |")
P(f"| *REAL gold* | *unknown - the question* | *0.5138* | *{Z_REAL:+.4f}* | *{GAP:+.4f}* | *100%* |")
P("")
bestD = max(RES["D"].values(), key=lambda v: v["disp"])
P(f"- max displacement from block balancing = **{bestD['disp']:+.4f}** ({100*bestD['disp']/GAP:.0f}% of required), "
  f"at lag-1 reversal rates of {min(v['rev'] for v in RES['D'].values()):.4f}-{max(v['rev'] for v in RES['D'].values()):.4f} "
  f"(REAL is 0.5138).")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, seed=1070203, ND=ND, window=WN,
                         mu_iid=MU_IID, zeta_real=Z_REAL, gap_required=GAP,
                         prereg="data/c107_prereg.md", runtime_s=round(time.time() - T0, 1)),
               uniform_sweep=RES["A"], state_sweep=RES["B"], yearinternal=RES["C"], blockbalanced=RES["D"]),
          open(os.path.join(D, "c107c_response_sweep.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c107c_response_sweep_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c107c_response_sweep_result.md / .json")
