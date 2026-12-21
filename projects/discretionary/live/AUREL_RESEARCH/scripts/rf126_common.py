# -*- coding: utf-8 -*-
"""rf126 shared helpers. READ-ONLY on caches; writes nothing."""
import json, os
import numpy as np
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINN = 30            # same as c126c
OOS_K = 2019 * 4     # same split as c126c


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
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 3: return np.nan
    ra, rb = rankdata(a), rankdata(b); ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / den) if den > 0 else np.nan


def sp_p(r, n):
    from math import erfc, sqrt
    if n is None or n < 5 or not np.isfinite(r): return np.nan
    rr = min(abs(r), 1 - 1e-12)
    t = rr * np.sqrt((n - 2) / max(1e-12, 1 - rr * rr))
    return float(erfc(t / sqrt(2)))


def qkey(ts):
    d = datetime.fromtimestamp(int(ts), tz=timezone.utc); return d.year * 4 + (d.month - 1) // 3


def qlabel(k): return "%dQ%d" % (k // 4, k % 4 + 1)


def sb(r): return 2 * r / (1 + r) if np.isfinite(r) and r > -1 else np.nan


def ols_resid(y, X):
    y = np.asarray(y, float)
    M = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in X])
    b, *_ = np.linalg.lstsq(M, y, rcond=None)
    yh = M @ b
    ss = 1 - ((y - yh) ** 2).sum() / max(1e-30, ((y - y.mean()) ** 2).sum())
    return y - yh, float(ss), b


def ar1_of(series):
    """lag-1 Spearman of a quarterly series assumed already consecutive-filtered."""
    x, y = series[:-1], series[1:]
    r = spearman(x, y); return r, sp_p(r, len(x))


def load_trades():
    d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
    tr = d["trades"]
    out = dict(
        et=np.array([t["entry_time"] for t in tr], np.int64),
        risk=np.array([t["risk"] for t in tr], float),
        hold=np.array([t["hold"] for t in tr], int),
        R=np.array([t["R"] for t in tr], float),
        mlen=np.array([len(t["mfe"]) for t in tr], int),
        mx=np.array([max(t["mfe"]) for t in tr], float),
        frozen=d["frozen"],
    )
    # uniform K-bar reach (no heterogeneous censoring): max over first K bars
    for K in (12, 24, 48):
        out["mxK%d" % K] = np.array([max(t["mfe"][:K + 1]) for t in tr], float)
    out["q"] = np.array([qkey(t) for t in out["et"]])
    out["day"] = out["et"] // 86400
    return out


def quarters(q, minn=MINN):
    return np.array([k for k in np.unique(q) if (q == k).sum() >= minn])


def qmean(vals, q, qs, mask=None):
    """quarterly mean of vals (optionally over a subset mask); nan if <8 obs in quarter."""
    o = np.full(len(qs), np.nan)
    for i, k in enumerate(qs):
        m = (q == k)
        if mask is not None: m = m & mask
        if m.sum() >= 8: o[i] = vals[m].mean()
    return o


def qfrac(vals, q, qs, thr, mask=None):
    o = np.full(len(qs), np.nan)
    for i, k in enumerate(qs):
        m = (q == k)
        if mask is not None: m = m & mask
        if m.sum() >= 8: o[i] = (vals[m] >= thr).mean()
    return o


def xau_bars():
    z = np.load(os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz"))
    ts, cl = z["ts"], z["close"]
    keep = np.concatenate(([True], cl[1:] != cl[:-1]))
    return ts[keep], cl[keep]


def quarterly_vol_level(qs):
    """same construction as c126c: active-bar logret sd and mean price per quarter."""
    ts_a, c_a = xau_bars()
    r_a = np.diff(np.log(c_a)); qb = np.array([qkey(t) for t in ts_a[1:]])
    vol = np.array([r_a[qb == k].std(ddof=1) if (qb == k).sum() > 2 else np.nan for k in qs])
    lvl = np.array([c_a[1:][qb == k].mean() if (qb == k).sum() > 0 else np.nan for k in qs])
    return vol, lvl


def entry_sigma(et, win=288):
    """c126 s_t definition: sd(last `win` active logrets, t and earlier) * price_t * sqrt(win).
    Floor-free, SL-independent price scale at each trade's entry."""
    ts_a, c_a = xau_bars()
    r = np.diff(np.log(c_a))                 # r[i] belongs to bar i+1 (ts_a[i+1])
    cs = np.concatenate(([0.0], np.cumsum(r)))
    cs2 = np.concatenate(([0.0], np.cumsum(r * r)))
    n = len(r)
    idx = np.arange(n)
    lo = np.maximum(0, idx - win + 1)
    cnt = (idx - lo + 1).astype(float)
    s1 = cs[idx + 1] - cs[lo]
    s2 = cs2[idx + 1] - cs2[lo]
    var = np.maximum(0.0, (s2 - s1 * s1 / cnt) / np.maximum(1.0, cnt - 1))
    sd = np.sqrt(var)                        # sd of returns ending at bar idx+1
    sd_full = np.concatenate(([np.nan], sd))  # aligned to ts_a index
    # trade entry -> last active bar at or before entry_time
    j = np.searchsorted(ts_a, et, side="right") - 1
    ok = (j >= win) & (j < len(ts_a))
    sig = np.full(len(et), np.nan)
    jj = j[ok]
    sig[ok] = sd_full[jj] * c_a[jj] * np.sqrt(win)
    return sig, ok


def c2(inst_prevq, target_q, qs, oos_k=OOS_K):
    """C2 as in c126c: prev-quarter instrument -> this-quarter target, consecutive quarters only."""
    cons = qs[1:] == qs[:-1] + 1
    kk = qs[1:][cons]
    x = np.asarray(inst_prevq, float)[:-1][cons]
    y = np.asarray(target_q, float)[1:][cons]
    good = np.isfinite(x) & np.isfinite(y)
    x, y, kk = x[good], y[good], kk[good]
    nis = kk < oos_k
    out = {}
    for nm, sel in (("all", np.ones(len(kk), bool)), ("IS", nis), ("OOS", ~nis)):
        if sel.sum() < 5: out[nm] = (np.nan, np.nan, int(sel.sum())); continue
        r = spearman(x[sel], y[sel]); out[nm] = (r, sp_p(r, int(sel.sum())), int(sel.sum()))
    out["_xy"] = (x, y, kk)
    return out


def fmt(o, key):
    r, p, n = o[key]
    return "%s=%+.3f(p=%.4f,n=%d)" % (key, r, p, n)
