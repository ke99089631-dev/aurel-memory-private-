# -*- coding: utf-8 -*-
"""
c109 probe - BEFORE pre-registration.  Fix the group definitions and print what the
denominator audit will actually be computing.  Read-only, existing npz only.

Question being prepared: "% of the zeta gap closed by randomising the signs of group X"
is used by c105 (94% for the top quintile) as if it were a SHARE of a decomposition.
A share must (a) be additive over a partition and (b) be compared against what a
size-blind subset of the same COUNT would close.  This probe prints:
  1. the real period / bar count of the npz,
  2. the |step| distribution and the actual COUNT share of each |step| quintile
     (gold M5 closes live on a 0.01 USD grid -> massive ties -> nominal quintiles
      are NOT 20% each; c105b's thr=quantile(.80) may not be a 20% count group),
  3. the zero-increment (flat bar) fraction, which is excluded from every null,
  4. anchor counts per window.
"""
import os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
print(f"bars={len(c):,}  period={str(np.datetime64(int(ts[0]),'s'))} .. {str(np.datetime64(int(ts[-1]),'s'))}")
print(f"keys={list(z.keys())}")

dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
nz = mag > 0
print(f"increments={len(dc):,}  nonzero={nz.sum():,} ({100*nz.mean():.2f}%)  "
      f"flat={(~nz).sum():,} ({100*(~nz).mean():.2f}%)")
print(f"|step| nonzero: min={mag[nz].min():.4f} med={np.median(mag[nz]):.4f} "
      f"p90={np.quantile(mag[nz],0.90):.4f} max={mag[nz].max():.4f}")

# c105b's definition
thr80 = float(np.quantile(mag[nz], 0.80))
big = nz & (mag > thr80)
print(f"\nc105b def: thr=quantile(.80)={thr80:.4f}  -> big count={big.sum():,} "
      f"= {100*big.sum()/nz.sum():.2f}% of nonzero (NOT necessarily 20%)  "
      f"sum|step| share={mag[big].sum()/mag[nz].sum():.4f}")

# rank-based quintiles with deterministic tie-break (what c109 will use)
print("\n## rank-based quintiles of |step| among nonzero increments (tie-break = bar index)")
order = np.argsort(mag[nz], kind="stable")          # stable -> ties ordered by index
idx_nz = np.flatnonzero(nz)
q = np.zeros(len(dc), np.int8)                       # 0 = flat/excluded, 1..5 = quintile
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    q[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1
print("| group | count | count share | sum|step| share | |step| range |")
print("|---|---|---|---|---|")
for k in range(1, 6):
    m = q == k
    print(f"| Q{k} | {m.sum():,} | {m.sum()/nz.sum():.4f} | {mag[m].sum()/mag[nz].sum():.4f} | "
          f"{mag[m].min():.4f}..{mag[m].max():.4f} |")
print(f"| sum | {(q>0).sum():,} | {(q>0).sum()/nz.sum():.4f} | "
      f"{mag[q>0].sum()/mag[nz].sum():.4f} | |")

# anchors per window
pos = np.arange(WW + 2, len(c), STEP)
t = ts[pos]
yr = t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
print(f"\nanchors total={len(pos):,}  IS(<=2017)={int(((yr>=2010)&(yr<=2017)).sum()):,}  "
      f"OOS(2018-2026)={int(((yr>=2018)&(yr<=2026)).sum()):,}")
print(f"\nprobe runtime {time.time()-T0:.1f}s")
