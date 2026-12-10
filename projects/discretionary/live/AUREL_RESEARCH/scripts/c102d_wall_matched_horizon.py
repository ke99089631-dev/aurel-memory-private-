# -*- coding: utf-8 -*-
"""
c102d - carry the matched-horizon result into the production-relevant geometry.

c102c showed: with Y and (A, phi) measured over the SAME 274 bars, the DAY RANGE obeys
  b_A ~ 1.0, b_phi ~ 0.5*b_A  (random walk in ACTIVITY time; Clark 1973 / Mandelbrot-Taylor)
in 3 markets x 2 windows. That downgrades c101's "b_phi ~ 0" to a horizon-mismatch statement.

Open question this creates: does the WALL WIDTH (= the stop distance `risk` of the actual
setup family, the object cycle100/101 built their gate on) obey the same law, or is it a
different kind of object? Same decomposition, Y = log(risk/price), window = [t-288, t-15]
(ends 15 bars BEFORE entry -> no lookahead).

Benchmarks for the ratio b_phi/b_A:  1.0 = clock vol sufficient | 0.5 = RW in activity time
                                     0.0 = rides per-active-bar amplitude only.
Read-only, existing caches only. No new scan, no new path cache. No R / win-rate claim (D2).
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(102004)
W, GAP, B = 288, 15, 300
L = W - GAP + 1
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b[1:]

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

def fit2(Y, X, days):
    b = ols(Y, X); db = DayBoot(days); vA, vP, vR = [], [], []
    for _ in range(B):
        idx = db.draw()
        try:
            bb = ols(Y[idx], X[idx]); vA.append(bb[0]); vP.append(bb[1]); vR.append(bb[1] / bb[0])
        except Exception: pass
    vA, vP, vR = map(np.array, (vA, vP, vR))
    return (float(b[0]), float(b[1]), float(b[1] / b[0]),
            float(vP.std(ddof=1)), float(np.quantile(vP, .025)), float(np.quantile(vP, .975)),
            float(np.quantile(vR, .025)), float(np.quantile(vR, .975)))

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
act = (tr > 0).astype(float)
S, N = roll_sum(tr, L), roll_sum(act, L)
S14, N14 = roll_sum(tr, 14), roll_sum(act, 14)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
wk = np.array([str(t.get("wall_kind", "?")) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
j = i0 - GAP                                   # roll_sum(.,L)[j] covers bars j-L+1 .. j = i0-W .. i0-GAP
good = j >= L
V = np.full(len(i0), np.nan); PHI = np.full(len(i0), np.nan)
V[good] = S[j[good]] / L; PHI[good] = N[j[good]] / L
ATR14 = S14[i0] / 14.0; PHI14 = N14[i0] / 14.0
price = c[i0]
ok = np.isfinite(V) & (V > 0) & (PHI > 0) & (price > 0) & np.isfinite(ATR14) & (ATR14 > 0) & (PHI14 > 0)
V, PHI, price, risk, yr, wk, cts, ATR14, PHI14 = (a[ok] for a in (V, PHI, price, risk, yr, wk, cts, ATR14, PHI14))
day = cts // 86400
Y = np.log(risk / price); LV = np.log(V); LPH = np.log(PHI); LA = LV - LPH; LP = np.log(price)
LA14 = np.log(ATR14) - np.log(PHI14); LPH14 = np.log(PHI14)

P("# c102d - does the WALL WIDTH obey the activity-time random-walk law?")
P("")
P(f"n = {len(Y):,} setups (dropped {int((~ok).sum()):,}); window = bars [entry-{W}, entry-{GAP}] (274 bars, "
  f"ends {GAP} bars before entry = no lookahead); Y = log(risk/price); log price controlled.")
P(f"median phi(274) = {np.median(PHI):.3f}, sd(log phi) = {LPH.std():.4f}  "
  f"(vs the 14-bar phi: phi=1 share {float((PHI14==1).mean()):.3f}, sd {LPH14.std():.4f})")
P("")
P("## Matched horizon (A and phi over the same 274 bars as the implied container)")
P("")
P("| window | n | **b_A** | **b_phi** | boot se | 95% CI(b_phi) | **ratio b_phi/b_A** | 95% CI(ratio) | nearest benchmark |")
P("|---|---|---|---|---|---|---|---|---|")
rows = {}
WINS = {"IS 2010-2017": (2010, 2017), "OOS 2018-26H1": (2018, 2026),
        "recent 2024-26H1": (2024, 2026), "16y pooled": (2010, 2026)}
for w, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_)
    X = np.column_stack([LA[m], LPH[m], LP[m]])
    bA, bP, rt, se, clo, chi, rlo, rhi = fit2(Y[m], X, day[m])
    near = min((("1.0 clock", abs(rt - 1.0)), ("0.5 RW-activity", abs(rt - 0.5)), ("0 A-only", abs(rt))),
               key=lambda z: z[1])[0]
    rows[w] = dict(n=int(m.sum()), bA=bA, bphi=bP, ratio=rt, se=se, lo=clo, hi=chi, rlo=rlo, rhi=rhi, nearest=near)
    P(f"| {w} | {m.sum():,} | **{bA:+.4f}** | **{bP:+.4f}** | {se:.4f} | [{clo:+.4f}, {chi:+.4f}] | "
      f"**{rt:+.3f}** | [{rlo:+.3f}, {rhi:+.3f}] | {near} |")
P("")

P("## Same setups, 70-minute horizon (c101's spec, re-run here for a like-for-like contrast)")
P("")
P("| window | n | b_A(14) | b_phi(14) | boot se | 95% CI | ratio |")
P("|---|---|---|---|---|---|---|")
rows14 = {}
for w, (a, b_) in WINS.items():
    m = (yr >= a) & (yr <= b_)
    X = np.column_stack([LA14[m], LPH14[m], LP[m]])
    bA, bP, rt, se, clo, chi, rlo, rhi = fit2(Y[m], X, day[m])
    rows14[w] = dict(bA=bA, bphi=bP, ratio=rt, se=se, lo=clo, hi=chi)
    P(f"| {w} | {m.sum():,} | {bA:+.4f} | {bP:+.4f} | {se:.4f} | [{clo:+.4f}, {chi:+.4f}] | {rt:+.3f} |")
P("")

P("## wall_kind split (matched horizon, 16y)")
P("")
P("| wall_kind | n | b_A | b_phi | ratio | 95% CI(ratio) |")
P("|---|---|---|---|---|---|")
rowsk = {}
for k in sorted(set(wk.tolist())):
    m = wk == k
    if m.sum() < 400: continue
    X = np.column_stack([LA[m], LPH[m], LP[m]])
    bA, bP, rt, se, clo, chi, rlo, rhi = fit2(Y[m], X, day[m])
    rowsk[k] = dict(n=int(m.sum()), bA=bA, bphi=bP, ratio=rt, rlo=rlo, rhi=rhi)
    P(f"| {k} | {m.sum():,} | {bA:+.4f} | {bP:+.4f} | **{rt:+.3f}** | [{rlo:+.3f}, {rhi:+.3f}] |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(W=W, GAP=GAP, L=L, B=B, n=int(len(Y)), runtime_s=round(time.time() - T0, 1)),
               matched=rows, h14=rows14, wall_kind=rowsk),
          open(os.path.join(D, "c102d_wall_matched_horizon.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c102d_wall_matched_horizon_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c102d_wall_matched_horizon_result.md / .json")
