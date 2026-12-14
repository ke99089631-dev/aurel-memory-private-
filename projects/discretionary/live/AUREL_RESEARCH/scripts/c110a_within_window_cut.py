# -*- coding: utf-8 -*-
"""
c110a - the construction-free redesign rf109 section 4 registered as TOP priority:
re-cut the |step| quintiles INSIDE each window so the count share is exactly 20.00%
in every window, then re-measure
   (A) Sigma_k close(Q_k)        -- rf109 1-3 found spread 0.93 over W1..W4 (global cut)
   (B) close(Q5) per sub-window  -- rf109 1-5 found W3 +20% vs W4 +102% (global cut)

Pre-registration: data/c110_prereg.md (written after c110_probe.py, which printed NO zeta,
and before this script ran; not edited since).  P1..P5 + falsification clause there.

Engine (prep / rng_of / fit / ols_cluster / zeta_delta) copied VERBATIM from
rf109a_magmatched.py (itself verbatim from c109a -> c105b).  Only the group definition
(within-window quantile cut) and the position-restricted rng_of changed.

Seeds 1100001 / 1100002 / 1100003 -- independent of c109 (1090001*) and rf109 (109001**).
3 seed blocks so the HEADLINE number is reported with a BAND, not only an se
(methodology candidates 334 / 335; rf109 1-4 showed c109's "+-4pp" was a mean-se, not a band).

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
Partial results are flushed after every block so a truncated run still lands numbers.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
NDRAW = 5                      # draws per seed block
SEEDS = [1100001, 1100002, 1100003]
DOSE = [0.20, 0.45, 0.60, 0.80]
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

# ---- engine, verbatim from rf109a / c109a / c105b ---------------------------------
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

def rng_of_sub(level, pos, sel):
    """range over the L-bar lookback, computed ONLY at the selected anchor indices.
    Positions outside `sel` get NaN and are never used (every window mask is a subset)."""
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
    z, _ = zeta_delta(b, V)
    return z
# ---------------------------------------------------------------------------------

d = prep()
n = len(d["dc"]); mag = d["mag"]; nz = mag > 0
sgn_real = np.sign(d["dc"])
ALLSEL = np.ones(len(d["pos"]), bool)

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W1 2010-2013", 2010, 2013), ("W2 2014-2017", 2014, 2017),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]
MASKS, SEL, QW, MSH = {}, {}, {}, {}
for wn, a, b_ in WINS:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    SEL[wn] = (d["yr"] >= a) & (d["yr"] <= b_)
    wmb = nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    iw = np.flatnonzero(wmb); ow = np.argsort(mag[iw], kind="stable")
    cw = np.linspace(0, len(ow), 6).astype(int)
    tm = mag[wmb].sum()
    for k in range(5):
        M = np.zeros(n, bool); M[iw[ow[cw[k]:cw[k + 1]]]] = True
        QW[(wn, k + 1)] = M
        MSH[(wn, k + 1)] = float(mag[M].sum() / tm)

P("# c110a - WITHIN-WINDOW quintile cut (rf109 section 4's top-priority redesign)")
P("")
P("Pre-registration `data/c110_prereg.md` (P1..P5 + falsification clause), written after the")
P("1.9 s probe and before this script ran.  Engine verbatim from `rf109a_magmatched.py`")
P(f"(L={LW}, GAP={GAP}, STEP={STEP}, year x hour FE, day-cluster SE, close-only, weekend-free).")
P(f"{len(SEEDS)} seed blocks x {NDRAW} paired draws, seeds {SEEDS}.")
P("")
P("**Declared BEFORE running (prereg section 4): expected se of `Sigma` ~0.07 with 15 pooled draws;")
P("the P1 threshold of 0.40 is decidable, a 0.10-level difference is NOT.**")
P("")

# ---- real zeta -------------------------------------------------------------------
RNG_real = rng_of_sub(d["c"], d["pos"], ALLSEL)
REAL, NOBS = {}, {}
for wn, _, _ in WINS:
    REAL[wn] = fit(d, MASKS[wn], RNG_real)
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())
P("## 0. P5 engine sanity (n counted from the SAME `ok` mask `fit` uses -- methodology 337)")
P("")
P("| window | n | zeta_real | c105b/c109a/rf109a reference | match |")
P("|---|---|---|---|---|")
P5a = True
for wn, _, _ in WINS:
    ref = {"IS 2010-2017": 0.4797, "OOS 2018-26H1": 0.4917}.get(wn)
    if ref is None:
        P(f"| {wn} | {NOBS[wn]:,} | {REAL[wn]:+.4f} | (sub-window) | - |")
    else:
        ok = abs(REAL[wn] - ref) <= 0.0005; P5a &= ok
        P(f"| {wn} | {NOBS[wn]:,} | {REAL[wn]:+.4f} | {ref:+.4f} | {'OK' if ok else 'MISMATCH'} |")
P("")

# ---- draws ------------------------------------------------------------------------
Z = {}          # (block, win, arm) -> list of zeta
def push(bi, wn, an, v):
    Z.setdefault((bi, wn, an), []).append(v)

def flush(nb):
    """write partial md+json after each block"""
    json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS,
                             blocks_done=nb, dose=DOSE, prereg="data/c110_prereg.md",
                             npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                             runtime_s=round(time.time() - T0, 1)),
                   real=REAL, nobs=NOBS, mshare={f"{w}|Q{k}": MSH[(w, k)] for w, _, _ in WINS
                                                 for k in range(1, 6)},
                   raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
              open(os.path.join(D, "c110a_within_window_cut.json"), "w"), indent=1, default=float)

for bi, sd in enumerate(SEEDS):
    rng = np.random.default_rng(sd)
    for j in range(NDRAW):
        u = rng.random(n) < 0.5
        w = rng.random(n)
        flip = np.where(u, -1.0, 1.0)
        # global arms: all + dose grid (one full rng_of each, shared by all 6 windows)
        for an, M in [("all", nz)] + [(f"dose{p:.2f}", nz & (w < p)) for p in DOSE]:
            s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
            RR = rng_of_sub(np.cumsum(mag * s), d["pos"], ALLSEL)
            for wn, _, _ in WINS:
                push(bi, wn, an, fit(d, MASKS[wn], RR))
        # window-specific quintile arms (rng_of restricted to that window's anchors)
        for wn, _, _ in WINS:
            for k in range(1, 6):
                M = QW[(wn, k)]
                s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
                RR = rng_of_sub(np.cumsum(mag * s), d["pos"], SEL[wn])
                push(bi, wn, f"Q{k}", fit(d, MASKS[wn], RR))
        P(f"  block {bi+1}/{len(SEEDS)} seed {sd}  draw {j+1}/{NDRAW}  [{time.time()-T0:.1f}s]")
    flush(bi + 1)
P("")

# ---- aggregate --------------------------------------------------------------------
ARMS = ["all"] + [f"dose{p:.2f}" for p in DOSE] + [f"Q{k}" for k in range(1, 6)]
def close_j(bi, wn, an):
    za = np.array(Z[(bi, wn, "all")], float)
    v = np.array(Z[(bi, wn, an)], float)
    return (v - REAL[wn]) / (za - REAL[wn])

CL = {}   # (win, arm) -> dict(per_block=[...], mean, se_blocks, band, pooled_se)
for wn, _, _ in WINS:
    for an in ARMS:
        pb = [float(close_j(bi, wn, an).mean()) for bi in range(len(SEEDS))]
        allj = np.concatenate([close_j(bi, wn, an) for bi in range(len(SEEDS))])
        CL[(wn, an)] = dict(per_block=pb, mean=float(np.mean(pb)),
                            se_blocks=float(np.std(pb, ddof=1) / np.sqrt(len(pb))),
                            band=[float(min(pb)), float(max(pb))],
                            pooled_se=float(allj.std(ddof=1) / np.sqrt(len(allj))))

SUMS = {}
for wn, _, _ in WINS:
    per_block = [float(sum(close_j(bi, wn, f"Q{k}").mean() for k in range(1, 6)))
                 for bi in range(len(SEEDS))]
    sj = np.concatenate([np.sum([close_j(bi, wn, f"Q{k}") for k in range(1, 6)], axis=0)
                         for bi in range(len(SEEDS))])
    SUMS[wn] = dict(per_block=per_block, mean=float(np.mean(per_block)),
                    band=[float(min(per_block)), float(max(per_block))],
                    se=float(sj.std(ddof=1) / np.sqrt(len(sj))))

P("## 1. additivity under the WITHIN-WINDOW cut  (count share = 20.00% in EVERY window)")
P("")
P("| window | Q1 | Q2 | Q3 | Q4 | Q5 | **Sigma** | pooled se | seed band of Sigma | rf109 GLOBAL-cut Sigma |")
P("|---|---|---|---|---|---|---|---|---|---|")
RF109_SIG = {"IS 2010-2017": 1.61, "OOS 2018-26H1": 0.94, "W1 2010-2013": 1.83,
             "W2 2014-2017": 1.48, "W3 2018-2021": 1.10, "W4 2022-26H1": 0.90}
for wn, _, _ in WINS:
    s = SUMS[wn]
    P(f"| {wn} | " + " | ".join(f"{100*CL[(wn, f'Q{k}')]['mean']:+.0f}%" for k in range(1, 6)) +
      f" | **{s['mean']:.2f}** | {s['se']:.2f} | [{s['band'][0]:.2f}, {s['band'][1]:.2f}] | "
      f"{RF109_SIG[wn]:.2f} |")
P("")
sub = [SUMS[w]["mean"] for w in ("W1 2010-2013", "W2 2014-2017", "W3 2018-2021", "W4 2022-26H1")]
spread = float(max(sub) - min(sub))
P1 = bool(spread <= 0.40)
P(f"**P1: spread of Sigma over W1..W4 = {spread:.2f}** (global cut: 0.93)  -> "
  f"**{'HIT' if P1 else 'MISS'}** (threshold <= 0.40)")
P("")

P("## 2. close(Q5) per window under the within-window cut  (band, not just se -- cand. 334)")
P("")
P("| window | Q5 mag share (within) | **close(Q5)** | per-block | band | pooled se | rf109 GLOBAL-cut |")
P("|---|---|---|---|---|---|---|")
RF109_Q5 = {"IS 2010-2017": 0.68, "OOS 2018-26H1": 0.61, "W1 2010-2013": None,
            "W2 2014-2017": None, "W3 2018-2021": 0.20, "W4 2022-26H1": 1.02}
for wn, _, _ in WINS:
    cc = CL[(wn, "Q5")]
    ref = RF109_Q5[wn]
    P(f"| {wn} | {100*MSH[(wn,5)]:.1f}% | **{100*cc['mean']:+.0f}%** | " +
      "/".join(f"{100*x:+.0f}" for x in cc["per_block"]) +
      f" | [{100*cc['band'][0]:+.0f}, {100*cc['band'][1]:+.0f}] | {100*cc['pooled_se']:.0f}pp | " +
      (f"{100*ref:+.0f}%" if ref is not None else "-") + " |")
P("")
d43 = CL[("W4 2022-26H1", "Q5")]["mean"] - CL[("W3 2018-2021", "Q5")]["mean"]
# paired-ish se of the difference (independent windows -> quadrature)
se43 = float(np.hypot(CL[("W4 2022-26H1", "Q5")]["pooled_se"], CL[("W3 2018-2021", "Q5")]["pooled_se"]))
P2 = bool(abs(d43) <= 0.30)
P(f"**P2: |close(Q5;W4) - close(Q5;W3)| = {100*abs(d43):.0f}pp +-{100*se43:.0f}pp** "
  f"(global cut: 82pp)  -> **{'HIT' if P2 else 'MISS'}** (threshold <= 30pp)")
P("")

# P3: Spearman rho between close(Q5) and within-window Q5 mag share, over the 6 windows
def rank(a):
    o = np.argsort(a, kind="stable"); r = np.empty(len(a), float); r[o] = np.arange(len(a), dtype=float)
    return r
xs = np.array([MSH[(wn, 5)] for wn, _, _ in WINS])
ys = np.array([CL[(wn, "Q5")]["mean"] for wn, _, _ in WINS])
rx, ry = rank(xs), rank(ys)
rho = float(np.corrcoef(rx, ry)[0, 1])
P3 = bool(rho >= 0.70)
P(f"**P3: Spearman rho( close(Q5) , within-window Q5 sum|step| share ) over 6 windows = "
  f"{rho:+.2f}** -> **{'HIT' if P3 else 'MISS'}** (threshold >= +0.70; n=6, suggestive only)")
P("")

so = SUMS["OOS 2018-26H1"]
P4 = bool(0.85 <= so["mean"] <= 1.25)
P(f"**P4: OOS Sigma = {so['mean']:.2f} (band [{so['band'][0]:.2f}, {so['band'][1]:.2f}], se {so['se']:.2f})** "
  f"-> **{'HIT' if P4 else 'MISS'}** (threshold [0.85, 1.25])")
P("")

P("## 3. dose curve (size-blind random control) per window, within-window-cut run")
P("")
P("| window | " + " | ".join(f"p={p:.2f}" for p in DOSE) + " |")
P("|---|" + "---|" * len(DOSE))
mono = {}
for wn, _, _ in WINS:
    v = [CL[(wn, f"dose{p:.2f}")]["mean"] for p in DOSE] + [1.0]
    s = [CL[(wn, f"dose{p:.2f}")]["pooled_se"] for p in DOSE] + [0.0]
    mono[wn] = all(v[i + 1] >= v[i] - 2 * np.hypot(s[i], s[i + 1]) for i in range(len(v) - 1))
    P(f"| {wn} | " + " | ".join(f"{100*CL[(wn, f'dose{p:.2f}')]['mean']:+.0f}%" for p in DOSE) + " |")
P("")
allone = all(abs(CL[(wn, "all")]["mean"] - 1.0) < 1e-9 for wn, _, _ in WINS)
P5 = bool(P5a and allone and all(mono.values()))
P(f"**P5: zeta_real {'OK' if P5a else 'FAIL'} / close(all)=1.000 {'OK' if allone else 'FAIL'} / "
  f"dose monotone {sum(mono.values())}/6 windows** -> **{'HIT' if P5 else 'MISS'}**")
P("")

P("## 4. pre-registered verdicts")
P("")
VERD = dict(P1=P1, P2=P2, P3=P3, P4=P4, P5=P5)
P("| # | prediction | measured | verdict |")
P("|---|---|---|---|")
P(f"| P1 | spread of Sigma over W1..W4 <= 0.40 | **{spread:.2f}** (was 0.93) | **{'HIT' if P1 else 'MISS'}** |")
P(f"| P2 | \\|close(Q5;W4)-close(Q5;W3)\\| <= 30pp | **{100*abs(d43):.0f}pp** (was 82pp) | **{'HIT' if P2 else 'MISS'}** |")
P(f"| P3 | Spearman rho >= +0.70 | **{rho:+.2f}** | **{'HIT' if P3 else 'MISS'}** |")
P(f"| P4 | OOS Sigma in [0.85, 1.25] | **{so['mean']:.2f}** | **{'HIT' if P4 else 'MISS'}** |")
P(f"| P5 | engine sanity | see section 0/3 | **{'HIT' if P5 else 'MISS'}** |")
P("")
FALS = bool((not P1) and (not P2))
P(f"**Pre-registered falsification clause (P1 MISS *and* P2 MISS => H110 is FALSE): "
  f"{'TRIGGERED -- H110 FALSE' if FALS else 'not triggered'}**")
P("")
P(f"hits {sum(VERD.values())}/5 | total runtime {time.time()-T0:.1f}s")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seeds=SEEDS, dose=DOSE,
                         blocks_done=len(SEEDS), prereg="data/c110_prereg.md",
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n),
                         runtime_s=round(time.time() - T0, 1)),
               real=REAL, nobs=NOBS,
               mshare={f"{w}|Q{k}": MSH[(w, k)] for w, _, _ in WINS for k in range(1, 6)},
               close={f"{w}|{a}": CL[(w, a)] for w, _, _ in WINS for a in ARMS},
               sums=SUMS, spread=spread, d43=d43, se43=se43, rho=rho,
               verdicts=VERD, falsification_triggered=FALS,
               raw={f"{b}|{w}|{a}": v for (b, w, a), v in Z.items()}),
          open(os.path.join(D, "c110a_within_window_cut.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c110a_within_window_cut_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c110a_within_window_cut_result.md / .json")
