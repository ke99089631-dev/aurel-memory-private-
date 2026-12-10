# -*- coding: utf-8 -*-
"""
c101c - (1) WHERE is gamma identified? drop the post-break hours entirely and print the
            remaining phi<1 count -> is 'activity time' separable from 'post-break'?
        (2) harden the cross-market instrument fact: US500/US100 activity density by year
            RESTRICTED to US cash hours on weekdays (is the 2012 0.19 a session effect or a
            feed-density defect?).
Read-only, existing caches only.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(101003)
B = 400
out = []
def P(s=""):
    out.append(str(s)); print(s)

def ols(Y, X):
    A = np.column_stack([np.ones(len(Y))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def fit(Yw, Xw, dw, which):
    b = ols(Yw, Xw); db = DayBoot(dw); v = np.empty(B); v[:] = np.nan
    for k in range(B):
        idx = db.draw()
        try: v[k] = ols(Yw[idx], Xw[idx])[which]
        except Exception: pass
    v = v[np.isfinite(v)]
    if len(v) < 10: return b[which], np.nan, np.nan, np.nan
    return b[which], float(np.std(v, ddof=1)), float(np.quantile(v, .025)), float(np.quantile(v, .975))

z = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
bts = z["ts"].astype(np.int64); bh, bl, bc = z["high"], z["low"], z["close"]
pc = np.empty_like(bc); pc[0] = bc[0]; pc[1:] = bc[:-1]
tr = np.maximum(bh - bl, np.maximum(np.abs(bh - pc), np.abs(bl - pc)))
act = (tr > 0).astype(np.float64)
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll(act, 14)

cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
jh = np.array([int(t["jh"]) for t in TRD])
ii = np.clip(np.searchsorted(bts, cts, side="left") - 1, 0, None)
price = bc[ii]; ATR = s14[ii] / 14.0; PHI = n14[ii] / 14.0
ok = np.isfinite(ATR) & (ATR > 0) & (PHI > 0) & (price > 0)
cts, risk, yr, jh, price, ATR, PHI = (a[ok] for a in (cts, risk, yr, jh, price, ATR, PHI))
day = cts // 86400
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); LPH = np.log(PHI)
thin = PHI < 1

P("# c101c - where is gamma identified, and is the index activity drift a feed defect?")
P("")
P("## A - gamma with the post-break hours removed (the strongest counter-argument, in code)")
P("")
P("87% of the phi<1 setups sit in JST 6-9 = UTC 21-24 = the daily feed/exchange break window.")
P("If 'activity time' is separable from 'post-break', gamma must survive their removal.")
P("")
P("| sample | n | n(phi<1) | sd(log phi) | gamma | boot se | 95% CI |")
P("|---|---|---|---|---|---|---|")
rows = {}
for tag, keep in (("all hours", np.ones(len(Y), bool)),
                  ("drop JST 7", jh != 7),
                  ("drop JST 7-8", ~np.isin(jh, [7, 8])),
                  ("drop JST 6-9 (whole break vicinity)", ~np.isin(jh, [6, 7, 8, 9]))):
    m = keep
    nthin = int(thin[m].sum()); sdp = float(np.std(LPH[m], ddof=1))
    if nthin < 10 or sdp < 1e-6:
        P("| %s | %d | %d | %.4f | -- not identified -- | | |" % (tag, m.sum(), nthin, sdp))
        rows[tag] = dict(n=int(m.sum()), nthin=nthin, sd=sdp, gamma=None)
        continue
    g, se, lo, hi = fit(Y[m], np.column_stack([LA[m], LPH[m], LP[m]]), day[m], 2)
    rows[tag] = dict(n=int(m.sum()), nthin=nthin, sd=sdp, gamma=g, se=se, lo=lo, hi=hi)
    P("| %s | %d | %d | %.4f | %+.4f | %.4f | [%+.4f, %+.4f] |" % (tag, m.sum(), nthin, sdp, g, se, lo, hi))
P("")
P("concentration: share of total (log phi)^2 carried by JST 6-9 = %.3f" %
  float((LPH[np.isin(jh, [6, 7, 8, 9])] ** 2).sum() / (LPH ** 2).sum()))
P("")

# ---------- B: index feed density ----------
P("## B - is the US500/US100 activity drift (0.19 in 2012 -> 0.65 in 2021+) a feed defect?")
P("")
def years_of(t):
    return t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
P("restricted to US cash hours (UTC 14-20) on weekdays, so sessions cannot explain it.")
P("")
hdr = None
tbl = {}
for nm, fn in (("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")):
    zz = np.load(os.path.join(D, "macro", fn))
    t2 = zz["ts"].astype(np.int64); c2 = zz["close"]
    a2 = np.r_[False, np.diff(c2) != 0].astype(float)
    y2 = years_of(t2); h2 = ((t2 // 3600) % 24); wd = ((t2 // 86400 + 4) % 7)
    m = (wd <= 4) & (h2 >= 14) & (h2 <= 20)
    ys = sorted(set(y2[m].tolist()))
    hdr = hdr or ys
    tbl[nm] = {int(y): (float(a2[m & (y2 == y)].mean()), int((m & (y2 == y)).sum())) for y in ys}
allys = sorted(set().union(*[set(v.keys()) for v in tbl.values()]))
P("| market | " + " | ".join(str(y) for y in allys) + " |")
P("|---|" + "---|" * len(allys))
for nm in tbl:
    P("| %s | " % nm + " | ".join(("%.2f" % tbl[nm][y][0]) if y in tbl[nm] and tbl[nm][y][1] > 500 else "-"
                                  for y in allys) + " |")
P("")
P("| market | bars in US cash hours per year (sanity: is the grid itself filled?) |")
P("|---|---|")
for nm in tbl:
    P("| %s | " % nm + " ".join(("%d:%d" % (y, tbl[nm][y][1])) for y in allys if y in tbl[nm]) + " |")
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "c101c_identification_result.md"), "w", encoding="utf-8").write("\n".join(out))
json.dump(dict(gamma_by_hour_removal=rows,
               index_active_share_cash={k: {str(y): v[0] for y, v in tbl[k].items()} for k in tbl}),
          open(os.path.join(D, "c101c_identification.json"), "w"), indent=1)
print("written: data/c101c_identification_result.md + .json")
