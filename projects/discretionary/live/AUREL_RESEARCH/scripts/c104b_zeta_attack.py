# -*- coding: utf-8 -*-
"""
c104b - attack the NEW claim of c104 IN CODE (charter s.C), i.e. break my own result.

THE NEW CLAIM (c104 sec.1/4): zeta = b_phi/b_A survives year x hour FE in 6/6 cells, and the
level separates by ASSET CLASS and is stable for 15-17 years:
      XAU  zeta ~ 0.42-0.45  (SUB-diffusive vs the activity-time RW benchmark 0.5)
      US500/US100 zeta ~ 0.54-0.63 (SUPER-diffusive)

THE STRONGEST COUNTER-ARGUMENTS, registered BEFORE this ran, with my predictions:

 A0 DEFINITIONAL PARITY (the one I believe most). XAU is measured with TR steps and an OHLC
    range; the indices with |dclose| steps and a close-only range. The asset-class gap may be
    pure definition. PREDICTION: the gap NARROWS but survives, i.e. XAU close-only zeta stays
    below the index close-only zeta by >= half of the raw gap (~0.07+). Confidence: medium.
 A1 TICK QUANTISATION. phi is a feed property; in low-phi windows active bars may be pinned at
    1 tick, so A is a constant and the range is mechanically (ticks moved)*tick.
    PREDICTION: XAU median A / tick >= 4 in >= 90% of rows => quantisation cannot drive it.
    Confidence: medium-high.
 A2 ACTIVITY THRESHOLD. redefine active as step > k*tick, k in {1,2,4}.
    PREDICTION: zeta moves < 0.05 per step of k for XAU. Confidence: low-medium.
 A3 SESSION MISMATCH. gold trades ~23h, index feeds are cash-session dominated; the asset gap
    could be "different clock". Measure all 3 markets on IDENTICAL hours (4h window inside the
    US cash session). PREDICTION: separation survives (XAU < index). Confidence: medium.
 A4 NULL CALIBRATION (the decisive one). Replace the price path with a synthetic one on the
    SAME activity mask:
      N1 i.i.d. Gaussian, constant sigma  -> zeta must be ~0.50 (estimator unbiased)
      N2 real |step| magnitudes GLOBALLY PERMUTED, random signs -> ~0.50 (fat tails harmless)
      N3 real |step| magnitudes IN PLACE (vol clustering kept), random signs -> ???
    PREDICTION: N1, N2 in [0.47, 0.53]; N3 in [0.45, 0.55] too, i.e. volatility clustering ALONE
    does NOT produce zeta 0.42. If N3 lands at ~0.42 for gold, the sub-diffusion claim is dead
    and zeta is just a vol-clustering readout. Confidence: medium (this is the real risk).
 A5 INTERPRETATION. simulate AR(1) increments (rho sweep) on the gold mask to map zeta -> rho.
    PREDICTION: zeta 0.42 corresponds to rho ~ -0.05..-0.15. Confidence: low (exploratory).

Read-only. Existing npz caches only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(104204)
STEP = 17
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

def win_minmax(level, pos, Lw, Ww):
    hi = np.full(len(pos), np.nan); lo = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - Ww)[:, None] + np.arange(Lw)[None, :]
        blk = level[ix]; hi[s:e] = blk.max(1); lo[s:e] = blk.min(1)
    return hi - lo

RAW = {}
def raw(sym):
    if sym in RAW: return RAW[sym]
    if sym == "XAU":
        z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
        d = dict(ts=z["ts"].astype(np.int64), close=z["close"].astype(float),
                 high=z["high"].astype(float), low=z["low"].astype(float))
    else:
        z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
        d = dict(ts=z["ts"].astype(np.int64), close=z["close"].astype(float))
        d["high"] = d["low"] = d["close"]
    RAW[sym] = d; return d

def cell(sym, Lw=274, gap=15, mode="close", kthr=1, hours=None, yr_from=None, synth=None):
    """mode: 'close' (|dclose| steps, close-only range) or 'tr' (TR steps, OHLC range).
       synth: None | ('N1',) | ('N2',) | ('N3',) | ('AR', rho) -> replaces the path."""
    d = raw(sym); Ww = Lw + gap - 1
    c = d["close"]; ts = d["ts"]
    dc = np.r_[0.0, np.diff(c)]
    tickg = np.abs(dc[dc != 0])
    tick = float(np.quantile(tickg, 0.001)) if len(tickg) else 1.0
    if mode == "tr":
        pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
        step = np.maximum(d["high"] - d["low"], np.maximum(np.abs(d["high"] - pc), np.abs(d["low"] - pc)))
        lv_hi, lv_lo = d["high"], d["low"]
    else:
        step = np.abs(dc); lv_hi = lv_lo = c
    mask = step > (kthr * tick - 1e-12) if kthr > 1 else step > 0
    if synth is not None:
        kind = synth[0]
        mag = np.abs(step) * mask
        if kind == "N1":
            s = np.full(len(c), float(np.mean(mag[mask])) if mask.any() else 1.0) * mask
            sgn = rng.choice([-1.0, 1.0], len(c)); sstep = s * sgn
        elif kind == "N2":
            mm = mag[mask].copy(); rng.shuffle(mm)
            s = np.zeros(len(c)); s[mask] = mm
            sstep = s * rng.choice([-1.0, 1.0], len(c))
        elif kind == "N3":
            sstep = mag * rng.choice([-1.0, 1.0], len(c))
        elif kind == "AR":
            rho = synth[1]; z0 = rng.standard_normal(len(c))
            e = np.empty(len(c)); e[0] = z0[0]
            for i in range(1, len(c)):     # AR(1) in CLOCK time; inactive bars carry no step
                e[i] = rho * e[i - 1] + z0[i]
            sstep = e * float(np.mean(mag[mask])) * mask
        lvl = np.cumsum(sstep)
        step = np.abs(sstep); lv_hi = lv_lo = lvl
        mask = np.abs(sstep) > 0
    act = mask.astype(float)
    S = roll_sum(step, Lw); N = roll_sum(act, Lw)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), Lw)   # 0=Sun .. 6=Sat
    pos = np.arange(Ww + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    RNG = win_minmax(lv_hi, pos, Lw, Ww) if lv_hi is lv_lo else None
    if RNG is None:
        h = np.full(len(pos), np.nan); l = np.full(len(pos), np.nan)
        for s_ in range(0, len(pos), 20000):
            e_ = min(s_ + 20000, len(pos)); ix = (pos[s_:e_] - Ww)[:, None] + np.arange(Lw)[None, :]
            h[s_:e_] = lv_hi[ix].max(1); l[s_:e_] = lv_lo[ix].min(1)
        RNG = h - l
    j = pos - gap
    V = S[j] / Lw; PHI = N[j] / Lw; price = c[pos]; wkf = WK[j] / Lw
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (price > 0) & (wkf <= 0.0)
    if hours is not None:
        ok &= np.isin(hr, hours)
    if yr_from is not None:
        ok &= yr >= yr_from
    Y = np.log(RNG[ok] / price[ok]); LV = np.log(V[ok]); LPH = np.log(PHI[ok]); LP = np.log(price[ok])
    g = yr[ok] * 100 + hr[ok]
    b, Vc, G = ols_cluster(demean(Y, g), np.column_stack([demean(LV, g), demean(LPH, g), demean(LP, g)]), day[ok])
    z, zse = zeta_delta(b, Vc)
    aot = float(np.median(step[mask])) / tick if mask.any() else float("nan")
    return dict(n=int(ok.sum()), G=G, bA=float(b[1]), c_phi=float(b[2]), zeta=z, se=zse,
                tick=tick, a_over_tick=aot, sd_lph=float(LPH.std()),
                share_1tick=float(np.mean(step[mask] <= 1.5 * tick)) if mask.any() else float("nan"))

P("# c104b - breaking my own c104 result in code (A0-A5, all pre-registered in the file header)")
P("")
P("All rows here use spec S2-equivalent: windows with ZERO weekend bars + year x hour FE + day-cluster SE.")
P("")

# ---------------------------------------------------------------- A0 definitional parity
P("## A0. 定義のパリティ（最有力の反証）: XAU を指数と同じ close-only 定義にする")
P("")
P("| market | definition | window | n | **b_A** | **zeta** | se | sd(log phi) |")
P("|---|---|---|---|---|---|---|---|")
a0 = {}
for sym, yf in (("XAU", 2010), ("XAU", 2018), ("US500", 2018), ("US100", 2018)):
    for mode in (("tr", "close") if sym == "XAU" else ("close",)):
        r = cell(sym, mode=mode, yr_from=yf)
        a0[f"{sym}|{mode}|{yf}+"] = r
        P(f"| {sym} | {'TR + OHLC range' if mode=='tr' else '|dclose| + close range'} | {yf}+ | {r['n']:,} | "
          f"**{r['bA']:+.4f}** | **{r['zeta']:+.4f}** | {r['se']:.4f} | {r['sd_lph']:.4f} |")
P("")
gap_raw = a0["XAU|tr|2018+"]["zeta"] - a0["US500|close|2018+"]["zeta"]
gap_par = a0["XAU|close|2018+"]["zeta"] - a0["US500|close|2018+"]["zeta"]
P(f"raw asset gap (XAU TR vs US500 close) = {gap_raw:+.4f} ; parity gap (both close-only) = {gap_par:+.4f} "
  f"=> {100*gap_par/gap_raw:.0f}% of the gap survives definitional parity")
P("")

# ---------------------------------------------------------------- A1/A2 tick + threshold
P("## A1/A2. tick 量子化と活動の閾値")
P("")
P("| market | tick (0.1%ile of nonzero |dclose|) | median active step / tick | share of active bars <= 1.5 tick | k=1 zeta | k=2 zeta | k=4 zeta |")
P("|---|---|---|---|---|---|---|")
a2 = {}
for sym in ("XAU", "US500", "US100"):
    row = {}
    for k in (1, 2, 4):
        row[k] = cell(sym, mode="close", kthr=k, yr_from=2018)
    a2[sym] = row
    b = row[1]
    P(f"| {sym} | {b['tick']:.5f} | {b['a_over_tick']:.2f} | {b['share_1tick']:.3f} | "
      f"**{row[1]['zeta']:+.4f}** | {row[2]['zeta']:+.4f} | {row[4]['zeta']:+.4f} |")
P("")

# ---------------------------------------------------------------- A3 matched session
P("## A3. 同一セッション（3 市場を同じ時計で）: L=48 (4h) 窓・アンカー hour in {19,20} UTC・2018+")
P("")
P("| market | definition | n | **b_A** | **zeta** | se | sd(log phi) |")
P("|---|---|---|---|---|---|---|")
a3 = {}
for sym, mode in (("XAU", "close"), ("XAU", "tr"), ("US500", "close"), ("US100", "close")):
    r = cell(sym, Lw=48, gap=1, mode=mode, hours=(19, 20), yr_from=2018)
    a3[f"{sym}|{mode}"] = r
    P(f"| {sym} | {mode} | {r['n']:,} | **{r['bA']:+.4f}** | **{r['zeta']:+.4f}** | {r['se']:.4f} | {r['sd_lph']:.4f} |")
P("")

# ---------------------------------------------------------------- A4 null calibration
P("## A4. 帰無の校正（決定的）: 同じ活動マスク上の合成パス（close-only・2018+・L=274）")
P("")
P("N1 = i.i.d. Gaussian 定数 sigma / N2 = 実 |step| を全体置換＋ランダム符号 / N3 = 実 |step| を**その場に残し**符号のみランダム（ボラのクラスタリングを保持）")
P("")
P("| market | path | n | **b_A** | **zeta** | se | 0.5 からの距離 |")
P("|---|---|---|---|---|---|---|")
a4 = {}
for sym in ("XAU", "US500"):
    r0 = cell(sym, mode="close", yr_from=2018)
    a4[f"{sym}|REAL"] = r0
    P(f"| {sym} | REAL | {r0['n']:,} | **{r0['bA']:+.4f}** | **{r0['zeta']:+.4f}** | {r0['se']:.4f} | {r0['zeta']-0.5:+.4f} |")
    for kind in ("N1", "N2", "N3"):
        r = cell(sym, mode="close", yr_from=2018, synth=(kind,))
        a4[f"{sym}|{kind}"] = r
        P(f"| {sym} | {kind} | {r['n']:,} | **{r['bA']:+.4f}** | **{r['zeta']:+.4f}** | {r['se']:.4f} | {r['zeta']-0.5:+.4f} |")
P("")

# ---------------------------------------------------------------- A5 rho mapping
P("## A5. 解釈（探索）: AR(1) 増分の rho 掃引 -> zeta の対応表（XAU の活動マスク・close-only・2018+）")
P("")
P("| rho | zeta | se | b_A |")
P("|---|---|---|---|")
a5 = {}
for rho in (-0.15, -0.08, 0.0, +0.08, +0.15):
    r = cell("XAU", mode="close", yr_from=2018, synth=("AR", rho))
    a5[f"{rho:+.2f}"] = r
    P(f"| {rho:+.2f} | **{r['zeta']:+.4f}** | {r['se']:.4f} | {r['bA']:+.4f} |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1)), a0=a0,
               a2={k: {kk: vv for kk, vv in v.items()} for k, v in a2.items()},
               a3=a3, a4=a4, a5=a5,
               gap_raw=gap_raw, gap_parity=gap_par),
          open(os.path.join(D, "c104b_zeta_attack.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c104b_zeta_attack_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c104b_zeta_attack_result.md / .json")
