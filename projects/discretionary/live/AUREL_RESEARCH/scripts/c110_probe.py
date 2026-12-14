# -*- coding: utf-8 -*-
"""
c110_probe - INVENTORY ONLY.  Prints NO zeta, NO close, NO gap.

Purpose: measure the COMPOSITION of global-cut vs within-window-cut quintiles, so the
pre-registration (data/c110_prereg.md) can be written with the construction known and the
result unknown.  This is the ">>" item rf109 section 4 registered as top priority:

   "re-cut the quintiles INSIDE each window (count share exactly 20% in every window).
    Only then can the window spread of Sigma (0.90..1.83) be split into
    'construction-driven' and 'regime-driven'.  Until this runs, every close-based ratio
    from c105..c109 is provisional."

Read-only.  Existing npz only.  NO new M5 scan, NO new path cache.  No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
STEP, LW, GAP = 17, 274, 15
WW = LW + GAP - 1
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
c = z["close"].astype(float); ts = z["ts"].astype(np.int64)
n = len(c)
dc = np.r_[0.0, np.diff(c)]; mag = np.abs(dc)
nz = mag > 0
yr_bar = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
pos = np.arange(WW + 2, n, STEP)
yr_anchor = ts[pos].astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970

WINS = [("IS 2010-2017", 2010, 2017), ("OOS 2018-26H1", 2018, 2026),
        ("W1 2010-2013", 2010, 2013), ("W2 2014-2017", 2014, 2017),
        ("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]

P("# c110_probe - composition inventory (NO zeta computed anywhere in this script)")
P("")
P(f"npz `data/macro/XAU_m5_ohlc.npz` | bars {n:,} | "
  f"{str(ts[0].astype('datetime64[s]'))[:10]} .. {str(ts[-1].astype('datetime64[s]'))[:10]}")
P(f"nonzero |step| bars {int(nz.sum()):,} ({100*nz.mean():.2f}%) | flat {100*(1-nz.mean()):.2f}%")
P(f"anchors (STEP={STEP}, L={LW}, GAP={GAP}) {len(pos):,}")
P("")

# ---- global cut (what c105..rf109 used) ------------------------------------------
idx_nz = np.flatnonzero(nz)
order = np.argsort(mag[nz], kind="stable")
qg = np.zeros(n, np.int8)
cut = np.linspace(0, len(order), 6).astype(int)
for k in range(5):
    qg[idx_nz[order[cut[k]:cut[k + 1]]]] = k + 1
thr_global = float(np.sort(mag[nz])[int(0.80 * nz.sum())])

# ---- within-window cut (this cycle) ----------------------------------------------
QW = {}
COMP = {}
for wn, a, b_ in WINS:
    wmb = nz & (yr_bar >= a) & (yr_bar <= b_)
    iw = np.flatnonzero(wmb)
    ow = np.argsort(mag[iw], kind="stable")
    q = np.zeros(n, np.int8)
    cw = np.linspace(0, len(ow), 6).astype(int)
    for k in range(5):
        q[iw[ow[cw[k]:cw[k + 1]]]] = k + 1
    QW[wn] = q
    tm = mag[wmb].sum(); tc = int(wmb.sum())
    for k in range(1, 6):
        Mg = (qg == k) & wmb
        Mw = (q == k) & wmb
        COMP[f"{wn}|Q{k}"] = dict(
            g_cshare=float(Mg.sum() / tc), g_mshare=float(mag[Mg].sum() / tm),
            w_cshare=float(Mw.sum() / tc), w_mshare=float(mag[Mw].sum() / tm))
    COMP[f"{wn}|_n"] = dict(bars=tc, anchors=int(((yr_anchor >= a) & (yr_anchor <= b_)).sum()),
                            thr_w=float(np.quantile(mag[wmb], 0.80)),
                            med=float(np.median(mag[wmb])))

P("## 1. the construction defect rf109 1-1 found, restated")
P("")
P("| window | bars(nz) | anchors | median \\|step\\| | **Q5 count share GLOBAL cut** | **Q5 count share WITHIN cut** |")
P("|---|---|---|---|---|---|")
for wn, _, _ in WINS:
    nfo = COMP[f"{wn}|_n"]; cc = COMP[f"{wn}|Q5"]
    P(f"| {wn} | {nfo['bars']:,} | {nfo['anchors']:,} | {nfo['med']:.4f} | "
      f"**{100*cc['g_cshare']:.1f}%** | **{100*cc['w_cshare']:.2f}%** |")
P("")
P(f"global 80th pct of |step| = {thr_global:.4f}; per-window 80th pct = " +
  " / ".join(f"{wn.split()[0]} {COMP[f'{wn}|_n']['thr_w']:.4f}" for wn, _, _ in WINS))
P("")

P("## 2. what the within-window cut does NOT fix: the magnitude share")
P("")
P("| window | Q5 mag share GLOBAL | Q5 mag share WITHIN | Q1..Q5 mag shares (within cut) |")
P("|---|---|---|---|")
for wn, _, _ in WINS:
    cc = COMP[f"{wn}|Q5"]
    P(f"| {wn} | {100*cc['g_mshare']:.1f}% | **{100*cc['w_mshare']:.1f}%** | " +
      " / ".join(f"{100*COMP[f'{wn}|Q{k}']['w_mshare']:.3f}" for k in range(1, 6)) + " |")
P("")
mw = [COMP[f"{wn}|Q5"]["w_mshare"] for wn, _, _ in WINS[2:]]
mg = [COMP[f"{wn}|Q5"]["g_mshare"] for wn, _, _ in WINS[2:]]
P(f"spread of Q5 mag share over W1..W4:  GLOBAL cut {100*(max(mg)-min(mg)):.1f}pp  ->  "
  f"WITHIN cut **{100*(max(mw)-min(mw)):.1f}pp**")
P("")
P("=> the within-window re-cut equalises COUNT exactly (20.00% everywhere) but leaves a")
P("   residual magnitude-share dispersion.  Whatever survives after the re-cut therefore")
P("   cannot be blamed on 'Q5 was 26.4% of the bars OOS but 8.4% in W2'.")
P("")
P(f"probe runtime {time.time()-T0:.1f}s  (ZERO zeta / close / gap computed)")

json.dump(dict(meta=dict(npz="data/macro/XAU_m5_ohlc.npz", bars=int(n), nz=int(nz.sum()),
                         anchors=int(len(pos)), L=LW, GAP=GAP, STEP=STEP,
                         thr_global=thr_global, runtime_s=round(time.time() - T0, 2)),
               comp=COMP),
          open(os.path.join(D, "c110_probe.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c110_probe.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c110_probe.md / .json")
