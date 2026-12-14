# -*- coding: utf-8 -*-
"""
c107 PROBE - device/census only. Printed BEFORE the prereg is written.

Methodology debt 319 (cycle106): read the apparatus before pre-registering.
This probe prints ONLY (a) the npz grid conventions, (b) how V / PHI / the range window are
constructed in c105b/rf105c's fit(), (c) the census of the 5x5 (size quintile x state quintile)
cells, (d) the cost of ONE fit in seconds.

It deliberately prints NO reversal rate and NO zeta. Those are the test statistics of cycle107.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5.
"""
import os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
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

def prep(sym):
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"))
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
    return dict(c=c, ts=ts, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day,
                V=V, PHI=PHI, price=price, base=base, Sfull=S, Nfull=N)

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
    return 1.0 + b[2] / b[1], int(ok.sum()), G

P("# c107 PROBE - apparatus + census (NO reversal rate, NO zeta printed)")
P("")
d = prep("XAU")
c, ts, mag = d["c"], d["ts"], d["mag"]
P(f"## 1. grid")
P(f"- file `data/macro/XAU_m5_ohlc.npz`, rows = {len(c):,}")
P(f"- coverage {str(ts[0].astype('datetime64[s]'))} .. {str(ts[-1].astype('datetime64[s]'))}")
dt = np.diff(ts.astype(np.int64))
P(f"- dt==300s rows {int((dt == 300).sum()):,} / {len(dt):,} (padded equal-spaced grid)")
P(f"- flat bars (|dp|==0) = {float((mag == 0).mean()):.4f} of all rows")
P("")
P("## 2. how the regression is built (verbatim from c105b/rf105c `prep`+`fit`)")
P(f"- window: range is taken over level[pos-{WW} .. pos-{WW}+{LW}-1]  (L={LW} bars), decision point `pos`, GAP={GAP}, STEP={STEP}")
P(f"- V[pos] = mean(|dp|) over mag[pos-{WW} .. pos-{GAP}]  => **V spans EXACTLY the same {LW} bars as the range**")
P(f"- PHI[pos] = fraction of non-flat bars over the same {LW} bars")
P("- Y = log(range/price); regressors = log V, log PHI, log price; year x hour fixed effects (demeaned); SE clustered by day")
P("- zeta = 1 + b_phi / b_V   (a RATIO of slopes, i.e. a scaling exponent, not a level)")
P("- base filter: V>0, PHI>0, price>0, weekend fraction of the window == 0")
P("")
P("## 3. state variable used by cycle107 (bar level, causal, same construction as V)")
P(f"- Vbar[t] = Sfull[t]/{LW} = mean |dp| over the trailing {LW} bars ENDING at t (identical formula to V, shifted)")
Vbar = d["Sfull"] / LW
nz = mag > 0
P(f"- finite Vbar rows {int(np.isfinite(Vbar).sum()):,}; non-flat rows {int(nz.sum()):,}")
P("")
P("## 4. census: windows and the 5x5 cells")
for nm, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    m = d["base"] & (d["yr"] >= lo) & (d["yr"] <= hi)
    P(f"- {nm}: windows n={int(m.sum()):,}, day clusters={len(np.unique(d['day'][m])):,}, year x hour FE cells={len(np.unique(d['yr'][m]*100+d['hr'][m]))}")
P("")
for nm, lo, hi in (("IS 2010-2017", 2010, 2017), ("OOS 2018-2026H1", 2018, 2026)):
    yrb = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    sel = nz & (yrb >= lo) & (yrb <= hi) & np.isfinite(Vbar)
    qs = np.quantile(mag[sel], [.2, .4, .6, .8])
    qv = np.quantile(Vbar[sel], [.2, .4, .6, .8])
    lab = np.searchsorted(qs, mag, side="right")
    lv = np.searchsorted(qv, Vbar, side="right")
    ok = np.zeros(len(mag), bool)
    ok[:-1] = sel[:-1] & nz[1:]
    i = np.flatnonzero(ok)
    P(f"**{nm}**  pairs n={len(i):,}")
    P(f"- |dp| quintile cuts (USD): {', '.join(f'{x:.3f}' for x in qs)}")
    P(f"- Vbar quintile cuts (USD/bar): {', '.join(f'{x:.4f}' for x in qv)}")
    tab = np.zeros((5, 5), int)
    for a in range(5):
        for b_ in range(5):
            tab[a, b_] = int(((lab[i] == a) & (lv[i] == b_)).sum())
    P("")
    P("| size q \\ state q | V1 | V2 | V3 | V4 | V5 | row n |")
    P("|---|---|---|---|---|---|---|")
    for a in range(5):
        P(f"| Q{a+1} | " + " | ".join(f"{tab[a,b_]:,}" for b_ in range(5)) + f" | {tab[a].sum():,} |")
    P(f"| col n | " + " | ".join(f"{tab[:,b_].sum():,}" for b_ in range(5)) + f" | {tab.sum():,} |")
    P("")
    P(f"- min cell {tab.min():,}; cells with n<500: {int((tab < 500).sum())}/25 "
      f"(=> size and state are correlated but NOT collinear; off-diagonal mass {100*(tab.sum()-np.trace(tab))/tab.sum():.1f}%)")
    P("")

P("## 5. cost of one fit (seconds) - value NOT printed")
rng = np.random.default_rng(107)
m = d["base"] & (d["yr"] >= 2018) & (d["yr"] <= 2026)
t1 = time.time()
s = rng.choice(np.array([-1.0, 1.0]), len(mag)); s[~nz] = 0.0
_z, nok, G = fit(d, m, rng_of(np.cumsum(mag * s), d["pos"]))
t2 = time.time()
P(f"- one synthetic sign draw + rng_of + fit = **{t2-t1:.2f}s** (n used {nok:,}, clusters {G:,})")
P(f"- => a 5-draw variant costs ~{5*(t2-t1):.0f}s; budget 3 min allows roughly {int(170/(t2-t1))} fits")
P("")
P(f"total probe runtime {time.time()-T0:.1f}s")
open(os.path.join(D, "c107_probe.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c107_probe.md")
