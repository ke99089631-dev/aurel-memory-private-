# -*- coding: utf-8 -*-
"""[rf132 共通] 2026-12-22 反証レーン — c132 の記録統計 D を独立に再実装する。
読取りのみ・発注ゼロ・MT5 非接続・R 不使用。事前固定 = data/rf132_prereg.md
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
MAC = os.path.join(DATA, "macro")

T2020 = 1577836800
T2023 = 1672531200
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}


# ------------------------------------------------------------------ 推定量（c117/c132 と同一仕様を独立に再実装）
def rec_count(X):
    """厳密上側記録数（起点 S_0 = 0）。"""
    S = np.cumsum(X, axis=1)
    M = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S)
    prev[:, 0] = 0.0
    prev[:, 1:] = M[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)


def asym(X):
    return rec_count(X).astype(np.float64) - rec_count(-X).astype(np.float64)


def _perm(X, rg):
    try:
        return rg.permuted(X, axis=1)
    except AttributeError:                      # 旧 numpy 用の退避路
        P = rg.random(X.shape).argsort(axis=1)
        return np.take_along_axis(X, P, axis=1)


def Dvec(X, B, rg, parts=False):
    """D(w) = A_obs(w) - mean_perm A(w)。parts=True なら (D, D+, D-) を返す。"""
    W = X.shape[0]
    accp = np.zeros(W)
    accm = np.zeros(W)
    st = np.empty(B)
    for b in range(B):
        Xp = _perm(X, rg)
        rp = rec_count(Xp).astype(np.float64)
        rm = rec_count(-Xp).astype(np.float64)
        accp += rp
        accm += rm
        st[b] = (rp - rm).mean()
    rp0 = rec_count(X).astype(np.float64)
    rm0 = rec_count(-X).astype(np.float64)
    d = (rp0 - rm0) - (accp - accm) / B
    if parts:
        return d, float(st.std(ddof=1)), rp0 - accp / B, rm0 - accm / B
    return d, float(st.std(ddof=1))


def demean(X):
    return X - X.mean(axis=1, keepdims=True)


# ------------------------------------------------------------------ データ / 窓
def load(asset, gap=12):
    z = np.load(os.path.join(MAC, ASSETS[asset]))
    ts = z["ts"].astype(np.int64)
    cl = z["close"].astype(float)
    d = np.diff(np.log(cl))
    td = ts[1:]
    zero = (d == 0.0)
    a = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(a) != 0)
    rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(d=d, td=td, zero=zero, grp=grp, price=cl[1:], n_brk=int(len(brk)))


def windows(D, n, compress=True):
    """c132 の windows() と同一構成 + セッション開始からの距離を追加で返す。"""
    idx = np.flatnonzero(~D["zero"]) if compress else np.arange(len(D["d"]))
    g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first                    # セッション内の有効手番号
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]
    if len(sel) < n:
        return None
    W = len(sel) // n
    gg = g[keep].reshape(W, n)
    P = pos[keep].reshape(W, n)
    T = D["td"][sel].reshape(W, n)
    # セッション開始時刻 = そのグループの最初の有効手の時刻
    g0 = np.zeros(len(cnt), dtype=np.int64)
    uq = np.unique(g)
    g0[uq] = D["td"][idx][np.searchsorted(g, uq)]
    return dict(X=D["d"][sel].reshape(W, n),
                price0=D["price"][sel].reshape(W, n)[:, 0],
                t0=T[:, 0],
                wpos=P[:, 0] // n,
                mv0=P[:, 0],                              # 窓先頭の有効手番号（距離）
                el0=T[:, 0] - g0[gg[:, 0]],               # 窓先頭の経過秒
                sess_len=cnt[gg[:, 0]],
                W=W,
                bad_span=int((gg[:, 0] != gg[:, -1]).sum()))


def years(ts):
    return np.asarray(ts, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970


def eras(asset):
    if asset == "XAU":
        return [("IS 2010-2019", lambda t: t < T2020), ("OOS 2020-2026H1", lambda t: t >= T2020)]
    return [("IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
            ("OOS' 2023-2026H1", lambda t: t >= T2023)]


# 本件の標的 3 セル（c132 §6 の生存主張）
TARGETS = [("XAU", "OOS 2020-2026H1", lambda t: t >= T2020, 0.4343),
           ("US500", "OOS' 2023-2026H1", lambda t: t >= T2023, 0.8965),
           ("US100", "OOS' 2023-2026H1", lambda t: t >= T2023, 0.9334)]
