# -*- coding: utf-8 -*-
"""
rf105e - ATTACK A4 (pre-registered in data/rf105_prereg.md section 5; the prereg called this file
rf105d_inference_cost.py - renamed because rf105d became the self-check of rf105c).

A4-1  c105a's published z is (year mean G) / (BINOMIAL null sd). That null sd ignores the year-to-year
      heterogeneity c105a itself measured (year_sd / null_sd = 3.1-6.8). Replace it with the
      year-level t and Holm-correct the 30 cells (3 markets x 2 windows x 5 horizons).
A4-2  the decay c105a self-registered: OLS trend on the 17 annual G values, and the 2021-26H1
      subwindow on its own.
A4-3  cost. The gross tradable value of the Q5 reversal, E[-sign(r_t)*r_{t+1} | Q5] in bp per bar,
      against the live broker spread (spread_log.jsonl, READ ONLY).

Read-only. Existing npz + read-only read of the production spread log. No new scan/cache. No MT5.
"""
import json, math, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LIVE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # ...\live\AUREL_RESEARCH
LIVE = os.path.dirname(LIVE)                                               # ...\live
out = []
def P(s=""):
    out.append(str(s)); print(s)

# ---- Student-t two-sided p via the regularised incomplete beta (no scipy dependency) ----------
def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3e-16, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0; dd = 1.0 - qab * x / qap
    if abs(dd) < FPMIN: dd = FPMIN
    dd = 1.0 / dd; h = dd
    for mm in range(1, MAXIT + 1):
        m2 = 2 * mm
        aa = mm * (b - mm) * x / ((qam + m2) * (a + m2))
        dd = 1.0 + aa * dd
        if abs(dd) < FPMIN: dd = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        dd = 1.0 / dd; h *= dd * c
        aa = -(a + mm) * (qab + mm) * x / ((a + m2) * (qap + m2))
        dd = 1.0 + aa * dd
        if abs(dd) < FPMIN: dd = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        dd = 1.0 / dd; de = dd * c; h *= de
        if abs(de - 1.0) < EPS: break
    return h

def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lb = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    return math.exp(lb) * betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else \
        1.0 - math.exp(lb) * betacf(b, a, 1 - x) / b

def t_p(t, df):
    if not np.isfinite(t) or df <= 0: return float("nan")
    return float(betai(0.5 * df, 0.5, df / (df + t * t)))

# ---- data -------------------------------------------------------------------------------------
MK = ("XAU", "US500", "US100")
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))
HS = (1, 2, 3, 6, 12)
MINY = 2000
CACHE = {}
for sym in MK:
    z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); c = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    CACHE[sym] = dict(yr=ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970,
                      dow=((ts // 86400 + 4) % 7).astype(np.int64), r=r,
                      live=np.isfinite(r) & (np.abs(r) > 0))
    del z, ts, c

def pairs(sym, h):
    d = CACHE[sym]
    live, dow = d["live"], d["dow"]
    ok = np.zeros(len(live), bool)
    ok[:-h] = live[:-h] & live[h:] & (dow[:-h] >= 1) & (dow[:-h] <= 5) & (dow[h:] >= 1) & (dow[h:] <= 5)
    return np.flatnonzero(ok)

def per_year_G(sym, h, a, b_, quint=(0, 4)):
    d = CACHE[sym]; yr, r = d["yr"], d["r"]
    idx = pairs(sym, h); idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
    gs, ys = [], []
    for y in sorted(set(yr[idx].tolist())):
        j = idx[yr[idx] == y]
        if len(j) < MINY: continue
        x, xn = r[j], r[j + h]
        q = np.quantile(np.abs(x), [.2, .4, .6, .8])
        lab = np.searchsorted(q, np.abs(x), side="right")
        rv = (np.sign(x) != np.sign(xn)).astype(float)
        gs.append(float(rv[lab == quint[1]].mean() - rv[lab == quint[0]].mean())); ys.append(y)
    return np.array(ys), np.array(gs)

P("# rf105e - ATTACK A4: inference and cost")
P("")

# ---- A4-1 -------------------------------------------------------------------------------------
P("## A4-1  year-level t in place of c105a's binomial z, Holm over all 30 cells")
P("")
P("c105a's z = year mean / BINOMIAL null sd. c105a also reported year_sd/null_sd = 3.1-6.8, i.e.")
P("the binomial sd understates the real dispersion 3-7x, so that z is not a test of the year mean.")
P("")
cells = []
for sym in MK:
    for wn, a, b_ in WIN:
        for h in HS:
            ys, gs = per_year_G(sym, h, a, b_)
            if len(gs) < 3: continue
            mu = float(gs.mean()); se = float(gs.std(ddof=1) / np.sqrt(len(gs)))
            t = mu / se if se > 0 else float("nan")
            cells.append(dict(cell=f"{sym}|{wn}|h={h}", sym=sym, win=wn, h=h, years=len(gs),
                              G=mu, se=se, t=t, df=len(gs) - 1, p=t_p(t, len(gs) - 1)))
ps = np.array([c["p"] for c in cells])
order = np.argsort(ps)
mcount = len(cells)
holm = np.zeros(mcount); run = 0.0
for rank, i in enumerate(order):
    v = min(1.0, (mcount - rank) * ps[i]); run = max(run, v); holm[i] = run
for i, c in enumerate(cells):
    c["p_holm"] = float(holm[i]); c["holm_sig_5pct"] = bool(holm[i] < 0.05)
P(f"| cell | years | G | year se | **year t** | p | **Holm p (m={mcount})** | survives 5% |")
P("|---|---|---|---|---|---|---|---|")
for c in cells:
    P(f"| {c['cell']} | {c['years']} | {c['G']:+.4f} | {c['se']:.4f} | **{c['t']:+.2f}** | "
      f"{c['p']:.2e} | **{c['p_holm']:.3f}** | {'YES' if c['holm_sig_5pct'] else 'no'} |")
P("")
P(f"[A4-1 {time.time()-T0:.1f}s]")
P("")

# ---- A4-2 -------------------------------------------------------------------------------------
P("## A4-2  the decay c105a self-registered, tested")
P("")
ys_all, gs_all = [], []
for wn, a, b_ in WIN:
    y, g = per_year_G("XAU", 1, a, b_)
    ys_all.append(y); gs_all.append(g)
ys = np.concatenate(ys_all); gs = np.concatenate(gs_all)
o = np.argsort(ys); ys, gs = ys[o], gs[o]
X = np.column_stack([np.ones(len(ys)), ys - ys.mean()])
bb = np.linalg.lstsq(X, gs, rcond=None)[0]
resid = gs - X @ bb
s2 = float(resid @ resid / (len(ys) - 2))
covb = s2 * np.linalg.inv(X.T @ X)
t_slope = float(bb[1] / math.sqrt(covb[1, 1]))
P(f"XAU annual G, {int(ys[0])}-{int(ys[-1])} ({len(ys)} years): " + " ".join(f"{int(a)}:{b:+.4f}" for a, b in zip(ys, gs)))
P("")
P(f"- OLS trend slope = **{bb[1]:+.5f} / year**, t = **{t_slope:+.2f}** (df {len(ys)-2}), "
  f"p = {t_p(t_slope, len(ys)-2):.4f}")
sub = {}
for nm, lo, hi in (("2010-2020", 2010, 2020), ("2021-2026H1", 2021, 2026), ("2024-2026H1", 2024, 2026)):
    s = (ys >= lo) & (ys <= hi); v = gs[s]
    mu = float(v.mean()); se = float(v.std(ddof=1) / np.sqrt(len(v)))
    sub[nm] = dict(n=int(len(v)), G=mu, se=se, ci=[mu - 1.96 * se, mu + 1.96 * se],
                   t=float(mu / se), p=t_p(mu / se, len(v) - 1))
    P(f"- **{nm}**: n={len(v)} years, G = **{mu:+.4f}**, year 95% CI [{mu-1.96*se:+.4f},{mu+1.96*se:+.4f}], "
      f"t = **{mu/se:+.2f}** (df {len(v)-1}), p = {t_p(mu/se, len(v)-1):.4f}")
P("")

# ---- A4-3 -------------------------------------------------------------------------------------
P("## A4-3  cost: what is the Q5 reversal worth in bp?")
P("")
P("payoff of one counter-trend bar = -sign(r_t) * r_{t+1}, in bp. Entering at close t and leaving at")
P("close t+1 crosses the spread once in and once out = 1x the quoted spread; the pre-registered")
P("cost-doubling line is 2x.")
P("")
pay = {}
d = CACHE["XAU"]; yr, r = d["yr"], d["r"]
idx = pairs("XAU", 1)
rows = {}
for wn, a, b_ in (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099),
                  ("recent 2021+", 2021, 2099), ("2024+", 2024, 2099)):
    jj = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
    peryr = {k: [] for k in range(5)}
    for y in sorted(set(yr[jj].tolist())):
        j = jj[yr[jj] == y]
        if len(j) < MINY: continue
        x, xn = r[j], r[j + 1]
        q = np.quantile(np.abs(x), [.2, .4, .6, .8])
        lab = np.searchsorted(q, np.abs(x), side="right")
        pv = -np.sign(x) * xn * 1e4
        for k in range(5): peryr[k].append(float(pv[lab == k].mean()))
    rows[wn] = {}
    for k in range(5):
        v = np.array(peryr[k]); mu = float(v.mean()); se = float(v.std(ddof=1) / np.sqrt(len(v)))
        rows[wn][f"Q{k+1}"] = dict(n_years=len(v), bp=mu, se=se, t=float(mu / se) if se > 0 else float("nan"))
P("| window | years | Q1 bp | Q3 bp | **Q5 bp/bar** | year se | t |")
P("|---|---|---|---|---|---|---|")
for wn, v in rows.items():
    q5 = v["Q5"]
    P(f"| {wn} | {q5['n_years']} | {v['Q1']['bp']:+.3f} | {v['Q3']['bp']:+.3f} | "
      f"**{q5['bp']:+.3f}** | {q5['se']:.3f} | {q5['t']:+.2f} |")
pay = rows
P("")

# live spread, READ ONLY
sp = []
try:
    with open(os.path.join(LIVE, "spread_log.jsonl"), "r", encoding="utf-8", errors="ignore") as f:
        for ln in f:
            if '"spread_pt"' not in ln: continue
            try:
                o_ = json.loads(ln)
                if o_.get("bid", 0) > 0 and o_.get("spread_pt") is not None:
                    sp.append(1e4 * float(o_["spread_pt"]) / float(o_["bid"]))
            except Exception:
                continue
    sp = np.array(sp)
    spread_bp = float(np.median(sp)); spread_p90 = float(np.percentile(sp, 90))
    P(f"- live broker spread (spread_log.jsonl, {len(sp):,} ticks, read-only): median **{spread_bp:.3f} bp**, "
      f"p90 {spread_p90:.3f} bp")
except Exception as e:
    spread_bp, spread_p90 = float("nan"), float("nan")
    P(f"- spread log unreadable ({type(e).__name__}) - cost line left open")
if np.isfinite(spread_bp):
    for wn in ("OOS >=2018", "recent 2021+", "2024+"):
        q5 = pay[wn]["Q5"]["bp"]
        P(f"- **{wn}**: Q5 gross {q5:+.3f} bp vs 1x spread {spread_bp:.3f} bp "
          f"=> net **{q5-spread_bp:+.3f} bp**; vs 2x {2*spread_bp:.3f} bp => net **{q5-2*spread_bp:+.3f} bp**")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(runtime_s=round(time.time() - T0, 1), prereg="data/rf105_prereg.md"),
               holm=cells, annual=dict(years=[int(a) for a in ys], G=[float(b) for b in gs],
                                       slope=float(bb[1]), t_slope=t_slope, sub=sub),
               payoff=pay, spread_bp=spread_bp, spread_p90_bp=spread_p90),
          open(os.path.join(D, "rf105e_inference_cost.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf105e_inference_cost_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/rf105e_inference_cost_result.md / .json")
