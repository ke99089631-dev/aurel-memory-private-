# -*- coding: utf-8 -*-
"""
[cycle124] 2026-12-18 — H124-D(機構): κ は暦時間の関数か、「1本の移動 / 価格単位のノイズ床」の関数か

事前固定 = data/c124_prereg.md（数字を見る前に保存済み）。

P1 ★主判定  セル = log rv 5分位 × log P 5分位 → WLS κ = a + b*z_rv + c*z_P（N型: b≈c>0 / V型: c≈0）
P2          単変数 log a（= log median|ΔP| 価格単位）10分位 の傾き
P3 ★最重要  era 固定効果つきの時代内傾き（T＝暦仮説の排除）
P4          在外 Δκ のうち log a の平均シフトで説明される割合
P5          並べ替え帰無（a を era 内で窓間シャッフル・200 反復）
P7 ★反証    ビン変数を直前窓 a_(w-1)（同一セッション内）に差し替え＝ 窓内の機械的共変の排除
P6          感度 N=64 / N=256

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c124_noise_floor_result.md / .json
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
START = {"XAU": 2010, "US500": 2013, "US100": 2013}      # 事前固定: 指数の 2012 は零足率 0.8 で除外
ERAS = {"XAU":   [(2010, 2014), (2014, 2018), (2018, 2022), (2022, 2027)],
        "US500": [(2013, 2016), (2016, 2019), (2019, 2022), (2022, 2027)],
        "US100": [(2013, 2016), (2016, 2019), (2019, 2022), (2022, 2027)]}
IS_END_TS = np.datetime64("2023-01-01").astype("datetime64[s]").astype(np.int64)
NB = 400
rng = np.random.default_rng(124124)


# ---------------- 窓構成（c119〜c123 と同一） ----------------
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
    SG = g[keep].reshape(W, n)[:, 0]                      # セッション（グループ）id
    u = (D > 0).sum(axis=1) / n
    a = np.median(A, axis=1)                             # 価格単位の典型移動
    rv = np.median(np.abs(D), axis=1)                    # 相対ボラ
    pm = np.median(P, axis=1)
    yr = T.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    m = (yr >= START[sym]) & (a > 0) & (rv > 0)
    return dict(t=T[m], u=u[m], a=a[m], rv=rv[m], p=pm[m], yr=yr[m], sg=SG[m], n=n)


def kap(u, n):
    return float(np.var(u, ddof=1) / (0.25 / n))


def cells(u, binvar, labels, n, minw=40):
    """labels: 各窓のセル id（-1 は除外）。戻り: kappa, W, binvar のセル平均, セル内 IQR, セルの窓 index"""
    ks, ws, bs, iq, members = [], [], [], [], []
    for c in np.unique(labels):
        if c < 0:
            continue
        m = labels == c
        W = int(m.sum())
        if W < minw:
            continue
        ks.append(kap(u[m], n)); ws.append(W); bs.append(float(binvar[m].mean()))
        iq.append(float(np.subtract(*np.percentile(binvar[m], [75, 25]))))
        members.append(np.flatnonzero(m))
    return np.array(ks), np.array(ws, int), np.array(bs), np.array(iq), members


def qbin(x, q, mask=None):
    """x の q 分位ビン id。mask 外は -1。"""
    lab = np.full(len(x), -1)
    m = np.ones(len(x), bool) if mask is None else mask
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
    """セル内で窓を復元抽出 → κ_cell 再計算 → 同じ重みで再当てはめ"""
    out = np.empty((reps, X.shape[1]))
    us = [u[mm] for mm in members]
    for i in range(reps):
        y = np.array([kap(uu[rng.integers(0, len(uu), len(uu))], n) for uu in us])
        out[i] = wls(X, y, se)[0]
    return out


def ci(v, lo=5, hi=95):
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


say(f"# [c124] κ は暦の関数か、|ΔP|/ノイズ床 の関数か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定: `data/c124_prereg.md`（数字を見る前に保存）。衛生プローブ: `data/c124_probe.md`。既存 npz のみ・新規 scan ゼロ。")
say("")

B = {s: build(s, 128) for s in ASSETS}
say("| 資産 | 窓数 W | 期間 | 中央 a=median\\|ΔP\\| | 中央 rv | 中央 P |")
say("|---|---|---|---|---|---|")
for s in ASSETS:
    b = B[s]
    say(f"| {s} | {len(b['u'])} | {b['yr'].min()}–{b['yr'].max()} | {np.median(b['a']):.4f} | "
        f"{np.median(b['rv'])*1e4:.2f}bp | {np.median(b['p']):.0f} |")
say("")
say(f"（窓構築 {time.time()-t0:.1f}s）")
say("")

# ============================================================
say("## P1 ★主判定. セル = log rv 5分位 × log P 5分位（25 セル）の WLS")
say("")
say("| 資産 | 有効セル | 定数モデル κ̄ | **b (log rv)** | 90%CI | **c (log P)** | 90%CI | b−c | se(b−c) | 重みつき R² | 形 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
P1 = {}
for s in ASSETS:
    b = B[s]; lrv = np.log(b["rv"]); lp = np.log(b["p"])
    l1 = qbin(lrv, 5); l2 = qbin(lp, 5)
    lab = l1 * 5 + l2
    k, W, _, _, mem = cells(b["u"], lrv, lab, b["n"], minw=40)
    # セルごとの説明変数平均
    zr = np.array([lrv[mm].mean() for mm in mem]); zp = np.array([lp[mm].mean() for mm in mem])
    zr = (zr - zr.mean()) / zr.std(); zp = (zp - zp.mean()) / zp.std()
    se = k * np.sqrt(2.0 / (W - 1))
    X = np.column_stack([np.ones(len(k)), zr, zp])
    coef, sa, r2 = wls(X, k, se)
    bb = boot_coefs(b["u"], mem, X, se, b["n"])
    cb, cc = ci(bb[:, 1]), ci(bb[:, 2])
    dsd = float(np.std(bb[:, 1] - bb[:, 2], ddof=1))
    kb = float(np.sum(k / se ** 2) / np.sum(1 / se ** 2))
    form = ("N型(b≈c>0)" if (cb[0] > 0 and cc[0] > 0 and abs(coef[1] - coef[2]) <= 2 * dsd)
            else ("V型(c≈0)" if (cb[0] > 0 and cc[0] <= 0 <= cc[1]) else "どちらでもない"))
    P1[s] = dict(ncell=len(k), kbar=kb, b=float(coef[1]), b_ci=cb, c=float(coef[2]), c_ci=cc,
                 d=float(coef[1] - coef[2]), d_sd=dsd, r2=r2, form=form,
                 Wmin=int(W.min()), Wmax=int(W.max()))
    say(f"| {s} | {len(k)}/25 | {kb:.4f} | **{coef[1]:+.4f}** | [{cb[0]:+.4f}, {cb[1]:+.4f}] | "
        f"**{coef[2]:+.4f}** | [{cc[0]:+.4f}, {cc[1]:+.4f}] | {coef[1]-coef[2]:+.4f} | {dsd:.4f} | "
        f"{r2:.3f} | **{form}** |")
OUT["P1"] = P1
nz = sum(1 for s in ASSETS if P1[s]["b_ci"][0] > 0 or P1[s]["c_ci"][1] < 0 or P1[s]["c_ci"][0] > 0)
say("")
say(f"**事前固定 P1**: 「b か c の少なくとも一方が 90%CI で 0 を除外」= **{nz}/3**（合格ライン ≥2/3: "
    f"**{'合格' if nz >= 2 else '不合格'}**）／形 = {[P1[s]['form'] for s in ASSETS]}")
OUT["P1_pass"] = bool(nz >= 2)
say("")

# ============================================================
say("## P2. 単変数 log a（= log median|ΔP| 価格単位）10 分位")
say("")
say("| 資産 | セル | κ 最小→最大（a 昇順） | **傾き /1sd(log a)** | 90%CI | 重みつき R² |")
say("|---|---|---|---|---|---|")
P2 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"]); lab = qbin(la, 10)
    k, W, bm, iqr, mem = cells(b["u"], la, lab, b["n"], minw=40)
    o = np.argsort(bm); k, W, bm, mem = k[o], W[o], bm[o], [mem[i] for i in o]
    z = (bm - bm.mean()) / bm.std()
    se = k * np.sqrt(2.0 / (W - 1))
    X = np.column_stack([np.ones(len(k)), z])
    coef, sa, r2 = wls(X, k, se)
    bb = boot_coefs(b["u"], mem, X, se, b["n"])
    c1 = ci(bb[:, 1])
    P2[s] = dict(slope=float(coef[1]), ci=c1, r2=r2, kappa_by_decile=k.tolist(), W=W.tolist(),
                 loga=bm.tolist())
    say(f"| {s} | {len(k)} | {' '.join(f'{v:.3f}' for v in k)} | **{coef[1]:+.4f}** | "
        f"[{c1[0]:+.4f}, {c1[1]:+.4f}] | {r2:.3f} |")
OUT["P2"] = P2
say("")

# ============================================================
say("## P3 ★最重要. era 固定効果つきの時代内傾き（暦仮説 T の排除）")
say("")


def within_era(b, binv, nq=10, minw=40, eras=None):
    """era ごとに binv を nq 分位 → セル κ。era ダミー + 共通傾き の WLS。"""
    ks, ws, zs, ds, mem = [], [], [], [], []
    for ei, (y0, y1) in enumerate(eras):
        m = (b["yr"] >= y0) & (b["yr"] < y1) & np.isfinite(binv)
        if m.sum() < nq * minw:
            continue
        lab = np.full(len(binv), -1)
        lab[m] = qbin(binv, nq, m)[m]
        k, W, bm, iqr, mm = cells(b["u"], binv, lab, b["n"], minw=minw)
        if len(k) < 2:
            continue
        bm = bm - bm.mean()                                # era 内センタリング
        ks.append(k); ws.append(W); zs.append(bm)
        ds.append(np.full(len(k), ei)); mem += mm
    if not ks:
        return None
    k = np.concatenate(ks); W = np.concatenate(ws); z = np.concatenate(zs); dd = np.concatenate(ds)
    se = k * np.sqrt(2.0 / (W - 1))
    E = np.unique(dd)
    X = np.column_stack([(dd == e).astype(float) for e in E] + [z])
    return dict(k=k, W=W, z=z, se=se, X=X, mem=mem, nera=len(E), dd=dd, E=E)


say("| 資産 | era 数 | セル総数 | **時代内傾き /1 自然対数** | 90%CI | 0 を除外 | era 別の傾き（参考） | 重みつき R² |")
say("|---|---|---|---|---|---|---|---|")
P3 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"])
    w = within_era(b, la, 10, 40, ERAS[s])
    coef, sa, r2 = wls(w["X"], w["k"], w["se"])
    bb = boot_coefs(b["u"], w["mem"], w["X"], w["se"], b["n"])
    c1 = ci(bb[:, -1])
    per = []
    for e in w["E"]:
        m = w["dd"] == e
        cf, _, _ = wls(np.column_stack([np.ones(int(m.sum())), w["z"][m]]), w["k"][m], w["se"][m])
        per.append(float(cf[1]))
    P3[s] = dict(slope=float(coef[-1]), ci=c1, r2=r2, per_era=per, ncell=int(len(w["k"])),
                 era_means=[float(v) for v in coef[:-1]])
    say(f"| {s} | {w['nera']} | {len(w['k'])} | **{coef[-1]:+.4f}** | [{c1[0]:+.4f}, {c1[1]:+.4f}] | "
        f"{'はい' if (c1[0] > 0 or c1[1] < 0) else '**いいえ**'} | {' '.join(f'{v:+.3f}' for v in per)} | {r2:.3f} |")
OUT["P3"] = P3
n3 = sum(1 for s in ASSETS if P3[s]["ci"][0] > 0)
say("")
say(f"**事前固定 P3**: 「時代内傾き > 0 かつ 90%CI が 0 を除外」= **{n3}/3** ⇒ "
    f"**{'合格（κ は暦だけの関数ではない）' if n3 >= 2 else '不合格（N も V も棄却＝ κ は暦の関数 T）'}**")
OUT["P3_pass"] = bool(n3 >= 2)
say("")

# ============================================================
say("## P4. 在外 Δκ のうち log a の平均シフトで説明される割合（在 <2023-01-01 / 外 ≥）")
say("")
say("| 資産 | κ_in | κ_out | 生 Δκ | mean log a 在→外 | Δ log a | 時代内傾き | **説明分** | **説明率** |")
say("|---|---|---|---|---|---|---|---|---|")
P4 = {}
for s in ASSETS:
    b = B[s]; mi = b["t"] < IS_END_TS; mo = ~mi
    ki, ko = kap(b["u"][mi], b["n"]), kap(b["u"][mo], b["n"])
    la = np.log(b["a"]); dla = float(la[mo].mean() - la[mi].mean())
    sl = P3[s]["slope"]; expl = sl * dla; raw = ko - ki
    P4[s] = dict(k_in=ki, k_out=ko, raw=raw, dloga=dla, slope=sl, expl=expl,
                 share=expl / raw if raw != 0 else None, n_in=int(mi.sum()), n_out=int(mo.sum()))
    say(f"| {s} | {ki:.4f} | {ko:.4f} | **{raw:+.4f}** | {la[mi].mean():.3f} → {la[mo].mean():.3f} | "
        f"{dla:+.3f} | {sl:+.4f} | **{expl:+.4f}** | **{expl/raw*100:.0f}%** |")
OUT["P4"] = P4
sh = [P4[s]["share"] for s in ASSETS]
say("")
say(f"**事前固定 P4**: 説明率 = {[f'{v*100:.0f}%' for v in sh]} ／ 「≥50% を ≥2/3 資産」= "
    f"**{'成立' if sum(1 for v in sh if v >= 0.5) >= 2 else '不成立'}**")
OUT["P4_pass"] = bool(sum(1 for v in sh if v >= 0.5) >= 2)
say("")

# ============================================================
say("## P5. 並べ替え帰無（a を era 内で窓間シャッフル・200 反復・P2 の傾き）")
say("")
NP = 200
say("| 資産 | 実測傾き | 帰無 中央 | 帰無 5-95pct | **p（両側）** |")
say("|---|---|---|---|---|")
P5 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"]).copy()
    obs = P2[s]["slope"]
    era_id = np.zeros(len(la), int)
    for ei, (y0, y1) in enumerate(ERAS[s]):
        era_id[(b["yr"] >= y0) & (b["yr"] < y1)] = ei
    null = np.empty(NP)
    for i in range(NP):
        lap = la.copy()
        for ei in np.unique(era_id):
            m = np.flatnonzero(era_id == ei)
            lap[m] = la[m][rng.permutation(len(m))]
        lab = qbin(lap, 10)
        k, W, bm, _, mem = cells(b["u"], lap, lab, b["n"], minw=40)
        z = (bm - bm.mean()) / bm.std()
        se = k * np.sqrt(2.0 / (W - 1))
        null[i] = wls(np.column_stack([np.ones(len(k)), z]), k, se)[0][1]
    p = float((np.abs(null) >= abs(obs)).mean())
    P5[s] = dict(obs=obs, med=float(np.median(null)), lo=float(np.percentile(null, 5)),
                 hi=float(np.percentile(null, 95)), p=p)
    say(f"| {s} | {obs:+.4f} | {np.median(null):+.4f} | [{np.percentile(null,5):+.4f}, "
        f"{np.percentile(null,95):+.4f}] | **{p:.4f}** |")
OUT["P5"] = P5
say("")
say(f"**事前固定 P5**: p<0.05 を ≥2/3 = **{sum(1 for s in ASSETS if P5[s]['p'] < 0.05)}/3**")
OUT["P5_pass"] = bool(sum(1 for s in ASSETS if P5[s]["p"] < 0.05) >= 2)
say("")

# ============================================================
say("## P7 ★反証. ビン変数を直前窓 a_(w−1)（同一セッション内のみ）に差し替え")
say("")
say("（事前固定 §5 = 本サイクル最重大の反証。窓自身の実現量でビン分けすると、トレンド窓が高 a セルに集まり κ が機械的に上がる。")
say("　直前窓でビン分けすれば、ビン変数は u_w の実現前に観測可能＝機械的共変は切れる。）")
say("")
say("| 資産 | 使える窓（直前同セッション） | 単変数 傾き | 90%CI | **時代内傾き** | 90%CI | 0 を除外 | 同時版との比 |")
say("|---|---|---|---|---|---|---|---|")
P7 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"])
    lag = np.full(len(la), np.nan)
    same = np.zeros(len(la), bool); same[1:] = b["sg"][1:] == b["sg"][:-1]
    lag[1:][same[1:]] = la[:-1][same[1:]]
    ok = np.isfinite(lag)
    # 単変数
    lab = np.full(len(lag), -1); lab[ok] = qbin(lag, 10, ok)[ok]
    k, W, bm, _, mem = cells(b["u"], np.nan_to_num(lag), lab, b["n"], minw=40)
    z = (bm - bm.mean()) / bm.std(); se = k * np.sqrt(2.0 / (W - 1))
    X = np.column_stack([np.ones(len(k)), z])
    cf, _, r2 = wls(X, k, se)
    bb = boot_coefs(b["u"], mem, X, se, b["n"])
    cu = ci(bb[:, 1])
    # 時代内
    w = within_era(b, lag, 10, 40, ERAS[s])
    cf2, _, r22 = wls(w["X"], w["k"], w["se"])
    bb2 = boot_coefs(b["u"], w["mem"], w["X"], w["se"], b["n"])
    ce = ci(bb2[:, -1])
    P7[s] = dict(n_ok=int(ok.sum()), slope_uni=float(cf[1]), ci_uni=cu, r2_uni=r2,
                 slope_within=float(cf2[-1]), ci_within=ce, r2_within=r22,
                 ratio_to_contemp=float(cf2[-1] / P3[s]["slope"]) if P3[s]["slope"] else None,
                 kappa_by_decile=k.tolist())
    say(f"| {s} | {int(ok.sum())}/{len(la)} | {cf[1]:+.4f} | [{cu[0]:+.4f}, {cu[1]:+.4f}] | "
        f"**{cf2[-1]:+.4f}** | [{ce[0]:+.4f}, {ce[1]:+.4f}] | "
        f"{'はい' if (ce[0] > 0 or ce[1] < 0) else '**いいえ**'} | "
        f"{cf2[-1]/P3[s]['slope']*100:.0f}% |")
OUT["P7"] = P7
n7 = sum(1 for s in ASSETS if P7[s]["ci_within"][0] > 0)
say("")
say(f"**事前固定 P7**: 「直前窓でも時代内傾き > 0 かつ CI が 0 を除外」= **{n7}/3** ⇒ "
    f"**{'機構（事前観測可能な量で κ を条件づけられる）' if n7 >= 2 else '同時刻の機械的共変（機構とは書かない）'}**")
OUT["P7_pass"] = bool(n7 >= 2)
say("")

# ============================================================
say("## P6. 感度 N=64 / N=256（P3 と P7 の判定語）")
say("")
say("| N | 資産 | 窓数 | 時代内傾き（同時 a） | 0 除外 | 時代内傾き（直前 a） | 0 除外 |")
say("|---|---|---|---|---|---|---|")
P6 = {}
for n in (64, 256):
    for s in ASSETS:
        b = build(s, n)
        la = np.log(b["a"])
        mw = 40 if n != 64 else 80
        w = within_era(b, la, 10, mw, ERAS[s])
        cf, _, _ = wls(w["X"], w["k"], w["se"])
        bb = boot_coefs(b["u"], w["mem"], w["X"], w["se"], b["n"], reps=200)
        c1 = ci(bb[:, -1])
        lag = np.full(len(la), np.nan)
        same = np.zeros(len(la), bool); same[1:] = b["sg"][1:] == b["sg"][:-1]
        lag[1:][same[1:]] = la[:-1][same[1:]]
        w2 = within_era(b, lag, 10, mw, ERAS[s])
        if w2 is None:
            P6[f"{s}_{n}"] = dict(nwin=int(len(b["u"])), slope=float(cf[-1]), ci=c1,
                                  slope_lag=None, ci_lag=None, note="直前 a の era 内 10 分位がセル不足（設計不成立）")
            say(f"| {n} | {s} | {len(b['u'])} | {cf[-1]:+.4f} | [{c1[0]:+.4f}, {c1[1]:+.4f}] "
                f"{'はい' if c1[0] > 0 or c1[1] < 0 else '**いいえ**'} | — | **セル不足** |")
            continue
        cf2, _, _ = wls(w2["X"], w2["k"], w2["se"])
        bb2 = boot_coefs(b["u"], w2["mem"], w2["X"], w2["se"], b["n"], reps=200)
        c2 = ci(bb2[:, -1])
        P6[f"{s}_{n}"] = dict(nwin=int(len(b["u"])), slope=float(cf[-1]), ci=c1,
                              slope_lag=float(cf2[-1]), ci_lag=c2)
        say(f"| {n} | {s} | {len(b['u'])} | {cf[-1]:+.4f} | [{c1[0]:+.4f}, {c1[1]:+.4f}] "
            f"{'はい' if c1[0] > 0 or c1[1] < 0 else '**いいえ**'} | {cf2[-1]:+.4f} | "
            f"[{c2[0]:+.4f}, {c2[1]:+.4f}] {'はい' if c2[0] > 0 or c2[1] < 0 else '**いいえ**'} |")
OUT["P6"] = P6
say("")

# ============================================================
say("## P8（事後・観察）. P7 の帰無はどこまで信用できるか — 減衰と最小検出可能効果")
say("")
say("（事前固定には無い。方法論 398/399: 「0 を除外しない」は「効果が無い」ではないので、")
say("　直前 a が同時 a をどれだけ代理できるか ρ と、P7 が見える最小の真の傾きを印字する。）")
say("")
say("| 資産 | 使える窓 | **ρ(log a_w, log a_(w−1)) era 内** | P7 CI 半幅 | 減衰込み MDE = 半幅/ρ | 同時版の傾き | **MDE < 同時版か** |")
say("|---|---|---|---|---|---|---|")
P8 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"])
    same = np.zeros(len(la), bool); same[1:] = b["sg"][1:] == b["sg"][:-1]
    era_id = np.zeros(len(la), int)
    for ei, (y0, y1) in enumerate(ERAS[s]):
        era_id[(b["yr"] >= y0) & (b["yr"] < y1)] = ei
    x = np.full(len(la), np.nan); y = np.full(len(la), np.nan)
    x[1:][same[1:]] = la[:-1][same[1:]]; y[1:][same[1:]] = la[1:][same[1:]]
    ok = np.isfinite(x)
    xc = x.copy(); yc = y.copy()
    for ei in np.unique(era_id):                      # era 内センタリング
        m = ok & (era_id == ei)
        xc[m] -= x[m].mean(); yc[m] -= y[m].mean()
    rho = float(np.corrcoef(xc[ok], yc[ok])[0, 1])
    half = (P7[s]["ci_within"][1] - P7[s]["ci_within"][0]) / 2.0
    mde = half / rho if rho > 0 else np.nan
    P8[s] = dict(rho=rho, half=half, mde=mde, contemp=P3[s]["slope"],
                 decisive=bool(mde < P3[s]["slope"]))
    say(f"| {s} | {int(ok.sum())} | **{rho:+.3f}** | {half:.4f} | **{mde:.4f}** | {P3[s]['slope']:+.4f} | "
        f"{'**はい（帰無は情報的）**' if mde < P3[s]['slope'] else '**いいえ（検出力不足＝帰無は不決）**'} |")
OUT["P8"] = P8
say("")
say(f"⇒ P7 の帰無が情報的（＝同時版と同じ大きさの真の傾きなら見えたはず）= "
    f"**{sum(1 for s in ASSETS if P8[s]['decisive'])}/3**")
say("")

# ---- 観察: 10 分位ごとの κ（同時 a と直前 a） ----
say("## 観察. 十分位ごとの κ（a 昇順）")
say("")
for s in ASSETS:
    say(f"- **{s}** 同時 a: " + " ".join(f"{v:.3f}" for v in P2[s]["kappa_by_decile"]))
    say(f"- **{s}** 直前 a: " + " ".join(f"{v:.3f}" for v in P7[s]["kappa_by_decile"]))
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "c124_noise_floor_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c124_noise_floor.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c124_noise_floor_result.md")
