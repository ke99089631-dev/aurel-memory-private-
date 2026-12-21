# -*- coding: utf-8 -*-
"""rf127 shared helpers. READ-ONLY on caches; writes nothing outside AUREL_RESEARCH."""
import json, os
import numpy as np
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def qkey(ts):
    d = datetime.fromtimestamp(int(ts), tz=timezone.utc)
    return d.year * 4 + (d.month - 1) // 3


def qlabel(k):
    return "%dQ%d" % (k // 4, k % 4 + 1)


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
    m = np.isfinite(a) & np.isfinite(b); a, b = a[m], b[m]
    if len(a) < 3: return np.nan, np.nan, len(a)
    ra, rb = rankdata(a), rankdata(b); ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    r = float((ra * rb).sum() / den) if den > 0 else np.nan
    from math import erfc, sqrt
    n = len(a)
    if n < 5 or not np.isfinite(r): return r, np.nan, n
    rr = min(abs(r), 1 - 1e-12)
    t = rr * np.sqrt((n - 2) / max(1e-12, 1 - rr * rr))
    return r, float(erfc(t / sqrt(2))), n


def load():
    d = json.load(open(os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")))
    tr = d["trades"]
    o = dict(
        et=np.array([t["entry_time"] for t in tr], np.int64),
        risk=np.array([t["risk"] for t in tr], float),
        hold=np.array([t["hold"] for t in tr], int),
        R=np.array([t["R"] for t in tr], float),
        exr=np.array([t["exit_reason"] for t in tr], object),
        side=np.array([t["side"] for t in tr], object),
        wk=np.array([t["wall_kind"] for t in tr], object),
        frozen=d["frozen"],
    )
    srt = np.argsort(o["et"], kind="mergesort")
    for k in list(o.keys()):
        if k != "frozen": o[k] = o[k][srt]
    o["q"] = np.array([qkey(t) for t in o["et"]])
    return o


# ---------------- ICC (one-way, identical estimator to c127c) ----------------

def _icc_core(y, inv, n):
    s1 = np.bincount(inv, weights=y); s2 = np.bincount(inv, weights=y * y)
    k = len(n); N = n.sum(); cm = (s1 * s1 / n).sum()
    if k < 2 or N - k < 1: return np.nan, np.nan
    MSB = (cm - s1.sum() ** 2 / N) / (k - 1)
    MSW = (s2.sum() - cm) / (N - k)
    n0 = (N - (n * n).sum() / N) / (k - 1)
    den = MSB + (n0 - 1) * MSW
    return ((MSB - MSW) / den if den != 0 else np.nan), n0


def prep(y, g, minn=30):
    """returns yy, inv, n  after dropping non-finite and cells with < minn obs"""
    m = np.isfinite(y)
    yy, gg = np.asarray(y, float)[m], np.asarray(g)[m]
    u, inv = np.unique(gg, return_inverse=True)
    n = np.bincount(inv).astype(float)
    sel = np.where(n >= minn)[0]
    keep = np.isin(inv, sel)
    yy, inv = yy[keep], inv[keep]
    u2, inv = np.unique(inv, return_inverse=True)
    return yy, inv, np.bincount(inv).astype(float), m, keep


def icc(y, g, minn=30):
    yy, inv, n, _, _ = prep(y, g, minn)
    if len(n) < 2: return np.nan, 0, np.nan, 0
    v, n0 = _icc_core(yy, inv, n)
    return float(v), int(len(n)), float(n0), int(n.sum())


def icc_perm_null(y, g, minn=30, B=200, seed=7):
    """c127's null: full iid shuffle of y (destroys ALL time structure)."""
    rng = np.random.default_rng(seed)
    yy, inv, n, _, _ = prep(y, g, minn)
    if len(n) < 2: return np.nan, np.nan, np.nan
    o, _ = _icc_core(yy, inv, n)
    nul = np.array([_icc_core(yy[rng.permutation(len(yy))], inv, n)[0] for _ in range(B)])
    return float(np.nanmean(nul)), float(np.nanpercentile(nul, 95)), float(np.nanmean(nul >= o))


def icc_se(rho, n0, k):
    """asymptotic SE of one-way ICC (Fisher/Searle)."""
    if not np.isfinite(rho) or n0 <= 1 or k <= 1: return np.nan
    return float(np.sqrt(2 * (1 - rho) ** 2 * (1 + (n0 - 1) * rho) ** 2 / (n0 * (n0 - 1) * (k - 1))))


def runs_of(lab):
    chg = np.concatenate(([True], lab[1:] != lab[:-1]))
    idx = np.where(chg)[0]
    return np.diff(np.concatenate((idx, [len(lab)])))


def make_blocks(N, lengths, off):
    lab = np.zeros(N, int); i = int(off); j = 1
    while i < N:
        Lb = int(lengths[(j - 1) % len(lengths)])
        lab[i:i + Lb] = j; i += Lb; j += 1
    return lab


def null_blocks(y, lab, minn=30, B=200, seed=1271):
    """THE FAIR NULL (rf127a): re-cut the time-ordered sample into contiguous blocks with
    the same size multiset; calendar boundaries destroyed, serial dependence preserved."""
    rng = np.random.default_rng(seed)
    ln = runs_of(lab); med = max(2, int(np.median(ln))); out = []
    for _ in range(B):
        v, _k, _n0, _n = icc(y, make_blocks(len(y), rng.permutation(ln),
                                            int(rng.integers(0, med))), minn)
        out.append(v)
    return np.array(out, float)


def icc_vs_blocks(y, lab, minn=30, B=200, seed=1271):
    obs, k, n0, nn = icc(y, lab, minn)
    nb = null_blocks(y, lab, minn, B, seed)
    return dict(obs=obs, k=k, n0=n0, n=nn, blk_mean=float(np.nanmean(nb)),
                blk_p95=float(np.nanpercentile(nb, 95)),
                p_blk=float(np.nanmean(nb >= obs)),
                ratio=float(obs / np.nanmean(nb)) if np.nanmean(nb) != 0 else np.nan)


def se_strata(d):
    """calendar strata -> integer label array, in trade-time order."""
    et = d["et"]
    dt = [datetime.fromtimestamp(int(t), tz=timezone.utc) for t in et]
    day = et // 86400
    week = np.array([x.isocalendar()[0] * 53 + x.isocalendar()[1] for x in dt])
    month = np.array([x.year * 12 + x.month - 1 for x in dt])
    quarter = d["q"]
    half = np.array([x.year * 2 + (0 if x.month <= 6 else 1) for x in dt])
    year = np.array([x.year for x in dt])
    era = np.array([(x.year - 2010) // 4 for x in dt])
    return dict(day=day, week=week, month=month, quarter=quarter,
                half=half, year=year, era4y=era)
