# rf114 - REFUTATION lane: try to BREAK cycle114 (variance-budget clock) with code.
# Targets: c114 P1 (curve collapse 0.339/0.752), P2 (alpha*~1 => "variance itself"),
#          P3 (non-starter calibration), §1-4 (alignment placebo), §1-5 ("effect dies at 4h").
# READ-ONLY. Existing caches only. No new scan. No MT5. No orders. Writes only under AUREL_RESEARCH/.
import json, os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = []
def P(s=""):
    print(s); OUT.append(str(s))

NBIN = 336
CAP  = 576                      # 48h of M5 bars = how far we let a budget clock reach hypothetically
RNG  = np.random.default_rng(1140)

P("# rf114 - breaking cycle114 (the variance-budget clock)")
P("")
P("## 0. BREAK CRITERIA, FIXED BEFORE ANY NUMBER BELOW WAS COMPUTED")
P("")
P("| id | attack | BROKEN if |")
P("|---|---|---|")
P("| B0 | replication gate | I cannot reproduce c114b A1 (0.339 / 0.752) within +-0.010 |")
P("| B1 | cache ceiling / censoring | >=25% of OOS paths have the budget clock unresolvable inside the stored path |")
P("| B2 | look-till-exit clock (k=L, ZERO variance info, pure look-ahead) | its D <= D(budget) in both windows |")
P("| B3 | aligned-but-dumb clocks | any of them reaches ratio <= 1.15x the real ratio in BOTH windows |")
P("| B4 | entry-hour partition dependence | OOS ratio >= 1.00 under any equally defensible 8-group partition |")
P("| B5 | regime subsets (4 blocks) | >=1 block has ratio >= 1.00 |")
P("| B6 | n-weighted dispersion | OOS ratio >= 0.95 |")
P("| B7 | month-block bootstrap CI on the ratio | 90% CI of the OOS ratio contains 1.00 |")
P("| B8 | doubled execution cost in the start threshold | OOS ratio >= 0.95 |")
P("| B9 | horizon claim (1-5 'effect dies at 4h') | >50% of OOS paths are ceiling-bound at c=48 |")
P("| B10 | P3 independence | an aligned-but-dumb clock also reaches P3 sd ratio <= 0.85 in both windows |")
P("")

# ---------------------------------------------------------------- load (identical to c114b)
z = np.load(os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz"))
ts, hi, lo, cl = z["ts"].astype(np.int64), z["high"], z["low"], z["close"]
d = json.load(open(os.path.join(BASE, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]

def binof(t):
    t = np.asarray(t, dtype=np.int64)
    wd = ((t // 86400) + 3) % 7
    return (wd * 48 + ((t % 86400) // 1800)).astype(np.int64)

ent  = np.array([t["entry_time"] for t in tr], dtype=np.int64)
yr   = np.array([t["year"] for t in tr], dtype=np.int64)
Rfin = np.array([t["R"] for t in tr], dtype=float)
hold = np.array([t["hold"] for t in tr], dtype=np.int64)
risk = np.array([t["risk"] for t in tr], dtype=float)
L    = np.array([len(t["mfe"]) for t in tr], dtype=np.int64)
jh   = np.array([datetime.fromtimestamp(int(t), timezone.utc).hour for t in ent], dtype=np.int64)
mon  = np.array([datetime.fromtimestamp(int(t), timezone.utc).strftime("%Y-%m") for t in ent])
N = len(tr)
mfe_flat = np.concatenate([np.asarray(t["mfe"], dtype=np.float32) for t in tr])
off = np.zeros(N + 1, dtype=np.int64); off[1:] = np.cumsum(L)
bar_ts  = np.repeat(ent, L) + 300 * (np.arange(len(mfe_flat), dtype=np.int64) - np.repeat(off[:-1], L) + 1)
bar_bin = binof(bar_ts)

Y2018 = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp())
is_bar = ts < Y2018
bbin = binof(ts)
r2 = np.zeros(len(ts)); r2[1:] = np.log(cl[1:] / cl[:-1]) ** 2

def make_w(v, binarr, mask, cntref=None):
    s = np.bincount(binarr[mask], weights=v[mask], minlength=NBIN)
    n = np.bincount(binarr[mask], minlength=NBIN).astype(float)
    w = np.where(n > 0, s / np.maximum(n, 1), 0.0)
    nn = n if cntref is None else cntref
    return w / ((w * nn).sum() / nn.sum()), n

W_cc, cnt = make_w(r2, bbin, is_bar)
def renorm(w): return w / max((w * cnt).sum() / cnt.sum(), 1e-12)

WIN = {"IS 2010-2017": yr <= 2017, "OOS 2018-2026H1": yr >= 2018}
G8  = jh // 3

def k_bar(c):     return np.minimum(c, L)
def k_budget(W, c):
    vcum = np.cumsum(W[bar_bin])
    base = np.where(off[:-1] > 0, vcum[off[:-1] - 1], 0.0)
    return np.minimum(np.clip(np.searchsorted(vcum, base + c, side="left") - off[:-1] + 1, 1, None), L)
def st_of(k, startR):
    return mfe_flat[off[:-1] + k - 1] >= startR
def disp(st, mask, grp, ngrp, weighted=False):
    fs, ns = [], []
    for g in range(ngrp):
        m = mask & (grp == g)
        if m.sum() > 0:
            fs.append(st[m].mean()); ns.append(m.sum())
    fs = np.array(fs); ns = np.array(ns, float)
    if weighted:
        mu = (fs * ns).sum() / ns.sum()
        return float(np.sqrt((ns * (fs - mu) ** 2).sum() / ns.sum())), ns.min()
    return float(fs.std(ddof=1)), ns.min()
def ratio(stb, stv, mask, grp=G8, ngrp=8, weighted=False):
    a = disp(stb, mask, grp, ngrp, weighted)[0]
    b = disp(stv, mask, grp, ngrp, weighted)[0]
    return a, b, (b / a if a > 0 else float("nan"))

SR = 0.5
st_bar12 = st_of(k_bar(12), SR)
st_bud12 = st_of(k_budget(W_cc, 12), SR)

# ---------------------------------------------------------------- B0 replication gate
P("## B0 - replication gate")
P("")
P("| window | n | D(bar) | D(budget) | ratio | c114b A1 | delta |")
P("|---|---|---|---|---|---|---|")
C114 = {"IS 2010-2017": 0.339, "OOS 2018-2026H1": 0.752}
rep_ok = True
REAL = {}
for wn, m in WIN.items():
    a, b, r = ratio(st_bar12, st_bud12, m)
    REAL[wn] = r
    dd = r - C114[wn]
    if abs(dd) > 0.010: rep_ok = False
    P("| %s | %d | %.4f | %.4f | **%.3f** | %.3f | %+.3f |" % (wn, int(m.sum()), a, b, r, C114[wn], dd))
P("")
P("B0: %s" % ("**PASS** - c114b A1 reproduced; every number below is computed on the same objects."
            if rep_ok else "**FAIL - could not reproduce; all verdicts below are void**"))
P("")

# ---------------------------------------------------------------- B1 cache ceiling
P("## B1 - ATTACK: the stored path is TRUNCATED at 49 bars, and the budget clock runs into that ceiling")
P("")
P("c114 §7-4 left the truncation rule unexplained. It is exact:")
P("  **len(mfe) == min(hold+1, 49) for %d / %d paths** -> the cache stores at most 49 bars (~4h) of every path."
  % (int((L == np.minimum(hold + 1, 49)).sum()), N))
P("  hold max %d but len(mfe) max %d; %d paths (%.1f%%) are cut by the ceiling, not by their exit."
  % (hold.max(), L.max(), int((hold > 48).sum()), 100 * (hold > 48).mean()))
P("")
P("So `k = min(k_budget, L)` is NOT 'the position had already closed' (what the prereg §3 assumed when it")
P("called the measurement censoring-free). For a quiet entry hour the budget clock needs ~1/0.25 = 4x more")
P("bars than the bar clock, i.e. ~48 - exactly the ceiling. Where it cannot resolve, the clock silently")
P("becomes **'look at the whole stored path'**, whose length is set by the realised exit, not by variance.")
P("")
# hypothetical required bars, ignoring the path end
def k_required(W, cs, cap=CAP, chunk=2000):
    outk = {c: np.full(N, cap + 1, dtype=np.int64) for c in cs}
    steps = 300 * np.arange(1, cap + 1, dtype=np.int64)
    for s in range(0, N, chunk):
        e = min(s + chunk, N)
        bb = binof(ent[s:e, None] + steps[None, :])
        cum = np.cumsum(W[bb].astype(np.float64), axis=1)
        for c in cs:
            hit = cum >= c
            any_hit = hit.any(axis=1)
            kk = np.where(any_hit, hit.argmax(axis=1) + 1, cap + 1)
            outk[c][s:e] = kk
    return outk
KREQ = k_required(W_cc, [6, 12, 24, 48])
kr12 = KREQ[12]
ceil12 = kr12 > L
P("| window | n | budget clock UNRESOLVED inside stored path (k_req>L) | of which ceiling-bound (L==49) | median k_req(12) |")
P("|---|---|---|---|---|")
for wn, m in WIN.items():
    P("| %s | %d | %d (**%.1f%%**) | %d | %d |" % (wn, int(m.sum()), int((ceil12 & m).sum()),
      100 * ceil12[m].mean(), int((ceil12 & m & (L == 49)).sum()), int(np.median(kr12[m]))))
P("")
P("| 3h group | n (OOS) | median k_req(12) | unresolved %% (OOS) | F(bar,12) OOS | F(budget,12) OOS |")
P("|---|---|---|---|---|---|")
mo = WIN["OOS 2018-2026H1"]
for g in range(8):
    gm = mo & (G8 == g)
    P("| %02d-%02dh | %d | %d | %.1f%% | %.4f | %.4f |" % (g * 3, g * 3 + 2, int(gm.sum()),
      int(np.median(kr12[gm])), 100 * ceil12[gm].mean(), st_bar12[gm].mean(), st_bud12[gm].mean()))
P("")
P("Decomposition of F(budget,12) into the part the clock actually resolved and the part it did not:")
P("")
P("| window | share resolved | F(budget) \\| resolved | share unresolved | F(budget) \\| unresolved | F(bar) \\| unresolved |")
P("|---|---|---|---|---|---|")
for wn, m in WIN.items():
    r_, u_ = m & ~ceil12, m & ceil12
    P("| %s | %.3f | %.4f | %.3f | %.4f | %.4f |" % (wn, r_.sum() / m.sum(), st_bud12[r_].mean(),
      u_.sum() / m.sum(), st_bud12[u_].mean(), st_bar12[u_].mean()))
P("")
P("Ratio recomputed on paths where BOTH clocks resolve strictly inside the stored path (k_req<=L and L>=12):")
P("(caveat, stated up front: this conditions on hold, which is outcome-correlated. It is applied identically")
P(" to both clocks, so the *comparison* is apples-to-apples, but the subsample is not the population.)")
P("")
P("| window | n kept | D(bar) | D(budget) | **ratio** | vs as-is |")
P("|---|---|---|---|---|---|")
both_ok = (~ceil12) & (L >= 12)
B1r = {}
for wn, m in WIN.items():
    mm = m & both_ok
    a, b, r = ratio(st_bar12, st_bud12, mm)
    B1r[wn] = r
    P("| %s | %d | %.4f | %.4f | **%.3f** | %.3f |" % (wn, int(mm.sum()), a, b, r, REAL[wn]))
P("")
B1_broken = ceil12[mo].mean() >= 0.25
P("B1 verdict: unresolved share OOS = %.1f%% (threshold 25%%) -> **%s**" %
  (100 * ceil12[mo].mean(), "BROKEN" if B1_broken else "survived"))
P("")

# ---------------------------------------------------------------- B2 look-till-exit clock
P("## B2 - ATTACK: a clock with ZERO variance information reproduces the collapse")
P("")
P("The 'look-till-exit' clock: k = L for every path. It contains no profile, no hour, no variance -")
P("only the realised exit (pure look-ahead). If it collapses the curves as well as the budget clock does,")
P("then what the budget clock buys in quiet hours is *more look*, not *the right clock*.")
P("")
st_exit = st_of(L, SR)
P("| window | D(bar) | D(budget) | D(look-till-exit) | exit/bar | budget/bar |")
P("|---|---|---|---|---|---|")
B2 = {}
for wn, m in WIN.items():
    a = disp(st_bar12, m, G8, 8)[0]
    b = disp(st_bud12, m, G8, 8)[0]
    c_ = disp(st_exit, m, G8, 8)[0]
    B2[wn] = (c_, b)
    P("| %s | %.4f | %.4f | %.4f | **%.3f** | %.3f |" % (wn, a, b, c_, c_ / a, b / a))
P("")
B2_broken = all(B2[w][0] <= B2[w][1] for w in WIN)
P("B2 verdict: look-till-exit D <= budget D in both windows -> **%s**" % ("BROKEN" if B2_broken else "survived"))
P("")

# ---------------------------------------------------------------- B3 aligned-but-dumb clocks
P("## B3 - ATTACK: c114 §1-4 only tried MIS-aligned placebos. Here are ALIGNED but dumb ones.")
P("")
P("Every control in c114 §1-4 (shift +6h/+12h, time-reverse, US500) breaks the alignment. None of them")
P("keeps the alignment and throws away the variance detail. These four do:")
P("")
pop = cnt > 0
# (a) per-group constant dilation: 8 numbers, IS-estimated, no bin detail at all
cg = np.zeros(8, dtype=np.int64)
mi = WIN["IS 2010-2017"]
for g in range(8):
    cg[g] = int(np.median(kr12[mi & (G8 == g)]))
k_dil = np.minimum(cg[G8], L)
st_dil = st_of(k_dil, SR)
# (b) binary two-level aligned clock: 1 free parameter
med = np.median(W_cc[pop])
hiW = W_cc[pop & (W_cc > med)].mean(); loW = W_cc[pop & (W_cc <= med)].mean()
W_bin = renorm(np.where(W_cc > med, hiW, loW) * pop)
# (c) rank clock: keeps the ORDER of the 336 bins, destroys every magnitude
rk = np.zeros(NBIN); order = np.argsort(np.argsort(W_cc[pop]))
rk[pop] = (order + 1) / (pop.sum() + 1.0)
W_rank = renorm(rk)
# (d) 2-harmonic daily clock: same every weekday, no weekend/closed structure
hod = np.zeros(48)
for s in range(48):
    sel = pop & (np.arange(NBIN) % 48 == s)
    hod[s] = W_cc[sel].mean() if sel.any() else 0.0
F = np.fft.rfft(hod); F[3:] = 0
hod2 = np.maximum(np.fft.irfft(F, n=48), 1e-6)
W_h2 = renorm(np.tile(hod2, 7) * pop)
P("per-group constant dilation c_g (3h groups, median k_req(12) on IS only): " + " ".join("%02d-%02dh:%d" % (g*3, g*3+2, cg[g]) for g in range(8)))
P("binary clock levels: quiet %.4f / active %.4f (ratio %.2fx) | rank clock keeps order only | 2-harmonic clock = DC+2 daily harmonics, identical every weekday" % (loW, hiW, hiW/max(loW,1e-9)))
P("")
P("| clock | variance info retained | IS ratio | OOS ratio | <=1.15x real in BOTH? |")
P("|---|---|---|---|---|")
P("| **XAU full 336-bin variance profile (c114)** | everything | **%.3f** | **%.3f** | - |" % (REAL["IS 2010-2017"], REAL["OOS 2018-2026H1"]))
dumb = [("per-group constant dilation (8 ints)", None),
        ("binary two-level aligned", W_bin),
        ("rank-only (order kept, magnitudes destroyed)", W_rank),
        ("2 daily harmonics (no weekend structure)", W_h2)]
B3_broken = False; B3rows = {}
for nm, W in dumb:
    rr = []
    for wn, m in WIN.items():
        stv = st_dil if W is None else st_of(k_budget(W, 12), SR)
        rr.append(ratio(st_bar12, stv, m)[2])
    ok = all(rr[i] <= 1.15 * REAL[w] for i, w in enumerate(WIN))
    if ok: B3_broken = True
    B3rows[nm] = rr
    P("| %s | %s | %.3f | %.3f | %s |" % (nm, "none (8 fitted ints)" if W is None else
      ("2 levels" if nm.startswith("binary") else ("order only" if nm.startswith("rank") else "smooth daily only")),
      rr[0], rr[1], "**YES**" if ok else "no"))
P("")
P("B3 verdict: an aligned clock that throws the variance detail away matches the real one -> **%s**" %
  ("BROKEN (the 336-bin variance profile is not what is doing the work)" if B3_broken else "survived"))
P("")

# ---------------------------------------------------------------- B4 partition dependence
P("## B4 - ATTACK: the ratio is a dispersion across an ARBITRARY entry-hour partition")
P("")
P("c114 reports one partition (jh//3). The 3h boundaries at 00/03/06... are not privileged.")
P("")
parts = {"jh//3 (c114)": jh // 3, "boundary +1h": ((jh + 1) % 24) // 3, "boundary +2h": ((jh + 2) % 24) // 3}
# equal-count 8 groups by hour volume
ordh = np.argsort(-np.bincount(jh, minlength=24))
cum = np.cumsum(np.bincount(jh, minlength=24)[np.argsort(jh[:0].astype(int)) if False else np.arange(24)])
qs = np.searchsorted(cum, np.linspace(0, cum[-1], 9)[1:-1])
lab = np.zeros(24, dtype=np.int64)
for i, h in enumerate(range(24)):
    lab[h] = int(np.searchsorted(qs, h, side="left"))
parts["equal-count 8 (by hour)"] = lab[jh]
parts["4 groups of 6h"] = jh // 6
parts["12 groups of 2h"] = jh // 2
P("| partition | n groups | IS ratio | OOS ratio | OOS >= 1.00? |")
P("|---|---|---|---|---|")
B4_broken = False
for nm, gg in parts.items():
    ng = int(gg.max()) + 1
    rr = []
    for wn, m in WIN.items():
        rr.append(ratio(st_bar12, st_bud12, m, gg, ng)[2])
    if rr[1] >= 1.00: B4_broken = True
    P("| %s | %d | %.3f | **%.3f** | %s |" % (nm, ng, rr[0], rr[1], "**YES -> (R1) fires**" if rr[1] >= 1.0 else "no"))
P("")
P("B4 verdict: **%s**" % ("BROKEN" if B4_broken else "survived (sign is partition-stable)"))
P("")

# ---------------------------------------------------------------- B5 regime subsets
P("## B5 - ATTACK: regime subsets (c114 only ever split 2010-2017 / 2018-2026)")
P("")
blocks = {"2010-2013": (yr >= 2010) & (yr <= 2013), "2014-2017": (yr >= 2014) & (yr <= 2017),
          "2018-2021": (yr >= 2018) & (yr <= 2021), "2022-2026H1": yr >= 2022}
P("| block | n | D(bar) | D(budget) | **ratio** | >=1.00? |")
P("|---|---|---|---|---|---|")
B5_broken = False
for nm, m in blocks.items():
    a, b, r = ratio(st_bar12, st_bud12, m)
    if r >= 1.00: B5_broken = True
    P("| %s | %d | %.4f | %.4f | **%.3f** | %s |" % (nm, int(m.sum()), a, b, r, "**YES**" if r >= 1.0 else "no"))
P("")
P("B5 verdict: **%s**" % ("BROKEN" if B5_broken else "survived"))
P("")

# ---------------------------------------------------------------- B6 n-weighted dispersion
P("## B6 - ATTACK: D is an UNWEIGHTED sd across groups, so a 600-path group counts as much as a 3000-path one")
P("")
P("| window | D_w(bar) | D_w(budget) | **ratio (n-weighted)** | ratio (unweighted, c114) |")
P("|---|---|---|---|---|")
B6 = {}
for wn, m in WIN.items():
    a, b, r = ratio(st_bar12, st_bud12, m, weighted=True)
    B6[wn] = r
    P("| %s | %.4f | %.4f | **%.3f** | %.3f |" % (wn, a, b, r, REAL[wn]))
P("")
B6_broken = B6["OOS 2018-2026H1"] >= 0.95
P("B6 verdict: **%s**" % ("BROKEN" if B6_broken else "survived"))
P("")

# ---------------------------------------------------------------- B7 bootstrap CI
P("## B7 - ATTACK: c114 quotes the ratio as a POINT ESTIMATE with no interval anywhere")
P("")
umon = np.unique(mon)
midx = {u: np.where(mon == u)[0] for u in umon}
def boot_ratio(mask, B=800, grp=G8, ngrp=8):
    sel_m = np.unique(mon[mask]); out = np.empty(B)
    pool = [midx[u] for u in sel_m]
    for b in range(B):
        pick = RNG.integers(0, len(pool), len(pool))
        ii = np.concatenate([pool[p] for p in pick])
        ii = ii[mask[ii]]
        fs_b, fs_v, ns = [], [], []
        gg = grp[ii]
        for g in range(ngrp):
            s = gg == g
            if s.sum() > 0:
                fs_b.append(st_bar12[ii][s].mean()); fs_v.append(st_bud12[ii][s].mean())
        a = np.std(fs_b, ddof=1); c_ = np.std(fs_v, ddof=1)
        out[b] = c_ / a if a > 0 else np.nan
    return out[np.isfinite(out)]
P("Month-block bootstrap (resample calendar months with replacement, B=800), 8-group reading:")
P("")
P("| window | point | boot median | **90% CI** | P(ratio >= 1.00) | P(ratio > 0.70) |")
P("|---|---|---|---|---|---|")
B7_broken = False
for wn, m in WIN.items():
    bs = boot_ratio(m)
    lo_, hi_ = np.percentile(bs, [5, 95])
    if hi_ >= 1.00 and wn.startswith("OOS"): B7_broken = True
    P("| %s | %.3f | %.3f | **[%.3f, %.3f]** | %.3f | %.3f |" %
      (wn, REAL[wn], np.median(bs), lo_, hi_, float((bs >= 1.0).mean()), float((bs > 0.70).mean())))
P("")
P("B7 verdict: **%s**" % ("BROKEN (OOS CI contains 1.00)" if B7_broken else "survived (OOS CI excludes 1.00)"))
P("")

# ---------------------------------------------------------------- B8 doubled cost
P("## B8 - ATTACK: double the execution cost (c114 §7-5 admits zero cost was applied)")
P("")
P("`mfe` is in R, and `risk` is the per-path R denominator in USD, so a USD cost converts exactly:")
P("round-trip spread measured in c113 = 0.32 USD -> cost_R = 0.32/risk. Doubled = 0.64/risk.")
P("risk: p10 %.2f / median %.2f / p90 %.2f USD -> cost_R median %.4f (1x), %.4f (2x)" %
  (*np.percentile(risk, [10, 50, 90]), float(np.median(0.32 / risk)), float(np.median(0.64 / risk))))
P("")
P("| start threshold | IS D(bar) | IS ratio | OOS D(bar) | **OOS ratio** |")
P("|---|---|---|---|---|")
B8 = {}
for nm, thr in (("0.5R (c114)", np.full(N, 0.5)), ("0.5R + 1x cost", 0.5 + 0.32 / risk),
                ("0.5R + 2x cost", 0.5 + 0.64 / risk), ("0.5R + 4x cost", 0.5 + 1.28 / risk)):
    sb_ = st_of(k_bar(12), thr); sv_ = st_of(k_budget(W_cc, 12), thr)
    row = []
    for wn, m in WIN.items():
        a, b, r = ratio(sb_, sv_, m); row += [a, r]
    B8[nm] = row[3]
    P("| %s | %.4f | **%.3f** | %.4f | **%.3f** |" % (nm, row[0], row[1], row[2], row[3]))
P("")
B8_broken = B8["0.5R + 2x cost"] >= 0.95
P("B8 verdict: **%s**" % ("BROKEN" if B8_broken else "survived"))
P("")

# ---------------------------------------------------------------- B9 horizon artefact
P("## B9 - ATTACK: c114 §1-5 ('the effect dies by 4 hours') is the 49-bar ceiling, not the market")
P("")
P("At clock c the budget clock needs ~c/w bars. The quiet groups have w~0.25, so c=48 needs ~192 bars.")
P("The cache stores 49. The two clocks are therefore FORCED to converge as c grows - with no market content.")
P("")
P("| c | median k_req (OOS) | ceiling-bound share OOS (k_req>L) | k_req>49 share OOS | OOS ratio (c114 A3) |")
P("|---|---|---|---|---|")
a3 = {6: 0.695, 12: 0.752, 24: 0.874, 48: 0.960}
B9_broken = False
for c in (6, 12, 24, 48):
    kr = KREQ[c]
    cb = (kr > L)[mo].mean()
    if c == 48 and cb > 0.50: B9_broken = True
    P("| %d | %d | **%.1f%%** | %.1f%% | %.3f |" % (c, int(np.median(kr[mo])), 100 * cb,
      100 * float((kr[mo] > 49).mean()), a3[c]))
P("")
P("B9 verdict: **%s**" % ("BROKEN (the horizon decay is mechanical)" if B9_broken else "survived"))
P("")

# ---------------------------------------------------------------- B10 P3 independence
P("## B10 - ATTACK: is P3 independent evidence, or a restatement of P1?")
P("")
P("P3 measures sd of P(R>0 | non-starter) across groups. The non-starter SET changes with the clock, so any")
P("clock that equalises the non-start RATE across hours equalises how adversely selected the non-starters are.")
P("")
win_ = Rfin > 0
def p3sd(st, m, grp=G8, ngrp=8, minn=30):
    ns_mask = m & (~st); fs, nn = [], []
    for g in range(ngrp):
        gm = ns_mask & (grp == g)
        if gm.sum() >= minn:
            fs.append(win_[gm].mean()); nn.append(gm.sum())
    return float(np.std(fs, ddof=1)), int(ns_mask.sum())
P("| clock | variance info | IS sd | OOS sd | IS ratio | OOS ratio | <=0.85 both? |")
P("|---|---|---|---|---|---|---|")
base3 = {w: p3sd(st_bar12, m)[0] for w, m in WIN.items()}
P("| bar (baseline) | - | %.4f | %.4f | 1.000 | 1.000 | - |" % (base3["IS 2010-2017"], base3["OOS 2018-2026H1"]))
B10_broken = False
for nm, stv in (("budget (c114)", st_bud12), ("per-group constant dilation", st_dil),
                ("binary two-level", st_of(k_budget(W_bin, 12), SR)),
                ("look-till-exit (k=L)", st_exit)):
    vs = [p3sd(stv, m)[0] for m in WIN.values()]
    rr = [vs[i] / base3[w] for i, w in enumerate(WIN)]
    ok = all(x <= 0.85 for x in rr)
    if nm != "budget (c114)" and ok: B10_broken = True
    P("| %s | %s | %.4f | %.4f | **%.3f** | **%.3f** | %s |" % (nm,
      "full" if nm.startswith("budget") else ("8 ints" if nm.startswith("per-group") else
      ("2 levels" if nm.startswith("binary") else "NONE")), vs[0], vs[1], rr[0], rr[1],
      "**YES**" if ok else "no"))
P("")
P("B10 verdict: **%s**" % ("BROKEN (P3 is not independent evidence for a VARIANCE clock)" if B10_broken else "survived"))
P("")

# ---------------------------------------------------------------- family size
P("## multiple testing - the size of the specification family actually explored")
P("")
cells = []
for nm, gg in parts.items():
    for wn, m in WIN.items():
        cells.append(ratio(st_bar12, st_bud12, m, gg, int(gg.max()) + 1)[2])
for nm in B3rows: cells += B3rows[nm]
cells = np.array([c for c in cells if np.isfinite(c)])
P("ratio cells computed in this file (partitions x windows + dumb clocks x windows): n=%d, median %.3f, min %.3f, max %.3f, share >= 1.00 = %.1f%%"
  % (len(cells), float(np.median(cells)), float(cells.min()), float(cells.max()), 100 * float((cells >= 1).mean())))
P("c114 pre-registered 3 predictions and reported 2 hits; P1 (the main one) MISSED at the prereg-mandated 8 groups.")
P("")

# ---------------------------------------------------------------- summary
P("## VERDICT TABLE")
P("")
V = {"B1 cache ceiling / censoring": B1_broken, "B2 look-till-exit clock": B2_broken,
     "B3 aligned-but-dumb clocks": B3_broken, "B4 partition dependence": B4_broken,
     "B5 regime subsets": B5_broken, "B6 n-weighted D": B6_broken,
     "B7 bootstrap CI": B7_broken, "B8 doubled cost": B8_broken,
     "B9 horizon artefact": B9_broken, "B10 P3 independence": B10_broken}
P("| attack | result |")
P("|---|---|")
for k, v in V.items():
    P("| %s | %s |" % (k, "**BROKEN**" if v else "survived"))
P("")
P("hits %d / %d" % (sum(V.values()), len(V)))
P("")
P("runtime %.1f s" % (time.time() - T0))

open(os.path.join(BASE, "data", "rf114_break_result.md"), "w", encoding="utf-8").write("\n".join(OUT))
json.dump({"replication_ok": bool(rep_ok), "real_ratio": REAL, "resolved_only_ratio": B1r,
           "unresolved_share_OOS": float(ceil12[mo].mean()),
           "dumb_clocks": B3rows, "nweighted": B6, "verdicts": {k: bool(v) for k, v in V.items()},
           "runtime_s": round(time.time() - T0, 1)},
          open(os.path.join(BASE, "data", "rf114_break.json"), "w"), indent=1)
print("WROTE data/rf114_break_result.md + .json")
