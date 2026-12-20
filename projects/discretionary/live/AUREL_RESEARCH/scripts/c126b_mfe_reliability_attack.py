# -*- coding: utf-8 -*-
"""c126b (POST-HOC / explicitly labelled): attack c125b's headline r_xx(quarterly mean max(mfe_R))=0.934
with the SAME overlap critique that killed c126's geometry rho_q, plus the operational AR(1) test
that c125 never ran. Read-only, existing caches only.
"""
import json, os, time
import numpy as np
from datetime import datetime, timezone
import importlib.util

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("c126", os.path.join(ROOT, "scripts", "c126_reach_regime.py"))
# do not execute c126; re-implement the few helpers locally
rng = np.random.default_rng(777)
log = []
def P(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s, flush=True)

def rankdata(x):
    x = np.asarray(x, float); o = np.argsort(x, kind="mergesort")
    r = np.empty(len(x), float); r[o] = np.arange(1, len(x) + 1); sx = x[o]; i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sx[j + 1] == sx[i]: j += 1
        if j > i: r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r
def spearman(a, b):
    ra, rb = rankdata(a), rankdata(b); ra -= ra.mean(); rb -= rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else np.nan
def sp_p(r, n):
    from math import erfc, sqrt
    if n < 5 or not np.isfinite(r): return np.nan
    t = r * np.sqrt((n - 2) / max(1e-12, 1 - r * r)); return float(erfc(abs(t) / sqrt(2)))
def qkey(ts):
    d = datetime.fromtimestamp(int(ts), tz=timezone.utc); return d.year * 4 + (d.month - 1) // 3
def qlabel(k): return "%dQ%d" % (k // 4, k % 4 + 1)
def sb(r): return 2 * r / (1 + r) if np.isfinite(r) and r > -1 else np.nan

d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
mx = np.array([max(t["mfe"]) for t in tr], float)
R = np.array([t["R"] for t in tr], float)
hold = np.array([t["hold"] for t in tr], float)
q = np.array([qkey(t) for t in et])
day = et // 86400
o = np.argsort(et); et, mx, R, hold, q, day = et[o], mx[o], R[o], hold[o], q[o], day[o]
P("trades=%d quarters=%d span=%s..%s  mean max(mfe)=%.4f mean R=%+.4f"
  % (len(tr), len(np.unique(q)), qlabel(q[0]), qlabel(q[-1]), mx.mean(), R.mean()))

MINN = 30
qs = np.array([k for k in np.unique(q) if (q == k).sum() >= MINN])

def qmean(vals):
    return np.array([vals[q == k].mean() for k in qs])

def split_half(vals, mode):
    a1, a2, ks = [], [], []
    for k in qs:
        m = np.where(q == k)[0]
        if mode == "index":   g = (np.arange(len(m)) % 2) == 0
        elif mode == "day":   g = (day[m] % 2) == 0
        elif mode == "half":  g = np.arange(len(m)) < len(m) // 2
        elif mode == "dayblk":                      # alternate blocks of 5 calendar days
            g = ((day[m] // 5) % 2) == 0
        if g.sum() < 8 or (~g).sum() < 8: continue
        ks.append(k); a1.append(vals[m][g].mean()); a2.append(vals[m][~g].mean())
    r = spearman(a1, a2); return r, sb(r), len(ks)

P("--- B1: split-half reliability of quarterly means (4 splits) [POST-HOC attack on c125b] ---")
B1 = {}
for name, vals in [("max_mfe", mx), ("R", R), ("hold", hold)]:
    B1[name] = {}
    row = []
    for mode in ["index", "day", "dayblk", "half"]:
        r, rxx, nq = split_half(vals, mode)
        B1[name][mode] = dict(r_half=r, r_xx=rxx, nq=nq); row.append("%s=%.3f" % (mode, rxx))
    # moment estimate with trade-count vs day-count as effective n
    m_q = qmean(vals)
    sd_q = np.array([vals[q == k].std(ddof=1) for k in qs])
    n_tr = np.array([(q == k).sum() for k in qs], float)
    n_day = np.array([len(np.unique(day[q == k])) for k in qs], float)
    vb = float(np.var(m_q, ddof=1))
    rf_tr = max(0.0, 1 - float(np.mean(sd_q ** 2 / n_tr)) / vb)
    rf_day = max(0.0, 1 - float(np.mean(sd_q ** 2 / n_day)) / vb)
    B1[name]["moment"] = dict(var_between=vb, real_frac_ntrades=rf_tr, real_frac_ndays=rf_day,
                              mean_n_trades=float(n_tr.mean()), mean_n_days=float(n_day.mean()))
    P("  [%-8s] r_xx %s | real_frac n=trades %.3f -> n=days %.3f (n_tr=%.0f n_day=%.0f)"
      % (name, "  ".join(row), rf_tr, rf_day, n_tr.mean(), n_day.mean()))

P("--- B2: is quarterly max(mfe_R) just realized volatility? ---")
z = np.load(os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz"))
ts, cl = z["ts"], z["close"]
keep = np.concatenate(([True], cl[1:] != cl[:-1]))
ts_a, c_a = ts[keep], cl[keep]
r_a = np.diff(np.log(c_a))
qb = np.array([qkey(t) for t in ts_a[1:]])
vol_q, lvl_q = [], []
for k in qs:
    m = qb == k
    vol_q.append(r_a[m].std(ddof=1) if m.sum() > 100 else np.nan)
    lvl_q.append(c_a[1:][m].mean() if m.sum() > 100 else np.nan)
vol_q = np.array(vol_q); lvl_q = np.array(lvl_q)
m_mfe = qmean(mx); m_R = qmean(R); m_hold = qmean(hold)
ok = np.isfinite(vol_q)
B2 = {}
for nm, v in [("vol_level", vol_q), ("ann_vol_pct", vol_q * np.sqrt(288 * 252) * 100), ("price_level", lvl_q)]:
    r = spearman(m_mfe[ok], v[ok]); B2[nm] = dict(rho=r, p=sp_p(r, ok.sum()))
    P("  rho(quarterly mean max(mfe_R), %s) = %+.4f (p=%.5f, nq=%d)" % (nm, r, sp_p(r, ok.sum()), ok.sum()))
dv = np.diff(np.log(vol_q[ok])); dm = np.diff(m_mfe[ok])
r = spearman(dm, dv); B2["dvol"] = dict(rho=r, p=sp_p(r, len(dv)))
P("  rho(d mean max(mfe_R), dlog vol) = %+.4f (p=%.5f)" % (r, sp_p(r, len(dv))))
r = spearman(m_mfe[ok], m_hold[ok]); B2["hold"] = dict(rho=r, p=sp_p(r, ok.sum()))
P("  rho(quarterly mean max(mfe_R), mean hold bars) = %+.4f (p=%.5f)" % (r, sp_p(r, ok.sum())))

P("--- B3: THE operational test c125 never ran: does quarterly max(mfe_R) persist? ---")
CUT = 2019 * 4
def ar1(ks, m, lo=None, hi=None):
    cons = ks[1:] == ks[:-1] + 1
    x, y, kk = m[:-1][cons], m[1:][cons], ks[1:][cons]
    sel = np.ones(len(kk), bool)
    if lo is not None: sel &= kk >= lo
    if hi is not None: sel &= kk < hi
    if sel.sum() < 8: return np.nan, np.nan, int(sel.sum())
    r = spearman(x[sel], y[sel]); return r, sp_p(r, int(sel.sum())), int(sel.sum())
B3 = {}
for nm, v in [("max_mfe", m_mfe), ("R", m_R), ("vol", vol_q), ("hold", m_hold)]:
    vv = np.where(np.isfinite(v), v, np.nan)
    good = np.isfinite(vv)
    ks2, v2 = qs[good], vv[good]
    a = ar1(ks2, v2); i = ar1(ks2, v2, hi=CUT); oo = ar1(ks2, v2, lo=CUT)
    B3[nm] = dict(all=a, IS=i, OOS=oo)
    P("  [%-8s] AR1 all=%+.3f(p=%.4f,n=%d)  IS=%+.3f(p=%.4f,n=%d)  OOS=%+.3f(p=%.4f,n=%d)"
      % (nm, a[0], a[1], a[2], i[0], i[1], i[2], oo[0], oo[1], oo[2]))

# lag-1 of vol predicting mfe (cross-persistence), the only ex-ante-usable version
cons = qs[1:] == qs[:-1] + 1
okc = cons & np.isfinite(vol_q[:-1]) & np.isfinite(m_mfe[1:])
r = spearman(vol_q[:-1][okc], m_mfe[1:][okc]); B3["vol_prev_to_mfe"] = dict(rho=r, p=sp_p(r, okc.sum()), n=int(okc.sum()))
P("  rho(prev-quarter vol, this-quarter mean max(mfe_R)) = %+.4f (p=%.4f, n=%d)" % (r, sp_p(r, okc.sum()), okc.sum()))

out = dict(note="POST-HOC. attack on c125b r_xx=0.934 + AR(1) never run in c125",
           n_trades=len(tr), nq=int(len(qs)), B1=B1, B2=B2, B3=B3, runtime_s=time.time() - T0)
with open(os.path.join(ROOT, "data", "c126b_mfe_reliability_attack.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(ROOT, "data", "c126b_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("DONE t=%.1fs" % (time.time() - T0))
