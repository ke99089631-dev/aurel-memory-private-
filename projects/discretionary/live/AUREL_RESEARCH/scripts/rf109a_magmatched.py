# -*- coding: utf-8 -*-
"""
rf109a - REFUTATION of cycle109's two surviving OOS claims.

Pre-registration: data/rf109_prereg.md (written after rf109_probe.py, which printed NO zeta,
and before this script ran; not edited since).

Attacked:
  (ii) c109 1-4: "close(Q5) - close_dose(0.20) = +50pp OOS, to be read as a LOWER bound on
       concentration into Q5's sign structure, because the control does not reproduce Q5's
       share of sum|step| (62.6%)".
  (i)  c109 1-2: "sum_k close(Q_k) = 1.07 +- 0.09 OOS => additivity holds".

Weapons (all code, pre-registered R1-R5):
  R1 magnitude-share-matched control (c109's own untested H109-B), window-specific target.
  R2 does `close` collapse onto ONE curve in randomised sum|step| share?  (top10/20/30)
  R3 different in/out split: 4 disjoint sub-windows instead of the 2010-17 / 2018-26 halves.
  R4 look-ahead in the GROUP DEFINITION: quintile cut refitted on IS only, applied OOS.
  R5 engine sanity.

prep / rng_of / fit / ols_cluster / zeta_delta copied VERBATIM from c109a_denominator_audit.py
(itself verbatim from c105b).  Only the arm definitions and the window list changed.
Seed 10900109 (INDEPENDENT of c109's 1090001).

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(10900109)
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

# ---- engine, verbatim from c109a / c105b -----------------------------------------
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
                price=price, base=base, yr_bar=yr_bar)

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
# ---------------------------------------------------------------------------------

d = prep()
n = len(d["dc"])
nz = d["mag"] > 0
idx_nz = np.flatnonzero(nz)
sgn_real = np.sign(d["dc"])
mag = d["mag"]

# global rank quintiles, identical to c109a
order = np.argsort(mag[nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1

# top-x% groups (top20 == Q5)
srt = np.sort(mag[nz])[::-1]
THR = {}
for pct in (0.10, 0.20, 0.30):
    THR[f"top{int(100*pct)}"] = float(srt[int(round(pct * nz.sum())) - 1])

# R4: quintile cut refitted on IS ONLY (no look-ahead in the group definition)
is_bar = nz & (d["yr_bar"] >= 2010) & (d["yr_bar"] <= 2017)
thr_is = float(np.quantile(mag[is_bar], 0.80))

DOSE = [0.20, 0.33, 0.46, 0.63, 0.71, 0.80]
GROUPS = {}
GROUPS["all"] = nz
for k in range(1, 6):
    GROUPS[f"Q{k}"] = qg == k
GROUPS["top10"] = nz & (mag >= THR["top10"])
GROUPS["top30"] = nz & (mag >= THR["top30"])
GROUPS["Q5_IScut"] = nz & (mag >= thr_is)
ARMS = ["all", "Q1", "Q2", "Q3", "Q4", "Q5", "top10", "top30", "Q5_IScut"] + \
       [f"dose{p:.2f}" for p in DOSE]

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W1 2010-2013", 2010, 2013), ("W2 2014-2017", 2014, 2017),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]
MASKS = {wn: d["base"] & (d["yr"] >= a) & (d["yr"] <= b_) for wn, a, b_ in WINS}

P("# rf109a - REFUTING cycle109: the magnitude-share-matched control (c109's own H109-B)")
P("")
P("Pre-registration: `data/rf109_prereg.md`.  Engine verbatim from `c109a_denominator_audit.py`")
P(f"(L={LW}, GAP={GAP}, STEP={STEP}, year x hour FE, day-cluster SE, close-only, weekend-free).")
P(f"{NDRAW} paired draws, seed **10900109** (independent of c109's 1090001).")
P(f"Group cuts: top10 |step|>={THR['top10']:.4f} | top20==Q5 |step|>={THR['top20']:.4f} | "
  f"top30 |step|>={THR['top30']:.4f} | **Q5_IScut (IS-only 80th pct) |step|>={thr_is:.4f}**")
P("")

# ---- composition per window (no zeta) ---------------------------------------------
P("## 0. composition of each arm INSIDE each window (the quantity c109 assumed was 20%/62.6%)")
P("")
COMP = {}
for wn, a, b_ in WINS:
    wmb = nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    tm = mag[wmb].sum(); tc = wmb.sum()
    for an in ARMS:
        if an.startswith("dose"):
            p = float(an[4:]); COMP[f"{wn}|{an}"] = dict(cshare=p, mshare=p)
        else:
            M = GROUPS[an] & wmb
            COMP[f"{wn}|{an}"] = dict(cshare=float(M.sum() / tc), mshare=float(mag[M].sum() / tm))
P("| window | arm | count share in window | **sum\\|step\\| share in window** |")
P("|---|---|---|---|")
for wn, _, _ in WINS:
    for an in ["Q5", "top10", "top30", "Q5_IScut"]:
        cc = COMP[f"{wn}|{an}"]
        P(f"| {wn} | {an} | {100*cc['cshare']:.1f}% | **{100*cc['mshare']:.1f}%** |")
P("")
P("c109 compared OOS `close(Q5)` against `dose(0.20)` calling it count-matched.  In the OOS")
P(f"window Q5 is {100*COMP['OOS 2018-26H1|Q5']['cshare']:.1f}% of the bars and "
  f"{100*COMP['OOS 2018-26H1|Q5']['mshare']:.1f}% of sum|step|, so dose(0.20) is matched on NEITHER.")
P("")

# ---- real zeta --------------------------------------------------------------------
RNG_real = rng_of(d["c"], d["pos"])
REAL, NOBS = {}, {}
for wn, _, _ in WINS:
    REAL[wn] = fit(d, MASKS[wn], RNG_real)
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())
P("## 1. R5 engine sanity")
P("")
P("| window | n | zeta_real | c105b/c109a reference | match |")
P("|---|---|---|---|---|")
R5a = True
for wn, ref_z in (("IS 2010-2017", 0.4797), ("OOS 2018-26H1", 0.4917)):
    ok = abs(REAL[wn] - ref_z) <= 0.0005
    R5a &= ok
    P(f"| {wn} | {NOBS[wn]:,} | {REAL[wn]:+.4f} | {ref_z:+.4f} | {'OK' if ok else 'MISMATCH'} |")
for wn, _, _ in WINS[2:]:
    P(f"| {wn} | {NOBS[wn]:,} | {REAL[wn]:+.4f} | (new split) | - |")
P("")

# ---- draws --------------------------------------------------------------------------
Z = {(wn, an): [] for wn, _, _ in WINS for an in ARMS}
for j in range(NDRAW):
    u = rng.random(n) < 0.5
    w = rng.random(n)
    flip = np.where(u, -1.0, 1.0)
    for an in ARMS:
        M = (nz & (w < float(an[4:]))) if an.startswith("dose") else GROUPS[an]
        s = sgn_real.copy()
        s[M] = sgn_real[M] * flip[M]
        RR = rng_of(np.cumsum(mag * s), d["pos"])
        for wn, _, _ in WINS:
            Z[(wn, an)].append(fit(d, MASKS[wn], RR))
    P(f"  draw {j+1}/{NDRAW} done  [{time.time()-T0:.1f}s]")
P("")

# per-draw close (paired), and ratio-of-means close (c109-comparable)
CLOSE_J, RES = {}, {}
for wn, _, _ in WINS:
    za = np.array(Z[(wn, "all")], float)
    denom_j = za - REAL[wn]
    B = float(za.mean()) - REAL[wn]
    se_all = float(za.std(ddof=1)) / np.sqrt(NDRAW)
    for an in ARMS:
        v = np.array(Z[(wn, an)], float)
        CLOSE_J[f"{wn}|{an}"] = (v - REAL[wn]) / denom_j
        A = float(v.mean()) - REAL[wn]
        se = float(v.std(ddof=1)) / np.sqrt(NDRAW)
        close = A / B
        se_close = abs(close) * np.sqrt((se / A) ** 2 + (se_all / B) ** 2) if A != 0 else float("nan")
        RES[f"{wn}|{an}"] = dict(zeta=float(v.mean()), sd=float(v.std(ddof=1)), se=se, disp=A,
                                 close=float(close), se_close=float(se_close),
                                 close_paired_mean=float(CLOSE_J[f"{wn}|{an}"].mean()),
                                 close_paired_se=float(CLOSE_J[f"{wn}|{an}"].std(ddof=1) / np.sqrt(NDRAW)),
                                 cshare=COMP[f"{wn}|{an}"]["cshare"],
                                 mshare=COMP[f"{wn}|{an}"]["mshare"],
                                 draws=[float(x) for x in v])

def dose_curve(wn):
    xs = np.array([0.0] + DOSE + [1.0])
    ys = np.array([0.0] + [RES[f"{wn}|dose{p:.2f}"]["close"] for p in DOSE] + [1.0])
    return xs, ys

def dose_at(wn, p):
    """close of a random (size-blind) control that randomises share p of the signs,
    interpolated on the nested dose grid."""
    xs, ys = dose_curve(wn); return float(np.interp(p, xs, ys))

def dose_at_j(wn, p):
    xs = np.array([0.0] + DOSE + [1.0])
    M = np.column_stack([np.zeros(NDRAW)] +
                        [CLOSE_J[f"{wn}|dose{q:.2f}"] for q in DOSE] + [np.ones(NDRAW)])
    return np.array([np.interp(p, xs, M[j]) for j in range(NDRAW)])

P("## 2. the dose curve (size-blind random control) per window")
P("")
P("| window | p=0.20 | 0.33 | 0.46 | 0.63 | 0.71 | 0.80 |")
P("|---|---|---|---|---|---|---|")
for wn, _, _ in WINS:
    P(f"| {wn} | " + " | ".join(f"{100*RES[f'{wn}|dose{p:.2f}']['close']:+.0f}%" for p in DOSE) + " |")
P("")

P("## 3. main arms: close, and the TWO brackets of 'excess over a control'")
P("")
P("`cnt-matched` = dose(p = the arm's count share in that window).  `mag-matched` = dose(p = the")
P("arm's sum|step| share in that window) = the control c109 registered as missing (H109-B).")
P("")
P("| window | arm | cnt% | mag% | **close** | se | c109-style excess vs dose(0.20) | vs cnt-matched | "
  "**vs mag-matched** | paired se of that diff |")
P("|---|---|---|---|---|---|---|---|---|---|")
EXC = {}
for wn, _, _ in WINS:
    for an in ["Q5", "top10", "top30", "Q5_IScut"]:
        r = RES[f"{wn}|{an}"]
        e109 = r["close"] - RES[f"{wn}|dose0.20"]["close"]
        ecnt = r["close"] - dose_at(wn, r["cshare"])
        emag = r["close"] - dose_at(wn, r["mshare"])
        dj = CLOSE_J[f"{wn}|{an}"] - dose_at_j(wn, r["mshare"])
        se_pair = float(dj.std(ddof=1) / np.sqrt(NDRAW))
        EXC[f"{wn}|{an}"] = dict(e109=float(e109), ecnt=float(ecnt), emag=float(emag),
                                 emag_paired=float(dj.mean()), emag_paired_se=se_pair)
        P(f"| {wn} | {an} | {100*r['cshare']:.1f}% | {100*r['mshare']:.1f}% | "
          f"**{100*r['close']:+.0f}%** | {100*r['se_close']:.0f}pp | {100*e109:+.0f}pp | "
          f"{100*ecnt:+.0f}pp | **{100*emag:+.0f}pp** | {100*se_pair:.0f}pp |")
P("")

# ---- pre-registered verdicts -------------------------------------------------------
P("## 4. pre-registered verdicts R1-R5")
P("")
VERD = {}
P("| # | prediction | measured | verdict |")
P("|---|---|---|---|")

m5 = RES["OOS 2018-26H1|Q5"]["mshare"]
r1 = EXC["OOS 2018-26H1|Q5"]["emag"]
VERD["R1"] = bool(r1 <= 0.10)
P(f"| **R1** | OOS `close(Q5) - close(dose(m5))` <= +0.10 (c109 reported +50pp vs dose(0.20)) | "
  f"m5={m5:.3f} -> **{100*r1:+.0f}pp** (paired {100*EXC['OOS 2018-26H1|Q5']['emag_paired']:+.0f}pp "
  f"+-{100*EXC['OOS 2018-26H1|Q5']['emag_paired_se']:.0f}pp) | "
  f"**{'HIT' if VERD['R1'] else 'MISS'}** |")

r2 = {}
for an in ["top10", "Q5", "top30"]:
    r = RES[f"OOS 2018-26H1|{an}"]
    r2[an] = abs(r["close"] - dose_at("OOS 2018-26H1", r["mshare"]))
VERD["R2"] = bool(all(v <= 0.12 for v in r2.values()))
P(f"| **R2** | OOS `\\|close(top-x) - close(dose(m_x))\\| <= 0.12` for x=10,20,30 | " +
  ", ".join(f"{k} {100*v:.0f}pp" for k, v in r2.items()) +
  f" | **{'HIT' if VERD['R2'] else 'MISS'}** |")

SUMS, SESUM = {}, {}
for wn, _, _ in WINS:
    cs = [RES[f"{wn}|Q{k}"]["close"] for k in range(1, 6)]
    SUMS[wn] = float(np.sum(cs))
    SESUM[wn] = float(np.sqrt(np.sum(np.square([RES[f"{wn}|Q{k}"]["se_close"] for k in range(1, 6)]))))
sub = [SUMS[w] for w in ("W1 2010-2013", "W2 2014-2017", "W3 2018-2021", "W4 2022-26H1")]
spread = float(max(sub) - min(sub))
gap24 = SUMS["W2 2014-2017"] - SUMS["W4 2022-26H1"]
VERD["R3"] = bool(gap24 >= 0.20 and spread >= 0.30)
P(f"| **R3** | sub-window `sum_k close(Q_k)`: `Sigma(W2)-Sigma(W4) >= +0.20` and spread >= 0.30 | "
  f"W1 {SUMS['W1 2010-2013']:.2f} / W2 {SUMS['W2 2014-2017']:.2f} / W3 {SUMS['W3 2018-2021']:.2f} / "
  f"W4 {SUMS['W4 2022-26H1']:.2f} -> diff **{gap24:+.2f}**, spread **{spread:.2f}** | "
  f"**{'HIT' if VERD['R3'] else 'MISS'}** |")

r4 = RES["OOS 2018-26H1|Q5_IScut"]["close"] - RES["OOS 2018-26H1|Q5"]["close"]
VERD["R4"] = bool(r4 >= 0.03)
P(f"| **R4** | OOS `close(Q5_IScut) - close(Q5_global) >= +0.03` | **{100*r4:+.0f}pp** | "
  f"**{'HIT' if VERD['R4'] else 'MISS'}** |")

allone = all(abs(RES[f"{wn}|all"]["close"] - 1.0) < 1e-9 for wn, _, _ in WINS)
mono = {}
for wn, _, _ in WINS:
    v = [RES[f"{wn}|dose{p:.2f}"]["close"] for p in DOSE] + [1.0]
    s = [RES[f"{wn}|dose{p:.2f}"]["se_close"] for p in DOSE] + [0.0]
    mono[wn] = all(v[i + 1] >= v[i] - 2 * np.sqrt(s[i] ** 2 + s[i + 1] ** 2) for i in range(len(v) - 1))
VERD["R5"] = bool(R5a and allone and all(mono.values()))
P(f"| **R5** | zeta_real reproduces, close(all)=1.000, dose monotone within 2se | "
  f"zeta {'OK' if R5a else 'FAIL'} / close(all) {'OK' if allone else 'FAIL'} / "
  f"mono {sum(mono.values())}/6 windows | **{'HIT' if VERD['R5'] else 'MISS'}** |")
P("")

fals = bool(r1 > 0.25)
P(f"**Pre-registered falsification of MY attack** (OOS Q5 excess over the mag-matched control "
  f"> +0.25): **{'TRIGGERED - c109 (ii) SURVIVES' if fals else 'not triggered'}**")
P("")

# ---- additivity table, all six windows ---------------------------------------------
P("## 5. R3 detail: additivity on a DIFFERENT in/out split")
P("")
P("| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma** | +-se | Q5 mag share |")
P("|---|---|---|---|---|---|---|---|---|")
for wn, _, _ in WINS:
    P(f"| {wn} | " + " | ".join(f"{100*RES[f'{wn}|Q{k}']['close']:+.0f}%" for k in range(1, 6)) +
      f" | **{SUMS[wn]:.2f}** | {SESUM[wn]:.2f} | {100*COMP[f'{wn}|Q5']['mshare']:.1f}% |")
P("")

# one-variable collapse: close vs randomised sum|step| share, all arms pooled
P("## 6. R2 detail: is `close` a one-variable function of the randomised sum|step| share?")
P("")
P("| window | arm | mag share randomised | close | dose(same mag share) | residual |")
P("|---|---|---|---|---|---|")
COLL = []
for wn, _, _ in WINS:
    for an in ["Q1", "Q2", "Q3", "Q4", "Q5", "top10", "top30", "Q5_IScut"]:
        r = RES[f"{wn}|{an}"]
        pred = dose_at(wn, r["mshare"])
        COLL.append(dict(win=wn, arm=an, m=r["mshare"], close=r["close"], pred=pred,
                         resid=r["close"] - pred))
        P(f"| {wn} | {an} | {100*r['mshare']:.1f}% | {100*r['close']:+.0f}% | {100*pred:+.0f}% | "
          f"{100*(r['close']-pred):+.0f}pp |")
rr = np.array([x["resid"] for x in COLL])
P("")
P(f"pooled residual of the one-variable (mag-share) model over {len(rr)} arm x window cells: "
  f"mean {100*rr.mean():+.1f}pp, sd {100*rr.std(ddof=1):.1f}pp, "
  f"max|resid| {100*np.abs(rr).max():.0f}pp")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seed=10900109,
                         prereg="data/rf109_prereg.md", runtime_s=round(time.time() - T0, 1),
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         thr=THR, thr_is=thr_is),
               real=REAL, nobs=NOBS, cells=RES, comp=COMP, excess=EXC,
               sums=SUMS, se_sums=SESUM, verdicts=VERD,
               r1=r1, r2=r2, r3=dict(sub=sub, gap24=gap24, spread=spread), r4=r4,
               collapse=COLL, my_falsification_triggered=fals),
          open(os.path.join(D, "rf109a_magmatched.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf109a_magmatched_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf109a_magmatched_result.md / .json")
