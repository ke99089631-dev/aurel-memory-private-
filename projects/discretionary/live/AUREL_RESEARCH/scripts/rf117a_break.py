# -*- coding: utf-8 -*-
"""
[rf117a 反証レーン] 2026-12-17
標的 = cycle117 §9「保留（限定つき継続）＝ 金の在窓(2010-19)の記録不足」
      obs/N1 = 0.8625 [0.8234, 0.9019] / 枠を揃えて 0.9164 [0.8673, 0.9444]
攻撃:
  A1 帰無の梯子（N0/N1/N2/N3 符号置換/N4 時間反転）を「窓単位ペア」で測り直す
  A2 量子化（刻み）監査: 走行最高値への「厳密同値」到達数・弱記録版 ρ・jitter
  A3 年別分解（D2 準拠）＋符号検定＋分割日の感度（2015/2017/2020/2022）
  A4 多重検定補正（c117 が見た 30 セル）
読取専用: 既存 npz のみ。MT5 非接続・発注ゼロ・R 不使用（補遺 D2/S6）。
出力: data/rf117a_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(1170017)

NS = [32, 64, 128, 256, 512]
GAP = 12
T_SPLIT = 1577836800
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

say(f"# [rf117a] cycle117 §9 の唯一の生存主張を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say("標的: **金の在窓 (2010-19) の記録不足** `obs/N1 = 0.8625 [0.8234, 0.9019]`（枠一致 0.9164）。")
say("")

# ---------------------------------------------------------------- c117 と同一の基盤（意図的に同一コード）
def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0))
    return float(np.exp(lp).sum())
TH = {n: sa_records(n) for n in NS}

def rec_count(X, strict=True):
    S = np.cumsum(X, axis=1)
    A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1) if strict else (S >= prev).sum(axis=1)

def load(a, gap=GAP):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0)
    rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(ts=ts, cl=cl, d=d, td=td, zero=zero, grp=grp, n_brk=len(brk))

def windows(D, n, compress=True, phase=0):
    idx = np.flatnonzero(~D["zero"]) if compress else np.arange(len(D["d"]))
    g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    pos = pos - phase                                   # 位相ずらし（A3 用・rf117b で使用）
    keep = (pos >= 0) & (pos < ((cnt[g] - phase).clip(0) // n) * n)
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n)
    T = D["td"][sel].reshape(W, n)
    I = sel.reshape(W, n)
    gg = g[keep].reshape(W, n)
    wg = gg[:, 0]                                        # 各窓のセッション ID
    wcnt = np.bincount(wg, minlength=int(wg.max()) + 1)  # セッションあたり窓数
    wstart = np.concatenate(([0], np.cumsum(wcnt)))[wg]
    widx = np.arange(W) - wstart                         # セッション内の窓番号（0 = 開場直後）
    return dict(X=X, I=I, t0=T[:, 0], t1=T[:, -1], W=W, wg=wg, widx=widx, nwin=wcnt[wg],
                bad_span=int((gg[:, 0] != gg[:, -1]).sum()), bad_zero=int((X == 0.0).sum()),
                raw_bars=(T[:, -1] - T[:, 0]) // 300 + 1)

DD = {a: load(a) for a in ASSETS}

def yrs(t0_arr):
    # 年はカレンダー境界で切る（c117 の 31557600 近似は 2026 年で約 14 日ずれる）
    return np.array([time.gmtime(int(t))[0] for t in t0_arr])

# ---------------------------------------------------------------- A1 帰無の梯子（ペア化）
say("## A1 — 帰無の梯子を「窓単位ペア」で測り直す（c117 は N2 を自分の表に出しながら看板に使わなかった）")
say("")
say("N0 = 解析 SA（無ドリフト・連続・iid）／N1 = 符号 iid 化（|Δ| の並び＝分散 path を保存）／")
say("**N2 = 窓内置換（増分の多重集合＝ドリフト・歪度・上下回数を完全保存、並びだけ破壊）** ＝ 「path 構造」の正しい帰無／")
say("N3 = 観測符号の置換（上下回数を保存・符号と大きさの対応だけ破壊）／N4 = 時間反転（全部保存・時間の矢だけ反転）。")
say("")

B_NULL = 200
def nulls(X, B=B_NULL, which=("N1", "N2", "N3", "N4")):
    """窓ごとの帰無期待値 (W,) を返す dict"""
    W, n = X.shape
    out = {}
    absX = np.abs(X); sgn = np.sign(X)
    if "N1" in which:
        acc = np.zeros(W)
        for b in range(B):
            acc += rec_count(absX * (rng.integers(0, 2, X.shape) * 2 - 1))
        out["N1"] = acc / B
    if "N2" in which:
        acc = np.zeros(W)
        for b in range(B):
            P = rng.random(X.shape).argsort(axis=1)
            acc += rec_count(np.take_along_axis(X, P, axis=1))
        out["N2"] = acc / B
    if "N3" in which:
        acc = np.zeros(W)
        for b in range(B):
            P = rng.random(X.shape).argsort(axis=1)
            acc += rec_count(absX * np.take_along_axis(sgn, P, axis=1))
        out["N3"] = acc / B
    if "N4" in which:
        out["N4"] = rec_count(X[:, ::-1]).astype(float)
    return out

def blockboot(v, yr, B=2000, q=(5, 95)):
    uy = np.unique(yr); parts = {y: v[yr == y] for y in uy}
    if len(uy) < 2: return (float("nan"), float("nan"))
    out = np.empty(B)
    for b in range(B):
        pick = rng.choice(uy, size=len(uy), replace=True)
        out[b] = np.concatenate([parts[y] for y in pick]).mean()
    return float(np.percentile(out, q[0])), float(np.percentile(out, q[1]))

LAD = {}
for a in ["XAU", "US500", "US100"]:
    say(f"### {a}")
    say("| n | 時代 | W | R̄_obs | obs/N0 | obs/N1 | obs/N2 | **obs/N2 の 90%CI** | obs/N3 | obs/N4 |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for n in NS:
        w = windows(DD[a], n)
        if w is None: continue
        r = rec_count(w["X"]).astype(float)
        y = yrs(w["t0"])
        for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
            if mk.sum() < 10: continue
            Xm = w["X"][mk]; rm = r[mk]; ym = y[mk]
            nl = nulls(Xm)
            row = dict(W=int(mk.sum()), Robs=float(rm.mean()), N0=TH[n])
            for k, v in nl.items(): row[k] = float(v.mean())
            # obs/N2 のペア CI: 窓ごとの比ではなく「差」を年ブロック bootstrap し、N2 平均で割る
            dif = rm - nl["N2"]
            lo, hi = blockboot(dif, ym)
            row["ratio_N2_lo"] = (row["N2"] + lo) / row["N2"]
            row["ratio_N2_hi"] = (row["N2"] + hi) / row["N2"]
            LAD[f"{a}|{n}|{era}"] = row
            say(f"| {n} | {era} | {row['W']:,} | {row['Robs']:.3f} | {row['Robs']/TH[n]:.4f} | "
                f"{row['Robs']/row['N1']:.4f} | **{row['Robs']/row['N2']:.4f}** | "
                f"[{row['ratio_N2_lo']:.4f}, {row['ratio_N2_hi']:.4f}] | "
                f"{row['Robs']/row['N3']:.4f} | {row['Robs']/row['N4']:.4f} |")
    say("")
R["ladder"] = LAD

say("**A1 の読み**: ")
k = lambda a, n, e: LAD.get(f"{a}|{n}|{e}")
x1, x2 = k("XAU", 128, "IS"), k("XAU", 128, "OOS")
if x1 and x2:
    say(f"- XAU n=128: obs/N2 = **IS {x1['Robs']/x1['N2']:.4f} / OOS {x2['Robs']/x2['N2']:.4f}** "
        f"⇒ 在外差 = **{(x2['Robs']/x2['N2'])-(x1['Robs']/x1['N2']):+.4f}**"
        f"（c117 の obs/N1 基準では +{(x2['Robs']/x2['N1'])-(x1['Robs']/x1['N1']):.4f}、理論基準では "
        f"+{(x2['Robs']/TH[128])-(x1['Robs']/TH[128]):.4f}）。")
say("")

# ---------------------------------------------------------------- A2 量子化監査
say("## A2 — 量子化（刻み）監査: SA 則が要求する「連続性」の破れを直接数える")
say("")
say("記録は**厳密 `>`** で数えている。価格が格子上にあるなら「走行最高値に**ちょうど一致**」が正の確率で起き、")
say("厳密記録は機械的に落ちる。c117c は『中央 |Δ| は刻みの 299 倍 (IS) / 580 倍 (OOS)』＝ **在のほうが相対的に粗い格子**")
say("と測っており、これは不足の在/外差と**同じ向き**。ここを数える。")
say("")

def grid_audit(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    out = {}
    for era, mk in [("IS", ts < T_SPLIT), ("OOS", ts >= T_SPLIT)]:
        c = cl[mk]
        for h in [0.001, 0.01, 0.05, 0.1, 0.25]:
            q = np.abs(c / h - np.round(c / h)) < 1e-6
            out[f"{era}|mult{h}"] = float(q.mean())
        d = np.abs(np.diff(c)); d = d[d > 0]
        out[f"{era}|med_abs_dprice"] = float(np.median(d))
        out[f"{era}|med_price"] = float(np.median(c))
    return out

say("| 資産 | 時代 | 中央値価格 | 中央 |Δ価格| | 0.01 の倍数率 | 0.05 | 0.1 | 中央Δ/0.01 |")
say("|---|---|---|---|---|---|---|---|")
GA = {}
for a in ASSETS:
    g = grid_audit(a); GA[a] = g
    for era in ["IS", "OOS"]:
        say(f"| {a} | {era} | {g[f'{era}|med_price']:.2f} | {g[f'{era}|med_abs_dprice']:.4f} | "
            f"{g[f'{era}|mult0.01']:.4f} | {g[f'{era}|mult0.05']:.4f} | {g[f'{era}|mult0.1']:.4f} | "
            f"{g[f'{era}|med_abs_dprice']/0.01:.1f} |")
R["grid"] = GA
say("")

say("### A2-b 走行最高値への「厳密同値」到達数（弱記録 − 厳密記録）")
say("連続過程なら確率 0。ここが不足 (R̄_N2 − R̄_obs) と同程度なら、看板は**刻みの人工物**。")
say("")
say("| 資産 | n | 時代 | R̄_obs(厳密) | R̄_obs(弱 `≥`) | 同値到達 | 不足 R̄_N2−R̄_obs | 同値/不足 |")
say("|---|---|---|---|---|---|---|---|")
TIE = {}
for a in ASSETS:
    for n in [64, 128, 256]:
        w = windows(DD[a], n)
        if w is None: continue
        # 価格空間の整数格子で数える（log 累和の丸め誤差が同値をコイン投げにするのを避ける）
        cl = DD[a]["cl"]
        for era, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
            if mk.sum() < 10: continue
            I = w["I"][mk]                       # d のインデックス → 価格は cl[i+1]
            P = np.rint(cl[I + 1] / 0.01).astype(np.int64)
            P0 = np.rint(cl[I[:, 0]] / 0.01).astype(np.int64)[:, None]   # 窓始点の価格
            Q = P - P0                                                   # 整数（0.01 単位）path
            A = np.maximum.accumulate(Q, axis=1)
            prev = np.empty_like(Q); prev[:, 0] = 0; prev[:, 1:] = A[:, :-1]
            np.maximum(prev, 0, out=prev)
            r_strict = (Q > prev).sum(axis=1).astype(float)
            r_weak = (Q >= prev).sum(axis=1).astype(float)
            tie = (r_weak - r_strict).mean()
            row = LAD.get(f"{a}|{n}|{era}")
            short = (row["N2"] - row["Robs"]) if row else float("nan")
            TIE[f"{a}|{n}|{era}"] = dict(strict=float(r_strict.mean()), weak=float(r_weak.mean()),
                                         tie=float(tie), shortfall=float(short))
            say(f"| {a} | {n} | {era} | {r_strict.mean():.3f} | {r_weak.mean():.3f} | **{tie:.3f}** | "
                f"{short:.3f} | {tie/short if short and short==short and short!=0 else float('nan'):.3f} |")
R["tie"] = TIE
say("")

# ---------------------------------------------------------------- A3 年別分解・分割日感度
say("## A3 — 年別分解（補遺 D2 準拠: 一括で語らない）と分割日の感度")
say("")
say("XAU・n=128・**obs/N2**（並びだけの帰無）を暦年ごとに。年ブロック bootstrap の CI は 10 年しかない IS では")
say("甘くなるので、**年別の点推定の符号**も併記する。")
say("")
w = windows(DD["XAU"], 128)
r = rec_count(w["X"]).astype(float)
nl_all = nulls(w["X"], B=B_NULL, which=("N1", "N2"))
y = yrs(w["t0"])
say("| 年 | W | R̄_obs | R̄_N2 | obs/N2 | obs/N1 |")
say("|---|---|---|---|---|---|")
YR = {}
for yy in sorted(set(y.tolist())):
    m = y == yy
    if m.sum() < 20: continue
    ro, n2, n1 = r[m].mean(), nl_all["N2"][m].mean(), nl_all["N1"][m].mean()
    YR[str(yy)] = dict(W=int(m.sum()), Robs=float(ro), N2=float(n2), N1=float(n1),
                       rN2=float(ro/n2), rN1=float(ro/n1))
    say(f"| {yy} | {int(m.sum()):,} | {ro:.3f} | {n2:.3f} | **{ro/n2:.4f}** | {ro/n1:.4f} |")
R["by_year"] = YR
say("")
ys = sorted(int(k) for k in YR)
isy = [k for k in ys if k < 2020]; osy = [k for k in ys if k >= 2020]
neg_is = sum(YR[str(k)]["rN2"] < 1 for k in isy); neg_os = sum(YR[str(k)]["rN2"] < 1 for k in osy)
say(f"- **符号検定 (obs/N2 < 1)**: IS {neg_is}/{len(isy)} 年・OOS {neg_os}/{len(osy)} 年。")
say(f"- IS 年の obs/N2 幅 = [{min(YR[str(k)]['rN2'] for k in isy):.4f}, {max(YR[str(k)]['rN2'] for k in isy):.4f}] / "
    f"OOS = [{min(YR[str(k)]['rN2'] for k in osy):.4f}, {max(YR[str(k)]['rN2'] for k in osy):.4f}]")
# 単調トレンド vs 2020 ステップ
xx = np.array(ys, dtype=float); vv = np.array([YR[str(k)]["rN2"] for k in ys])
ww = np.array([YR[str(k)]["W"] for k in ys], dtype=float)
A1_ = np.vstack([np.ones_like(xx), xx - xx.mean()]).T
cf_t = np.linalg.lstsq(A1_ * np.sqrt(ww)[:, None], vv * np.sqrt(ww), rcond=None)
res_t = float(((vv - A1_ @ cf_t[0])**2 * ww).sum())
A2_ = np.vstack([np.ones_like(xx), (xx >= 2020).astype(float)]).T
cf_s = np.linalg.lstsq(A2_ * np.sqrt(ww)[:, None], vv * np.sqrt(ww), rcond=None)
res_s = float(((vv - A2_ @ cf_s[0])**2 * ww).sum())
say(f"- **線形トレンド** (傾き {cf_t[0][1]:+.5f}/年) の重み付き残差 {res_t:.5f} vs **2020 ステップ** "
    f"(段差 {cf_s[0][1]:+.4f}) の残差 {res_s:.5f} ⇒ "
    f"{'ステップのほうが当てはまる' if res_s < res_t else '**単調トレンドのほうが当てはまる（2020 の断層は離散化の産物）**'}")
R["trend_vs_step"] = dict(slope=float(cf_t[0][1]), res_trend=res_t, step=float(cf_s[0][1]), res_step=res_s)
say("")
say("### 分割日の感度（在外の境界を動かす）")
say("| 分割日 | IS: W / obs/N2 | OOS: W / obs/N2 | 差 |")
say("|---|---|---|---|")
SP = {}
for lab, ts_ in [("2014-01-01", 1388534400), ("2016-01-01", 1451606400), ("2018-01-01", 1514764800),
                 ("2020-01-01", 1577836800), ("2022-01-01", 1640995200), ("2024-01-01", 1704067200)]:
    m = w["t0"] < ts_
    a_ = r[m].mean()/nl_all["N2"][m].mean(); b_ = r[~m].mean()/nl_all["N2"][~m].mean()
    SP[lab] = dict(w_is=int(m.sum()), is_=float(a_), w_oos=int((~m).sum()), oos=float(b_), d=float(b_-a_))
    say(f"| {lab} | {int(m.sum()):,} / {a_:.4f} | {int((~m).sum()):,} / {b_:.4f} | **{b_-a_:+.4f}** |")
R["split_sens"] = SP
say("")

# ---------------------------------------------------------------- A4 多重検定
say("## A4 — 多重検定補正（c117 が実際に見たセル数）")
say("")
say("c117 の scan = 3 資産 × 5 n × 2 時代 = **30 セル**（さらに帰無 3 枚・圧縮/生 bar 2 通り）。")
say("生存主張はそのうち 1 セル（XAU・n=128・IS）。年ブロック bootstrap から片側 p を出し Holm 補正する。")
say("")
def boot_p(v, yr, B=4000):
    """H0: 平均 ≤ 0 に対する片側 p（差 dif の bootstrap 分布が 0 を上回る割合）"""
    uy = np.unique(yr); parts = {y: v[yr == y] for y in uy}
    out = np.empty(B)
    for b in range(B):
        pick = rng.choice(uy, size=len(uy), replace=True)
        out[b] = np.concatenate([parts[y] for y in pick]).mean()
    return float((out >= 0).mean())
PV = {}
for a in ASSETS:
    for n in NS:
        ww_ = windows(DD[a], n)
        if ww_ is None: continue
        rr = rec_count(ww_["X"]).astype(float); yy_ = yrs(ww_["t0"])
        for era, mk in [("IS", ww_["t0"] < T_SPLIT), ("OOS", ww_["t0"] >= T_SPLIT)]:
            if mk.sum() < 10: continue
            nl = nulls(ww_["X"][mk], B=50, which=("N2",))
            dif = rr[mk] - nl["N2"]
            PV[f"{a}|{n}|{era}"] = boot_p(dif, yy_[mk])
ks = sorted(PV, key=lambda k: PV[k]); m_ = len(PV)
say("| セル | 片側 p (obs<N2) | Holm 閾値 | 生存 |")
say("|---|---|---|---|")
alive = True
HOLM = {}
for i, kk in enumerate(ks):
    thr = 0.05 / (m_ - i)
    ok = PV[kk] < thr and alive
    if not ok: alive = False
    HOLM[kk] = dict(p=PV[kk], thr=thr, holm=bool(ok))
    if i < 12 or kk.startswith("XAU|128"):
        say(f"| {kk} | {PV[kk]:.4f} | {thr:.5f} | {'OK' if ok else '—'} |")
R["holm"] = HOLM
say(f"\n- セル数 m = {m_}。**XAU|128|IS の Holm 判定 = {HOLM.get('XAU|128|IS',{}).get('holm')}** "
    f"(p = {PV.get('XAU|128|IS', float('nan')):.4f})")
say("")

say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf117a_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "rf117a_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
