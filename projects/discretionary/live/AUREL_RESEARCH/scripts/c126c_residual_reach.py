# -*- coding: utf-8 -*-
"""c126c (POST-HOC): is there ANY reach regime left after realized vol + price level are removed?
and is the persistent part ex-ante usable on a MEASURABLE (binary) target instead of mean R?
Read-only, existing caches only.
"""
import json, os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time(); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
def ols_resid(y, X):
    X = np.column_stack([np.ones(len(y))] + list(X))
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    yh = X @ b
    ss = 1 - ((y - yh) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return y - yh, float(ss), b
def ar1(ks, m, lo=None, hi=None):
    cons = ks[1:] == ks[:-1] + 1
    x, y, kk = m[:-1][cons], m[1:][cons], ks[1:][cons]
    sel = np.ones(len(kk), bool)
    if lo is not None: sel &= kk >= lo
    if hi is not None: sel &= kk < hi
    if sel.sum() < 8: return np.nan, np.nan, int(sel.sum())
    r = spearman(x[sel], y[sel]); return r, sp_p(r, int(sel.sum())), int(sel.sum())

d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
et = np.array([t["entry_time"] for t in tr], np.int64)
mx = np.array([max(t["mfe"]) for t in tr], float)
R = np.array([t["R"] for t in tr], float)
q = np.array([qkey(t) for t in et]); day = et // 86400
MINN = 30
qs = np.array([k for k in np.unique(q) if (q == k).sum() >= MINN])
m_mfe = np.array([mx[q == k].mean() for k in qs])
m_R = np.array([R[q == k].mean() for k in qs])

z = np.load(os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz"))
ts, cl = z["ts"], z["close"]
keep = np.concatenate(([True], cl[1:] != cl[:-1])); ts_a, c_a = ts[keep], cl[keep]
r_a = np.diff(np.log(c_a)); qb = np.array([qkey(t) for t in ts_a[1:]])
vol_q = np.array([r_a[qb == k].std(ddof=1) for k in qs])
lvl_q = np.array([c_a[1:][qb == k].mean() for k in qs])

P("nq=%d  %s..%s" % (len(qs), qlabel(qs[0]), qlabel(qs[-1])))
P("--- C1: decompose quarterly mean max(mfe_R) on log(vol) + log(price) ---")
res, r2, b = ols_resid(m_mfe, [np.log(vol_q), np.log(lvl_q)])
P("  R^2 = %.4f   (beta_logvol=%+.4f  beta_logprice=%+.4f)" % (r2, b[1], b[2]))
res_v, r2v, _ = ols_resid(m_mfe, [np.log(vol_q)])
P("  R^2 vol only = %.4f ; price only = %.4f" % (r2v, ols_resid(m_mfe, [np.log(lvl_q)])[1]))

a = ar1(qs, m_mfe); ar_res = ar1(qs, res)
ai = ar1(qs, res, hi=2019 * 4); ao = ar1(qs, res, lo=2019 * 4)
P("  AR1 raw max(mfe)   = %+.3f (p=%.4f)" % (a[0], a[1]))
P("  AR1 RESIDUAL       = %+.3f (p=%.4f, n=%d) | IS %+.3f (p=%.4f) | OOS %+.3f (p=%.4f)"
  % (ar_res[0], ar_res[1], ar_res[2], ai[0], ai[1], ao[0], ao[1]))

# residual reliability: split-half of residualised quarterly means
def split_half_resid(mode):
    a1, a2, ks = [], [], []
    for k in qs:
        m = np.where(q == k)[0]
        if mode == "day": g = (day[m] % 2) == 0
        elif mode == "dayblk": g = ((day[m] // 5) % 2) == 0
        else: g = (np.arange(len(m)) % 2) == 0
        if g.sum() < 8 or (~g).sum() < 8: continue
        ks.append(k); a1.append(mx[m][g].mean()); a2.append(mx[m][~g].mean())
    ks = np.array(ks); a1 = np.array(a1); a2 = np.array(a2)
    sel = np.isin(qs, ks)
    X = [np.log(vol_q[sel]), np.log(lvl_q[sel])]
    e1, _, _ = ols_resid(a1, X); e2, _, _ = ols_resid(a2, X)
    r = spearman(e1, e2); return r, sb(r), len(ks)
C1b = {}
row = []
for mode in ["day", "dayblk", "index"]:
    r, rxx, nq = split_half_resid(mode); C1b[mode] = dict(r_half=r, r_xx=rxx, nq=nq)
    row.append("%s=%.3f" % (mode, rxx))
P("  residual r_xx (3 splits): %s   <- is there a reach regime BEYOND vol+level?" % "  ".join(row))

P("--- C2: ex-ante usable? prev-quarter instruments -> this-quarter MEASURABLE geometry ---")
hit15 = np.array([(mx[q == k] >= 1.5).mean() for k in qs])
hit20 = np.array([(mx[q == k] >= 2.0).mean() for k in qs])
hit10 = np.array([(mx[q == k] >= 1.0).mean() for k in qs])
cons = qs[1:] == qs[:-1] + 1
kk = qs[1:][cons]
C2 = {}
for tgt_name, tgt in [("P(mfe>=1.0)", hit10), ("P(mfe>=1.5)", hit15), ("P(mfe>=2.0)", hit20), ("meanR", m_R)]:
    C2[tgt_name] = {}
    for inst_name, inst in [("prev mean max(mfe)", m_mfe), ("prev vol", vol_q)]:
        x = inst[:-1][cons]; y = tgt[1:][cons]
        rall = spearman(x, y); nis = kk < 2019 * 4
        ris = spearman(x[nis], y[nis]); ros = spearman(x[~nis], y[~nis])
        C2[tgt_name][inst_name] = dict(all=[rall, sp_p(rall, len(x))], IS=[ris, sp_p(ris, nis.sum())],
                                       OOS=[ros, sp_p(ros, (~nis).sum())])
        P("  %-12s <- %-20s all=%+.3f(p=%.4f) IS=%+.3f(p=%.4f) OOS=%+.3f(p=%.4f)"
          % (tgt_name, inst_name, rall, sp_p(rall, len(x)), ris, sp_p(ris, nis.sum()), ros, sp_p(ros, (~nis).sum())))

# reliability of the binary targets (are THEY measurable, unlike mean R?)
P("--- C3: are the binary TP-hit targets themselves measurable at quarterly level? ---")
C3 = {}
for nm, thr in [("P(mfe>=1.0)", 1.0), ("P(mfe>=1.5)", 1.5), ("P(mfe>=2.0)", 2.0)]:
    row = []
    C3[nm] = {}
    for mode in ["day", "dayblk", "index"]:
        a1, a2 = [], []
        for k in qs:
            m = np.where(q == k)[0]
            if mode == "day": g = (day[m] % 2) == 0
            elif mode == "dayblk": g = ((day[m] // 5) % 2) == 0
            else: g = (np.arange(len(m)) % 2) == 0
            if g.sum() < 8 or (~g).sum() < 8: continue
            a1.append((mx[m][g] >= thr).mean()); a2.append((mx[m][~g] >= thr).mean())
        r = spearman(a1, a2); C3[nm][mode] = sb(r); row.append("%s=%.3f" % (mode, sb(r)))
    P("  %-12s r_xx: %s" % (nm, "  ".join(row)))

out = dict(note="POST-HOC supplementary to c126", nq=int(len(qs)),
           C1=dict(r2_vol_price=r2, r2_vol=r2v, beta=[float(x) for x in b],
                   ar1_raw=a, ar1_resid=ar_res, ar1_resid_IS=ai, ar1_resid_OOS=ao, resid_rxx=C1b),
           C2=C2, C3=C3, runtime_s=time.time() - T0)
with open(os.path.join(ROOT, "data", "c126c_residual_reach.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, default=float)
with open(os.path.join(ROOT, "data", "c126c_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(log))
P("DONE t=%.1fs" % (time.time() - T0))
