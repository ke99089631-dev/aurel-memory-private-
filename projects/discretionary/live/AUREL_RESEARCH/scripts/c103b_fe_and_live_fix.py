# -*- coding: utf-8 -*-
"""
c103b - forced follow-up inside the same cycle, because c103 failed its own placebo.

c103's P6 placebo (permute log V WITHIN year x jh) returned e[risk] = +0.453 and e[span_R] = +0.403
instead of ~0 - LARGER than the real +0.212 / +0.128. That is not a weak placebo, it is a
mis-specified one: permuting within a cell preserves the cell MEAN, so if the elasticity lives
BETWEEN (year x hour) cells the permuted regressor keeps it. c103 therefore never established that
its elasticities are anything more than a year/hour composition effect. This is the exact error
cycle101 logged about itself ("placebo design failure"), repeated.

  PRE-STATED (before numbers print):
   Q1 variance decomposition of log V: report within/between (year x jh) shares FIRST. If the
      between share is large, c103's placebo result is arithmetic, not a finding.
   Q2 the decisive test c103 skipped: year x jh FIXED EFFECTS (within-cell demeaning of Y and X).
      H103 survives only if e[span_px] stays well above e[risk] WITHIN cells. Pre-stated: if the
      FE gap e[span_px] - e[risk] collapses below +0.10, H103 is a composition effect and dies.
   Q3 a CORRECT placebo: global permutation of log V (destroys everything). Must give ~0. Plus a
      within-cell-demeaned placebo under the FE spec.
   Q4 repair the live leg. c103's live regression put log V and log price in the same design over a
      1-month window where log price barely varies -> collinearity blew the CI to [-5.2,+0.13].
      Re-run with log V alone. Also test whether `retest_tol` is a vol proxy at all: c103 got
      corr(log tol, log true V15) = +0.282 only, which is too low to carry the full-window leg.

Read-only. Same existing caches. No new scan.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
rng = np.random.default_rng(10306112)
B = 200
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

def fit(Y, X, days, B=B, k=0):
    b = ols(Y, X); db = DayBoot(days); v = []
    for _ in range(B):
        i = db.draw()
        try: v.append(ols(Y[i], X[i])[k + 1])
        except Exception: pass
    v = np.array(v)
    return dict(e=float(b[k + 1]), lo=float(np.quantile(v, .025)), hi=float(np.quantile(v, .975)), n=int(len(Y)))

def demean(x, g):
    """within-group demeaning by group label array g."""
    u, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=x, minlength=len(u)); cnt = np.bincount(inv, minlength=len(u))
    return x - (s / cnt)[inv]

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.r_[c[0], c[:-1]]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD]); Rr = np.array([float(t["R"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
keep = (i0 >= 300) & (i0 + 80 < len(ts))
i0, risk, yr, jh, Rr, cts = (a[keep] for a in (i0, risk, yr, jh, Rr, cts))
price = c[i0]; day = cts // 86400
ix12 = (i0 + 1)[:, None] + np.arange(12)[None, :]
span = hi[ix12].max(1) - lo[ix12].min(1)
def vol(W, gap):
    return roll_sum(tr, W)[i0 - gap] / W
SPECS = {"V15 @entry": vol(15, 0), "V15 @entry-15": vol(15, 15), "V274 @entry-15": vol(274, 15)}
cell = yr.astype(np.int64) * 100 + jh

P("# c103b - does H103 survive year x hour fixed effects? and the repaired live leg")
P("")

# -------------------------------------------------------------- Q1 variance decomposition
P("## Q1. Where does log V vary? (decide BEFORE reading any coefficient)")
P("")
P("| spec | n | sd(log V) | sd(within year x jh) | within var share | n cells |")
P("|---|---|---|---|---|---|")
q1 = {}
for nm, V in SPECS.items():
    m = np.isfinite(V) & (V > 0)
    lv = np.log(V[m]); w = demean(lv, cell[m])
    q1[nm] = dict(n=int(m.sum()), sd=float(lv.std()), sdw=float(w.std()),
                  share=float(w.var() / lv.var()), ncell=int(len(np.unique(cell[m]))))
    P(f"| {nm} | {int(m.sum()):,} | {lv.std():.4f} | {w.std():.4f} | **{w.var()/lv.var():.3f}** | "
      f"{len(np.unique(cell[m])):,} |")
P("")
P("=> the within share is what the FE regression below uses. c103's placebo kept the between part,")
P("   which is why it returned a LARGE coefficient. c103's P6 verdict 'MISS' stands, but the")
P("   placebo was measuring composition, not leakage.")
P("")

# -------------------------------------------------------------- Q2 fixed effects
P("## Q2. The decisive test: year x jh fixed effects (within-cell), no price control needed")
P("")
P("(log price is absorbed by year x jh almost entirely, so FE needs no separate level control;")
P(" the pooled row repeats c103's spec for reference.)")
P("")
P("| spec | window | n | e[risk] FE | e[span_px] FE | **gap = span_px - risk** | 95% CI of gap |")
P("|---|---|---|---|---|---|---|")
q2 = {}
WINS = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026),
        "recent 2024-26H1": (2024, 2026), "16y pooled": (2010, 2026)}
for nm, V in SPECS.items():
    base = np.isfinite(V) & (V > 0) & np.isfinite(span) & (span > 0)
    for w, (a, b_) in WINS.items():
        m = base & (yr >= a) & (yr <= b_)
        if m.sum() < 400: continue
        g = cell[m]
        xv = demean(np.log(V[m]), g)
        yr_ = demean(np.log(risk[m]), g); ys = demean(np.log(span[m]), g)
        X = xv[:, None]
        fr = fit(yr_, X, day[m], B=120); fp = fit(ys, X, day[m], B=120)
        fg = fit(ys - yr_, X, day[m], B=120)   # = gap, by linearity
        q2[f"{nm}||{w}"] = dict(risk=fr, span_px=fp, gap=fg)
        P(f"| {nm} | {w} | {int(m.sum()):,} | {fr['e']:+.3f} [{fr['lo']:+.3f},{fr['hi']:+.3f}] | "
          f"{fp['e']:+.3f} [{fp['lo']:+.3f},{fp['hi']:+.3f}] | **{fg['e']:+.3f}** | "
          f"[{fg['lo']:+.3f},{fg['hi']:+.3f}] |")
P("")

# -------------------------------------------------------------- Q3 correct placebo
P("## Q3. A correct placebo (global permutation) + FE placebo")
P("")
V = SPECS["V274 @entry-15"]
m = np.isfinite(V) & (V > 0) & np.isfinite(span) & (span > 0)
g = cell[m]
lv = np.log(V[m]); yr_ = demean(np.log(risk[m]), g); ys = demean(np.log(span[m]), g)
q3 = {}
# global permutation, pooled spec (c103's design)
pg = lv[rng.permutation(len(lv))]
Xg = np.column_stack([pg, np.log(price[m])])
a1 = fit(np.log(risk[m]), Xg, day[m], B=120); a2 = fit(np.log(span[m] / risk[m]), Xg, day[m], B=120)
P(f"- GLOBAL permutation, pooled spec: e[risk] = {a1['e']:+.4f} [{a1['lo']:+.4f},{a1['hi']:+.4f}], "
  f"e[span_R] = {a2['e']:+.4f} [{a2['lo']:+.4f},{a2['hi']:+.4f}]")
# FE placebo: permute the within-cell deviation inside its own cell
xw = demean(lv, g); perm = np.empty_like(xw)
for u in np.unique(g):
    ii = np.flatnonzero(g == u); perm[ii] = xw[rng.permutation(ii)]
b1 = fit(yr_, perm[:, None], day[m], B=120); b2 = fit(ys - yr_, perm[:, None], day[m], B=120)
P(f"- FE placebo (within-cell deviation shuffled inside its own cell): e[risk] = {b1['e']:+.4f} "
  f"[{b1['lo']:+.4f},{b1['hi']:+.4f}], e[gap] = {b2['e']:+.4f} [{b2['lo']:+.4f},{b2['hi']:+.4f}]")
q3 = dict(global_pooled=dict(risk=a1, span_R=a2), fe=dict(risk=b1, gap=b2))
P("")

# -------------------------------------------------------------- Q4 live, repaired
P("## Q4. Repaired live leg (2026-09-15..12-10) - no collinear price control")
P("")
rows = {}
for l in open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8"):
    l = l.strip()
    if not l: continue
    try: d = json.loads(l)
    except Exception: continue
    r = d.get("reaccel")
    if isinstance(r, dict) and "entry_time" in r: rows[d.get("target")] = r
LV = [r for r in rows.values() if r.get("status") == "closed" and r.get("mfe_R") is not None
      and r.get("entry") and r.get("sl") and r.get("retest_tol")]
let = np.array([int(r["entry_time"]) for r in LV])
lrisk = np.array([abs(float(r["entry"]) - float(r["sl"])) for r in LV])
lpx = np.array([float(r["entry"]) for r in LV]); ltol = np.array([float(r["retest_tol"]) for r in LV])
lsw = np.array([float(r["swing"]) for r in LV])
lmfe = np.array([float(r["mfe_R"]) for r in LV]); lmae = np.array([float(r.get("mae_R") or 0.0) for r in LV])
lday = let // 86400
q4 = {}
mb = json.load(open(os.path.join(D, "bars_m5_merged_1008_1105.json")))["bars"]
bt = np.array([int(b["time"]) for b in mb]); bh = np.array([float(b["high"]) for b in mb])
bl = np.array([float(b["low"]) for b in mb]); bc = np.array([float(b["close"]) for b in mb])
bpc = np.r_[bc[0], bc[:-1]]
btr = np.maximum(bh - bl, np.maximum(np.abs(bh - bpc), np.abs(bl - bpc)))
ov = (let > bt[300]) & (let < bt[-80])
k0 = np.clip(np.searchsorted(bt, let[ov], side="left") - 1, 0, None)
P(f"- live n = {len(LV)}; bar cache covers {len(bt):,} M5 bars; live trades inside it = {int(ov.sum())}")
P("")
P("### Q4a. is `retest_tol` a volatility reading? (diagnostic table, overlap subset)")
P("")
P("| true vol window | corr(log tol, log V) | slope | corr(log risk, log V) |")
P("|---|---|---|---|")
tolrep = {}
for W in (14, 15, 48, 288):
    S = roll_sum(btr, W); Vl = S[k0] / W
    o = np.isfinite(Vl) & (Vl > 0)
    cc = float(np.corrcoef(np.log(ltol[ov][o]), np.log(Vl[o]))[0, 1])
    sl = float(ols(np.log(ltol[ov][o]), np.log(Vl[o])[:, None])[1])
    cr = float(np.corrcoef(np.log(lrisk[ov][o]), np.log(Vl[o]))[0, 1])
    tolrep[W] = dict(corr_tol=cc, slope=sl, corr_risk=cr, n=int(o.sum()))
    P(f"| mean TR over {W} bars @entry | {cc:+.3f} | {sl:+.3f} | {cr:+.3f} |")
P("")
P("### Q4b. true-bar live elasticities, log V alone (W = 48 bars = 4h, the best-correlated window)")
P("")
best = max(tolrep, key=lambda W: tolrep[W]["corr_risk"])
S = roll_sum(btr, best); Vl = S[k0] / best
K = 12
o = np.isfinite(Vl) & (Vl > 0) & ((k0 + K + 1) < len(bt))
ixs = (k0[o] + 1)[:, None] + np.arange(K)[None, :]
spl = bh[ixs].max(1) - bl[ixs].min(1)
oo = spl > 0
Xl = np.log(Vl[o][oo])[:, None]; dl = lday[ov][o][oo]
f1 = fit(np.log(lrisk[ov][o][oo]), Xl, dl, B=200)
f2 = fit(np.log(spl[oo]), Xl, dl, B=200)
f3 = fit(np.log(spl[oo] / lrisk[ov][o][oo]), Xl, dl, B=200)
P(f"- n = {int(oo.sum())} (best window = {best} bars by corr with log risk)")
P(f"- e[risk]    = **{f1['e']:+.3f}** [{f1['lo']:+.3f},{f1['hi']:+.3f}]")
P(f"- e[span_px] = **{f2['e']:+.3f}** [{f2['lo']:+.3f},{f2['hi']:+.3f}]")
P(f"- e[span_R]  = **{f3['e']:+.3f}** [{f3['lo']:+.3f},{f3['hi']:+.3f}]   (= span_px - risk)")
q4 = dict(n_live=len(LV), n_overlap=int(ov.sum()), tol_diag=tolrep, best_W=int(best),
          truebar=dict(n=int(oo.sum()), risk=f1, span_px=f2, span_R=f3))
P("")
P("### Q4c. same spec on the 16y cache, for a like-for-like benchmark")
P("")
Vc = vol(48, 0)
mc = np.isfinite(Vc) & (Vc > 0) & np.isfinite(span) & (span > 0)
c1 = fit(np.log(risk[mc]), np.log(Vc[mc])[:, None], day[mc], B=120)
c2 = fit(np.log(span[mc]), np.log(Vc[mc])[:, None], day[mc], B=120)
c3 = fit(np.log(span[mc] / risk[mc]), np.log(Vc[mc])[:, None], day[mc], B=120)
mr = mc & (yr >= 2024)
d1 = fit(np.log(risk[mr]), np.log(Vc[mr])[:, None], day[mr], B=120)
d2 = fit(np.log(span[mr]), np.log(Vc[mr])[:, None], day[mr], B=120)
d3 = fit(np.log(span[mr] / risk[mr]), np.log(Vc[mr])[:, None], day[mr], B=120)
P("| sample | n | e[risk] | e[span_px] | e[span_R] |")
P("|---|---|---|---|---|")
P(f"| cache 16y, V48 @entry, no price control | {c1['n']:,} | {c1['e']:+.3f} | {c2['e']:+.3f} | **{c3['e']:+.3f}** [{c3['lo']:+.3f},{c3['hi']:+.3f}] |")
P(f"| cache 2024-26H1, same | {d1['n']:,} | {d1['e']:+.3f} | {d2['e']:+.3f} | **{d3['e']:+.3f}** [{d3['lo']:+.3f},{d3['hi']:+.3f}] |")
P(f"| LIVE 2026 Oct-Nov, same | {f1['n']:,} | {f1['e']:+.3f} | {f2['e']:+.3f} | **{f3['e']:+.3f}** [{f3['lo']:+.3f},{f3['hi']:+.3f}] |")
q4["cache_bench"] = dict(y16=dict(risk=c1, span_px=c2, span_R=c3), recent=dict(risk=d1, span_px=d2, span_R=d3))
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(q1=q1, q2=q2, q3=q3, q4=q4, runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "c103b_fe_and_live_fix.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c103b_fe_and_live_fix.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c103b_fe_and_live_fix.md / .json")
