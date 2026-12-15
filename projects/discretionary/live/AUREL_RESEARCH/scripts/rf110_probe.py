# -*- coding: utf-8 -*-
"""
rf110 probe -- composition inventory ONLY.  Prints bar counts, anchor counts, within-window
quintile thresholds / count shares / |step| shares, and the composition of a THIRD group
definition (causal volatility-normalised global cut).

**NO zeta, NO close, NO gap, NO Sigma is computed anywhere in this file.**
The pre-registration data/rf110_prereg.md is written after this probe and before any
zeta-bearing script runs.

prep() copied VERBATIM from c110a_within_window_cut.py (itself verbatim from rf109a -> c109a
-> c105b).  Read-only, existing npz only, no orders.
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

# ---- engine fragment, verbatim from c110a ----------------------------------------
def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r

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
    yr_bar = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    return dict(c=c, dc=dc, mag=mag, pos=pos, yr=yr, hr=hr, day=day, V=V, PHI=PHI,
                price=price, base=base, yr_bar=yr_bar, ts=ts, S=S)
# ----------------------------------------------------------------------------------

d = prep()
n = len(d["dc"]); mag = d["mag"]; nz = mag > 0

# 8 half-windows (2y each; H8 is 2.5y because the npz ends 2026-06-30) + the two
# 4-year windows c110 made its headline from.
HALVES = [("H1 2010-2011", 2010, 2011), ("H2 2012-2013", 2012, 2013),
          ("H3 2014-2015", 2014, 2015), ("H4 2016-2017", 2016, 2017),
          ("H5 2018-2019", 2018, 2019), ("H6 2020-2021", 2020, 2021),
          ("H7 2022-2023", 2022, 2023), ("H8 2024-26H1", 2024, 2026)]
REFS = [("W3 2018-2021", 2018, 2021), ("W4 2022-26H1", 2022, 2026)]
WINS = HALVES + REFS

P("# rf110 probe -- composition inventory only (NO zeta / close / gap / Sigma computed)")
P("")
P(f"npz `data/macro/XAU_m5_ohlc.npz`  bars = {n:,}  "
  f"{str(d['ts'][0].astype('datetime64[s]'))[:10]} .. {str(d['ts'][-1].astype('datetime64[s]'))[:10]}")
P(f"nonzero |step| bars = {int(nz.sum()):,} ({100*nz.mean():.2f}%)   anchors (STEP={STEP}) = {len(d['pos']):,}")
P(f"L={LW} GAP={GAP}  base-eligible anchors = {int(d['base'].sum()):,}")
P("")

# ---- A. within-window quintile cut (c110a's definition) ---------------------------
P("## A. within-window |step| quintile cut (c110a's design) applied to 2-year halves")
P("")
P("| window | anchors(base) | nonzero bars | Q5 count share | Q5 sum|step| share | p80 |step| | median |step| |")
P("|---|---|---|---|---|---|---|")
INV = {}
for wn, a, b_ in WINS:
    m_anc = d["base"] & (d["yr"] >= a) & (d["yr"] <= b_)
    wmb = nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    iw = np.flatnonzero(wmb); ow = np.argsort(mag[iw], kind="stable")
    cw = np.linspace(0, len(ow), 6).astype(int)
    tm = mag[wmb].sum()
    q5 = iw[ow[cw[4]:cw[5]]]
    cs = len(q5) / max(len(iw), 1); ms = mag[q5].sum() / tm
    p80 = float(np.quantile(mag[wmb], 0.80)); med = float(np.median(mag[wmb]))
    INV[wn] = dict(anchors=int(m_anc.sum()), nzbars=int(len(iw)), q5_count_share=float(cs),
                   q5_mag_share=float(ms), p80=p80, median=med)
    P(f"| {wn} | {int(m_anc.sum()):,} | {len(iw):,} | {100*cs:.2f}% | {100*ms:.1f}% | {p80:.4f} | {med:.4f} |")
P("")
hm = [INV[w]["q5_mag_share"] for w, _, _ in HALVES]
P(f"**spread of Q5 sum|step| share over the 8 halves = {100*(max(hm)-min(hm)):.1f}pp** "
  f"(c110a reported 8.3pp over its 4-year W1..W4)")
p80s = [INV[w]["p80"] for w, _, _ in HALVES]
P(f"**p80 |step| over the 8 halves: {min(p80s):.4f} .. {max(p80s):.4f} = x{max(p80s)/min(p80s):.1f}** "
  f"-- 'Q5' is a different physical size in each window under this cut")
P("")

# ---- B. third definition: causal volatility-normalised GLOBAL cut -----------------
# u_i = |step_i| / mean(|step| over the PREVIOUS LW bars, strictly excluding bar i)
Sm = d["S"]
Mprev = np.full(n, np.nan); Mprev[1:] = Sm[:-1] / LW
u = np.full(n, np.nan)
okn = nz & np.isfinite(Mprev) & (Mprev > 0)
u[okn] = mag[okn] / Mprev[okn]
iu = np.flatnonzero(okn); ou = np.argsort(u[iu], kind="stable")
cu = np.linspace(0, len(ou), 6).astype(int)
NQ = {}
for k in range(5):
    M = np.zeros(n, bool); M[iu[ou[cu[k]:cu[k + 1]]]] = True
    NQ[k + 1] = M
P("## B. third group definition: causal volatility-normalised GLOBAL cut")
P("")
P("u_i = |step_i| / mean(|step|) over the PREVIOUS 274 bars (strictly causal -- no look-ahead,")
P("no window-internal information).  Global quintiles of u.  This is the first group definition")
P("in this family that is simultaneously (a) causal and (b) not re-estimated inside each window.")
P("")
P(f"eligible bars (nonzero & causal scale available) = {int(okn.sum()):,}  "
  f"u quintile thresholds = " + " / ".join(f"{np.quantile(u[okn], q):.3f}" for q in (.2, .4, .6, .8)))
P("")
P("| window | Q5(norm) count share | Q5(norm) sum|step| share | Q1..Q5 count shares |")
P("|---|---|---|---|")
NINV = {}
for wn, a, b_ in WINS:
    wmb = okn & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)
    tot = int(wmb.sum()); tm = mag[nz & (d["yr_bar"] >= a) & (d["yr_bar"] <= b_)].sum()
    cshare = [float((NQ[k] & wmb).sum() / max(tot, 1)) for k in range(1, 6)]
    m5 = float(mag[NQ[5] & wmb].sum() / tm)
    NINV[wn] = dict(count_shares=cshare, q5_mag_share=m5)
    P(f"| {wn} | {100*cshare[4]:.2f}% | {100*m5:.1f}% | " +
      " / ".join(f"{100*x:.1f}" for x in cshare) + " |")
P("")
hc = [NINV[w]["count_shares"][4] for w, _, _ in HALVES]
hmn = [NINV[w]["q5_mag_share"] for w, _, _ in HALVES]
P(f"**normalised cut: Q5 count share over the 8 halves = {100*min(hc):.2f}%..{100*max(hc):.2f}% "
  f"(spread {100*(max(hc)-min(hc)):.2f}pp); Q5 sum|step| share spread = {100*(max(hmn)-min(hmn)):.1f}pp**")
P("")
P(f"runtime {time.time()-T0:.1f}s   (NO zeta computed)")

json.dump(dict(meta=dict(L=LW, GAP=GAP, STEP=STEP, bars=int(n), nonzero=int(nz.sum()),
                         anchors=int(len(d["pos"])), runtime_s=round(time.time() - T0, 1),
                         zeta_computed=False),
               within_window_cut=INV, normalised_cut=NINV,
               u_thresholds=[float(np.quantile(u[okn], q)) for q in (.2, .4, .6, .8)]),
          open(os.path.join(D, "rf110_probe.json"), "w"), indent=1, default=float)
open(os.path.join(D, "rf110_probe.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/rf110_probe.md / .json")
