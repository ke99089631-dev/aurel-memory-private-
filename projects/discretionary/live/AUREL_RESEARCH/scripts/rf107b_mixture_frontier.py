# -*- coding: utf-8 -*-
"""
rf107b - K-R3. Run cycle107's OWN registered escape hatch (§5 / H107-A) instead of deferring it.

cycle107 §5 says: "私が棄却したのは『一様な単一尺度の符号過程』であって、『符号構造』ではない。混合を
1 つも試していない。" and predicts that a mixture (fraction f of windows carrying the structure,
the rest iid) dissolves the 1-7 contradiction, because zeta is driven by the left tail of log range
while rev(h) is a pooled mean.

This runs the mixture on both families:
  - lag-1 family: inside selected day blocks, p_v = clip(0.5 + A(2-v)/2) by state quintile;
    outside, p = 0.5. (A true mixture of lag-1 chains - still one lag-1 chain overall.)
  - block family: inside selected day blocks, block-balanced signs at scale B=32; outside, iid.
Selection of the carrying days: (a) uniformly at random, (b) the lowest-Vbar days (predetermined,
backward-looking, so no look-ahead).

NOT RUN, and registered as a defect in H107-A as written: selecting the carrying windows by realised
log range. That conditions on the regression's own dependent variable; a success would prove nothing.

Pre-registered in data/rf107_prereg.md (K-R3) before any number was seen.
Read-only. Existing npz only. NO new M5 scan, NO new path cache. No MT5. No R, no orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(7010702)
STEP, LW, GP = 17, 274, 15
WW = LW + GP - 1
ND = 3
HS = (1, 2, 4, 12)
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

def prep():
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
    c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
    dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
    act = (mag > 0).astype(float)
    S = roll_sum(mag, LW); N = roll_sum(act, LW)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    WK = roll_sum(((dow == 0) | (dow == 6)).astype(float), LW)
    pos = np.arange(WW + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); day = (t // 86400).astype(np.int64)
    j = pos - GP
    V = S[j] / LW; PHI = N[j] / LW; price = c[pos]; wkf = WK[j] / LW
    base = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & (wkf <= 0.0)
    return dict(c=c, ts=ts, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, Vbar=S / LW,
                yrb=ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970,
                dayb=(ts // 86400).astype(np.int64), wkend=(dow == 0) | (dow == 6))

def rng_of(level, pos):
    r = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - WW)[:, None] + np.arange(LW)[None, :]
        blk = level[ix]; r[s:e] = blk.max(1) - blk.min(1)
    return r

d = prep()
mag, dc = d["mag"], d["dc"]
nz = mag > 0; nzi = np.flatnonzero(nz)
LO, HI, WN = 2018, 2026, "OOS 2018-2026H1"
m = d["base"] & (d["yr"] >= LO) & (d["yr"] <= HI)
sel = nz & (d["yrb"] >= LO) & (d["yrb"] <= HI) & np.isfinite(d["Vbar"]) & (~d["wkend"])

TR = json.load(open(os.path.join(D, "c107b_state_transplant.json")))["windows"][WN]
FP = json.load(open(os.path.join(D, "c107a_state_footprint.json")))["windows"][WN]
MU_IID, Z_REAL, GAP = TR["mu_iid"], TR["zeta_real"], TR["gap_real"]
qv = np.array(FP["state_cuts"])
lv = np.searchsorted(qv, np.nan_to_num(d["Vbar"], nan=-1.0), side="right")
lv_nz = lv[nzi]

def fit(RG):
    ok = m & np.isfinite(RG) & (RG > 0)
    Y = np.log(RG[ok] / d["price"][ok]); g = d["yr"][ok] * 100 + d["hr"][ok]
    b, V, G = ols_cluster(demean(Y, g),
                          np.column_stack([demean(np.log(d["V"][ok]), g),
                                           demean(np.log(d["PHI"][ok]), g),
                                           demean(np.log(d["price"][ok]), g)]), d["day"][ok])
    return float(1.0 + b[2] / b[1])

IDX = {}
for h in HS:
    ok = np.zeros(len(mag), bool); ok[:-h] = sel[:-h] & nz[h:]
    IDX[h] = np.flatnonzero(ok)
def revs(s):
    return {h: float((s[IDX[h]] != s[IDX[h] + h]).mean()) for h in HS}

# ---- day-block carrier selection (predetermined, backward-looking only) -------------------
days_nz = d["dayb"][nzi]
udays = np.unique(d["dayb"][sel])
day_V = {}
for u in udays:
    pass
# mean Vbar per day, computed from the backward-looking Vbar (no future information)
dsel = d["dayb"][sel]; vsel = d["Vbar"][sel]
ud2, inv2 = np.unique(dsel, return_inverse=True)
dmean = np.bincount(inv2, weights=vsel) / np.bincount(inv2)
order_lowV = ud2[np.argsort(dmean)]

def carrier_mask(f, mode, r):
    k = max(int(round(f * len(ud2))), 1)
    chosen = (r.choice(ud2, size=k, replace=False) if mode == "random" else order_lowV[:k])
    cs = np.zeros(int(days_nz.max()) + 2, bool); cs[chosen] = True
    return cs[days_nz]           # boolean over nzi

def mix_lag1(f, A, mode, r):
    car = carrier_mask(f, mode, r)
    pv = np.clip(0.5 + A * (2 - np.arange(5)) / 2.0, 0.01, 0.99)
    pr = np.empty(len(nzi)); pr[0] = 0.0
    pr[1:] = np.where(car[1:], pv[lv_nz[:-1]], 0.5)
    mult = np.where(r.random(len(nzi)) < pr, -1.0, 1.0)
    s = np.zeros(len(mag)); s[nzi] = np.cumprod(mult)
    return s, float(car.mean())

def mix_block(f, B, mode, r):
    car = carrier_mask(f, mode, r)
    v = np.where(r.random(len(nzi)) < 0.5, -1.0, 1.0)          # iid everywhere
    ci = np.flatnonzero(car)
    if len(ci):
        blk = np.arange(len(ci)) // B
        o = np.argsort(blk.astype(np.float64) + r.random(len(ci)), kind="stable")
        cnt = np.bincount(blk); start = np.r_[0, np.cumsum(cnt)[:-1]]
        bv = np.where((np.arange(len(ci)) - start[blk]) < (cnt[blk] // 2), 1.0, -1.0)
        v[ci[o]] = bv
    s = np.zeros(len(mag)); s[nzi] = v
    return s, float(car.mean())

P("# rf107b - K-R3: the mixture escape hatch that cycle107 §5 registered but did not run")
P("")
P(f"All arms on **{WN}** (n windows {int(m.sum()):,}), |step| bit-identical, seed 7010702, {ND} draws.")
P(f"Reference: iid null **{MU_IID:+.4f}**, REAL **{Z_REAL:+.4f}**, required displacement "
  f"**{GAP:.4f}**. REAL rev: 1 -> 0.5138, 2 -> 0.5058 (rf107a 90% CI [0.5047, 0.5068]).")
P("")
P("Pre-registered breaks: (i) c107 §9 BREAKS if a cell reaches >=100% of the gap with "
  "rev(2) >= 0.4985; (ii) c107 §5's escape BREAKS if no cell reaching >=80% of the gap keeps "
  "rev(2) >= 0.4990.")
P("")

RES = {}
for mode in ("random", "lowV"):
    P(f"## Carrier days selected: **{mode}**")
    P("")
    P("| family | f (days) | share of bars | A or B | zeta (mean of 3) | displacement | **% of gap** | rev(1) | **rev(2)** | rev(4) | rev(12) |")
    P("|---|---|---|---|---|---|---|---|---|---|---|")
    for f in (0.1, 0.2, 0.3, 0.5):
        for A in (0.25, 0.50, 1.00):
            zz, rr, sh = [], [], []
            for _ in range(ND):
                s, fb = mix_lag1(f, A, mode, rng); sh.append(fb)
                zz.append(fit(rng_of(np.cumsum(mag * s), d["pos"]))); rr.append(revs(s))
            zm = float(np.mean(zz)); disp = MU_IID - zm
            rm = {h: float(np.mean([x[h] for x in rr])) for h in HS}
            RES[f"lag1|{mode}|f={f}|A={A}"] = dict(zeta=zm, zsd=float(np.std(zz, ddof=1)),
                                                   disp=float(disp), pct=float(100 * disp / GAP),
                                                   rev={str(h): rm[h] for h in HS},
                                                   bar_share=float(np.mean(sh)))
            P(f"| lag-1 | {f:.1f} | {np.mean(sh):.3f} | A={A:.2f} | {zm:+.4f} | {disp:+.4f} | "
              f"**{100*disp/GAP:.0f}%** | {rm[1]:.4f} | **{rm[2]:.4f}** | {rm[4]:.4f} | {rm[12]:.4f} |")
        zz, rr, sh = [], [], []
        for _ in range(ND):
            s, fb = mix_block(f, 32, mode, rng); sh.append(fb)
            zz.append(fit(rng_of(np.cumsum(mag * s), d["pos"]))); rr.append(revs(s))
        zm = float(np.mean(zz)); disp = MU_IID - zm
        rm = {h: float(np.mean([x[h] for x in rr])) for h in HS}
        RES[f"block|{mode}|f={f}|B=32"] = dict(zeta=zm, zsd=float(np.std(zz, ddof=1)),
                                               disp=float(disp), pct=float(100 * disp / GAP),
                                               rev={str(h): rm[h] for h in HS},
                                               bar_share=float(np.mean(sh)))
        P(f"| block | {f:.1f} | {np.mean(sh):.3f} | B=32 | {zm:+.4f} | {disp:+.4f} | "
          f"**{100*disp/GAP:.0f}%** | {rm[1]:.4f} | **{rm[2]:.4f}** | {rm[4]:.4f} | {rm[12]:.4f} |")
    P("")
    P(f"[{time.time()-T0:.1f}s]")
    P("")

P("## Verdicts against the pre-registered break conditions")
P("")
hit9 = [k for k, v in RES.items() if v["pct"] >= 100.0 and v["rev"]["2"] >= 0.4985]
l1_80 = {k: v for k, v in RES.items() if k.startswith("lag1") and v["pct"] >= 80.0}
l1_keep = [k for k, v in l1_80.items() if v["rev"]["2"] >= 0.4990]
bl_80 = {k: v for k, v in RES.items() if k.startswith("block") and v["pct"] >= 80.0}
bl_keep = [k for k, v in bl_80.items() if v["rev"]["2"] >= 0.4990]
P(f"- **K-R3 (i) - does the mixture rescue the lag-1 class from c107 §9?** cells reaching >=100% of "
  f"the gap with rev(2) >= 0.4985: **{len(hit9)}** {sorted(hit9) if hit9 else ''}")
P(f"- **K-R3 (ii) - lag-1 family**: {len(l1_80)} cells reach >=80% of the gap; of those, "
  f"**{len(l1_keep)}** keep rev(2) >= 0.4990 {sorted(l1_keep) if l1_keep else ''}")
P(f"- **block family**: {len(bl_80)} cells reach >=80% of the gap; of those, **{len(bl_keep)}** keep "
  f"rev(2) >= 0.4990 {sorted(bl_keep) if bl_keep else ''}")
P("")
P("### Efficiency: displacement bought per unit of even-h dip (the quantity §5 claims mixing improves)")
P("")
P("| family | mode | f | best A/B | % of gap | 0.5 - rev(2) | **% of gap per 0.001 of dip** |")
P("|---|---|---|---|---|---|---|")
EFF = {}
for fam in ("lag1", "block"):
    for mode in ("random", "lowV"):
        for f in (0.1, 0.2, 0.3, 0.5):
            cand = {k: v for k, v in RES.items() if k.startswith(f"{fam}|{mode}|f={f}")}
            k = max(cand, key=lambda x: cand[x]["pct"])
            v = cand[k]; dip = 0.5 - v["rev"]["2"]
            eff = v["pct"] / (dip / 0.001) if dip > 1e-6 else float("inf")
            EFF[k] = dict(pct=v["pct"], dip=float(dip), eff=float(eff))
            P(f"| {fam} | {mode} | {f:.1f} | {k.split('|')[-1]} | {v['pct']:.0f}% | {dip:+.4f} | "
              f"**{eff:.1f}**" + ("(no dip)" if dip <= 1e-6 else "") + " |")
P("")
P("REAL gold buys 100% of the gap at a dip of **-0.0058** (rev(2)=0.5058 is ABOVE 0.5), i.e. the real "
  "series pays a NEGATIVE dip - no lag-1 mixture can be on that side of zero at any f.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(L=LW, GAP=GP, STEP=STEP, ND=ND, seed=7010702, window=WN,
                         mu_iid=MU_IID, zeta_real=Z_REAL, gap_required=GAP, horizons=list(HS),
                         prereg="data/rf107_prereg.md", runtime_s=round(time.time() - T0, 1),
                         not_run="range-quantile carrier selection (circular: conditions on Y)"),
               cells=RES, efficiency=EFF,
               kr3_break_c107_s9=bool(len(hit9) > 0),
               kr3_break_c107_s5_lag1=bool(len(l1_80) > 0 and len(l1_keep) == 0)),
          open(os.path.join(D, "rf107b_mixture_frontier.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf107b_mixture_frontier_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf107b_mixture_frontier_result.md / .json")
