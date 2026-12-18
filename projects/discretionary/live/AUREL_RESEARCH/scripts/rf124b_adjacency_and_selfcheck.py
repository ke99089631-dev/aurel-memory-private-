# -*- coding: utf-8 -*-
"""
[REFUTE rf124 — 追試] rf124a で出た 2 つの異常の原因を切る。すべて**診断／観察**であり、
事前固定の合否語は新たに作らない（数字を見た後に閾値を書かない）。

S1 ★ rf124a Q2 で「スプリットハーフは SAME 腕でも傾きゼロ・κ̄ が 0.78→0.94」になった原因を切る。
     同一の 128 本窓・同一 n=64 で「隣接を保つ腕（前半 64 / 後半 64）」vs「隣接を壊す腕（偶 / 奇）」を比べる。
     さらに stride 3,4 で減衰曲線。
S2   符号自己相関 r_k（k=1..8）の a 十分位依存。κ ≈ 1 + 2Σ(1−k/n)·r_k の分解で
     「κ<1 と その a 依存は何ラグに居るのか」を印字。
S3   自己点検: rf124a Q5b（無状態ペアリサンプル）の帰無帯が広すぎた件 —— 帰無側の sd(log a) を測り、
     あの検定が成立していたのかを判定する。
S4   自己点検: rf124a Q5a（符号 IID プラセボ）を Q1 の看板ラング（年 FE）でも回す（ラングを揃える）。

読取りと分析のみ。既存 npz のみ。発注ゼロ / MT5 非接続 / 本番ファイル無変更。
出力: data/rf124b_adjacency_result.md / .json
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
rng = np.random.default_rng(824124)

# ---- rf124a と同一の部品（再掲・依存を作らない） ----
def build(sym, n=128, gap=12):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); dp = np.abs(np.diff(cl)); px = cl[1:]; td = ts[1:]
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
    D = d[sel].reshape(W, n); A = dp[sel].reshape(W, n); P = px[sel].reshape(W, n)
    T = td[sel].reshape(W, n)[:, 0]
    u = (D > 0).sum(axis=1) / n
    a = np.median(A, axis=1); rv = np.median(np.abs(D), axis=1); pm = np.median(P, axis=1)
    yr = T.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    m = (yr >= START[sym]) & (a > 0) & (rv > 0)
    return dict(t=T[m], u=u[m], a=a[m], rv=rv[m], p=pm[m], yr=yr[m], n=n, D=D[m], A=A[m])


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


def boot_coefs(u, members, X, se, n, reps=NB):
    out = np.empty((reps, X.shape[1]))
    us = [u[mm] for mm in members]
    for i in range(reps):
        y = np.array([kap(uu[rng.integers(0, len(uu), len(uu))], n) for uu in us])
        out[i] = wls(X, y, se)[0]
    return out


def ci(v, lo=5, hi=95):
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


def blockid(yr, kind, sym):
    if kind == "era":
        bid = np.full(len(yr), -1)
        for ei, (y0, y1) in enumerate(ERAS[sym]):
            bid[(yr >= y0) & (yr < y1)] = ei
        return bid
    return yr - START[sym]


def within_block(u, binv, bid, n, nq=5, minw=40):
    ks, ws, zs, ds, mem, spreads = [], [], [], [], [], []
    base = np.isfinite(binv) & (bid >= 0)
    for bb in np.unique(bid[base]):
        m = base & (bid == bb)
        if m.sum() < nq * minw:
            continue
        lab = qbin_mask(binv, nq, m); lab[~m] = -1
        kk, ww, bm, mm = [], [], [], []
        for c in range(nq):
            mc = lab == c
            Wc = int(mc.sum())
            if Wc < minw:
                continue
            kk.append(kap(u[mc], n)); ww.append(Wc); bm.append(float(binv[mc].mean()))
            mm.append(np.flatnonzero(mc))
        if len(kk) < 2:
            continue
        bm = np.array(bm); bm = bm - bm.mean()
        spreads.append(binv[m] - binv[m].mean())
        ks.append(np.array(kk)); ws.append(np.array(ww, int)); zs.append(bm)
        ds.append(np.full(len(kk), bb)); mem += mm
    if not ks:
        return None
    k = np.concatenate(ks); W = np.concatenate(ws); z = np.concatenate(zs); dd = np.concatenate(ds)
    se = k * np.sqrt(2.0 / (W - 1))
    E = np.unique(dd)
    X = np.column_stack([(dd == e).astype(float) for e in E] + [z])
    return dict(k=k, W=W, z=z, se=se, X=X, mem=mem, nblk=len(E),
                sd_within=float(np.std(np.concatenate(spreads))), ncell=len(k))


def fit(u, binv, bid, n, nq=5, minw=40, reps=NB):
    w = within_block(u, binv, bid, n, nq, minw)
    if w is None:
        return None
    cf, _, r2 = wls(w["X"], w["k"], w["se"])
    c1 = ci(boot_coefs(u, w["mem"], w["X"], w["se"], n, reps)[:, -1])
    return dict(slope=float(cf[-1]), ci=c1, half=(c1[1] - c1[0]) / 2, r2=r2,
                kbar=float(np.sum(w["k"] / w["se"] ** 2) / np.sum(1 / w["se"] ** 2)),
                ncell=w["ncell"], sd_within=w["sd_within"],
                excl0=bool(c1[0] > 0 or c1[1] < 0))


say(f"# [REFUTE rf124 追試] 隣接性の分離と自己点検 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**すべて診断／観察**（事前固定の合否語は新設しない）。rf124a の 2 つの異常を切る。")
say("")

B = {s: build(s, 128) for s in ASSETS}

# ============================================================
say("## S1 ★. 「隣接を保つ 64 本」vs「隣接を壊す 64 本」—— 同一窓・同一 n")
say("")
say("rf124a Q2 では偶足／奇足の 64 本で κ̄ が 0.90〜0.95（128 本では 0.78〜0.83）に跳ね、")
say("**a の傾きが SAME 腕でも消えた**。原因が「n が半分になったから」なのか「隣接足を抜いたから」なのかを、")
say("**同じ 128 本窓の中で**切り分ける。前半64／後半64 は隣接を保ち、偶/奇 は隣接を壊す。n はすべて 64。")
say("")
say("| 資産 | 部分列 | 隣接 | n | **κ̄** | **a の時代内傾き** | 90%CI | 0 除外 |")
say("|---|---|---|---|---|---|---|---|")
S1 = {}
for s in ASSETS:
    b = B[s]; bid = blockid(b["yr"], "era", s)
    subsets = [("全128本", slice(None), True, 128),
               ("前半64本", slice(0, 64), True, 64),
               ("後半64本", slice(64, 128), True, 64),
               ("偶足64本", slice(0, None, 2), False, 64),
               ("奇足64本", slice(1, None, 2), False, 64)]
    for nm, sl, adj, nn in subsets:
        D = b["D"][:, sl]; A = b["A"][:, sl]
        uu = (D > 0).sum(axis=1) / nn
        la = np.log(np.median(A, axis=1))
        r = fit(uu, la, bid, nn, 5, 40)
        S1[f"{s}_{nm}"] = dict(adj=adj, n=nn, **{k: v for k, v in r.items() if k != "mem"})
        say(f"| {s} | {nm} | {'保つ' if adj else '**壊す**'} | {nn} | **{r['kbar']:.4f}** | "
            f"**{r['slope']:+.4f}** | [{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | "
            f"{'はい' if r['excl0'] else '**いいえ**'} |")
OUT["S1"] = S1
say("")
say("### stride による減衰（隣接を 1,2,3,4 本おきに壊す・同一窓）")
say("")
say("| 資産 | stride | 使う本数 n | κ̄ | a の時代内傾き | 90%CI |")
say("|---|---|---|---|---|---|")
S1b = {}
for s in ASSETS:
    b = B[s]; bid = blockid(b["yr"], "era", s)
    for st in (1, 2, 3, 4):
        D = b["D"][:, 0::st]; A = b["A"][:, 0::st]; nn = D.shape[1]
        uu = (D > 0).sum(axis=1) / nn
        la = np.log(np.median(A, axis=1))
        r = fit(uu, la, bid, nn, 5, 40, reps=150)
        S1b[f"{s}_st{st}"] = {k: v for k, v in r.items()}
        say(f"| {s} | {st} | {nn} | {r['kbar']:.4f} | {r['slope']:+.4f} | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] |")
OUT["S1b"] = S1b
say("")

# ============================================================
say("## S2. 符号自己相関 r_k の a 依存 —— κ<1 とその a 依存は何ラグに居るのか")
say("")
say("s_i = sign(Δlog P) ∈ {−1,+1}（零足は既に除去済み）。窓ごとに m_k = mean_i(s_i·s_(i+k))。")
say("恒等式 κ ≈ 1 + 2·Σ_k (1−k/n)·m̄_k（n=128）でセル κ を再構成し、ラグ別の寄与を分解する。")
say("")
KMAX = 12
S2 = {}
for s in ASSETS:
    b = B[s]; n = b["n"]; bid = blockid(b["yr"], "era", s)
    S = np.where(b["D"] > 0, 1.0, -1.0)
    M = np.column_stack([(S[:, :n - k] * S[:, k:]).mean(axis=1) for k in range(1, KMAX + 1)])
    la = np.log(b["a"])
    # era 内 5 分位（era 内センタリングした log a で層別し、全 era を束ねてセル平均）
    lab = np.full(len(la), -1)
    for e in np.unique(bid[bid >= 0]):
        m = bid == e
        lab[m] = qbin_mask(la, 5, m)[m]
    say(f"### {s}")
    say("")
    say("| a 分位(era内) | 窓数 | 実測 κ | 再構成 κ (k≤12) | **m̄_1** | m̄_2 | m̄_3 | m̄_4 | m̄_5-12 平均 | lag1 だけの κ |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    rows = []
    for c in range(5):
        m = lab == c
        kk = kap(b["u"][m], n)
        mb = M[m].mean(axis=0)
        w = np.array([1 - (k + 1) / n for k in range(KMAX)])
        recon = 1 + 2 * np.sum(w * mb)
        k1 = 1 + 2 * w[0] * mb[0]
        rows.append(dict(cell=c, W=int(m.sum()), kappa=kk, recon=float(recon),
                         m=[float(v) for v in mb], k1=float(k1)))
        say(f"| {c+1} | {int(m.sum())} | {kk:.4f} | {recon:.4f} | **{mb[0]:+.4f}** | {mb[1]:+.4f} | "
            f"{mb[2]:+.4f} | {mb[3]:+.4f} | {mb[4:].mean():+.4f} | {k1:.4f} |")
    S2[s] = rows
    d_k = rows[-1]["kappa"] - rows[0]["kappa"]
    d_k1 = rows[-1]["k1"] - rows[0]["k1"]
    d_rest = (rows[-1]["recon"] - rows[-1]["k1"]) - (rows[0]["recon"] - rows[0]["k1"])
    say("")
    say(f"- 最大分位 − 最小分位: **Δκ(実測) = {d_k:+.4f}** ／ そのうち **lag1 の寄与 = {d_k1:+.4f}"
        f"（{d_k1/d_k*100:.0f}%）** ／ lag2-12 の寄与 = {d_rest:+.4f}（{d_rest/d_k*100:.0f}%）")
    say("")
    S2[s + "_decomp"] = dict(dk=d_k, dk1=d_k1, drest=d_rest, share1=d_k1 / d_k)
OUT["S2"] = S2

# ============================================================
say("## S3 自己点検. rf124a Q5b（無状態ペアリサンプル）は検定として成立していたか")
say("")
say("Q5b の帰無帯は [−0.198,+0.220] 等と極端に広かった。原因の候補は「帰無側でボラのクラスタリングが消え、")
say("**窓間の log a のばらつき自体が潰れる**」こと。潰れていれば 1 自然対数あたりの傾きは必然的に暴れ、")
say("あの検定は**私の設計ミス**であって c124 への反証ではない。帰無側の sd(log a) を測る。")
say("")
say("| 資産 | 実測の era 内 sd(log a) | 無状態帰無の sd(log a)（20 反復平均） | 比 | 判定 |")
say("|---|---|---|---|---|")
S3 = {}
for s in ASSETS:
    b = B[s]; n = b["n"]; bid = blockid(b["yr"], "era", s)
    la = np.log(b["a"])
    real = []
    for e in np.unique(bid[bid >= 0]):
        m = bid == e
        real.append(la[m] - la[m].mean())
    sd_real = float(np.std(np.concatenate(real)))
    sds = []
    for i in range(20):
        la2 = np.empty(len(la))
        for e in np.unique(bid[bid >= 0]):
            m = np.flatnonzero(bid == e)
            aa = b["A"][m].ravel()
            aa = aa[rng.permutation(len(aa))].reshape(len(m), n)
            la2[m] = np.log(np.median(aa, axis=1))
        tmp = []
        for e in np.unique(bid[bid >= 0]):
            m = bid == e
            tmp.append(la2[m] - la2[m].mean())
        sds.append(np.std(np.concatenate(tmp)))
    sd_null = float(np.mean(sds))
    ratio = sd_null / sd_real
    ok = ratio >= 0.5
    S3[s] = dict(sd_real=sd_real, sd_null=sd_null, ratio=ratio, valid=bool(ok))
    say(f"| {s} | {sd_real:.3f} | {sd_null:.3f} | **{ratio:.2f}** | "
        f"{'検定成立' if ok else '**設計不成立（私のミス）**'} |")
OUT["S3"] = S3
say("")

# ============================================================
say("## S4 自己点検. 符号 IID プラセボを Q1 の看板ラング（年 FE）でも回す")
say("")
say("rf124a Q5a は era ラングで回し、era ラングの実測と比べた。Q1 の看板は**年ラング**なので揃える。")
say("")
NPL = 60
say("| 資産 | ラング | 帰無 中央 | 帰無 5-95pct | 実測 | 帯の外か |")
say("|---|---|---|---|---|---|")
S4 = {}
for s in ASSETS:
    b = B[s]; n = b["n"]; la = np.log(b["a"])
    for kind, lab in (("era", "era(4)"), ("year", "年")):
        bid = blockid(b["yr"], kind, s)
        w0 = within_block(b["u"], la, bid, n, 5, 40)
        obs = float(wls(w0["X"], w0["k"], w0["se"])[0][-1])
        null = np.empty(NPL)
        for i in range(NPL):
            ur = rng.binomial(n, 0.5, len(la)) / n
            w = within_block(ur, la, bid, n, 5, 40)
            null[i] = wls(w["X"], w["k"], w["se"])[0][-1]
        lo, hi = float(np.percentile(null, 5)), float(np.percentile(null, 95))
        out = bool(obs < lo or obs > hi)
        S4[f"{s}_{kind}"] = dict(med=float(np.median(null)), lo=lo, hi=hi, obs=obs, outside=out)
        say(f"| {s} | {lab} | {np.median(null):+.4f} | [{lo:+.4f}, {hi:+.4f}] | {obs:+.4f} | "
            f"{'**はい**' if out else '**いいえ**'} |")
OUT["S4"] = S4
nyr = sum(1 for s in ASSETS if S4[f"{s}_year"]["outside"])
nera = sum(1 for s in ASSETS if S4[f"{s}_era"]["outside"])
say("")
say(f"⇒ 実測が符号 IID 帯の外: **era ラング {nera}/3 ／ 年ラング {nyr}/3**")
OUT["S4_n"] = dict(era=nera, year=nyr)
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf124b_adjacency_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf124b_adjacency.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf124b_adjacency_result.md")
