# -*- coding: utf-8 -*-
"""
c109a - does "% of the zeta gap closed" behave like a SHARE?

Pre-registration: data/c109_prereg.md (written before this script ran; not edited since).
Target = the contradiction rf108 section 6 registered: c105's 94% (OOS Q5), rf108's 74%
(of that Q5 structure being the arrow) and c108's 26% (arrow share of the gap) cannot all
be true.  Leading suspect = the denominator "% of gap" is not a share.

H109: close(M) = (zeta_null(M) - zeta_real) / (zeta_null(all) - zeta_real) is NOT additive
over a partition, and responds mainly to the COUNT of randomised signs, because zeta is built
from an EXTREMAL statistic (window max-min) which saturates.

prep / rng_of / fit / ols_cluster / zeta_delta taken VERBATIM from scripts/c105b_targeted_sign_null.py.
Only change: which sign set is randomised, plus a paired coin field shared across arms.

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(1090001)
STEP, LW, GAP, NDRAW = 17, 274, 15, 10
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

# ---- engine, verbatim from c105b -------------------------------------------------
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
# ---------------------------------------------------------------------------------

d = prep()
n = len(d["dc"])
nz = d["mag"] > 0
idx_nz = np.flatnonzero(nz)
sgn_real = np.sign(d["dc"])

# rank quintiles, tie-break = bar index (fixed in c109_probe.py)
order = np.argsort(d["mag"][nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026)]
MASKS = {}
for wn, a, b_ in WINS:
    MASKS[wn] = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)

DOSE = [0.05, 0.10, 0.20, 0.40, 0.60, 0.80]
ARMS = [("all", None)] + [(f"Q{k}", k) for k in range(1, 6)] + [(f"dose{p:.2f}", p) for p in DOSE]

P("# c109a - is \"% of the zeta gap closed\" a share?  (denominator audit)")
P("")
P("Pre-registration: `data/c109_prereg.md`.  Engine verbatim from c105b "
  f"(L={LW}, GAP={GAP}, STEP={STEP}, year x hour FE, day-cluster SE, close-only, weekend-free).")
P(f"{NDRAW} paired draws per arm, seed 1090001.  |step| NEVER moves => V, phi, price, FE bit-identical.")
P("Paired coin field: draw j builds ONE uniform field u_j; every arm applies that SAME field")
P("restricted to its own sign set.  Dose subsets come from a second field w_j thresholded at p,")
P("so they are NESTED in p.")
P("")
P(f"bars {n:,} | nonzero increments {int(nz.sum()):,} ({100*nz.mean():.2f}%) | "
  f"flat {int((~nz).sum()):,} (excluded from every null)")
P("")
P("## 0. group definitions (count share is exactly 20% per quintile; probe-verified)")
P("")
P("| group | count | count share | sum\\|step\\| share |")
P("|---|---|---|---|")
GSHARE = {}
for k in range(1, 6):
    m = qg == k
    GSHARE[f"Q{k}"] = (float(m.sum() / nz.sum()), float(d["mag"][m].sum() / d["mag"][nz].sum()))
    P(f"| Q{k} | {int(m.sum()):,} | {m.sum()/nz.sum():.4f} | {d['mag'][m].sum()/d['mag'][nz].sum():.4f} |")
P("")

# real zeta per window
RNG_real = rng_of(d["c"], d["pos"])
REAL, NOBS = {}, {}
for wn, _, _ in WINS:
    REAL[wn] = fit(d, MASKS[wn], RNG_real)
    NOBS[wn] = int((MASKS[wn] & np.isfinite(RNG_real) & (RNG_real > 0)).sum())
P("## 1. engine sanity (P5): zeta_real and n must reproduce c105b")
P("")
P("| window | n | zeta_real | c105b | match |")
P("|---|---|---|---|---|")
for wn, ref_z, ref_n in (("IS 2010-2017", 0.4797, 28385), ("OOS 2018-26H1", 0.4917, 30303)):
    ok = (abs(REAL[wn] - ref_z) <= 0.0005) and (NOBS[wn] == ref_n)
    P(f"| {wn} | {NOBS[wn]:,} | {REAL[wn]:+.4f} | {ref_z:+.4f} / {ref_n:,} | {'OK' if ok else 'MISMATCH'} |")
P("")

# ---- draws ------------------------------------------------------------------------
Z = {(wn, an): [] for wn, _, _ in WINS for an, _ in ARMS}
for j in range(NDRAW):
    u = rng.random(n) < 0.5          # shared coin field for this draw
    w = rng.random(n)                # shared subset field (nested dose)
    flip = np.where(u, -1.0, 1.0)
    for an, spec in ARMS:
        if an == "all":
            M = nz
        elif an.startswith("Q"):
            M = qg == int(an[1])
        else:
            M = nz & (w < spec)
        s = sgn_real.copy()
        s[M] = sgn_real[M] * flip[M]
        RR = rng_of(np.cumsum(d["mag"] * s), d["pos"])
        for wn, _, _ in WINS:
            Z[(wn, an)].append(fit(d, MASKS[wn], RR))
    P(f"  draw {j+1}/{NDRAW} done  [{time.time()-T0:.1f}s]")
P("")

def stats(wn, an):
    v = np.array(Z[(wn, an)], float)
    mu = float(v.mean()); sd = float(v.std(ddof=1)); se = sd / np.sqrt(len(v))
    return mu, sd, se

RES = {}
for wn, _, _ in WINS:
    mu_all, sd_all, se_all = stats(wn, "all")
    B = mu_all - REAL[wn]
    for an, _ in ARMS:
        mu, sd, se = stats(wn, an)
        A = mu - REAL[wn]
        close = A / B
        se_close = abs(close) * np.sqrt((se / A) ** 2 + (se_all / B) ** 2) if A != 0 else float("nan")
        RES[f"{wn}|{an}"] = dict(zeta=mu, sd=sd, se=se, disp=A, close=close, se_close=float(se_close),
                                 n=NOBS[wn], draws=[float(x) for x in Z[(wn, an)]])

P("## 2. the audit table")
P("")
P("`close` = (zeta_arm - zeta_real) / (zeta_all - zeta_real).  If `close` were a SHARE, the five")
P("quintiles would sum to 1.00 and `dose(p)` would equal p.")
P("")
P("| window | arm | randomised count share | zeta (mean of 10) | sd | displacement | **close** | se(close) |")
P("|---|---|---|---|---|---|---|---|")
for wn, _, _ in WINS:
    for an, spec in ARMS:
        if an == "all":
            cshare = 1.0
        elif an.startswith("Q"):
            cshare = GSHARE[an][0]
        else:
            cshare = spec
        r = RES[f"{wn}|{an}"]
        P(f"| {wn} | {an} | {cshare:.3f} | {r['zeta']:+.4f} | {r['sd']:.4f} | {r['disp']:+.4f} | "
          f"**{100*r['close']:+.0f}%** | {100*r['se_close']:.0f}pp |")
P("")

P("## 3. pre-registered verdicts")
P("")
VERD = {}
P("| # | prediction | IS 2010-2017 | OOS 2018-26H1 | verdict |")
P("|---|---|---|---|---|")

# P1 additivity
sums, se_sums = {}, {}
for wn, _, _ in WINS:
    cs = [RES[f"{wn}|Q{k}"]["close"] for k in range(1, 6)]
    ses = [RES[f"{wn}|Q{k}"]["se_close"] for k in range(1, 6)]
    sums[wn] = float(np.sum(cs)); se_sums[wn] = float(np.sqrt(np.sum(np.square(ses))))
p1 = all(sums[wn] >= 1.30 for wn, _, _ in WINS)
VERD["P1"] = p1
P(f"| **P1** | sum of 5 quintile `close` >= 1.30 (additive = 1.00) | "
  f"**{sums['IS 2010-2017']:.2f}** (+-{se_sums['IS 2010-2017']:.2f}) | "
  f"**{sums['OOS 2018-26H1']:.2f}** (+-{se_sums['OOS 2018-26H1']:.2f}) | "
  f"**{'HIT' if p1 else 'MISS'}** |")

# P2 dose concavity
d20 = {wn: RES[f"{wn}|dose0.20"]["close"] for wn, _, _ in WINS}
p2 = all(d20[wn] >= 0.40 for wn, _, _ in WINS)
VERD["P2"] = p2
P(f"| **P2** | `close_dose(0.20)` >= 0.40 (linear = 0.20) | **{100*d20['IS 2010-2017']:.0f}%** | "
  f"**{100*d20['OOS 2018-26H1']:.0f}%** | **{'HIT' if p2 else 'MISS'}** |")

# P3 calibrated Q5 excess, OOS
exc = {wn: RES[f"{wn}|Q5"]["close"] - d20[wn] for wn, _, _ in WINS}
p3 = exc["OOS 2018-26H1"] <= 0.35
VERD["P3"] = p3
P(f"| **P3** | OOS `close(Q5) - close_dose(0.20)` <= 0.35 | {100*exc['IS 2010-2017']:+.0f}pp | "
  f"**{100*exc['OOS 2018-26H1']:+.0f}pp** | **{'HIT' if p3 else 'MISS'}** |")

# P4 renormalised Q5
ren = {wn: RES[f"{wn}|Q5"]["close"] / sums[wn] for wn, _, _ in WINS}
p4 = ren["OOS 2018-26H1"] <= 0.70
VERD["P4"] = p4
P(f"| **P4** | OOS `close(Q5)/sum_k close(Q_k)` <= 0.70 (naive 0.94) | {100*ren['IS 2010-2017']:.0f}% | "
  f"**{100*ren['OOS 2018-26H1']:.0f}%** | **{'HIT' if p4 else 'MISS'}** |")

# P5 sanity: monotone dose + close(all)=1
mono = {}
for wn, _, _ in WINS:
    v = [RES[f"{wn}|dose{p:.2f}"]["close"] for p in DOSE] + [1.0]
    s = [RES[f"{wn}|dose{p:.2f}"]["se_close"] for p in DOSE] + [0.0]
    mono[wn] = all(v[i + 1] >= v[i] - 2 * np.sqrt(s[i] ** 2 + s[i + 1] ** 2) for i in range(len(v) - 1))
allone = all(abs(RES[f"{wn}|all"]["close"] - 1.0) < 1e-9 for wn, _, _ in WINS)
p5 = allone and all(mono.values())
VERD["P5"] = p5
P(f"| **P5** | close(all)=1.000 and dose monotone in p within 2se | "
  f"{'mono OK' if mono['IS 2010-2017'] else 'mono FAIL'} | "
  f"{'mono OK' if mono['OOS 2018-26H1'] else 'mono FAIL'} | **{'HIT' if p5 else 'MISS'}** |")
P("")

# falsification clause
fals = (sums["OOS 2018-26H1"] < 1.30) and (exc["OOS 2018-26H1"] > 0.50)
P(f"**Pre-registered falsification of H109** (OOS sum < 1.30 AND OOS Q5 excess > 0.50): "
  f"**{'TRIGGERED - H109 FALSE' if fals else 'not triggered'}**")
P("")

P("## 4. reconciling the registered contradiction (94% / 74% / 26%)")
P("")
for wn, _, _ in WINS:
    s = sums[wn]
    P(f"- **{wn}**: sum of the five quintile shares = **{s:.2f}** => the five 'shares' over-count the")
    P(f"  gap by **{100*(s-1):+.0f}%**.  Renormalised, Q5 holds {100*ren[wn]:.0f}% of the gap, not "
      f"{100*RES[f'{wn}|Q5']['close']:.0f}%.")
    P(f"  A size-blind random 20% of the signs (which carries ~20% of sum|step|, vs Q5's "
      f"{100*GSHARE['Q5'][1]:.0f}%) already closes **{100*d20[wn]:.0f}%**,")
    P(f"  so Q5's excess over a count-matched control is **{100*exc[wn]:+.0f}pp**, not "
      f"{100*RES[f'{wn}|Q5']['close']:.0f}%.")
P("")
arrow_naive = {"IS 2010-2017": None, "OOS 2018-26H1": 0.74 * RES["OOS 2018-26H1|Q5"]["close"]}
P(f"- rf108's chain: (arrow share of the gap) = 0.74 x close(Q5) = "
  f"**{100*arrow_naive['OOS 2018-26H1']:.0f}%** with the naive denominator, but "
  f"**{100*0.74*ren['OOS 2018-26H1']:.0f}%** once the quintile shares are renormalised, and "
  f"**{100*0.74*exc['OOS 2018-26H1']:+.0f}pp** against a count-matched control.")
P(f"  c108's arrow estimate was +26% (rf108 repaired it to +28% IS / -26% OOS, both |t| < 1.5).")
P("")

P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, ndraw=NDRAW, seed=1090001,
                         prereg="data/c109_prereg.md", runtime_s=round(time.time() - T0, 1),
                         npz="data/macro/XAU_m5_ohlc.npz", bars=int(n)),
               real=REAL, nobs=NOBS, group_share=GSHARE, cells=RES,
               verdicts={k: bool(v) for k, v in VERD.items()},
               sums=sums, se_sums=se_sums, dose20=d20, q5_excess=exc, q5_renorm=ren,
               falsification_triggered=bool(fals)),
          open(os.path.join(D, "c109a_denominator_audit.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c109a_denominator_audit_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c109a_denominator_audit_result.md / .json")
