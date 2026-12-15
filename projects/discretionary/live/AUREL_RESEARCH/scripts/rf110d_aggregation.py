# -*- coding: utf-8 -*-
"""
rf110d -- POST-HOC (NOT pre-registered; declared as such).  Forced onto the table by rf110a's
nested A-series and rf110b section 4.

rf110b measured close(Q5) year by year under c110's own within-window cut:
    W3's years 2018 +84%, 2019 +75%, 2020 +153%, 2021 +95%   (mean +102%)
    W4's years 2022 +81%, 2023 +68%, 2024 +113%, 2025 +99%, 2026H1 +87%  (mean +90%)
yet POOLED, c110 reports W3 = +24% and W4 = +74%.  The pooled value of W3 sits ~73pp BELOW
every one of its own four years, and the yearly ordering (W3 > W4) is the OPPOSITE of the
pooled ordering (W3 < W4) that c110 calls a regime.

That was measured under one cut.  This script repeats it under the INDEPENDENT causal
normalised cut of rf110c, to separate two possibilities:
  (a) the aggregation failure belongs to the within-window cut  -> cut is the culprit
  (b) it belongs to the close/zeta estimator itself             -> every close() number
      in c105..c110 inherits it

Engine verbatim from c110a_within_window_cut.py.  Groups = global quintiles of
u_i = |step_i| / mean(|step| over the previous 274 bars)  (identical to rf110c).
RoM + Fieller.  Seeds 1101001/2/3.  Read-only, existing npz only, no orders.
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

Mprev = np.full(n, np.nan); Mprev[1:] = d["S"][:-1] / LW
u = np.full(n, np.nan)
okn = nz & np.isfinite(Mprev) & (Mprev > 0)
u[okn] = mag[okn] / Mprev[okn]
iu = np.flatnonzero(okn); ou = np.argsort(u[iu], kind="stable")
cu = np.linspace(0, len(ou), 6).astype(int)
Q5N = np.zeros(n, bool); Q5N[iu[ou[cu[4]:cu[5]]]] = True

POOLED = [("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026),
          ("OOS 2018-26H1", 2018, 2026)]
YEARS = [(f"Y{y}", y, y) for y in range(2018, 2027)]
WINS = POOLED + YEARS
MASKS, NOBS = {}, {}
for wn, a, b_ in WINS:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)

P("# rf110d -- POST-HOC (not pre-registered): does `close` aggregate?")
P("")
P("**Declared: this section was NOT in `data/rf110_prereg.md`.  It was forced onto the table by")
P("rf110a's nested A-series (+84% -> +77% -> +29% as years are added) and rf110b section 4.**")
P("Group definition = the causal normalised global cut of rf110c (INDEPENDENT of the")
P("within-window cut rf110b used), so this is a second cut asking the same question.")
P(f"{len(SEEDS)} blocks x {NDRAW} draws, seeds {SEEDS}.  RoM + Fieller.")
P("")

RNG_real = rng_of_sub(d["c"], d["pos"], ALLSEL)
REAL, REALSE = {}, {}
for wn, a, b_ in WINS:
    z, se = fit(d, MASKS[wn], RNG_real)
    REAL[wn] = z; REALSE[wn] = se
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())

Z = {}
for bi, sd in enumerate(SEEDS):
    rng = np.random.default_rng(sd)
    for j in range(NDRAW):
        u_ = rng.random(n) < 0.5
        flip = np.where(u_, -1.0, 1.0)
        for an, M in [("all", nz), ("Q5", Q5N)]:
            s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
            RR = rng_of_sub(np.cumsum(mag * s), d["pos"], ALLSEL)
            for wn, a, b_ in WINS:
                Z.setdefault((bi, wn, an), []).append(fit(d, MASKS[wn], RR)[0])
        P(f"  block {bi+1}/{len(SEEDS)} seed {sd}  draw {j+1}/{NDRAW}  [{time.time()-T0:.1f}s]")
P("")

CL = {}
for wn, a, b_ in WINS:
    A = np.concatenate([np.array(Z[(bi, wn, "Q5")], float) - REAL[wn] for bi in range(len(SEEDS))])
    B = np.concatenate([np.array(Z[(bi, wn, "all")], float) - REAL[wn] for bi in range(len(SEEDS))])
    lo, hi, fin = fieller(A, B)
    CL[wn] = dict(close=float(A.mean() / B.mean()), se=delta_se(A, B), fieller=[lo, hi],
                  finite=bool(fin), Bbar=float(B.mean()), zeta_real=REAL[wn], n=NOBS[wn])

P("## 1. per-year close(Q5) under the causal normalised cut")
P("")
P("| year | n | zeta_real | B = denominator | **close(Q5)** | Fieller 95% | se | rf110b (within-window cut) |")
P("|---|---|---|---|---|---|---|---|")
WITHIN = {"Y2018": .84, "Y2019": .75, "Y2020": 1.53, "Y2021": .95, "Y2022": .81,
          "Y2023": .68, "Y2024": 1.13, "Y2025": .99, "Y2026": .87}
for wn, a, b_ in YEARS:
    c = CL[wn]
    P(f"| {wn} | {c['n']:,} | {c['zeta_real']:+.4f} | {c['Bbar']:+.4f} | **{100*c['close']:+.0f}%** | "
      f"[{100*c['fieller'][0]:+.0f}, {100*c['fieller'][1]:+.0f}] | {100*c['se']:.0f}pp | "
      f"{100*WITHIN[wn]:+.0f}% |")
P("")

P("## 2. the aggregation test: pooled value vs its own parts")
P("")
P("| window | pooled close(Q5) | its years | **n-weighted mean of the years** | **B-weighted mean** | pooled - parts | pooled inside the range of its parts? |")
P("|---|---|---|---|---|---|---|")
AGG = {}
for wname, ys in [("W3 2018-2021", [2018, 2019, 2020, 2021]),
                  ("W4 2022-26H1", [2022, 2023, 2024, 2025, 2026]),
                  ("OOS 2018-26H1", list(range(2018, 2027)))]:
    keys = [f"Y{y}" for y in ys]
    v = np.array([CL[k]["close"] for k in keys]); nn = np.array([CL[k]["n"] for k in keys], float)
    bb = np.array([CL[k]["Bbar"] for k in keys])
    wn_ = float((v * nn).sum() / nn.sum()); wb_ = float((v * bb).sum() / bb.sum())
    pooled = CL[wname]["close"]
    inside = bool(v.min() <= pooled <= v.max())
    AGG[wname] = dict(pooled=pooled, n_weighted=wn_, B_weighted=wb_, inside=inside,
                      parts={k: CL[k]["close"] for k in keys})
    P(f"| {wname} | **{100*pooled:+.0f}%** | " + " / ".join(f"{100*CL[k]['close']:+.0f}" for k in keys) +
      f" | **{100*wn_:+.0f}%** | {100*wb_:+.0f}% | **{100*(pooled-wn_):+.0f}pp** | "
      f"{'yes' if inside else '**NO**'} |")
P("")

g_pool = CL["W4 2022-26H1"]["close"] - CL["W3 2018-2021"]["close"]
g_year = AGG["W4 2022-26H1"]["n_weighted"] - AGG["W3 2018-2021"]["n_weighted"]
P(f"**The quantity c110 reads as a regime difference:**")
P(f"  pooled 4-year windows        : close(Q5;W4) - close(Q5;W3) = **{100*g_pool:+.0f}pp**")
P(f"  the same windows, year by year: n-weighted  = **{100*g_year:+.0f}pp**  "
  f"(sign {'AGREES' if g_pool*g_year > 0 else '**REVERSES**'})")
P("")
P("## 3. same test on rf110b's within-window-cut numbers (c110's own cut)")
P("")
w3w = np.array([WITHIN[f"Y{y}"] for y in (2018, 2019, 2020, 2021)])
w4w = np.array([WITHIN[f"Y{y}"] for y in (2022, 2023, 2024, 2025, 2026)])
P(f"| cut | pooled W3 | years of W3 (mean) | pooled W4 | years of W4 (mean) | pooled gap | yearly gap |")
P("|---|---|---|---|---|---|---|")
P(f"| c110 within-window (rf110a/b, my seeds) | **+29%** | {100*w3w.mean():+.0f}% | **+78%** | "
  f"{100*w4w.mean():+.0f}% | **+49pp** | **{100*(w4w.mean()-w3w.mean()):+.0f}pp** |")
P(f"| causal normalised (this script) | **{100*CL['W3 2018-2021']['close']:+.0f}%** | "
  f"{100*AGG['W3 2018-2021']['n_weighted']:+.0f}% | **{100*CL['W4 2022-26H1']['close']:+.0f}%** | "
  f"{100*AGG['W4 2022-26H1']['n_weighted']:+.0f}% | **{100*g_pool:+.0f}pp** | **{100*g_year:+.0f}pp** |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS,
                         prereg_status="POST-HOC, not in data/rf110_prereg.md",
                         cut="causal volatility-normalised global",
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         runtime_s=round(time.time() - T0, 1)),
               close={w: CL[w] for w in CL}, aggregation=AGG,
               gap_pooled=g_pool, gap_yearly=g_year,
               raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
          open(os.path.join(D, "rf110d_aggregation.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110d_aggregation_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110d_aggregation_result.md / .json")
