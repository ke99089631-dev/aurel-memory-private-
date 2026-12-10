# -*- coding: utf-8 -*-
"""
REFUTE c101 - attack B: the sec.1-7 'instrument fact' that c101 registers to DATA_MAP
as binding on every future cycle, plus the phi288 closure.

  U1  c101 computes its weekday filter as wd = ((ts//86400 + 4) % 7) and keeps wd<=4,
      commenting '0=Mon'. 1970-01-01 was a THURSDAY, so wd is shifted by +1 and wd<=4
      selects {Sun,Mon,Tue,Wed,Thu}: it KEEPS Sunday and DROPS Friday. Both c101
      sec.6 ('weekday active share') and c101c sec.B (the per-year US-cash-hours table
      that is the evidence for 'the index drift is 100% off-hours') use it.
      Recompute with the correct map.

  U2  'XAU activity share is 0.68-0.71 flat across all 24 UTC hours => in gold the
      activity rate is not an instrument of market activity but a constant of the feed.'
      That single sentence is what closes the gold subordination route in c101 sec.5 and
      what sends the next cycle to the indices (H101-E). It is computed over ALL calendar
      days (weekends included, ~28% of the grid) and with |dclose|>0 on XAU_m5_close.npz,
      while the regressor phi actually uses TR>0 on XAU_m5_ohlc.npz. Redo it four ways.

  U3  Is phi<1 the CME settlement break, and does its hour move with US DST? If so the
      'post-break' label c101 cannot separate from 'activity time' is a calendar object
      whose clock position shifts twice a year.

  U4  The phi288 CLOSURE ('day-scale activity regime adds nothing', |95% upper| <= 0.040
      << 0.10 band) was estimated with the same censored dependent variable. Re-run it
      as a Tobit before letting a channel be closed.

Read-only. Analysis only. Writes only under AUREL_RESEARCH/data.
"""
import json, os, time, datetime as dt
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
rng = np.random.default_rng(1010102)
BT = 150
out = []
def P(s=""):
    out.append(str(s)); print(s)

def ols(Yw, X):
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    b, *_ = np.linalg.lstsq(A, Yw, rcond=None); return b

class DayBoot:
    def __init__(self, days):
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = rng.integers(0, self.nd, self.nd); L = self.lens[pick]; tot = int(L.sum())
        off = np.r_[0, np.cumsum(L)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, L) + np.repeat(self.starts[pick], L)]

def tobit(Yw, X, cens, lim, b0=None):
    A = np.column_stack([np.ones(len(Yw))] + [X[:, j] for j in range(X.shape[1])])
    u = ~cens; Au, Yu = A[u], Yw[u]; Ac, Lc = A[cens], lim[cens]
    if b0 is None: b0, *_ = np.linalg.lstsq(A, Yw, rcond=None)
    r = Yw - A @ b0
    th0 = np.r_[b0, np.log(max(np.std(r), 1e-6))]
    def nll(th):
        b = th[:-1]; s = np.exp(th[-1])
        zz = (Yu - Au @ b) / s; w = (Lc - Ac @ b) / s
        lp = norm.logcdf(w)
        f = -(-0.5 * np.sum(zz * zz) - len(Yu) * th[-1] + np.sum(lp))
        lam = np.exp(norm.logpdf(w) - lp)
        gb = (Au.T @ zz) / s - (Ac.T @ lam) / s
        gs = np.sum(zz * zz - 1.0) - np.sum(lam * w)
        return f, -np.r_[gb, gs]
    rr = minimize(nll, th0, jac=True, method="L-BFGS-B", options=dict(maxiter=400, ftol=1e-11))
    return rr.x[:-1], float(np.exp(rr.x[-1]))

TRUE_WD = lambda t: ((t // 86400) + 3) % 7      # 1970-01-01 = Thursday = idx 3 (0=Mon)
C101_WD = lambda t: ((t // 86400) + 4) % 7      # what c101 used

P("# REFUTE c101 - attack B (the DATA_MAP instrument fact, and the phi288 closure)")
P("")

# ================================================================ U1 weekday map
P("## U1 - the weekday filter c101 used in sec.6 and c101c sec.B")
P("")
for d_ in range(7, 14):
    t = int(dt.datetime(2026, 12, d_, tzinfo=dt.timezone.utc).timestamp())
    nmv = dt.datetime.utcfromtimestamp(t).strftime("%a")
    P("  2026-12-%02d %s : true idx %d | c101 idx %d | kept by c101's 'wd<=4 = Mon-Fri'? %s" % (
        d_, nmv, TRUE_WD(t), C101_WD(t), "YES" if C101_WD(t) <= 4 else "NO"))
P("")
P("**c101's 'weekdays' = {Sun, Mon, Tue, Wed, Thu}. Friday is dropped, Sunday is kept.**")
P("")

# ================================================================ U2 XAU hour profile 4 ways
P("## U2 - 'XAU activity is a flat feed constant across all 24 UTC hours'")
P("")
zc = np.load(os.path.join(D, "macro", "XAU_m5_close.npz"))
tc = zc["ts"].astype(np.int64); cc = zc["close"]
act_dc = np.r_[False, np.diff(cc) != 0].astype(float)          # c101's definition
zo = np.load(os.path.join(D, "macro", "XAU_m5_ohlc.npz"))
to = zo["ts"].astype(np.int64); oh, ol, oc = zo["high"], zo["low"], zo["close"]
pc = np.empty_like(oc); pc[0] = oc[0]; pc[1:] = oc[:-1]
tr = np.maximum(oh - ol, np.maximum(np.abs(oh - pc), np.abs(ol - pc)))
act_tr = (tr > 0).astype(float)                                # what phi actually uses
P("grids: close npz %d bars (%s..%s) | ohlc npz %d bars (%s..%s) | same ts? %s" % (
    len(tc), dt.datetime.utcfromtimestamp(int(tc[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(tc[-1])).strftime("%Y-%m-%d"),
    len(to), dt.datetime.utcfromtimestamp(int(to[0])).strftime("%Y-%m-%d"),
    dt.datetime.utcfromtimestamp(int(to[-1])).strftime("%Y-%m-%d"),
    "yes" if (len(tc) == len(to) and np.array_equal(tc, to)) else "NO"))
P("overall active share: |dclose|>0 %.4f | TR>0 %.4f" % (act_dc.mean(), act_tr.mean()))
P("")
hh = ((to // 3600) % 24).astype(int)
wd = TRUE_WD(to)
variants = [
    ("c101: |dclose|>0, ALL days", act_dc, np.ones(len(to), bool)),
    ("TR>0 (the regressor's own def), ALL days", act_tr, np.ones(len(to), bool)),
    ("TR>0, true Mon-Fri only", act_tr, wd <= 4),
    ("TR>0, true Mon-Fri, Sat/Sun bars dropped + Sun-evening open kept", act_tr, wd <= 4),
]
P("| variant | " + " | ".join("h%02d" % h for h in range(24)) + " | min | max | max-min |")
P("|---" * 28 + "|")
prof = {}
for lab, a, msk in variants[:3]:
    row = np.array([a[msk & (hh == h)].mean() for h in range(24)])
    prof[lab] = row
    P("| %s | " % lab + " | ".join("%.2f" % v for v in row) +
      " | %.2f | %.2f | **%.2f** |" % (row.min(), row.max(), row.max() - row.min()))
P("")
rw = prof["TR>0, true Mon-Fri only"]
nb = np.array([h for h in range(24) if h not in (21, 22, 23)])
P("excluding only the settlement-break hours (21,22,23 UTC), true Mon-Fri, TR>0:")
P("  range over the remaining 21 hours = %.4f .. %.4f (spread %.4f), mean %.4f" % (
    rw[nb].min(), rw[nb].max(), rw[nb].max() - rw[nb].min(), rw[nb].mean()))
P("  hours at the extremes: min h%02d, max h%02d" % (nb[np.argmin(rw[nb])], nb[np.argmax(rw[nb])]))
P("")
P("Asian vs US comparison on true weekdays (TR>0): h00-07 %.4f | h08-12 %.4f | h13-20 %.4f" % (
    rw[0:8].mean(), rw[8:13].mean(), rw[13:21].mean()))
P("")

# ================================================================ U3 DST
P("## U3 - is phi<1 the CME settlement break, and does its UTC hour move with US DST?")
P("")
mon = to.astype("datetime64[s]").astype("datetime64[M]").astype(int) % 12 + 1
summer = (mon >= 4) & (mon <= 10)       # crude US-DST proxy (Apr..Oct)
P("| period | h20 | h21 | h22 | h23 | h00 |")
P("|---|---|---|---|---|---|")
for lab, sm in (("Apr-Oct (US DST)", summer), ("Nov-Mar (US standard)", ~summer)):
    m0 = sm & (wd <= 4)
    P("| %s | " % lab + " | ".join("%.3f" % act_tr[m0 & (hh == h)].mean() for h in (20, 21, 22, 23, 0)) + " |")
P("")
P("(if the dead hour moves 21->22 between the two rows, phi<1 is the exchange break and its")
P(" clock position shifts twice a year - so 'post-break' is a moving calendar object, which")
P(" is exactly why a JST-hour FE cannot absorb it.)")
P("")

# ================================================================ U1b index table corrected
P("## U1b - c101c sec.B redone with the correct Mon-Fri (the 'drift is 100%% off-hours' claim)")
P("")
def years_of(t): return t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
tbl = {}
for nm, fn in (("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")):
    zz = np.load(os.path.join(D, "macro", fn))
    t2 = zz["ts"].astype(np.int64); c2 = zz["close"]
    a2 = np.r_[False, np.diff(c2) != 0].astype(float)
    y2 = years_of(t2); h2 = ((t2 // 3600) % 24)
    cash = (h2 >= 14) & (h2 <= 20)
    for tag, m in (("c101 (Sun-Thu)", cash & (C101_WD(t2) <= 4)),
                   ("corrected (Mon-Fri)", cash & (TRUE_WD(t2) <= 4))):
        tbl[(nm, tag)] = {int(y): (float(a2[m & (y2 == y)].mean()), int((m & (y2 == y)).sum()))
                          for y in sorted(set(y2[m].tolist()))}
ys = sorted(set().union(*[set(v.keys()) for v in tbl.values()]))
P("| market / filter | " + " | ".join(str(y) for y in ys) + " |")
P("|---" * (len(ys) + 1) + "|")
for nm in ("XAU", "US500", "US100"):
    for tag in ("c101 (Sun-Thu)", "corrected (Mon-Fri)"):
        d_ = tbl[(nm, tag)]
        P("| %s %s | " % (nm, tag) + " | ".join(
            ("%.2f" % d_[y][0]) if (y in d_ and d_[y][1] > 500) else "-" for y in ys) + " |")
P("")
P("bars per year retained (c101's sanity check 'the grid is full' cannot catch the bug,")
P("because Sun-Thu and Mon-Fri both retain ~5 days x 84 bars x 52 weeks):")
for nm in ("US500",):
    for tag in ("c101 (Sun-Thu)", "corrected (Mon-Fri)"):
        d_ = tbl[(nm, tag)]
        P("  %s %-20s : %s" % (nm, tag, " ".join("%d:%d" % (y, d_[y][1]) for y in ys if y in d_)))
P("")
P("Sunday-only active share in US cash hours (what c101 mixed in):")
for nm, fn in (("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz")):
    zz = np.load(os.path.join(D, "macro", fn))
    t2 = zz["ts"].astype(np.int64); c2 = zz["close"]
    a2 = np.r_[False, np.diff(c2) != 0].astype(float)
    h2 = ((t2 // 3600) % 24); m = (h2 >= 14) & (h2 <= 20) & (TRUE_WD(t2) == 6)
    mf = (h2 >= 14) & (h2 <= 20) & (TRUE_WD(t2) == 4)
    P("  %-6s Sunday %.4f (n %d) vs Friday %.4f (n %d)" % (nm, a2[m].mean(), m.sum(), a2[mf].mean(), mf.sum()))
P("")

# ================================================================ U4 phi288 closure under Tobit
P("## U4 - the phi288 CLOSURE re-estimated with the censoring fixed")
P("")
def roll(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
s14, n14 = roll(tr, 14), roll(act_tr, 14)
s288, n288 = roll(tr, 288), roll(act_tr, 288)
cache = json.load(open(os.path.join(D, "c1_reaccel_paths_2010_2026.json")))
TRD = cache["trades"]; MIN = float(cache["frozen"]["MIN_SL_W"])
cts = np.array([t["entry_time"] for t in TRD], dtype=np.int64)
risk = np.array([float(t["risk"]) for t in TRD]); yr = np.array([int(t["year"]) for t in TRD])
ii = np.clip(np.searchsorted(to, cts, side="left") - 1, 0, None)
price = oc[ii]; ATR = s14[ii] / 14.0; PHI = n14[ii] / 14.0; PHI288 = n288[ii] / 288.0
okm = np.isfinite(ATR) & (ATR > 0) & (PHI > 0) & (price > 0) & np.isfinite(PHI288) & (PHI288 > 0)
cts, risk, yr, price, ATR, PHI288 = (a[okm] for a in (cts, risk, yr, price, ATR, PHI288))
day = cts // 86400
Y = np.log(risk / price); LA = np.log(ATR); LP = np.log(price); L288 = np.log(PHI288)
CENS = risk <= MIN + 1e-9; LIM = np.log(MIN) - LP
P("n %d | sd(log phi288) %.4f | censored share %.4f" % (len(Y), np.std(L288, ddof=1), CENS.mean()))
P("")
P("| window | n | gamma288 OLS | **gamma288 Tobit** | boot se | 95% CI | \\|.\\| 95% upper | prereg band |")
P("|---|---|---|---|---|---|---|---|")
for nm, m in (("IS 2010-2017", yr <= 2017), ("OOS 2018-26H1", yr >= 2018),
              ("REC 2024-26H1", yr >= 2024), ("ALL 16y", np.ones(len(yr), bool))):
    Xm = np.column_stack([LA[m], L288[m], LP[m]])
    bo = ols(Y[m], Xm); bt, _ = tobit(Y[m], Xm, CENS[m], LIM[m], b0=bo)
    Ym, Cm, Lm = Y[m], CENS[m], LIM[m]
    db = DayBoot(day[m]); v = np.full(BT, np.nan)
    for k in range(BT):
        idx = db.draw()
        try: v[k] = tobit(Ym[idx], Xm[idx], Cm[idx], Lm[idx], b0=bt)[0][2]
        except Exception: pass
    v = v[np.isfinite(v)]
    lo, hi = float(np.quantile(v, .025)), float(np.quantile(v, .975))
    P("| %s | %d | %+.4f | **%+.4f** | %.4f | [%+.4f, %+.4f] | %.4f | 0.10 |" % (
        nm, m.sum(), bo[2], bt[2], float(np.std(v, ddof=1)), lo, hi, max(abs(lo), abs(hi))))
P("")
P("elapsed %.1f s" % (time.time() - T0))
open(os.path.join(D, "refute_c101b_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("written: data/refute_c101b_result.md")
