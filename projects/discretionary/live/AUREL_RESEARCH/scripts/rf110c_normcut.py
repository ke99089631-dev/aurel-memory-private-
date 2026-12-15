# -*- coding: utf-8 -*-
"""
rf110c -- K4: a THIRD group definition, strictly better composed than c110's and causal.

c110's "construction-free" cut re-estimates the |step| quintiles inside each window.  That
fixes the COUNT share (exactly 20.00%) but leaves (probe, before any zeta):
    Q5 sum|step| share spread 7.7-8.3pp, and "Q5" meaning a p80 |step| of 0.53 .. 2.41 (x4.5)
i.e. it swapped a pooled-distribution confound for a window-volatility confound, and it is
window-internal look-ahead.

Normalised causal cut:  u_i = |step_i| / mean(|step| over the PREVIOUS 274 bars), global
quintiles of u.  Strictly causal, not re-estimated per window, and (probe) BETTER balanced on
both axes at once: count share 19.45-20.55% (spread 1.10pp), sum|step| share spread 3.6pp.

If c110's W3-vs-W4 split in close(Q5) is a property of the market (regime) and not of the
grouping rule, it must appear here too.  Pre-registered: BROKEN if |gap| <= 25pp or the sign
flips; SURVIVED if >= 40pp.  (data/rf110_prereg.md)

Engine verbatim from c110a_within_window_cut.py.  RoM + Fieller.  Seeds 1101001/2/3.
Read-only, existing npz only, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
NDRAW = 5
SEEDS = [1101001, 1101002, 1101003]
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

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

def zeta_delta(b, V):
    cv, cp = b[1], b[2]; z = 1.0 + cp / cv
    g = np.zeros(len(b)); g[1] = -cp / cv ** 2; g[2] = 1.0 / cv
    return float(z), float(np.sqrt(max(float(g @ V @ g), 0.0)))

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    S = roll_sum(mag, LW); N = roll_sum((mag > 0).astype(float), LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    yr_bar = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, yr_bar=yr_bar, S=S)

def rng_of_sub(level, pos, sel):
    r = np.full(len(pos), np.nan)
    ps = pos[sel]
    for s in range(0, len(ps), 20000):
        e = min(s + 20000, len(ps)); ix = (ps[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[np.flatnonzero(sel)[s:e]] = blk.max(1) - blk.min(1)
    return r

def fit(d, m, RNG):
    ok = m & np.isfinite(RNG) & (RNG > 0)
    Y = np.log(RNG[ok] / d["price"][ok])
    g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    z, se = zeta_delta(b, V)
    return z, se

def fieller(A, B, z=1.959963985):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean(); C = np.cov(A, B, ddof=1) / nj
    qa = b * b - z * z * C[1, 1]; qb = -2.0 * (a * b - z * z * C[0, 1]); qc = a * a - z * z * C[0, 0]
    disc = qb * qb - 4.0 * qa * qc
    if qa > 0 and disc > 0:
        r = np.sqrt(disc); return float((-qb - r) / (2 * qa)), float((-qb + r) / (2 * qa)), True
    return float("nan"), float("nan"), False

def delta_se(A, B):
    A = np.asarray(A, float); B = np.asarray(B, float); nj = len(A)
    a, b = A.mean(), B.mean(); C = np.cov(A, B, ddof=1) / nj; th = a / b
    return float(np.sqrt(max((C[0, 0] - 2 * th * C[0, 1] + th * th * C[1, 1]) / (b * b), 0.0)))

d = prep()
n = len(d["dc"]); mag = d["mag"]; nz = mag > 0
sgn_real = np.sign(d["dc"])
ALLSEL = np.ones(len(d["pos"]), bool)

# ---- the normalised causal group definition --------------------------------------
Mprev = np.full(n, np.nan); Mprev[1:] = d["S"][:-1] / LW
u = np.full(n, np.nan)
okn = nz & np.isfinite(Mprev) & (Mprev > 0)
u[okn] = mag[okn] / Mprev[okn]
iu = np.flatnonzero(okn); ou = np.argsort(u[iu], kind="stable")
cu = np.linspace(0, len(ou), 6).astype(int)
NQ = {}
for k in range(5):
    M = np.zeros(n, bool); M[iu[ou[cu[k]:cu[k + 1]]]] = True
    NQ[k + 1] = M

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W1 2010-2013", 2010, 2013), ("W2 2014-2017", 2014, 2017),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026),
        ("H5 2018-2019", 2018, 2019), ("H6 2020-2021", 2020, 2021),
        ("H7 2022-2023", 2022, 2023), ("H8 2024-26H1", 2024, 2026)]
MASKS, CSH, MSH = {}, {}, {}
for wn, a, b_ in WINS:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    wmb = okn & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    tot = int(wmb.sum()); tm = mag[nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)].sum()
    CSH[wn] = float((NQ[5] & wmb).sum() / tot); MSH[wn] = float(mag[NQ[5] & wmb].sum() / tm)

P("# rf110c -- K4: causal, window-free, BETTER-balanced group definition")
P("")
P("u_i = |step_i| / mean(|step| over the previous 274 bars); global quintiles of u.")
P("Composition (from the pre-zeta probe): Q5 count share 19.45-20.55% (spread 1.10pp),")
P("Q5 sum|step| share spread 3.6pp -- vs c110's within-window cut 0.00pp / 7.7-8.3pp.")
P("**This cut dominates c110's on the very residual c110 section 5 named as its own worst**")
P("**weakness, and unlike c110's it uses no window-internal information.**")
P(f"Engine verbatim from `c110a_within_window_cut.py`.  {len(SEEDS)} blocks x {NDRAW} draws, "
  f"seeds {SEEDS}.  RoM + Fieller.")
P("")

RNG_real = rng_of_sub(d["c"], d["pos"], ALLSEL)
REAL, REALSE, NOBS = {}, {}, {}
for wn, a, b_ in WINS:
    z, se = fit(d, MASKS[wn], RNG_real)
    REAL[wn] = z; REALSE[wn] = se
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())

Z = {}
def push(bi, wn, an, v):
    Z.setdefault((bi, wn, an), []).append(v)

def dump(nb):
    json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS, blocks_done=nb,
                             prereg="data/rf110_prereg.md", cut="causal volatility-normalised global",
                             npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                             runtime_s=round(time.time() - T0, 1)),
                   real=REAL, real_se=REALSE, nobs=NOBS, q5_count_share=CSH, q5_mag_share=MSH,
                   raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
              open(os.path.join(D, "rf110c_normcut.json"), "w"), indent=1, default=float)

for bi, sd in enumerate(SEEDS):
    rng = np.random.default_rng(sd)
    for j in range(NDRAW):
        u_ = rng.random(n) < 0.5
        flip = np.where(u_, -1.0, 1.0)
        for an, M in [("all", nz)] + [(f"Q{k}", NQ[k]) for k in range(1, 6)]:
            s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
            RR = rng_of_sub(np.cumsum(mag * s), d["pos"], ALLSEL)
            for wn, a, b_ in WINS:
                push(bi, wn, an, fit(d, MASKS[wn], RR)[0])
        P(f"  block {bi+1}/{len(SEEDS)} seed {sd}  draw {j+1}/{NDRAW}  [{time.time()-T0:.1f}s]")
    dump(bi + 1)
P("")

def AB(wn, an):
    A = np.concatenate([np.array(Z[(bi, wn, an)], float) - REAL[wn] for bi in range(len(SEEDS))])
    B = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    return A, B

CL, SUM = {}, {}
for wn, a, b_ in WINS:
    for k in range(1, 6):
        A, B = AB(wn, f"Q{k}")
        lo, hi, fin = fieller(A, B)
        CL[(wn, k)] = dict(close=float(A.mean() / B.mean()), se=delta_se(A, B),
                           fieller=[lo, hi], finite=bool(fin))
    Ssum = np.concatenate([np.sum([np.array(Z[(bi, wn, f"Q{k}")], float) - REAL[wn]
                                   for k in range(1, 6)], axis=0) for bi in range(len(SEEDS))])
    Ball = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    SUM[wn] = dict(sigma=float(Ssum.mean() / Ball.mean()), se=delta_se(Ssum, Ball))

P("## 1. close(Q_k) under the causal normalised cut")
P("")
P("| window | n | Q5 count share | Q5 mag share | Q1 | Q2 | Q3 | Q4 | **Q5** | Fieller(Q5) | **Sigma** | se | c110 within-cut Q5 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
C110Q5 = {"IS 2010-2017": 0.91, "OOS 2018-26H1": 0.74, "W1 2010-2013": 0.80,
          "W2 2014-2017": 0.87, "W3 2018-2021": 0.24, "W4 2022-26H1": 0.74}
for wn, a, b_ in WINS:
    c5 = CL[(wn, 5)]; ref = C110Q5.get(wn)
    P(f"| {wn} | {NOBS[wn]:,} | {100*CSH[wn]:.2f}% | {100*MSH[wn]:.1f}% | " +
      " | ".join(f"{100*CL[(wn,k)]['close']:+.0f}%" for k in range(1, 5)) +
      f" | **{100*c5['close']:+.0f}%** | [{100*c5['fieller'][0]:+.0f}, {100*c5['fieller'][1]:+.0f}] | "
      f"**{SUM[wn]['sigma']:.2f}** | {SUM[wn]['se']:.2f} | " +
      (f"{100*ref:+.0f}%" if ref is not None else "-") + " |")
P("")

w3, w4 = CL[("W3 2018-2021", 5)], CL[("W4 2022-26H1", 5)]
gap = w4["close"] - w3["close"]
seg = float(np.hypot(w3["se"], w4["se"]))
dis = w3["finite"] and w4["finite"] and (w3["fieller"][1] < w4["fieller"][0] or
                                         w4["fieller"][1] < w3["fieller"][0])
K4_broken = bool(abs(gap) <= 0.25 or gap < 0)
K4_surv = bool(abs(gap) >= 0.40 and gap > 0)
P(f"**K4: close(Q5;W3) = {100*w3['close']:+.0f}%  close(Q5;W4) = {100*w4['close']:+.0f}%  "
  f"gap = {100*gap:+.0f}pp +-{100*seg:.0f}pp; Fieller disjoint = {'YES' if dis else 'no'}**")
P(f"(c110's within-window cut on the same two windows: +24% vs +74%, gap +50pp, disjoint YES)")
P(f"**K4 verdict: {'BROKEN' if K4_broken else ('SURVIVED' if K4_surv else 'INCONCLUSIVE')}** "
  f"(prereg: BROKEN if |gap| <= 25pp or sign flips; SURVIVED if >= +40pp)")
P("")
below = [w for w, _, _ in WINS if SUM[w]["sigma"] < 1.00]
P(f"**K3 under this cut: windows with Sigma < 1.00 = {len(below)}/{len(WINS)} {below}**")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS,
                         blocks_done=len(SEEDS), prereg="data/rf110_prereg.md",
                         cut="causal volatility-normalised global",
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         runtime_s=round(time.time() - T0, 1)),
               real=REAL, real_se=REALSE, nobs=NOBS, q5_count_share=CSH, q5_mag_share=MSH,
               close={f"{w}|Q{k}": v for (w, k), v in CL.items()}, sums=SUM,
               K4=dict(w3=w3["close"], w4=w4["close"], gap=gap, se=seg, disjoint=bool(dis),
                       broken=K4_broken, survived=K4_surv),
               sigma_below_1=below,
               raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
          open(os.path.join(D, "rf110c_normcut.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110c_normcut_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110c_normcut_result.md / .json")
