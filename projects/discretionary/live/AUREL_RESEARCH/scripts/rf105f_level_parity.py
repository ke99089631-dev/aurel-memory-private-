# -*- coding: utf-8 -*-
"""
rf105f - the most serious counter-argument to rf105c/rf105d, tested.

c104c / c105b build the REAL arm from the ACTUAL close level (rng_of(d["c"], ...)) but every null
and every synthetic arm from a RECONSTRUCTED level (rng_of(cumsum(mag*s), ...)). If any part of the
REAL -> N3-all gap comes from that construction difference rather than from sign structure, then
  (a) c104c's zeta gap is partly an artefact, and
  (b) rf105c's "the implanted gradient only reproduces 12-24% of the gap" is explained trivially,
      because every synthetic arm is a cumsum path and so sits near N3-all for reasons unrelated
      to signs.

The test is one fit: cumsum(mag * sign(dc)) is algebraically identical to close - close[0], and the
range is shift-invariant, so a correct implementation must return the SAME zeta as the actual close.
Any difference is float error or a bug - in either arm.

Read-only. Existing npz only. No new scan/cache. No MT5.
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

def zeta_delta(b, V):
    cv, cp = b[1], b[2]; z = 1.0 + cp / cv
    g = np.zeros(len(b)); g[1] = -cp / cv ** 2; g[2] = 1.0 / cv
    return float(z), float(np.sqrt(max(float(g @ V @ g), 0.0)))

def prep(sym):
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"))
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
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI, price=price, base=base)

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
    return zeta_delta(b, V)[0]

P("# rf105f - level-construction parity: is the REAL arm comparable to the synthetic arms?")
P("")
res = {}
for sym, a, b_ in (("XAU", 2018, 2026), ("XAU", 2010, 2017), ("US500", 2022, 2026)):
    d = prep(sym)
    m = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    lv_close = d["c"]
    lv_recon = np.cumsum(d["mag"] * np.sign(d["dc"]))
    r1, r2 = rng_of(lv_close, d["pos"]), rng_of(lv_recon, d["pos"])
    z1, z2 = fit(d, m, r1), fit(d, m, r2)
    mx = float(np.nanmax(np.abs(r1 - r2)))
    res[f"{sym}|{a}-{b_}"] = dict(zeta_close=z1, zeta_recon=z2, diff=z1 - z2, max_abs_range_diff=mx)
    P(f"- **{sym} {a}-{b_}**: zeta(actual close) = **{z1:+.6f}**, zeta(cumsum(mag*sign)) = **{z2:+.6f}**, "
      f"diff = {z1-z2:+.2e}; max |range difference| over all windows = {mx:.3e}")
    del d
P("")
P("A zero difference means the REAL arm and the synthetic arms are built on the same object and the")
P("REAL -> N3-all gap cannot be a level-construction artefact. It does NOT validate anything else")
P("about zeta; it only removes this one alternative explanation of rf105c's result.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1)), cells=res),
          open(os.path.join(D, "rf105f_level_parity.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105f_level_parity_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105f_level_parity_result.md / .json")
