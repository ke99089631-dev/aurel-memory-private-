# -*- coding: utf-8 -*-
"""
c102e - horizon sweep. Settle the second form of the counter-argument.

c102d found a dissociation on the SAME 274 bars of the SAME market:
   day range   : b_phi/b_A ~ 0.46-0.63  (random walk in activity time)
   wall width  : b_phi/b_A ~ 0.05-0.13  (rides per-active-bar amplitude only)

Counter-argument v2: "the wall is detected over a lookback LONGER than 274 bars, so phi(274)
is simply not the wall's clock - 'matched horizon' is still mismatched for the wall."
TEST: sweep the decomposition window W over 72 / 288 / 864 / 2016 bars (6h / 1d / 3d / 7d) and
re-estimate the ratio for BOTH Y objects (wall width and day range, same setups, same bars).
  - If the counter is right, the wall ratio should climb toward ~0.5 at the wall's true horizon.
  - If the wall ratio stays ~0.1 at every horizon while the range ratio stays ~0.5, the
    dissociation is a property of the object, not of the horizon.
Read-only, existing caches only. No new scan / path cache. No R claim (D2).
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(102005)
GAP, B = 15, 200
WS = [72, 288, 864, 2016]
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

def fitr(Y, X, days):
    b = ols(Y, X); db = DayBoot(days); vr = []
    for _ in range(B):
        idx = db.draw()
        try:
            bb = ols(Y[idx], X[idx]); vr.append(bb[1] / bb[0])
        except Exception: pass
    vr = np.array(vr)
    return float(b[0]), float(b[1]), float(b[1] / b[0]), float(np.quantile(vr, .025)), float(np.quantile(vr, .975))

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"].astype(np.int64); hi = z["high"].astype(float); lo = z["low"].astype(float); c = z["close"].astype(float)
pc = np.empty_like(c); pc[0] = c[0]; pc[1:] = c[:-1]
tr = np.maximum(hi - lo, np.maximum(np.abs(hi - pc), np.abs(lo - pc)))
act = (tr > 0).astype(float)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
i0 = np.clip(np.searchsorted(ts, cts, side="left") - 1, 0, None)
P("# c102e - horizon sweep: is the wall/range dissociation about the object or the horizon?")
P("")
P(f"frozen params of the path cache = {cache.get('frozen')}")
P("")
P("Same setups, same bars, same regression `Y ~ b_A*logA + b_phi*logphi + logP`; only W changes.")
P("Benchmarks for ratio b_phi/b_A: 1.0 = clock-sufficient | 0.5 = RW in activity time | 0 = amplitude only.")
P("")
P("| W (bars) | ~span | n | median phi | sd(log phi) | **wall: ratio** | 95% CI | **day-range: ratio** | 95% CI |")
P("|---|---|---|---|---|---|---|---|---|")
rows = {}
span = {72: "6h", 288: "1d", 864: "3d", 2016: "7d"}
for W in WS:
    L = W - GAP + 1
    S, N = roll_sum(tr, L), roll_sum(act, L)
    j = i0 - GAP
    good = (j >= L) & (j < len(S))
    V = np.full(len(i0), np.nan); PHI = np.full(len(i0), np.nan)
    V[good] = S[j[good]] / L; PHI[good] = N[j[good]] / L
    # range over the SAME bars
    RNG = np.full(len(i0), np.nan)
    idxs = np.flatnonzero(good)
    for s in range(0, len(idxs), 4000):
        e = min(s + 4000, len(idxs)); sel = idxs[s:e]
        ix = (i0[sel] - W)[:, None] + np.arange(L)[None, :]
        RNG[sel] = hi[ix].max(1) - lo[ix].min(1)
    price = c[i0]
    ok = np.isfinite(V) & (V > 0) & (PHI > 0) & np.isfinite(RNG) & (RNG > 0) & (price > 0)
    Vb, PHIb, pb, rb, RNGb, db = (a[ok] for a in (V, PHI, price, risk, RNG, cts // 86400))
    LPH = np.log(PHIb); LA = np.log(Vb) - LPH; LP = np.log(pb)
    X = np.column_stack([LA, LPH, LP])
    wA, wP, wr, wlo, whi = fitr(np.log(rb / pb), X, db)
    gA, gP, gr, glo, ghi = fitr(np.log(RNGb / pb), X, db)
    rows[W] = dict(n=int(ok.sum()), med_phi=float(np.median(PHIb)), sd=float(LPH.std()),
                   wall=dict(bA=wA, bphi=wP, ratio=wr, lo=wlo, hi=whi),
                   rng=dict(bA=gA, bphi=gP, ratio=gr, lo=glo, hi=ghi))
    P(f"| {W} | {span[W]} | {ok.sum():,} | {np.median(PHIb):.3f} | {LPH.std():.4f} | "
      f"**{wr:+.3f}** | [{wlo:+.3f}, {whi:+.3f}] | **{gr:+.3f}** | [{glo:+.3f}, {ghi:+.3f}] |")
P("")
P("(b_A for reference)")
P("")
P("| W | wall b_A | wall b_phi | range b_A | range b_phi |")
P("|---|---|---|---|---|")
for W in WS:
    r = rows[W]
    P(f"| {W} | {r['wall']['bA']:+.4f} | {r['wall']['bphi']:+.4f} | {r['rng']['bA']:+.4f} | {r['rng']['bphi']:+.4f} |")
P("")
wr = [rows[W]["wall"]["ratio"] for W in WS]; gr = [rows[W]["rng"]["ratio"] for W in WS]
P(f"wall ratio across horizons: min {min(wr):+.3f} max {max(wr):+.3f}   "
  f"range ratio: min {min(gr):+.3f} max {max(gr):+.3f}")
P("")
P("VERDICT: counter-argument v2 wins if the wall ratio climbs toward ~0.5 at some horizon; "
  "the dissociation is a property of the OBJECT if the wall ratio stays far below the range ratio "
  "at EVERY horizon on the same bars.")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(WS=WS, GAP=GAP, B=B, runtime_s=round(time.time() - T0, 1)), rows=rows),
          open(os.path.join(D, "c102e_horizon_sweep.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c102e_horizon_sweep_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c102e_horizon_sweep_result.md / .json")
