# -*- coding: utf-8 -*-
"""
rf107_probe - READ THE DEVICE BEFORE PRE-REGISTERING (methodology candidate 319).

Prints ONLY structural facts needed to size the attack on cycle107:
  - per-year window counts and non-zero bar counts (can a per-year zeta even be fit?)
  - how the year x hour fixed effects degenerate inside a single year
  - timing of rng_of (the expensive part) vs fit (the cheap part)  => budget
  - the calendar composition of the OOS state quintiles (candidate 326's check line)

It deliberately prints NO reversal rate and NO zeta. Those are what the pre-registration
must be blind to.

Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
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

d = prep()
mag, dc = d["mag"], d["dc"]
nz = mag > 0; nzi = np.flatnonzero(nz)

P("# rf107_probe - structural facts only (no rev, no zeta printed)")
P("")
P(f"npz bars = {len(mag):,}; non-zero bars = {int(nz.sum()):,} "
  f"({100.0*nz.sum()/len(mag):.2f}%); flat-bar share = {100.0*(1-nz.sum()/len(mag)):.2f}%")
P(f"regression windows (base mask) = {int(d['base'].sum()):,}; grid STEP={STEP}, L={LW}, GAP={GAP}")
P("")

P("## 1. Per-year sample sizes (is a per-year zeta fit even defined?)")
P("")
P("| year | regression windows | distinct hours | distinct days (clusters) | non-zero bars (no weekend) |")
P("|---|---|---|---|---|")
rows = {}
for Y in range(2010, 2027):
    m = d["base"] & (d["yr"] == Y)
    nb = int((nz & (d["yrb"] == Y) & (~d["wkend"])).sum())
    if m.sum() == 0 and nb == 0:
        continue
    nh = int(len(np.unique(d["hr"][m]))) if m.sum() else 0
    nd = int(len(np.unique(d["day"][m]))) if m.sum() else 0
    rows[Y] = dict(windows=int(m.sum()), hours=nh, days=nd, nzbars=nb)
    P(f"| {Y} | {int(m.sum()):,} | {nh} | {nd} | {nb:,} |")
P("")
P("Note: inside a single year the `yr*100+hr` fixed effect collapses to an hour fixed effect "
  "(<=24 groups), and the day cluster count is the usable degrees of freedom for the SE.")
P("")

P("## 2. Calendar composition of the OOS state quintiles (candidate 326's own check line)")
P("")
FP = json.load(open(os.path.join(D, "c107a_state_footprint.json")))["windows"]
qv = np.array(FP["OOS 2018-2026H1"]["state_cuts"])
lv = np.searchsorted(qv, np.nan_to_num(d["Vbar"], nan=-1.0), side="right")
sel = nz & (d["yrb"] >= 2018) & (d["yrb"] <= 2026) & np.isfinite(d["Vbar"]) & (~d["wkend"])
i = np.flatnonzero(sel)
P("Share of each state quintile's bars coming from each year (window-global cuts, as c107a used):")
P("")
P("| state bin | " + " | ".join(str(y) for y in range(2018, 2027)) + " | n |")
P("|---|" + "---|" * 10)
comp = {}
for b in range(5):
    sub = d["yrb"][i][lv[i] == b]
    tot = len(sub)
    sh = [100.0 * (sub == y).sum() / max(tot, 1) for y in range(2018, 2027)]
    comp[b] = dict(n=tot, share={str(y): round(s, 1) for y, s in zip(range(2018, 2027), sh)})
    P(f"| V{b+1} | " + " | ".join(f"{s:.1f}%" for s in sh) + f" | {tot:,} |")
P("")
P("(If V5 is dominated by a few years, a pooled cross-sectional state effect is a calendar proxy.)")
P("")

P("## 3. Timing budget")
P("")
rng = np.random.default_rng(999)
t1 = time.time(); lvl = np.cumsum(mag * np.sign(dc)); RG = rng_of(lvl, d["pos"]); t_rng = time.time() - t1
m_all = d["base"] & (d["yr"] >= 2018) & (d["yr"] <= 2026)
def fit_mask(mk, RG):
    ok = mk & np.isfinite(RG) & (RG > 0)
    Y = np.log(RG[ok] / d["price"][ok]); g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    return b, G, int(ok.sum())
t2 = time.time(); _b, _G, _n = fit_mask(m_all, RG); t_fit_all = time.time() - t2
t3 = time.time()
for Y in range(2018, 2027):
    fit_mask(d["base"] & (d["yr"] == Y), RG)
t_fit_yr = time.time() - t3
P(f"- rng_of over all {len(d['pos']):,} windows: **{t_rng:.2f}s**  (the expensive step; 1 per draw)")
P(f"- one pooled OOS fit: {t_fit_all:.3f}s (n={_n:,}, clusters={_G})")
P(f"- nine per-year fits off the SAME rng_of: **{t_fit_yr:.3f}s total**")
P(f"=> a 20-draw per-year null costs about 20*({t_rng:.2f}+{t_fit_yr:.2f}) "
  f"= **{20*(t_rng+t_fit_yr):.0f}s**. Budget is the rng_of, not the fit.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, bars=int(len(mag)), nz=int(nz.sum()),
                         t_rng_of=round(t_rng, 3), t_fit_pooled=round(t_fit_all, 4),
                         t_fit_9years=round(t_fit_yr, 4), runtime_s=round(time.time() - T0, 1)),
               per_year=rows, oos_state_bin_calendar=comp),
          open(os.path.join(D, "rf107_probe.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf107_probe.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf107_probe.md / .json")
