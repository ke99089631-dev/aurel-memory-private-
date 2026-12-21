# -*- coding: utf-8 -*-
"""rf129 common: exact re-implementation of c129d's statistic + FFT all-shift null.

c129d statistic (reproduced bit-for-bit in logic):
  s_i(K) = mean(|R|_{i-K..i-1})            (trade INDEX, strictly < i)
  b_i    = expanding_mean(s_{<i})
  w_i    = clip(b_i/s_i, 0.25, 4.00); w[:1000] = 1
  per window: wb = mean(w|window); aligned var = var(w/wb * r, ddof=1)
  null    = {var(roll(w,k)/wb * r) : k = 1..m-1}   (exhaustive circular shift)
  align%  = 100*(1 - v_al/mean(null)); p = (#{null <= v_al}+1)/m
The exhaustive null is computed in O(m log m) by FFT instead of O(m^2).
READ-ONLY. No orders. No MT5.
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "data", "c1_reaccel_paths_2010_2026.json")
CLIP_LO, CLIP_HI, BURNIN = 0.25, 4.00, 1000
TRIG_SPREAD = 0.22  # frozen in the cache meta
KS = (25, 50, 250)


def load():
    d = json.load(open(CACHE, encoding="utf-8"))
    tr = sorted(d["trades"], key=lambda t: t["entry_time"])
    o = {
        "R": np.array([t["R"] for t in tr], float),
        "year": np.array([t["year"] for t in tr], int),
        "risk": np.array([t["risk"] for t in tr], float),
        "entry": np.array([t["entry_time"] for t in tr], float),
        "hold": np.array([t["hold"] for t in tr], float),
        "exit_reason": np.array([t["exit_reason"] for t in tr]),
        "jh": np.array([t["jh"] for t in tr], int),
    }
    o["exit"] = o["entry"] + o["hold"] * 300.0
    o["n"] = len(o["R"])
    return o


def windows(year, n):
    ev = np.arange(n) >= BURNIN
    return {
        "IS_2010_17":     ev & (year <= 2017),
        "OOS_2018_26":    ev & (year >= 2018),
        "OOS_2018_21":    ev & (year >= 2018) & (year <= 2021),
        "recent_2022_26": ev & (year >= 2022),
    }


def w_from_s(s):
    """b = expanding mean of s over strictly earlier indices; w = clip(b/s)."""
    n = len(s)
    sv = np.nan_to_num(s)
    vl = (~np.isnan(s)).astype(float)
    cs = np.concatenate([[0.0], np.cumsum(sv)])
    cc = np.concatenate([[0.0], np.cumsum(vl)])
    b = np.full(n, np.nan)
    i = np.arange(1, n)
    b[i] = np.where(cc[i] > 0, cs[i] / np.maximum(cc[i], 1), np.nan)
    w = np.ones(n)
    ok = (~np.isnan(s)) & (~np.isnan(b)) & (s > 0)
    w[ok] = np.clip(b[ok] / s[ok], CLIP_LO, CLIP_HI)
    w[:BURNIN] = 1.0
    return w


def s_index(a, K):
    """c129's predictor: trailing mean of a over trade indices i-K..i-1."""
    n = len(a)
    cum = np.concatenate([[0.0], np.cumsum(a)])
    s = np.full(n, np.nan)
    idx = np.arange(K, n)
    s[idx] = (cum[idx] - cum[idx - K]) / K
    return s


def s_pointintime(a, entry, exit_, K):
    """rf129-R1: trailing mean of a over the K most recently CLOSED trades,
    i.e. only trades j with exit_time_j <= entry_time_i are usable at entry i."""
    o = np.argsort(exit_, kind="mergesort")
    xs = exit_[o]
    asort = a[o]
    cum = np.concatenate([[0.0], np.cumsum(asort)])
    q = np.searchsorted(xs, entry, side="right")  # how many are closed by entry_i
    s = np.full(len(a), np.nan)
    ok = q >= K
    s[ok] = (cum[q[ok]] - cum[q[ok] - K]) / K
    return s


def allshift_var(w, r):
    """Exact var(roll(w,k)/mean(w) * r, ddof=1) for every k = 0..m-1 via FFT.
    Returns (v_aligned, null_array_k=1..m-1)."""
    m = len(w)
    wb = float(w.mean())
    W = np.fft.rfft(w); Rr = np.fft.rfft(r)
    W2 = np.fft.rfft(w * w); R2 = np.fft.rfft(r * r)
    s1 = np.fft.irfft(np.conj(W) * Rr, n=m)      # s1[k] = sum_i w[i-k] r[i]
    s2 = np.fft.irfft(np.conj(W2) * R2, n=m)     # s2[k] = sum_i w[i-k]^2 r[i]^2
    sx = s1 / wb
    sxx = s2 / (wb * wb)
    v = (sxx - sx * sx / m) / (m - 1)
    return float(v[0]), v[1:]


def cell(w_full, r_full, mask):
    w = w_full[mask]; r = r_full[mask]; m = len(r)
    v_al, null = allshift_var(w, r)
    nm = float(null.mean()); nsd = float(null.std(ddof=1))
    return {
        "n": m,
        "var_flat": float(np.var(r, ddof=1)),
        "var_aligned": v_al,
        "var_null_mean": nm,
        "align_pct": 100.0 * (1.0 - v_al / nm),
        "p": float((np.sum(null <= v_al) + 1) / m),
        "z": float((v_al - nm) / nsd),
        "t": float((nm - v_al) / nsd),   # positive = variance reduced vs misaligned
        "mean_R": float(r.mean()),
        "mean_w": float(w.mean()),
        "_null_t": (nm - null) / nsd,    # standardised null, for family max-T
    }


def table(w_by_K, r, wins, keep_null=False):
    out = {}
    for wn, mask in wins.items():
        out[wn] = {}
        for K in KS:
            c = cell(w_by_K[K], r, mask)
            if not keep_null:
                c.pop("_null_t")
            out[wn][f"K{K}"] = c
    return out


def fmt(tab):
    lines = []
    for wn, row in tab.items():
        s = " | ".join(
            f"K{K}: {row[f'K{K}']['align_pct']:+.2f}% p={row[f'K{K}']['p']:.4f} z={row[f'K{K}']['z']:+.2f}"
            for K in KS)
        lines.append(f"  {wn:16s} n={row['K25']['n']:5d} meanR={row['K25']['mean_R']:+.4f}  {s}")
    return "\n".join(lines)


def save(obj, name, log_lines):
    json.dump(obj, open(os.path.join(ROOT, "data", name + ".json"), "w", encoding="utf-8"),
              indent=1, ensure_ascii=False, default=float)
    open(os.path.join(ROOT, "data", name + "_log.txt"), "w", encoding="utf-8").write("\n".join(log_lines))
