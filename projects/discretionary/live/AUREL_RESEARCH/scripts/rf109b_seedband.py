# -*- coding: utf-8 -*-
"""
rf109b - seed band, aimed at MY OWN new claims as much as at c109's.

rf109a (seed 10900109) returned OOS close(Q5) = +61%, which falls OUTSIDE c109b's 5-seed band
(73..94%, reported as "81% +- 4pp").  And it returned close(Q5) = -1% in W3 2018-2021 vs +103%
in W4 2022-26H1, i.e. the whole OOS headline would live in the last 4.5 years.  Both of those
are single-seed numbers, so before writing them down I draw 4 more independent seeds.

Arms kept to {all, Q5, dose0.71} to stay cheap.  dose0.71 is the magnitude-matched control for
OOS (m5 = 0.713), so R1's -32pp gets a seed band too.

Engine verbatim from rf109a / c109a / c105b.  Read-only.  Existing npz only.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
WW = LW + GAP - 1
SEEDS = [10900201, 10900202, 10900203, 10900204]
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

d = prep()
n = len(d["dc"]); mag = d["mag"]
nz = mag > 0; idx_nz = np.flatnonzero(nz); sgn_real = np.sign(d["dc"])
order = np.argsort(mag[nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]
MASKS = {wn: d["base"] & (d["yr"] >= a) & (d["yr"] <= b_) for wn, a, b_ in WINS}
RNG_real = rng_of(d["c"], d["pos"])
REAL = {wn: fit(d, MASKS[wn], RNG_real) for wn, _, _ in WINS}

P("# rf109b - seed band for close(Q5), for the W3/W4 split, and for rf109a's -32pp")
P("")
P(f"{len(SEEDS)} new independent seeds {SEEDS}, {NDRAW} paired draws each.")
P("Arms {all, Q5, dose0.71}.  dose0.71 = the magnitude-matched control for the OOS window.")
P(f"zeta_real: " + " | ".join(f"{wn} {REAL[wn]:+.4f}" for wn, _, _ in WINS))
P("")

ARMS = ["all", "Q5", "dose0.71"]
TAB = {}
for sd_ in SEEDS:
    rng = np.random.default_rng(sd_)
    Z = {(wn, an): [] for wn, _, _ in WINS for an in ARMS}
    for j in range(NDRAW):
        u = rng.random(n) < 0.5
        w = rng.random(n)
        flip = np.where(u, -1.0, 1.0)
        for an in ARMS:
            M = (nz & (w < 0.71)) if an == "dose0.71" else (nz if an == "all" else (qg == 5))
            s = sgn_real.copy(); s[M] = sgn_real[M] * flip[M]
            RR = rng_of(np.cumsum(mag * s), d["pos"])
            for wn, _, _ in WINS:
                Z[(wn, an)].append(fit(d, MASKS[wn], RR))
    for wn, _, _ in WINS:
        za = np.array(Z[(wn, "all")], float); B = za.mean() - REAL[wn]
        for an in ARMS:
            v = np.array(Z[(wn, an)], float)
            TAB[f"{sd_}|{wn}|{an}"] = float((v.mean() - REAL[wn]) / B)
    P(f"  seed {sd_} done  [{time.time()-T0:.1f}s]")
P("")

P("## 1. close(Q5) - the headline quantity, now across 10 independent seeds")
P("")
P("| source | seed | IS | **OOS** | W3 2018-2021 | W4 2022-26H1 |")
P("|---|---|---|---|---|---|")
P("| c105b (c109 1-6) | 105002 | 78% | **94%** | - | - |")
P("| c109a | 1090001 | 64% | **77%** | - | - |")
P("| c109b | 1090011 | 72% | **73%** | - | - |")
P("| c109b | 1090012 | 66% | **84%** | - | - |")
P("| c109b | 1090013 | 67% | **79%** | - | - |")
P("| **rf109a** | 10900109 | 68% | **61%** | **-1%** | **+103%** |")
for sd_ in SEEDS:
    P(f"| **rf109b** | {sd_} | {100*TAB[f'{sd_}|IS 2010-2017|Q5']:.0f}% | "
      f"**{100*TAB[f'{sd_}|OOS 2018-26H1|Q5']:.0f}%** | "
      f"**{100*TAB[f'{sd_}|W3 2018-2021|Q5']:+.0f}%** | "
      f"**{100*TAB[f'{sd_}|W4 2022-26H1|Q5']:+.0f}%** |")
P("")
prior_oos = [0.94, 0.77, 0.73, 0.84, 0.79]
prior_is = [0.78, 0.64, 0.72, 0.66, 0.67]
mine_oos = [TAB[f"{s}|OOS 2018-26H1|Q5"] for s in SEEDS] + [0.61]
mine_is = [TAB[f"{s}|IS 2010-2017|Q5"] for s in SEEDS] + [0.68]
all_oos = np.array(prior_oos + mine_oos); all_is = np.array(prior_is + mine_is)
P(f"- c109's 5-seed report: OOS mean {100*np.mean(prior_oos):.0f}% "
  f"+-{100*np.std(prior_oos, ddof=1)/np.sqrt(5):.0f}pp (se), sd {100*np.std(prior_oos, ddof=1):.0f}pp, "
  f"band {100*min(prior_oos):.0f}..{100*max(prior_oos):.0f}%")
P(f"- **10 seeds (c109's 5 + my 5): OOS mean {100*all_oos.mean():.0f}% "
  f"+-{100*all_oos.std(ddof=1)/np.sqrt(len(all_oos)):.0f}pp (se), sd {100*all_oos.std(ddof=1):.0f}pp, "
  f"band {100*all_oos.min():.0f}..{100*all_oos.max():.0f}%**")
P(f"- 10 seeds IS: mean {100*all_is.mean():.0f}%, sd {100*all_is.std(ddof=1):.0f}pp, "
  f"band {100*all_is.min():.0f}..{100*all_is.max():.0f}%")
nout = int(sum((x < min(prior_oos)) or (x > max(prior_oos)) for x in mine_oos))
P(f"- **{nout}/5 of my seeds fall OUTSIDE c109's reported 5-seed band** "
  f"({100*min(prior_oos):.0f}..{100*max(prior_oos):.0f}%).")
P("")

P("## 2. the OOS sub-split: does the headline live only in 2022-26H1?  (MY claim, stress-tested)")
P("")
w3 = np.array([TAB[f"{s}|W3 2018-2021|Q5"] for s in SEEDS] + [-0.01])
w4 = np.array([TAB[f"{s}|W4 2022-26H1|Q5"] for s in SEEDS] + [1.03])
P(f"- W3 2018-2021 close(Q5): mean **{100*w3.mean():+.0f}%**, sd {100*w3.std(ddof=1):.0f}pp, "
  f"band {100*w3.min():+.0f}..{100*w3.max():+.0f}% (n=5 seeds)")
P(f"- W4 2022-26H1 close(Q5): mean **{100*w4.mean():+.0f}%**, sd {100*w4.std(ddof=1):.0f}pp, "
  f"band {100*w4.min():+.0f}..{100*w4.max():+.0f}% (n=5 seeds)")
P(f"- difference W4 - W3 = **{100*(w4.mean()-w3.mean()):+.0f}pp**, "
  f"se of difference {100*np.sqrt(w4.var(ddof=1)/5 + w3.var(ddof=1)/5):.0f}pp")
P("")

P("## 3. rf109a's R1 (-32pp) across seeds: close(Q5) - close(dose 0.71), OOS")
P("")
P("| seed | close(Q5) | close(dose0.71) | difference |")
P("|---|---|---|---|")
dif = []
for sd_ in SEEDS:
    a = TAB[f"{sd_}|OOS 2018-26H1|Q5"]; b2 = TAB[f"{sd_}|OOS 2018-26H1|dose0.71"]
    dif.append(a - b2)
    P(f"| {sd_} | {100*a:.0f}% | {100*b2:.0f}% | **{100*(a-b2):+.0f}pp** |")
P(f"| 10900109 (rf109a) | 61% | 93% | **-32pp** |")
dif = np.array(dif + [-0.32])
P("")
P(f"- mean **{100*dif.mean():+.0f}pp**, sd {100*dif.std(ddof=1):.0f}pp, "
  f"band {100*dif.min():+.0f}..{100*dif.max():+.0f}pp over 5 seeds.  "
  f"c109 reported **+50pp** against dose(0.20).")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(seeds=SEEDS, ndraw=NDRAW, real=REAL, tab=TAB,
               all_oos=list(map(float, all_oos)), all_is=list(map(float, all_is)),
               w3=list(map(float, w3)), w4=list(map(float, w4)), diff=list(map(float, dif)),
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "rf109b_seedband.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf109b_seedband_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf109b_seedband_result.md / .json")
