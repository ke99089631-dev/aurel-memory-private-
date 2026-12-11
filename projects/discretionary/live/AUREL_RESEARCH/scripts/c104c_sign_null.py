# -*- coding: utf-8 -*-
"""
c104c - the salvage: c104b/A4 showed 0.5 is the WRONG benchmark (an i.i.d. activity-time walk
with real magnitude heterogeneity gives zeta ~0.37-0.41, not 0.50). But A4 also handed us an
EXACT permutation null:

   N3 = keep |step| in place, randomise only the SIGN of each increment.
   => V (mean |step|) and phi (share of nonzero bars) per window are BIT-IDENTICAL to the real
      data, so the design matrix [logV, logphi, logP] and the FE cells are unchanged.
      Only Y (the window range) changes. The null is "increment SIGN structure is irrelevant".

Pre-registered BEFORE this ran:
  Q1: XAU REAL zeta < mean(N3) in BOTH windows (2010-17 and 2018-26), permutation p <= 1/13
      in both. Confidence: medium-high (one draw gave -0.067 in 2018+).
  Q2: US500/US100 REAL zeta inside the N3 null (|z| < 2) in both windows => the index "super
      diffusion" is NOT sign structure. Confidence: medium.
  Q3: the N3 null MEAN is itself NOT 0.5 in any of the 6 cells (so "landing on 0.5" was never
      the right test). Confidence: high.
  KILL: if XAU REAL is inside the null in either window, the c104 sub-diffusion claim dies.

Read-only. Existing npz caches only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(104304)
STEP, LW, GAP, NDRAW = 17, 274, 15, 12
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
    """close-only definitional parity for all markets. Returns fixed design + the step array."""
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz")); c = z["close"].astype(float)
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz")); c = z["close"].astype(float)
    ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)   # 0=Sun .. 6=Sat (epoch day0=Thu)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GAP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI, price=price, base=base)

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
    z, zse = zeta_delta(b, V)
    return dict(n=int(ok.sum()), G=G, bA=float(b[1]), zeta=z, se=zse)

CELLS = [("XAU", "IS 2010-2017", 2010, 2017), ("XAU", "OOS 2018-26H1", 2018, 2026),
         ("US500", "IS 2018-2021", 2018, 2021), ("US500", "OOS 2022-26H1", 2022, 2026),
         ("US100", "IS 2018-2021", 2018, 2021), ("US100", "OOS 2022-26H1", 2022, 2026)]

P("# c104c - the exact sign-permutation null (V and phi held BIT-IDENTICAL)")
P("")
P("Definitional parity: ALL markets close-only (|dclose| steps, close-only range). Weekend-free")
P(f"windows, year x hour FE, day-cluster SE. L={LW}, GAP={GAP}, STEP={STEP}, N3 draws = {NDRAW}.")
P("")
P("Null N3: randomise the SIGN of every 5-min increment, keep |increment| in place.")
P("  => identical V, phi, price, FE cells; only the window RANGE changes.")
P("  => tests exactly one thing: does the DIRECTIONAL structure of increments matter?")
P("")
P("| market | window | n | clusters | **REAL zeta** | cluster se | **null mean(N3)** | null sd | **REAL - null** | z | perm p (one-sided) | null mean = 0.5? |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
res = {}
for sym, wname, a, b_ in CELLS:
    d = prep(sym)
    m = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    real = fit(d, m, rng_of(d["c"], d["pos"]))
    zs = []
    for _ in range(NDRAW):
        sgn = rng.choice(np.array([-1.0, 1.0]), len(d["mag"]))
        lvl = np.cumsum(d["mag"] * sgn)
        zs.append(fit(d, m, rng_of(lvl, d["pos"]))["zeta"])
    zs = np.array(zs)
    mu, sd = float(zs.mean()), float(zs.std(ddof=1))
    diff = real["zeta"] - mu
    zsc = diff / sd if sd > 0 else float("nan")
    p1 = float((np.sum(zs <= real["zeta"]) + 1) / (NDRAW + 1))
    far = "NO (%.3f)" % mu if abs(mu - 0.5) > 2 * sd else "cannot reject"
    res[f"{sym}|{wname}"] = dict(n=real["n"], G=real["G"], real=real["zeta"], se=real["se"],
                                 bA=real["bA"], null_mu=mu, null_sd=sd, diff=diff, z=zsc,
                                 p=p1, draws=[float(v) for v in zs])
    P(f"| {sym} | {wname} | {real['n']:,} | {real['G']:,} | **{real['zeta']:+.4f}** | {real['se']:.4f} | "
      f"**{mu:+.4f}** | {sd:.4f} | **{diff:+.4f}** | {zsc:+.2f} | {p1:.3f} | {far} |")
    del d
P("")
P(f"[cells done {time.time()-T0:.1f}s]")
P("")
P("## 読み")
P("")
P("REAL < null  => 増分の符号構造が器を**縮める**（劣拡散・平均回帰的）。")
P("REAL > null  => 符号構造が器を**広げる**（超拡散・トレンド的）。")
P("REAL = null  => 符号は無関係＝ zeta の水準は振幅分布とクラスタリングだけで決まる（＝ `zeta=0.5` 着地に")
P("                subordination の含意は無い）。")
P("")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, runtime_s=round(time.time() - T0, 1)),
               cells=res), open(os.path.join(D, "c104c_sign_null.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c104c_sign_null_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c104c_sign_null_result.md / .json")
