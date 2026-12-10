# -*- coding: utf-8 -*-
"""
c102b - three cheap audits that the main c102 run made necessary.

(a) RECONCILE cycle101's DATA_MAP claim "US500/US100 US-cash activity = 0.64-0.73 (stable)".
    c102 measures 0.86-0.91 for UTC14-20 on WEEKDAYS, 2018+. Hypothesis: cycle101 did not
    filter weekends, and 0.90 * 5/7 = 0.64. Test it by computing both ways.
(b) APPLES-TO-APPLES identification metric: within-(year x hour) variance share of log phi
    for GOLD at its setup points, computed exactly as c102 computes it for the indices.
    (c101 only reported "99.5% of (log phi)^2 in JST6-9", which is a different statistic.)
(c) STRICTEST identified estimate: b_phi inside US cash hours WITH (year x hour) FE.

Read-only, existing caches only.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(102002)
out = []
def P(s=""):
    out.append(str(s)); print(s)

def within_share(v, cell):
    u, ci = np.unique(cell, return_inverse=True)
    mu = np.bincount(ci, weights=v, minlength=len(u)) / np.bincount(ci, minlength=len(u))
    return float(np.var(v - mu[ci]) / max(np.var(v), 1e-12))

def demean(v, g, ng):
    s = np.bincount(g, weights=v, minlength=ng); c = np.bincount(g, minlength=ng).astype(float)
    c[c == 0] = 1.0
    return v - (s / c)[g]

def ols_fe(Y, X, g):
    u, gi = np.unique(g, return_inverse=True); ng = len(u)
    Yd = demean(Y, gi, ng)
    Xd = np.column_stack([demean(X[:, j], gi, ng) for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(Xd, Yd, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

res = {}
P("# c102b - identification audit (three cheap checks forced by the c102 run)")
P("")

# ---------- (a) reconcile cycle101's index cash-activity number ----------
P("## (a) Reconciling cycle101's DATA_MAP line: 'US500/US100 US-cash activity 0.64-0.73, stable'")
P("")
P("| market | years | UTC14-20 weekdays ONLY | UTC14-20 incl. weekends | ratio | 5/7 = 0.714 |")
P("|---|---|---|---|---|---|")
rec = {}
for sym in ("US500", "US100"):
    z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); c = z["close"].astype(np.float64)
    act = (np.abs(np.r_[0.0, np.diff(c)]) > 0).astype(np.float64)
    hr = ((ts // 3600) % 24).astype(np.int64)
    wd = ((ts // 86400 + 3) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    for lab, m0 in (("2021-2026", yr >= 2021), ("2018-2026", yr >= 2018), ("2012-2017", (yr >= 2012) & (yr <= 2017))):
        cash = m0 & (hr >= 14) & (hr <= 20)
        a_wd = float(act[cash & (wd < 5)].mean()); a_all = float(act[cash].mean())
        rec[f"{sym}|{lab}"] = dict(weekday_only=a_wd, incl_weekend=a_all, ratio=a_all / a_wd)
        P(f"| {sym} | {lab} | {a_wd:.3f} | **{a_all:.3f}** | {a_all/a_wd:.3f} | 0.714 |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# ---------- (b) gold's within-(year x hour) variance share of log phi ----------
P("## (b) Apples-to-apples identification metric: within-(year x hour) variance share of log phi")
P("")
z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)
s14, n14 = roll_sum(tr, 14), roll_sum(act, 14)
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
gyr = np.array([int(t["year"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
gATR = s14[ii] / 14.0; gPHI = n14[ii] / 14.0
ghr = ((cts // 3600) % 24).astype(np.int64)
ok = np.isfinite(gATR) & (gATR > 0) & (gPHI > 0)
gPHI, gyr, ghr = gPHI[ok], gyr[ok], ghr[ok]
glph = np.log(gPHI)
gw = {}
for lab, m in (("gold 2010-2017", gyr <= 2017), ("gold 2018-26H1", gyr >= 2018), ("gold 16y", np.ones(len(gyr), bool))):
    gw[lab] = dict(n=int(m.sum()), sd=float(glph[m].std()), phi1=float((gPHI[m] == 1).mean()),
                   within=within_share(glph[m], gyr[m] * 24 + ghr[m]))
P("| sample | n | phi=1 share | sd(log phi) | **within (yr x hr) var share** |")
P("|---|---|---|---|---|")
for lab, v in gw.items():
    P(f"| {lab} | {v['n']:,} | {v['phi1']:.3f} | {v['sd']:.4f} | **{v['within']:.4f}** |")
P("| US500 2018-2021 (c102) | 15,103 | 0.560 | 0.3480 | **0.522** |")
P("| US500 2022-26H1 (c102) | 18,312 | 0.846 | 0.3307 | **0.489** |")
P("| US100 2018-2021 (c102) | 16,310 | 0.862 | 0.3389 | **0.510** |")
P("| US100 2022-26H1 (c102) | 18,726 | 0.905 | 0.3295 | **0.483** |")
P("")
P("Identified variation of log phi = within-share x var(log phi):")
P("")
P("| sample | var(log phi) | within share | **identified var** | vs gold 16y |")
P("|---|---|---|---|---|")
g16 = gw["gold 16y"]["sd"] ** 2 * gw["gold 16y"]["within"]
rows_iv = {}
for lab, v in gw.items():
    iv = v["sd"] ** 2 * v["within"]; rows_iv[lab] = iv
    P(f"| {lab} | {v['sd']**2:.5f} | {v['within']:.4f} | **{iv:.5f}** | {iv/g16:.1f}x |")
for lab, sd, wsh in (("US500 2018-2021", .3480, .522), ("US500 2022-26H1", .3307, .489),
                     ("US100 2018-2021", .3389, .510), ("US100 2022-26H1", .3295, .483)):
    iv = sd ** 2 * wsh; rows_iv[lab] = iv
    P(f"| {lab} | {sd**2:.5f} | {wsh:.4f} | **{iv:.5f}** | **{iv/g16:.1f}x** |")
P("")
P(f"t={time.time()-T0:.1f}s")
P("")

# ---------- (c) strictest identified estimate: US cash hours + (year x hour) FE ----------
P("## (c) Strictest identified estimate: US cash hours (UTC14-20, weekdays) WITH (year x hour) FE")
P("")
P("| market | window | n | bA | **b_phi** | boot se | 95% CI | b_phi / bA |")
P("|---|---|---|---|---|---|---|---|")
STEP, W_ATR, W_Y, GAP = 17, 14, 288, 15
strict = {}
for sym in ("US500", "US100"):
    z = np.load(os.path.join(D, "macro", f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); c = z["close"].astype(np.float64)
    r = np.abs(np.r_[0.0, np.diff(c)]); a = (r > 0).astype(np.float64)
    S14, N14 = roll_sum(r, W_ATR), roll_sum(a, W_ATR)
    pos = np.arange(W_Y + 2, len(c), STEP)
    t = ts[pos]
    yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    hr = ((t // 3600) % 24).astype(np.int64); wd = ((t // 86400 + 3) % 7).astype(np.int64)
    day = (t // 86400).astype(np.int64)
    V = S14[pos] / W_ATR; PHI = N14[pos] / W_ATR; price = c[pos]
    L = W_Y - GAP + 1; RNG = np.full(len(pos), np.nan)
    for s in range(0, len(pos), 20000):
        e = min(s + 20000, len(pos)); ix = (pos[s:e] - W_Y)[:, None] + np.arange(L)[None, :]
        blk = c[ix]; RNG[s:e] = blk.max(1) - blk.min(1)
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (yr >= 2018) \
         & (hr >= 14) & (hr <= 20) & (wd < 5)
    Y = np.log(RNG[ok] / price[ok]); LV = np.log(V[ok]); LPH = np.log(PHI[ok])
    LA = LV - LPH; LP = np.log(price[ok]); yk = yr[ok]; hk = hr[ok]; dk = day[ok]
    for lab, m in (("IS 2018-2021", yk <= 2021), ("OOS 2022-26H1", yk >= 2022)):
        X = np.column_stack([LA[m], LPH[m], LP[m]]); g = yk[m] * 24 + hk[m]
        b = ols_fe(Y[m], X, g)
        db = DayBoot(dk[m]); v = []
        for _ in range(150):
            idx = db.draw()
            try: v.append(ols_fe(Y[m][idx], X[idx], g[idx])[1])
            except Exception: pass
        v = np.array(v); lo, hi = np.quantile(v, .025), np.quantile(v, .975)
        strict[f"{sym}|{lab}"] = dict(n=int(m.sum()), bA=float(b[0]), bphi=float(b[1]),
                                      se=float(v.std(ddof=1)), lo=float(lo), hi=float(hi))
        P(f"| {sym} | {lab} | {m.sum():,} | {b[0]:+.4f} | **{b[1]:+.4f}** | {v.std(ddof=1):.4f} | "
          f"[{lo:+.4f}, {hi:+.4f}] | {b[1]/b[0]:+.3f} |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")

json.dump(dict(reconcile=rec, gold_within=gw, identified_var=rows_iv, strict=strict,
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "c102b_identification_audit.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c102b_identification_audit_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c102b_identification_audit_result.md / .json")
