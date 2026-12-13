# -*- coding: utf-8 -*-
"""
c105b - H104-A clause (e): the MECHANISM connection, pre-registered in data/c105_prereg.md (P5/P6).

c104c established: XAU window-range exponent zeta sits 0.085-0.090 BELOW its own exact
sign-permutation null; the equity index does not. c105a established (pre-registered) that gold
has a size-conditional reversal gradient and the indices do not.

This closes the loop: randomise the sign of ONLY the largest increments (top quintile of |step|),
leaving every other sign REAL. |step| is untouched everywhere => V, phi, price, FE cells stay
BIT-IDENTICAL, exactly as in c104c. If the size-conditional reversal of the BIG moves is what
shrinks the range, N3-big must close most of the REAL -> N3-all gap and N3-small must not.

prep / rng_of / fit / ols_cluster / zeta_delta are taken verbatim from scripts/c104c_sign_null.py
so the numbers are directly comparable to c104c.

Read-only. Existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(105002)
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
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
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz")); c = z["close"].astype(float)
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz")); c = z["close"].astype(float)
    ts = z["ts"].astype(np.int64)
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
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base)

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
    z, _ = zeta_delta(b, V)
    return z

CELLS = [("XAU", "IS 2010-2017", 2010, 2017), ("XAU", "OOS 2018-26H1", 2018, 2026),
         ("US500", "OOS 2022-26H1", 2022, 2026)]

P("# c105b - targeted sign null: is the range shrinkage carried by the BIG increments?")
P("")
P("Design parity with c104c (L=274, GAP=15, STEP=17, year x hour FE, day-cluster SE, close-only,")
P(f"weekend-free). {NDRAW} draws per variant. |step| never moves => V, phi, price, FE bit-identical.")
P("")
P("  N3-all   : randomise the sign of EVERY increment            (= c104c's null)")
P("  N3-big   : randomise the sign of the TOP-QUINTILE |step| only, all other signs REAL")
P("  N3-small : randomise the sign of the BOTTOM-80% |step| only, all other signs REAL")
P("")
P("Pre-registered P5: N3-big closes >=50% of the REAL -> N3-all gap; N3-small closes <50%.")
P("Pre-registered P6: US500 OOS shows no significant movement in either variant.")
P("")
P("| market | window | n | **REAL** | **N3-all** | gap | N3-big | 閉じた% | N3-small | 閉じた% | big が動かす Σ\\|step\\| 份 | 比例超過 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
res = {}
for sym, wname, a, b_ in CELLS:
    d = prep(sym)
    m = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    sgn_real = np.sign(d["dc"])
    nz = d["mag"] > 0
    thr = float(np.quantile(d["mag"][nz], 0.80))
    big = nz & (d["mag"] > thr)
    small = nz & (d["mag"] <= thr)
    share = float(d["mag"][big].sum() / d["mag"][nz].sum())
    real = fit(d, m, rng_of(d["c"], d["pos"]))
    draws = {}
    for vname, mask in (("N3-all", nz), ("N3-big", big), ("N3-small", small)):
        zs = []
        for _ in range(NDRAW):
            s = sgn_real.copy()
            s[mask] = rng.choice(np.array([-1.0, 1.0]), int(mask.sum()))
            zs.append(fit(d, m, rng_of(np.cumsum(d["mag"] * s), d["pos"])))
        draws[vname] = zs
    mu = {k: float(np.mean(v)) for k, v in draws.items()}
    sd = {k: float(np.std(v, ddof=1)) for k, v in draws.items()}
    gap = mu["N3-all"] - real
    cb = (mu["N3-big"] - real) / gap if gap != 0 else float("nan")
    cs_ = (mu["N3-small"] - real) / gap if gap != 0 else float("nan")
    nobs = int((m & np.isfinite(rng_of(d["c"], d["pos"]))).sum())
    res[f"{sym}|{wname}"] = dict(n=nobs, real=real, mu=mu, sd=sd, gap=gap, close_big=cb,
                                close_small=cs_, mag_share_big=share, thr=thr,
                                draws={k: [float(x) for x in v] for k, v in draws.items()})
    P(f"| {sym} | {wname} | {nobs:,} | **{real:+.4f}** | **{mu['N3-all']:+.4f}** (sd {sd['N3-all']:.4f}) | "
      f"{gap:+.4f} | {mu['N3-big']:+.4f} (sd {sd['N3-big']:.4f}) | **{100*cb:.0f}%** | "
      f"{mu['N3-small']:+.4f} (sd {sd['N3-small']:.4f}) | **{100*cs_:.0f}%** | {share:.3f} | "
      f"{cb/share if share>0 else float('nan'):.2f}x |")
    del d
P("")
P("「閉じた%」= (variant - REAL) / (N3-all - REAL)。100% ＝ その符号群だけで全部説明できる。")
P("「比例超過」= 閉じた% ÷ その群が担う Σ|step| 份。1.0 なら大きさに比例しただけ・>1 なら")
P("              大きい増分の符号構造に**集中**している。")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, runtime_s=round(time.time() - T0, 1),
                         prereg="data/c105_prereg.md"), cells=res),
          open(os.path.join(D, "c105b_targeted_sign_null.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c105b_targeted_sign_null_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c105b_targeted_sign_null_result.md / .json")
