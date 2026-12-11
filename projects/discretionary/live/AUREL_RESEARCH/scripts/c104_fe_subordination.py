# -*- coding: utf-8 -*-
"""
c104 - H103-A: re-estimate the matched-horizon activity-time decomposition under
year x hour FIXED EFFECTS, plus H102-G (yearly diffusion index as a regime meter).

Pre-registered in data/c104_prereg.md BEFORE this ran (P1-P7, kill conditions 1-4).

Reparametrisation (algebraically identical to c102c, but the NULL is explicit):
    Y = c0 + c_V*logV + c_phi*logphi + c_P*logP
    b_A = c_V ;  b_phi = c_V + c_phi ;  zeta = b_phi/b_A = 1 + c_phi/c_V
    c_phi = 0  <=> zeta = 1   = clock volatility is sufficient      (THE NULL)
    zeta = 0.5               = random walk in activity time (Clark/Mandelbrot)
    zeta = 0                 = amplitude only

Read-only. Existing npz caches only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(104104)
STEP, W, GAP, B = 17, 288, 15, 2000
L = W - GAP + 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def demean(x, g):
    """within-group demeaning; g = integer group labels."""
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); c = np.bincount(inv, minlength=len(u))
    return x - (s / c)[inv], len(u)

def ols_cluster(Y, X, cl):
    """OLS with intercept + day-cluster sandwich SE (HC1-ish G/(G-1)). Returns b, V."""
    A = np.column_stack([np.ones(len(Y)), X])
    XtX_i = np.linalg.pinv(A.T @ A)
    b = XtX_i @ (A.T @ Y)
    u = Y - A @ b
    o = np.argsort(cl, kind="stable"); c = cl[o]
    chg = np.flatnonzero(np.r_[True, c[1:] != c[:-1]]); G = len(chg)
    Au = A[o] * u[o][:, None]
    cs = np.cumsum(np.r_[np.zeros((1, Au.shape[1])), Au], axis=0)
    ends = np.r_[chg[1:], len(c)]
    S = cs[ends] - cs[chg]                      # G x k sums per cluster
    meat = S.T @ S
    V = XtX_i @ meat @ XtX_i * (G / max(G - 1, 1))
    return b, V, G

def zeta_delta(b, V, iV, iPhi):
    """zeta = 1 + c_phi/c_V  with delta-method SE from the covariance matrix."""
    cv, cp = b[iV], b[iPhi]
    z = 1.0 + cp / cv
    g = np.zeros(len(b)); g[iV] = -cp / cv ** 2; g[iPhi] = 1.0 / cv
    var = float(g @ V @ g)
    return float(z), float(np.sqrt(max(var, 0.0)))

def build(sym, Lw=L, gap=GAP):
    Ww = Lw + gap - 1
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
        ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float)
        c = z["close"].astype(float)
        pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
        step = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
        ts = z["ts"].astype(np.int64); c = z["close"].astype(float)
        hi = lo = c
        step = np.abs(np.r_[0.0, np.diff(c)])
    act = (step > 0).astype(float)
    dow_bar = ((ts // 86400 + 4) % 7).astype(np.int64)        # 0=Sun,1=Mon .. 5=Fri,6=Sat
    wknd = ((dow_bar == 0) | (dow_bar == 6)).astype(float)   # 0=Sun .. 6=Sat (epoch day0=Thu)
    S = roll_sum(step, Lw); N = roll_sum(act, Lw); WK = roll_sum(wknd, Lw)
    pos = np.arange(Ww + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    mo = t.astype("datetime64[s]").astype("datetime64[M]").astype(int)
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    RNG = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - Ww)[:, None] + np.arange(Lw)[None, :]
        RNG[s:e] = hi[ix].max(1) - lo[ix].min(1)
    j = pos - gap
    V = S[j] / Lw; PHI = N[j] / Lw; price = c[pos]; wkf = WK[j] / Lw
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (price > 0)
    d = dict(yr=yr[ok], mo=mo[ok], hr=hr[ok], day=day[ok], V=V[ok], PHI=PHI[ok],
             price=price[ok], RNG=RNG[ok], wkf=wkf[ok])
    d["Y"] = np.log(d["RNG"] / d["price"]); d["LV"] = np.log(d["V"]); d["LPH"] = np.log(d["PHI"])
    d["LA"] = d["LV"] - d["LPH"]; d["LP"] = np.log(d["price"])
    d["flat_bar"] = act; d["dow_bar"] = dow_bar
    return d

WIN = {"IS 2018-2021": (2018, 2021), "OOS 2022-26H1": (2022, 2026)}
WIN_X = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026)}
SYMS = ("US500", "US100", "XAU")

P("# c104 - H103-A: activity-time subordination under year x hour FIXED EFFECTS")
P("")
P("Spec = c102c skeleton (STEP 17, W 288, GAP 15, L 274, Y and (A,phi) on the SAME 274 bars),")
P("reparametrised as Y ~ logV + logphi + logP so that the NULL is explicit:")
P("  c_phi = 0 <=> zeta = 1 (clock vol sufficient) | zeta = 0.5 (RW in activity time) | zeta = 0 (amplitude only)")
P("S0 pooled (= c102c reproduction) | S1 year x hour FE | S2 S1 + windows with ZERO weekend bars | S3 year-month x hour FE")
P("SE = day-cluster sandwich, HC1 G/(G-1); zeta CI = delta method. (B=2000 day-block boot cross-check on 2 cells.)")
P("")

DAT = {sym: build(sym) for sym in SYMS}
P(f"[load+build 3 markets: {time.time()-T0:.1f}s]")
P("")

# ---------------------------------------------------------------- 0. diagnostics FIRST
P("## 0. 走る前の診断（係数を読む前に印字・方法論 (11)(16)）")
P("")
P("| market | window | n | day clusters | median phi | sd(log phi) | **within (yr x hr) var share of log phi** | share rows w/ weekend bars | median phi (weekend rows) | median phi (clean rows) |")
P("|---|---|---|---|---|---|---|---|---|---|")
diag = {}
for sym in SYMS:
    d = DAT[sym]
    for w, (a, b_) in ((WIN_X if sym == "XAU" else WIN).items()):
        m = (d["yr"] >= a) & (d["yr"] <= b_)
        g = d["yr"][m] * 100 + d["hr"][m]
        xw, ncell = demean(d["LPH"][m], g)
        vs = float(xw.var() / d["LPH"][m].var())
        hasw = d["wkf"][m] > 0
        key = f"{sym}|{w}"
        diag[key] = dict(n=int(m.sum()), days=int(np.unique(d["day"][m]).size), ncell=ncell,
                         var_share=vs, wknd_share=float(hasw.mean()),
                         med_phi=float(np.median(d["PHI"][m])),
                         med_phi_w=float(np.median(d["PHI"][m][hasw])) if hasw.any() else float("nan"),
                         med_phi_c=float(np.median(d["PHI"][m][~hasw])))
        r = diag[key]
        P(f"| {sym} | {w} | {r['n']:,} | {r['days']:,} | {r['med_phi']:.3f} | {d['LPH'][m].std():.4f} | "
          f"**{vs:.3f}** | {r['wknd_share']:.3f} | {r['med_phi_w']:.3f} | {r['med_phi_c']:.3f} |")
P("")
P("| market | flat-bar share by weekday (Sun,Mon,Tue,Wed,Thu,Fri,Sat) |")
P("|---|---|")
for sym in SYMS:
    d = DAT[sym]
    fs = [1.0 - d["flat_bar"][d["dow_bar"] == k].mean() for k in range(7)]
    P(f"| {sym} | " + " / ".join(f"{v:.3f}" for v in fs) + " |")
P("")

# ---------------------------------------------------------------- 1. the four specs
def run_spec(d, m, spec):
    """returns dict with bA, bphi, zeta, SEs, n, G."""
    if spec == "S2":
        m = m & (d["wkf"] <= 0.0)
    Y = d["Y"][m]; lv = d["LV"][m]; lp = d["LPH"][m]; lpr = d["LP"][m]; cl = d["day"][m]
    if spec == "S0":
        X = np.column_stack([lv, lp, lpr]); ncell = 0
    else:
        g = (d["yr"][m] * 100 + d["hr"][m]) if spec in ("S1", "S2") else (d["mo"][m] * 100 + d["hr"][m])
        Y, ncell = demean(Y, g); lv, _ = demean(lv, g); lp, _ = demean(lp, g); lpr, _ = demean(lpr, g)
        X = np.column_stack([lv, lp, lpr])
    b, V, G = ols_cluster(Y, X, cl)
    z, zse = zeta_delta(b, V, 1, 2)
    se = np.sqrt(np.diag(V))
    return dict(n=int(len(Y)), G=G, ncell=ncell, bA=float(b[1]), bA_se=float(se[1]),
                c_phi=float(b[2]), c_phi_se=float(se[2]),
                bphi=float(b[1] + b[2]), zeta=z, zeta_se=zse,
                zeta_lo=z - 1.96 * zse, zeta_hi=z + 1.96 * zse)

P("## 1. 4 spec × 6 セル（主結果）")
P("")
P("| market | window | spec | n | clusters | cells | **b_A** | c_phi | **b_phi** | **zeta = b_phi/b_A** | 95% CI (delta) | nearest |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|")
res = {}
for sym in SYMS:
    d = DAT[sym]
    for w, (a, b_) in ((WIN_X if sym == "XAU" else WIN).items()):
        m = (d["yr"] >= a) & (d["yr"] <= b_)
        for spec in ("S0", "S1", "S2", "S3"):
            r = run_spec(d, m, spec)
            near = min((("1 clock", abs(r["zeta"] - 1)), ("0.5 RW", abs(r["zeta"] - .5)),
                        ("0 Aonly", abs(r["zeta"]))), key=lambda z: z[1])[0]
            r["nearest"] = near
            res[f"{sym}|{w}|{spec}"] = r
            P(f"| {sym} | {w} | {spec} | {r['n']:,} | {r['G']:,} | {r['ncell']} | **{r['bA']:+.4f}** | "
              f"{r['c_phi']:+.4f} | **{r['bphi']:+.4f}** | **{r['zeta']:+.4f}** | "
              f"[{r['zeta_lo']:+.4f}, {r['zeta_hi']:+.4f}] | {near} |")
P("")
P(f"[specs done: {time.time()-T0:.1f}s]")
P("")

# ---------------------------------------------------------------- 2. placebos + injection
P("## 2. プラセボ 2 本（方法論 308）＋ 注入の陽性対照 ＋ MDE")
P("")
P("帰無は zeta = 1.00（c_phi = 0）。(a) 全体置換: logphi を全行でシャッフル。(b) FE 後の群内置換。")
P("注入: Y' = Y - 0.10*logphi => c_phi は厳密に -0.100 動くべき（推定器の健全性）。")
P("")
P("| market | window | c_phi (S1) | placebo (a) global | placebo (b) within-FE | injected shift in c_phi | MDE = 1.96*se(c_phi) |")
P("|---|---|---|---|---|---|---|")
plc = {}
for sym in SYMS:
    d = DAT[sym]
    for w, (a, b_) in ((WIN_X if sym == "XAU" else WIN).items()):
        m = (d["yr"] >= a) & (d["yr"] <= b_)
        g = d["yr"][m] * 100 + d["hr"][m]
        Yd, _ = demean(d["Y"][m], g); lvd, _ = demean(d["LV"][m], g)
        lpd, _ = demean(d["LPH"][m], g); lprd, _ = demean(d["LP"][m], g)
        cl = d["day"][m]
        base = res[f"{sym}|{w}|S1"]
        # (a) global permutation of raw logphi, then FE
        pa = rng.permutation(d["LPH"][m]); pad, _ = demean(pa, g)
        ba, _, _ = ols_cluster(Yd, np.column_stack([lvd, pad, lprd]), cl)
        # (b) within-FE-group permutation of the demeaned logphi
        order = np.argsort(g, kind="stable"); gs = g[order]
        chg = np.flatnonzero(np.r_[True, gs[1:] != gs[:-1]]); ends = np.r_[chg[1:], len(gs)]
        pb = np.empty_like(lpd)
        for s_, e_ in zip(chg, ends):
            blk = order[s_:e_]; pb[blk] = lpd[blk][rng.permutation(e_ - s_)]
        bb, _, _ = ols_cluster(Yd, np.column_stack([lvd, pb, lprd]), cl)
        # injection
        bi, _, _ = ols_cluster(Yd - 0.10 * lpd, np.column_stack([lvd, lpd, lprd]), cl)
        plc[f"{sym}|{w}"] = dict(c_phi=base["c_phi"], pa=float(ba[2]), pb=float(bb[2]),
                                 inj=float(bi[2] - base["c_phi"]), mde=1.96 * base["c_phi_se"])
        r = plc[f"{sym}|{w}"]
        P(f"| {sym} | {w} | {r['c_phi']:+.4f} | {r['pa']:+.4f} | {r['pb']:+.4f} | {r['inj']:+.4f} | {r['mde']:.4f} |")
P("")

# ---------------------------------------------------------------- 3. bootstrap cross-check
class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        dd = days[o]; chg = np.flatnonzero(np.r_[True, dd[1:] != dd[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(dd)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

P("## 3. day-block bootstrap B=2000 突合（方法論 311・見出し 2 セル）")
P("")
P("| market | window | clusters | zeta (S1) | delta 95% CI | boot 95% CI | boot sd |")
P("|---|---|---|---|---|---|---|")
boot = {}
for sym, w in (("XAU", "OOS 2018-26H1"), ("US500", "OOS 2022-26H1")):
    d = DAT[sym]; a, b_ = (WIN_X if sym == "XAU" else WIN)[w]
    m = (d["yr"] >= a) & (d["yr"] <= b_)
    g = d["yr"][m] * 100 + d["hr"][m]
    Yd, _ = demean(d["Y"][m], g); lvd, _ = demean(d["LV"][m], g)
    lpd, _ = demean(d["LPH"][m], g); lprd, _ = demean(d["LP"][m], g)
    Xa = np.column_stack([np.ones(len(Yd)), lvd, lpd, lprd])
    db = DayBoot(d["day"][m]); v = []
    for _ in range(B):
        ix = db.draw()
        bb, *_ = np.linalg.lstsq(Xa[ix], Yd[ix], rcond=None)
        v.append(1.0 + bb[2] / bb[1])
    v = np.array(v)
    base = res[f"{sym}|{w}|S1"]
    boot[f"{sym}|{w}"] = dict(lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)),
                              sd=float(v.std(ddof=1)), G=base["G"])
    r = boot[f"{sym}|{w}"]
    P(f"| {sym} | {w} | {base['G']:,} | {base['zeta']:+.4f} | [{base['zeta_lo']:+.4f}, {base['zeta_hi']:+.4f}] | "
      f"[{r['lo']:+.4f}, {r['hi']:+.4f}] | {r['sd']:.4f} |")
P("")
P(f"[boot done: {time.time()-T0:.1f}s]")
P("")

# ---------------------------------------------------------------- 4. yearly series (H102-G)
P("## 4. 年別 zeta（H102-G: レジームメーター候補の生死）— spec = 年内の 時刻 FE（= S1 を年で切る）")
P("")
P("| market | year | n | **zeta** | se | b_A |")
P("|---|---|---|---|---|---|")
yearly = {}
for sym in SYMS:
    d = DAT[sym]
    for y in range(int(d["yr"].min()), int(d["yr"].max()) + 1):
        m = d["yr"] == y
        if m.sum() < 500: continue
        g = d["hr"][m]
        Yd, _ = demean(d["Y"][m], g); lvd, _ = demean(d["LV"][m], g)
        lpd, _ = demean(d["LPH"][m], g); lprd, _ = demean(d["LP"][m], g)
        b, V, G = ols_cluster(Yd, np.column_stack([lvd, lpd, lprd]), d["day"][m])
        z, zse = zeta_delta(b, V, 1, 2)
        yearly[f"{sym}|{y}"] = dict(n=int(m.sum()), zeta=z, se=zse, bA=float(b[1]))
        P(f"| {sym} | {y} | {m.sum():,} | **{z:+.4f}** | {zse:.4f} | {b[1]:+.4f} |")
P("")
P("| market | years | mean zeta | **sd zeta** | min | max | AR(1) coef | AR(1) 95% CI | OOS: AR1 fit on 1st half -> 2nd half RMSE vs mean-RMSE |")
P("|---|---|---|---|---|---|---|---|---|")
ysum = {}
for sym in SYMS:
    ks = sorted([k for k in yearly if k.startswith(sym + "|")], key=lambda k: int(k.split("|")[1]))
    z = np.array([yearly[k]["zeta"] for k in ks])
    if len(z) < 5:
        P(f"| {sym} | {len(z)} | - | - | - | - | - | - | insufficient |"); continue
    x, y_ = z[:-1], z[1:]
    xc, yc = x - x.mean(), y_ - y_.mean()
    ar = float((xc @ yc) / (xc @ xc))
    resid = yc - ar * xc; s2 = float(resid @ resid) / max(len(xc) - 2, 1)
    arse = float(np.sqrt(s2 / (xc @ xc)))
    h = len(z) // 2
    xh, yh = z[:h - 1], z[1:h]
    if len(xh) >= 3:
        xhc, yhc = xh - xh.mean(), yh - yh.mean()
        a1 = float((xhc @ yhc) / (xhc @ xhc)); mu = float(yh.mean()); mx = float(xh.mean())
        xo, yo = z[h - 1:-1], z[h:]
        pred = mu + a1 * (xo - mx)
        rmse_ar = float(np.sqrt(np.mean((yo - pred) ** 2))); rmse_mu = float(np.sqrt(np.mean((yo - mu) ** 2)))
        oos = f"{rmse_ar:.4f} vs {rmse_mu:.4f}"
    else:
        rmse_ar = rmse_mu = float("nan"); oos = "n/a"
    ysum[sym] = dict(nyr=len(z), mean=float(z.mean()), sd=float(z.std(ddof=1)),
                     mn=float(z.min()), mx=float(z.max()), ar1=ar, ar1_se=arse,
                     rmse_ar=rmse_ar, rmse_mu=rmse_mu)
    P(f"| {sym} | {len(z)} | {z.mean():+.4f} | **{z.std(ddof=1):.4f}** | {z.min():+.4f} | {z.max():+.4f} | "
      f"{ar:+.3f} | [{ar-1.96*arse:+.3f}, {ar+1.96*arse:+.3f}] | {oos} |")
P("")

# ---------------------------------------------------------------- 5. scale sweep (exploration)
P("## 5. 尺度掃引（探索レッグ・P7）: zeta は尺度の関数か（XAU、spec = S2 相当: 土日足ゼロ行 ＋ 年×時刻 FE）")
P("")
P("| market | L (bars) | horizon | n | **zeta** | se | b_A |")
P("|---|---|---|---|---|---|---|")
sweep = {}
for sym in ("XAU", "US500"):
    for Lw in (36, 72, 274, 864):
        d2 = build(sym, Lw=Lw)
        m = (d2["yr"] >= (2010 if sym == "XAU" else 2018)) & (d2["wkf"] <= 0.0)
        if m.sum() < 500: continue
        g = d2["yr"][m] * 100 + d2["hr"][m]
        Yd, _ = demean(d2["Y"][m], g); lvd, _ = demean(d2["LV"][m], g)
        lpd, _ = demean(d2["LPH"][m], g); lprd, _ = demean(d2["LP"][m], g)
        b, V, G = ols_cluster(Yd, np.column_stack([lvd, lpd, lprd]), d2["day"][m])
        z, zse = zeta_delta(b, V, 1, 2)
        sweep[f"{sym}|{Lw}"] = dict(n=int(m.sum()), zeta=z, se=zse, bA=float(b[1]),
                                    sd_lph=float(d2["LPH"][m].std()))
        P(f"| {sym} | {Lw} | {Lw*5/60:.1f}h | {m.sum():,} | **{z:+.4f}** | {zse:.4f} | {b[1]:+.4f} |")
        del d2
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(step=STEP, W=W, GAP=GAP, L=L, B=B, runtime_s=round(time.time() - T0, 1)),
               diag=diag, cells=res, placebo=plc, boot=boot, yearly=yearly, ysum=ysum, sweep=sweep),
          open(os.path.join(D, "c104_fe_subordination.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c104_fe_subordination_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c104_fe_subordination_result.md / .json")
