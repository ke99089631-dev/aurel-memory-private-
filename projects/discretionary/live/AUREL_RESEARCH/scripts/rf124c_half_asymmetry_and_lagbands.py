# -*- coding: utf-8 -*-
"""
[REFUTE rf124 — 追試2] rf124b S1 で出た「前半64本では傾き 0/3・後半64本では 3/3」という
**同一窓の内部での割れ**と、S2 で出た「金だけ短ラグ再構成が a 依存を再現しない」を切る。

すべて診断／観察（事前固定の合否語は新設しない）。

U1  ビン変数を a_full(128本) に固定したまま、κ を取る部分列だけを変える（前半64/後半64/偶64/奇64）。
    ⇒ 割れが「ビン側」か「符号側」かを分離する。
U2  セッション内の窓の序数（seq1 = セッション最初の窓 / seq≥2）で分解。
U3  Δκ（a 最大分位 − 最小分位）の**厳密な**ラグ帯分解（k=1 / 2-4 / 5-12 / 13-32 / 33-127）。
    恒等式 κ = 1 + 2Σ_{k=1}^{n-1}(1−k/n)·m̄_k − n(2ū−1)² を閉じる。

読取りと分析のみ。既存 npz のみ。発注ゼロ / MT5 非接続 / 本番ファイル無変更。
出力: data/rf124c_half_asym_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

OUT = {}
ASSETS = ["XAU", "US500", "US100"]
START = {"XAU": 2010, "US500": 2013, "US100": 2013}
ERAS = {"XAU":   [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)],
        "US500": [(2013, 2016), (2016, 2019), (2019, 2022), (2022, 2027)],
        "US100": [(2013, 2016), (2016, 2019), (2019, 2022), (2022, 2027)]}
NB = 200
rng = np.random.default_rng(924124)


def build(sym, n=128, gap=12):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); dp = np.abs(np.diff(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    D = d[sel].reshape(W, n); A = dp[sel].reshape(W, n)
    T = td[sel].reshape(W, n)[:, 0]
    SG = g[keep].reshape(W, n)[:, 0]
    # セッション内の窓序数
    chg = np.concatenate(([True], SG[1:] != SG[:-1]))
    starts = np.flatnonzero(chg)
    seq = np.arange(W) - np.repeat(starts, np.diff(np.concatenate((starts, [W]))))
    a = np.median(A, axis=1)
    yr = T.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    m = (yr >= START[sym]) & (a > 0)
    return dict(t=T[m], a=a[m], yr=yr[m], n=n, D=D[m], A=A[m], seq=seq[m], sg=SG[m])


def kap(u, n):
    return float(np.var(u, ddof=1) / (0.25 / n))


def qbin_mask(x, q, m):
    lab = np.full(len(x), -1)
    edges = np.quantile(x[m], np.linspace(0, 1, q + 1))
    edges[0] -= 1e-12; edges[-1] += 1e-12
    lab[m] = np.clip(np.searchsorted(edges, x[m], side="right") - 1, 0, q - 1)
    return lab


def wls(X, y, se):
    w = 1.0 / se ** 2
    XtW = X.T * w
    cov = np.linalg.inv(XtW @ X)
    b = cov @ (XtW @ y)
    pred = X @ b
    ybar = np.sum(w * y) / np.sum(w)
    r2 = 1.0 - np.sum(w * (y - pred) ** 2) / np.sum(w * (y - ybar) ** 2)
    return b, np.sqrt(np.diag(cov)), float(r2)


def ci(v, lo=5, hi=95):
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


def eid(yr, sym):
    b = np.full(len(yr), -1)
    for ei, (y0, y1) in enumerate(ERAS[sym]):
        b[(yr >= y0) & (yr < y1)] = ei
    return b


def fit(u, binv, bid, n, nq=5, minw=40, sub=None, reps=NB):
    ks, ws, zs, ds, mem = [], [], [], [], []
    base = np.isfinite(binv) & (bid >= 0)
    if sub is not None:
        base = base & sub
    for bb in np.unique(bid[base]):
        m = base & (bid == bb)
        if m.sum() < nq * minw:
            continue
        lab = qbin_mask(binv, nq, m); lab[~m] = -1
        kk, ww, bm, mm = [], [], [], []
        for c in range(nq):
            mc = lab == c
            if int(mc.sum()) < minw:
                continue
            kk.append(kap(u[mc], n)); ww.append(int(mc.sum())); bm.append(float(binv[mc].mean()))
            mm.append(np.flatnonzero(mc))
        if len(kk) < 2:
            continue
        bm = np.array(bm) - np.mean(bm)
        ks.append(np.array(kk)); ws.append(np.array(ww, int)); zs.append(bm)
        ds.append(np.full(len(kk), bb)); mem += mm
    if not ks:
        return None
    k = np.concatenate(ks); W = np.concatenate(ws); z = np.concatenate(zs); dd = np.concatenate(ds)
    se = k * np.sqrt(2.0 / (W - 1)); E = np.unique(dd)
    X = np.column_stack([(dd == e).astype(float) for e in E] + [z])
    cf, _, r2 = wls(X, k, se)
    out = np.empty(reps)
    us = [u[mm] for mm in mem]
    for i in range(reps):
        y = np.array([kap(uu[rng.integers(0, len(uu), len(uu))], n) for uu in us])
        out[i] = wls(X, y, se)[0][-1]
    c1 = ci(out)
    return dict(slope=float(cf[-1]), ci=c1, half=(c1[1] - c1[0]) / 2, r2=r2, ncell=len(k),
                kbar=float(np.sum(k / se ** 2) / np.sum(1 / se ** 2)),
                excl0=bool(c1[0] > 0 or c1[1] < 0), nwin=int(sum(len(mm) for mm in mem)))


say(f"# [REFUTE rf124 追試2] 同一窓内の前半/後半の割れ と ラグ帯分解 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**すべて診断／観察**（事前固定の合否語は新設しない）。")
say("")
B = {s: build(s, 128) for s in ASSETS}

# ============================================================
say("## U1. ビン変数を a_full(128本) に固定し、κ を取る部分列だけ変える")
say("")
say("rf124b S1 では各腕が「その部分列の a」でビン分けしていた。ここでは**ビンは全腕で同一（窓全体の a）**。")
say("残る違いは『どの足の符号で κ を作るか』だけ。")
say("")
say("| 資産 | κ の部分列 | n | κ̄ | **a_full の時代内傾き** | 90%CI | 0 除外 |")
say("|---|---|---|---|---|---|---|")
U1 = {}
for s in ASSETS:
    b = B[s]; bid = eid(b["yr"], s); la = np.log(b["a"])
    for nm, sl, nn in (("全128", slice(None), 128), ("前半64", slice(0, 64), 64),
                       ("後半64", slice(64, 128), 64), ("偶64", slice(0, None, 2), 64),
                       ("奇64", slice(1, None, 2), 64)):
        D = b["D"][:, sl]
        u = (D > 0).sum(axis=1) / nn
        r = fit(u, la, bid, nn, 5, 40)
        U1[f"{s}_{nm}"] = r
        say(f"| {s} | {nm} | {nn} | {r['kbar']:.4f} | **{r['slope']:+.4f}** | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} |")
OUT["U1"] = U1
say("")

# ============================================================
say("## U2. セッション内の窓序数（seq1 = セッション最初の窓 / seq≥2）")
say("")
say("| 資産 | 部分集合 | 窓数 | κ̄ | 傾き（全128・a_full） | 90%CI | 0 除外 | 前半64の傾き | 後半64の傾き |")
say("|---|---|---|---|---|---|---|---|---|")
U2 = {}
for s in ASSETS:
    b = B[s]; bid = eid(b["yr"], s); la = np.log(b["a"])
    for nm, sub in (("seq1", b["seq"] == 0), ("seq≥2", b["seq"] >= 1)):
        u128 = (b["D"] > 0).sum(axis=1) / 128
        uf = (b["D"][:, :64] > 0).sum(axis=1) / 64
        ul = (b["D"][:, 64:] > 0).sum(axis=1) / 64
        r = fit(u128, la, bid, 128, 5, 40, sub=sub)
        rf_ = fit(uf, la, bid, 64, 5, 40, sub=sub, reps=120)
        rl = fit(ul, la, bid, 64, 5, 40, sub=sub, reps=120)
        U2[f"{s}_{nm}"] = dict(full=r, first=rf_, last=rl, nwin=int(sub.sum()))
        if r is None:
            say(f"| {s} | {nm} | {int(sub.sum())} | — | — | — | — | — | — |")
            continue
        say(f"| {s} | {nm} | {int(sub.sum())} | {r['kbar']:.4f} | **{r['slope']:+.4f}** | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} | "
            f"{rf_['slope']:+.4f} | {rl['slope']:+.4f} |")
OUT["U2"] = {k: {kk: (None if vv is None else {x: y for x, y in vv.items()})
                 for kk, vv in v.items() if kk != "nwin"} for k, v in U2.items()}
say("")

# ============================================================
say("## U3. Δκ（a 最大分位 − 最小分位・era 内）の厳密なラグ帯分解")
say("")
say("恒等式: κ = 1 + 2·Σ_{k=1}^{n−1}(1−k/n)·m̄_k − n(2ū−1)²　（m̄_k = セル内平均の lag-k 符号積）")
say("")
BANDS = [(1, 1), (2, 4), (5, 12), (13, 32), (33, 127)]
U3 = {}
for s in ASSETS:
    b = B[s]; n = b["n"]; bid = eid(b["yr"], s); la = np.log(b["a"])
    S = np.where(b["D"] > 0, 1.0, -1.0)
    u = (b["D"] > 0).sum(axis=1) / n
    M = np.empty((len(S), n - 1))
    for k in range(1, n):
        M[:, k - 1] = (S[:, :n - k] * S[:, k:]).mean(axis=1)
    wk = np.array([1 - k / n for k in range(1, n)])
    lab = np.full(len(la), -1)
    for e in np.unique(bid[bid >= 0]):
        m = bid == e
        lab[m] = qbin_mask(la, 5, m)[m]
    rows = []
    for c in (0, 4):
        m = lab == c
        mb = M[m].mean(axis=0)
        ub = u[m].mean()
        contrib = {}
        for lo, hi in BANDS:
            contrib[f"{lo}-{hi}"] = float(2 * np.sum(wk[lo - 1:hi] * mb[lo - 1:hi]))
        drift = float(-n * (2 * ub - 1) ** 2)
        tot = 1 + sum(contrib.values()) + drift
        rows.append(dict(cell=c, W=int(m.sum()), kappa=kap(u[m], n), recon=tot,
                         contrib=contrib, drift=drift))
    d = {kk: rows[1]["contrib"][kk] - rows[0]["contrib"][kk] for kk in rows[0]["contrib"]}
    dd_drift = rows[1]["drift"] - rows[0]["drift"]
    dk = rows[1]["kappa"] - rows[0]["kappa"]
    U3[s] = dict(rows=rows, delta=d, delta_drift=dd_drift, dkappa=dk)
    say(f"### {s}　（実測 κ: 最小分位 {rows[0]['kappa']:.4f} → 最大分位 {rows[1]['kappa']:.4f}・**Δκ = {dk:+.4f}**）")
    say("")
    say("| ラグ帯 | 最小分位の寄与 | 最大分位の寄与 | **Δ寄与** | Δκ に占める割合 |")
    say("|---|---|---|---|---|")
    for kk in rows[0]["contrib"]:
        say(f"| k={kk} | {rows[0]['contrib'][kk]:+.4f} | {rows[1]['contrib'][kk]:+.4f} | "
            f"**{d[kk]:+.4f}** | {d[kk]/dk*100:+.0f}% |")
    say(f"| ドリフト項 −n(2ū−1)² | {rows[0]['drift']:+.4f} | {rows[1]['drift']:+.4f} | "
        f"**{dd_drift:+.4f}** | {dd_drift/dk*100:+.0f}% |")
    say(f"| **再構成 κ** | {rows[0]['recon']:.4f} | {rows[1]['recon']:.4f} | "
        f"**{rows[1]['recon']-rows[0]['recon']:+.4f}** | {(rows[1]['recon']-rows[0]['recon'])/dk*100:+.0f}% |")
    say("")
OUT["U3"] = U3

say(f"（所要 {time.time()-t0:.1f}s）")
with open(os.path.join(DATA, "rf124c_half_asym_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf124c_half_asym.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf124c_half_asym_result.md")
