# -*- coding: utf-8 -*-
"""
[REFUTE rf124] 2026-12-18 — c124 の T1(P3) / T2(P1) / T3(P8) をコードで壊しにいく

事前固定 = data/rf124_prereg.md（数字を見る前に保存済み）

Q1 ★主攻撃  時間固定効果の粒度ラダー（era4 / 2年 / 年）・同一 5 分位 matched
Q2 ★決定打  同窓スプリットハーフ（偶足で a・奇足で u、およびその逆）＝ 窓損失ゼロ・減衰最小の分離設計
Q3          P1 に時間固定効果（金の c>0 は暦の言い換えか）
Q4          在外分割（<2023 / >=2023）＋ era 別傾きの CI
Q5          プラセボ 2 種（符号 IID / 無状態ペアリサンプル）

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf124_break_result.md / .json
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
IS_END_TS = np.datetime64("2023-01-01").astype("datetime64[s]").astype(np.int64)
NB = 300
rng = np.random.default_rng(424124)


# ---------------- 窓構成（c119〜c124 と完全同一。足行列も返す） ----------------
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
    SG = g[keep].reshape(W, n)[:, 0]
    u = (D > 0).sum(axis=1) / n
    a = np.median(A, axis=1)
    rv = np.median(np.abs(D), axis=1)
    pm = np.median(P, axis=1)
    yr = T.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    m = (yr >= START[sym]) & (a > 0) & (rv > 0)
    return dict(t=T[m], u=u[m], a=a[m], rv=rv[m], p=pm[m], yr=yr[m], sg=SG[m], n=n,
                D=D[m], A=A[m])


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
    """c124 と同一のブートストラップ（セル内で窓を復元抽出 → κ 再計算 → 同じ重みで再当てはめ）"""
    out = np.empty((reps, X.shape[1]))
    us = [u[mm] for mm in members]
    for i in range(reps):
        y = np.array([kap(uu[rng.integers(0, len(uu), len(uu))], n) for uu in us])
        out[i] = wls(X, y, se)[0]
    return out


def ci(v, lo=5, hi=95):
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


def blockid(b, kind, sym):
    yr = b["yr"]
    if kind == "era":
        bid = np.full(len(yr), -1)
        for ei, (y0, y1) in enumerate(ERAS[sym]):
            bid[(yr >= y0) & (yr < y1)] = ei
        return bid
    if kind == "y2":
        return (yr - START[sym]) // 2
    if kind == "year":
        return yr - START[sym]
    raise ValueError(kind)


def within_block(u, binv, bid, n, nq=5, minw=40, sub=None):
    """ブロック固定効果つき共通傾き（c124 の within_era を任意ブロックに一般化）。
    binv はセンタリングのみ（標準化しない）＝ 傾きは『1 自然対数あたり』で c124 P3 と同尺度。"""
    ks, ws, zs, ds, mem = [], [], [], [], []
    base = np.isfinite(binv) & (bid >= 0)
    if sub is not None:
        base = base & sub
    spreads = []
    for bb in np.unique(bid[base]):
        m = base & (bid == bb)
        if m.sum() < nq * minw:
            continue
        lab = qbin_mask(binv, nq, m)
        lab[~m] = -1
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
    sd_in = float(np.std(np.concatenate(spreads))) if spreads else np.nan
    return dict(k=k, W=W, z=z, se=se, X=X, mem=mem, nblk=len(E), dd=dd, E=E,
                sd_within=sd_in, ncell=len(k))


def fit_within(u, binv, bid, n, nq=5, minw=40, sub=None, reps=NB):
    w = within_block(u, binv, bid, n, nq, minw, sub)
    if w is None:
        return None
    cf, _, r2 = wls(w["X"], w["k"], w["se"])
    bb = boot_coefs(u, w["mem"], w["X"], w["se"], n, reps=reps)
    c1 = ci(bb[:, -1])
    return dict(slope=float(cf[-1]), ci=c1, half=(c1[1] - c1[0]) / 2.0, r2=r2,
                ncell=w["ncell"], nblk=w["nblk"], sd_within=w["sd_within"],
                kbar=float(np.sum(w["k"] / w["se"] ** 2) / np.sum(1 / w["se"] ** 2)),
                excl0=bool(c1[0] > 0 or c1[1] < 0), pos=bool(c1[0] > 0))


say(f"# [REFUTE rf124] c124（κ = f(median|ΔP|)）を壊しにいく — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定: `data/rf124_prereg.md`（数字を見る前に保存）。窓構築・κ・se・ブートストラップは c124 と完全同一。")
say("傾きはすべて **1 自然対数あたり**（c124 P3 と同尺度）。")
say("")

B = {s: build(s, 128) for s in ASSETS}
say(f"（窓構築 {time.time()-t0:.1f}s・窓数 " + " / ".join(f"{s}:{len(B[s]['u'])}" for s in ASSETS) + "）")
say("")

# ============================================================
say("## Q1 ★主攻撃. 時間固定効果の粒度ラダー（同一 5 分位・minw=40）")
say("")
say("c124 の P3 は **era 4 分割（1 era ≈ 4 年）**。しかし XAU は era4 の内側だけで中央|ΔP| が 0.465(2022)→2.33(2026)＝5 倍。")
say("「era 内の a 十分位」はまだ暦の並べ替えでありうる。ブロックを細かくして傾きが残るかを見る。")
say("")
say("| 資産 | ブロック | ブロック数 | セル | **傾き /1自然対数** | 90%CI | 0 除外 | CI 半幅 | ブロック内 sd(log a) | era ラング比 | 重みつき R² |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
Q1 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"])
    ref = None
    for kind, lab in (("era", "era(4)"), ("y2", "2年"), ("year", "年")):
        r = fit_within(b["u"], la, blockid(b, kind, s), b["n"], nq=5, minw=40)
        if kind == "era":
            ref = r["slope"]
        Q1[f"{s}_{kind}"] = r
        say(f"| {s} | {lab} | {r['nblk']} | {r['ncell']} | **{r['slope']:+.4f}** | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} | "
            f"{r['half']:.4f} | {r['sd_within']:.3f} | {r['slope']/ref*100:+.0f}% | {r['r2']:.3f} |")
OUT["Q1"] = Q1
n_year = sum(1 for s in ASSETS if Q1[f"{s}_year"]["pos"])
n_half = sum(1 for s in ASSETS if Q1[f"{s}_year"]["slope"] >= 0.5 * Q1[f"{s}_era"]["slope"])
n_pow = sum(1 for s in ASSETS if Q1[f"{s}_year"]["half"] < Q1[f"{s}_era"]["slope"])
say("")
say(f"**事前固定 Q1**: 年 FE で「傾き>0 かつ CI が 0 を除外」= **{n_year}/3**（T1 生存ライン ≥2/3）／"
    f"era ラングの ≥50% を保つ = **{n_half}/3** ／ 「見えたはず（CI 半幅 < era 傾き）」= **{n_pow}/3**")
verdict_q1 = ("T1 生存" if (n_year >= 2 and n_half >= 2)
              else ("**T1 BROKEN**" if n_pow >= 2 else "**不決（検出力不足）**"))
say(f"⇒ **{verdict_q1}**")
OUT["Q1_verdict"] = verdict_q1
say("")

# ============================================================
say("## Q2 ★決定打. 同窓スプリットハーフ（窓損失ゼロ・減衰は両腕で同一）")
say("")
say("各窓 128 本を 偶数位置 64 本 / 奇数位置 64 本 に分割。n=64・era(4) FE・5 分位で 4 腕。")
say("2 腕の違いは「a を測った足と u を測った足が同じか」だけ。a の測定誤差は両腕同一なので、")
say("**窓レベルの状態量なら CROSS/SAME の期待比 = 1**、**同足の大きさ–符号結合だけなら CROSS ≈ 0**。")
say("")
say("| 資産 | 腕 | κ̄ | **傾き** | 90%CI | 0 除外 | CI 半幅 |")
say("|---|---|---|---|---|---|---|")
Q2 = {}
for s in ASSETS:
    b = B[s]
    De, Do = b["D"][:, 0::2], b["D"][:, 1::2]
    Ae, Ao = b["A"][:, 0::2], b["A"][:, 1::2]
    nh = De.shape[1]
    ue = (De > 0).sum(axis=1) / nh; uo = (Do > 0).sum(axis=1) / nh
    lae = np.log(np.median(Ae, axis=1)); lao = np.log(np.median(Ao, axis=1))
    bid = blockid(b, "era", s)
    arms = {"SAME-e": (lae, ue), "SAME-o": (lao, uo), "CROSS-eo": (lae, uo), "CROSS-oe": (lao, ue)}
    res = {}
    for nm, (bv, uu) in arms.items():
        r = fit_within(uu, bv, bid, nh, nq=5, minw=40)
        res[nm] = r
        say(f"| {s} | {nm} | {r['kbar']:.4f} | **{r['slope']:+.4f}** | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} | {r['half']:.4f} |")
    # era 内 rho（偶 vs 奇の log a）
    xc = lae.copy(); yc = lao.copy()
    for e in np.unique(bid[bid >= 0]):
        m = bid == e
        xc[m] -= lae[m].mean(); yc[m] -= lao[m].mean()
    ok = bid >= 0
    rho = float(np.corrcoef(xc[ok], yc[ok])[0, 1])
    same = (res["SAME-e"]["slope"] + res["SAME-o"]["slope"]) / 2
    cross = (res["CROSS-eo"]["slope"] + res["CROSS-oe"]["slope"]) / 2
    crhalf = (res["CROSS-eo"]["half"] + res["CROSS-oe"]["half"]) / 2
    Q2[s] = dict(arms={k: v for k, v in res.items()}, rho=rho, same=same, cross=cross,
                 ratio=cross / same if same else None, cross_half=crhalf,
                 cross_excl=bool(res["CROSS-eo"]["pos"] and res["CROSS-oe"]["pos"]),
                 powered=bool(crhalf < same))
OUT["Q2"] = Q2
say("")
say("| 資産 | ρ(log a_偶, log a_奇) era内 | SAME 平均 | CROSS 平均 | **比 CROSS/SAME** | CROSS 両腕とも 0 除外 | CROSS 半幅 < SAME 傾き |")
say("|---|---|---|---|---|---|---|")
for s in ASSETS:
    q = Q2[s]
    say(f"| {s} | **{q['rho']:+.3f}** | {q['same']:+.4f} | {q['cross']:+.4f} | **{q['ratio']:+.2f}** | "
        f"{'はい' if q['cross_excl'] else '**いいえ**'} | {'はい' if q['powered'] else '**いいえ**'} |")
say("")
n_cross = sum(1 for s in ASSETS if Q2[s]["cross_excl"])
n_r50 = sum(1 for s in ASSETS if Q2[s]["ratio"] >= 0.5)
n_r25 = sum(1 for s in ASSETS if Q2[s]["ratio"] <= 0.25)
n_q2pow = sum(1 for s in ASSETS if Q2[s]["powered"])
if n_cross >= 2 and n_r50 >= 2:
    verdict_q2 = "**本物の窓状態量（c124 の『不決』は決着可能だった・私の人工物仮説は外れ）**"
elif n_r25 >= 2 and n_q2pow >= 2:
    verdict_q2 = "**人工物（窓レベルでは BROKEN）**"
else:
    verdict_q2 = "**不決**"
say(f"**事前固定 Q2**: CROSS 両腕 0 除外 = {n_cross}/3 ／ 比≥0.5 = {n_r50}/3 ／ 比≤0.25 = {n_r25}/3 ／ 検出力あり = {n_q2pow}/3")
say(f"⇒ **{verdict_q2}**")
OUT["Q2_verdict"] = verdict_q2
say("")

# ============================================================
say("## Q3. P1（金の b≈0 / c>0）に時間固定効果を入れる")
say("")
say("z は窓レベル global sd で統一（c124 はセル平均の sd で z 化しており設計を変えると尺度が動く）。")
say("")


def p1_fit(b, bid, nq, sdrv, sdp, minw=40, reps=NB):
    lrv = np.log(b["rv"]); lp = np.log(b["p"])
    ks, ws, zr, zp, ds, mem = [], [], [], [], [], []
    within_p = []
    base = bid >= 0
    for bb in np.unique(bid[base]):
        m = base & (bid == bb)
        if m.sum() < nq * nq * minw:
            continue
        l1 = qbin_mask(lrv, nq, m); l2 = qbin_mask(lp, nq, m)
        lab = np.where(m, l1 * nq + l2, -1)
        mr = lrv[m].mean(); mp = lp[m].mean()
        within_p.append(lp[m] - mp)
        got = 0
        for c in range(nq * nq):
            mc = lab == c
            Wc = int(mc.sum())
            if Wc < minw:
                continue
            ks.append(kap(b["u"][mc], b["n"])); ws.append(Wc)
            zr.append((lrv[mc].mean() - mr) / sdrv); zp.append((lp[mc].mean() - mp) / sdp)
            ds.append(bb); mem.append(np.flatnonzero(mc)); got += 1
        if got < 3:
            for _ in range(got):
                ks.pop(); ws.pop(); zr.pop(); zp.pop(); ds.pop(); mem.pop()
            within_p.pop()
    if len(ks) < 6:
        return None
    k = np.array(ks); W = np.array(ws, int); zr = np.array(zr); zp = np.array(zp); dd = np.array(ds)
    se = k * np.sqrt(2.0 / (W - 1))
    E = np.unique(dd)
    X = np.column_stack([(dd == e).astype(float) for e in E] + [zr, zp])
    cf, _, r2 = wls(X, k, se)
    bbs = boot_coefs(b["u"], mem, X, se, b["n"], reps=reps)
    cb = ci(bbs[:, -2]); cc = ci(bbs[:, -1])
    dsd = float(np.std(bbs[:, -2] - bbs[:, -1], ddof=1))
    return dict(b=float(cf[-2]), b_ci=cb, c=float(cf[-1]), c_ci=cc,
                d=float(cf[-2] - cf[-1]), d_sd=dsd, r2=r2, ncell=len(k), nblk=len(E),
                sd_within_p=float(np.std(np.concatenate(within_p))),
                c_excl=bool(cc[0] > 0 or cc[1] < 0), b_excl=bool(cb[0] > 0 or cb[1] < 0),
                dsig=bool(abs(cf[-2] - cf[-1]) >= 2 * dsd))


SDRV = {"XAU": 0.433, "US500": 0.630, "US100": 0.614}
SDP = {"XAU": 0.336, "US500": 0.430, "US100": 0.628}
say("| 資産 | 時間FE | セル | **b (log rv)** | 90%CI | **c (log P)** | 90%CI | b−c | sd(b−c) | b−c≥2sd | ブロック内 sd(log P) | R² |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
Q3 = {}
for s in ASSETS:
    b = B[s]
    none_bid = np.zeros(len(b["u"]), int)
    for kind, lab, nq in (("none", "なし(5×5)", 5), ("era", "era(3×3)", 3), ("year", "年(2×2)", 2)):
        bid = none_bid if kind == "none" else blockid(b, kind, s)
        r = p1_fit(b, bid, nq, SDRV[s], SDP[s])
        if r is None:
            say(f"| {s} | {lab} | — | — | — | — | — | — | — | — | — | **設計不成立** |")
            Q3[f"{s}_{kind}"] = None
            continue
        Q3[f"{s}_{kind}"] = r
        say(f"| {s} | {lab} | {r['ncell']} | **{r['b']:+.4f}** | [{r['b_ci'][0]:+.4f}, {r['b_ci'][1]:+.4f}] | "
            f"**{r['c']:+.4f}** | [{r['c_ci'][0]:+.4f}, {r['c_ci'][1]:+.4f}] | {r['d']:+.4f} | {r['d_sd']:.4f} | "
            f"{'はい' if r['dsig'] else '**いいえ**'} | {r['sd_within_p']:.3f} | {r['r2']:.3f} |")
OUT["Q3"] = Q3
g_era = Q3.get("XAU_era"); g_yr = Q3.get("XAU_year")
if g_era and g_yr:
    surv = g_era["c_excl"] and g_era["dsig"] and g_yr["c_excl"] and g_yr["dsig"]
    ident = (g_era["sd_within_p"] >= 0.10, g_yr["sd_within_p"] >= 0.10)
    if surv:
        verdict_q3 = "**T2 生存（金の c は時間 FE に耐えた）**"
    elif (not g_era["c_excl"] and ident[0]) or (not g_yr["c_excl"] and ident[1]):
        verdict_q3 = "**T2 BROKEN（識別力は残っているのに c が消えた）**"
    else:
        verdict_q3 = "**不決（価格水準の変動が時間 FE に吸われた）**"
else:
    verdict_q3 = "**判定不能（設計不成立）**"
say("")
say(f"**事前固定 Q3**（金のみが判定対象）⇒ **{verdict_q3}**")
OUT["Q3_verdict"] = verdict_q3
say("")

# ============================================================
say("## Q4. 在外分割（在 t<2023-01-01 / 外 ≥）＋ era 別傾きの CI")
say("")
say("c124 は P3 を一度も在外で割っていない（在外は P4 の Δκ 会計のみ）。年 FE・5 分位で切り直す。")
say("")
say("| 資産 | 部分集合 | 窓数 | ブロック | セル | **傾き** | 90%CI | 0 除外 | CI 半幅 | ブロック内 sd(log a) |")
say("|---|---|---|---|---|---|---|---|---|---|")
Q4 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"]); bid = blockid(b, "year", s)
    for nm, sub in (("在 <2023", b["t"] < IS_END_TS), ("外 ≥2023", b["t"] >= IS_END_TS)):
        r = fit_within(b["u"], la, bid, b["n"], nq=5, minw=40, sub=sub)
        Q4[f"{s}_{nm}"] = r
        if r is None:
            say(f"| {s} | {nm} | {int(sub.sum())} | — | — | — | — | — | — | **設計不成立** |")
            continue
        say(f"| {s} | {nm} | {int(sub.sum())} | {r['nblk']} | {r['ncell']} | **{r['slope']:+.4f}** | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} | "
            f"{r['half']:.4f} | {r['sd_within']:.3f} |")
say("")
say("### era 別の傾き（c124 が「参考」としか書かなかったもの・CI つき）")
say("")
say("| 資産 | era | 窓数 | 傾き | 90%CI | 0 除外 |")
say("|---|---|---|---|---|---|")
Q4E = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"]); bid = blockid(b, "era", s)
    for ei, (y0, y1) in enumerate(ERAS[s]):
        sub = bid == ei
        r = fit_within(b["u"], la, np.where(sub, 0, -1), b["n"], nq=5, minw=40, sub=sub)
        Q4E[f"{s}_e{ei}"] = r
        if r is None:
            continue
        say(f"| {s} | {y0}-{y1-1} | {int(sub.sum())} | {r['slope']:+.4f} | "
            f"[{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | {'はい' if r['excl0'] else '**いいえ**'} |")
OUT["Q4"] = Q4; OUT["Q4_era"] = Q4E
n_oos = sum(1 for s in ASSETS if Q4.get(f"{s}_外 ≥2023") and Q4[f"{s}_外 ≥2023"]["pos"])
n_era_pos = sum(1 for k, v in Q4E.items() if v and v["pos"])
say("")
say(f"**事前固定 Q4**: 外で「傾き>0 かつ CI が 0 を除外」= **{n_oos}/3** ／ era 別 12 本のうち 0 を除外して正 = **{n_era_pos}/12**")
OUT["Q4_oos_n"] = n_oos; OUT["Q4_era_pos"] = n_era_pos
say("")

# ============================================================
say("## Q5. プラセボ 2 種（60 反復・era(4) FE・5 分位）")
say("")
NPL = 60
say("| 資産 | プラセボ | 帰無 中央 | 帰無 5-95pct | 実測 | 帯の外か |")
say("|---|---|---|---|---|---|")
Q5 = {}
for s in ASSETS:
    b = B[s]; la = np.log(b["a"]); bid = blockid(b, "era", s); n = b["n"]
    obs = Q1[f"{s}_era"]["slope"]
    # --- Q5a: 符号 IID 乱択（a はビット単位で不変） ---
    na = np.empty(NPL)
    for i in range(NPL):
        ur = rng.binomial(n, 0.5, len(la)) / n
        w = within_block(ur, la, bid, n, 5, 40)
        na[i] = wls(w["X"], w["k"], w["se"])[0][-1]
    # --- Q5b: 無状態ペアリサンプル（era 内でバーを全シャッフル・(|ΔP|,符号) 対は保つ） ---
    nb = np.empty(NPL)
    D = b["D"]; A = b["A"]
    for i in range(NPL):
        la2 = np.empty(len(la)); u2 = np.empty(len(la))
        for e in np.unique(bid[bid >= 0]):
            m = np.flatnonzero(bid == e)
            dd = D[m].ravel(); aa = A[m].ravel()
            pm = rng.permutation(len(dd))
            dd = dd[pm].reshape(len(m), n); aa = aa[pm].reshape(len(m), n)
            la2[m] = np.log(np.median(aa, axis=1)); u2[m] = (dd > 0).sum(axis=1) / n
        w = within_block(u2, la2, bid, n, 5, 40)
        nb[i] = wls(w["X"], w["k"], w["se"])[0][-1]
    for nm, arr in (("Q5a 符号IID", na), ("Q5b 無状態", nb)):
        lo, hi = float(np.percentile(arr, 5)), float(np.percentile(arr, 95))
        out = bool(obs < lo or obs > hi)
        Q5[f"{s}_{nm}"] = dict(med=float(np.median(arr)), lo=lo, hi=hi, obs=obs, outside=out)
        say(f"| {s} | {nm} | {np.median(arr):+.4f} | [{lo:+.4f}, {hi:+.4f}] | {obs:+.4f} | "
            f"{'**はい**' if out else '**いいえ**'} |")
OUT["Q5"] = Q5
n5a_ok = sum(1 for s in ASSETS if abs(Q5[f"{s}_Q5a 符号IID"]["med"]) < 0.01 and Q5[f"{s}_Q5a 符号IID"]["outside"])
n5b_out = sum(1 for s in ASSETS if Q5[f"{s}_Q5b 無状態"]["outside"])
say("")
say(f"**事前固定 Q5a**（推定量の健全性）: |帰無中央|<0.01 かつ実測が帯の外 = **{n5a_ok}/3**"
    f"（{'推定量は傾きを作っていない' if n5a_ok >= 2 else '**警告: 推定量自体が傾きを作っている可能性**'}）")
say(f"**事前固定 Q5b**（窓状態 vs バーレベル結合）: 実測が帯の外 = **{n5b_out}/3**"
    f"（{'無状態帰無では再現できない＝窓レベルの状態がある' if n5b_out >= 2 else '**無状態帰無が実測を再現＝バーレベル結合で説明可能**'}）")
OUT["Q5a_n"] = n5a_ok; OUT["Q5b_n"] = n5b_out
say("")

say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "rf124_break_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf124_break.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf124_break_result.md")
