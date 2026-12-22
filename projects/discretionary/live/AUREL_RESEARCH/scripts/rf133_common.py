# -*- coding: utf-8 -*-
"""
[rf133_common] 2026-12-23 反証レーン共通部。
c133 / c133c と **ビット単位で同じ** 窓作り・記録数・delta を使う（実装差を反証の交絡にしないため）。
出典: scripts/c133c_horizon.py L28-51（rec_count / Ntot / load / windows）。
"""
import os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")

GAP = 12
T2020 = 1577836800; T2023 = 1672531200
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}


# ---------- c133c と同一（改変禁止） ----------
def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)


def Ntot(X):
    return rec_count(X).astype(np.float64) + rec_count(-X).astype(np.float64)


def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0); rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    return dict(d=d, td=td, zero=zero, grp=np.searchsorted(brk, np.arange(len(d)), side="right"))


def windows(D, n=128):
    idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    keep = (np.arange(len(idx)) - first) < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    X = D["d"][sel].reshape(W, n); T = D["td"][sel].reshape(W, n)
    # 位置 = セッション内の窓の順番（c133 の位置残差で使う）
    gw = D["grp"][sel].reshape(W, n)[:, 0]
    pos = np.zeros(W, dtype=np.int64)
    if W:
        chg = np.flatnonzero(np.diff(gw) != 0) + 1
        starts = np.concatenate(([0], chg))
        base = np.zeros(W, dtype=np.int64)
        for s, e2 in zip(starts, np.concatenate((chg, [W]))):
            base[s:e2] = np.arange(e2 - s)
        pos = base
    return dict(X=X, t0=T[:, 0], t1=T[:, -1], W=W, grp=gw, pos=pos)


def ac1(v):
    v = np.asarray(v, float)
    if len(v) < 8: return np.nan
    a, b = v[:-1], v[1:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


# ---------- rf133 の追加部 ----------
def draws(w, B, seed):
    """窓内置換を B 回引いて Ntot を返す（W×B）。"""
    rg = np.random.default_rng(seed)
    out = np.empty((w["W"], B))
    for b in range(B):
        P = rg.random(w["X"].shape).argsort(axis=1)
        out[:, b] = Ntot(np.take_along_axis(w["X"], P, axis=1))
    return out


def eras_for(a, t0):
    if a == "XAU":
        return [("IS 2010-2019", t0 < T2020), ("OOS 2020-2026H1", t0 >= T2020)]
    return [("IS' 2020-2022", (t0 >= T2020) & (t0 < T2023)), ("OOS' 2023-2026H1", t0 >= T2023)]


def month_key(t0):
    return np.asarray(t0, dtype="datetime64[s]").astype("datetime64[M]").astype(int)


def year_key(t0):
    return np.asarray(t0, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def monthly(vals, mo, mask, min_w=20, agg="mean"):
    """c133c L78-80 と同じ規約（ただし min_w / agg を外から掃けるようにした）。"""
    f = np.mean if agg == "mean" else np.median
    um = np.unique(mo[mask]); ser = []; keys = []
    for k in um:
        s = mask & (mo == k)
        if s.sum() >= min_w:
            ser.append(float(f(vals[s]))); keys.append(int(k))
    return np.asarray(ser), np.asarray(keys)


def null_iid(ser, B=2000, seed=31):
    """c133c の帰無（系列内トレンドも破壊する iid 置換）。"""
    rg = np.random.default_rng(seed)
    return np.array([ac1(rg.permutation(ser)) for _ in range(B)])


def null_trend(ser, B=2000, deg=1, seed=1733):
    """★rf133 A1: トレンド保存帰無。決定論的トレンドを残し、残差の順序だけ壊す。"""
    rg = np.random.default_rng(seed)
    x = np.arange(len(ser), dtype=float)
    co = np.polyfit(x, ser, deg); tr = np.polyval(co, x); res = ser - tr
    return np.array([ac1(tr + rg.permutation(res)) for _ in range(B)]), tr, res


def band(nl, lo=5, hi=95):
    return float(np.percentile(nl, lo)), float(np.percentile(nl, hi))


def p_right(obs, nl):
    nl = np.asarray(nl, float); nl = nl[~np.isnan(nl)]
    return float((1 + (nl >= obs).sum()) / (len(nl) + 1))


def bh(pvals, q=0.10):
    """Benjamini-Hochberg。有意となる p の閾値を返す（無ければ 0.0）。"""
    p = np.sort(np.asarray(pvals, float)); m = len(p)
    if m == 0: return 0.0
    ok = p <= (np.arange(1, m + 1) / m) * q
    return float(p[ok].max()) if ok.any() else 0.0
