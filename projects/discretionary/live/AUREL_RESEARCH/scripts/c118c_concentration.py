# -*- coding: utf-8 -*-
"""
[c118c] 2026-12-17 — A1 を生き延びたボラ勾配に、第2の交絡「ジャンプ集中度（イベント窓の形）」を当てる
機構仮説: 高ボラ窓 = 指標発表窓 ⇒ 1 本の巨大 bar が早い位置に来る ⇒ 走行最高値が早期に高く置かれ
記録が機械的に減る（置換では巨大 bar が一様に散るので N2 は減らない）。これは市場構造ではなく時計の人工物。
C1 集中度 c = max|Δ|/Σ|Δ| と最大 bar の位置 p = argmax/n を測る
C2 集中度三分位 × ボラ三分位の二元 → 勾配は集中度層内で生き残るか
C3 位置 p と不足の関係（早い max ほど深いか）
C4 金 vs US100 の集中度・位置の違いで符号反転が説明できるか
読取専用・新規 scan ゼロ・MT5 非接続・発注ゼロ・R 不使用。出力: data/c118c_concentration_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}; rng = np.random.default_rng(1180219)
GAP = 12; T_SPLIT = 1577836800; B = 120; N = 128

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

def build(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    X = d[sel].reshape(W, N); T = td[sel].reshape(W, N)
    acc = np.zeros(W)
    for _ in range(B):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    A = np.abs(X)
    return dict(r=rec_count(X).astype(float), n2=acc / B, v=np.median(A, axis=1),
                conc=A.max(axis=1) / A.sum(axis=1), pmax=A.argmax(axis=1) / float(N),
                yr=2008 + np.searchsorted(YB, T[:, 0], side="right") - 1,
                oos=T[:, 0] >= T_SPLIT, W=W)

def ratio(S, m):
    return float(S["r"][m].mean() / S["n2"][m].mean()) if m.sum() else float("nan")
def terc(x, m):
    q = np.quantile(x[m], [1/3, 2/3]); return np.searchsorted(q, x, side="right")

say(f"# [c118c] ジャンプ集中度による反証 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
D = {s: build(s) for s in ["XAU", "US100"]}
X = D["XAU"]

say("## C1 — 集中度と最大 bar の位置（記述）")
say("")
say("| 資産 | 時代 | ボラ三分位 | 中央 集中度 c | 中央 位置 p | obs/N2 |")
say("|---|---|---|---|---|---|")
OUT["C1"] = {}
for sym, S in D.items():
    for era, nm in [(~S["oos"], "IS"), (S["oos"], "OOS")]:
        vb = terc(S["v"], era)
        for j in range(3):
            m = era & (vb == j)
            row = dict(conc=float(np.median(S["conc"][m])), p=float(np.median(S["pmax"][m])),
                       ratio=ratio(S, m), W=int(m.sum()))
            OUT["C1"][f"{sym}_{nm}_T{j+1}"] = row
            say(f"| {sym} | {nm} | T{j+1} | {row['conc']:.4f} | {row['p']:.3f} | {row['ratio']:.4f} |")
say("")

say("## C2 — ★反証本体: 集中度三分位 × ボラ三分位（XAU・各時代内で切る）")
say("")
OUT["C2"] = {}
for era, nm in [(~X["oos"], "IS(2010-19)"), (X["oos"], "OOS(2020-26)")]:
    cb = terc(X["conc"], era); vb = terc(X["v"], era)
    say(f"### XAU {nm}")
    say("")
    say("| 集中度三分位 | 中央 c | ボラT1 | ボラT2 | ボラT3 | 勾配 T1−T3 | W(T1/T2/T3) |")
    say("|---|---|---|---|---|---|---|")
    rows = []
    for i in range(3):
        m0 = era & (cb == i)
        cells = [ratio(X, m0 & (vb == j)) for j in range(3)]
        ws = [int((m0 & (vb == j)).sum()) for j in range(3)]
        g = cells[0] - cells[2]
        rows.append(dict(cbin=i, med_c=float(np.median(X["conc"][m0])), cells=cells, W=ws, grad=g))
        say(f"| C{i+1} | {np.median(X['conc'][m0]):.4f} | {cells[0]:.4f} | {cells[1]:.4f} | "
            f"{cells[2]:.4f} | **{g:+.4f}** | {ws[0]:,}/{ws[1]:,}/{ws[2]:,} |")
    pos = sum(1 for r_ in rows if np.isfinite(r_["grad"]) and r_["grad"] > 0)
    say("")
    say(f"**勾配が正の集中度層 = {pos}/3** ／ 集中度の主効果（C1→C3 の obs/N2）= "
        f"{ratio(X, era & (cb==0)):.4f} → {ratio(X, era & (cb==1)):.4f} → {ratio(X, era & (cb==2)):.4f}")
    say("")
    OUT["C2"][nm] = dict(rows=rows, pos=pos,
                         main=[ratio(X, era & (cb == i)) for i in range(3)])

say("## C3 — 最大 bar の位置 p と不足（機構の直接検定）")
say("")
say("機構が本当なら『早い max ほど不足が深い』はず。4 分位で見る。")
say("")
say("| 資産 | 時代 | p∈[0,.25) | [.25,.5) | [.5,.75) | [.75,1] | 早−遅 |")
say("|---|---|---|---|---|---|---|")
OUT["C3"] = {}
for sym, S in D.items():
    for era, nm in [(~S["oos"], "IS"), (S["oos"], "OOS")]:
        q = [ratio(S, era & (S["pmax"] >= a) & (S["pmax"] < b))
             for a, b in [(0, .25), (.25, .5), (.5, .75), (.75, 1.01)]]
        OUT["C3"][f"{sym}_{nm}"] = dict(q=q, early_minus_late=q[0] - q[3])
        say(f"| {sym} | {nm} | {q[0]:.4f} | {q[1]:.4f} | {q[2]:.4f} | {q[3]:.4f} | **{q[0]-q[3]:+.4f}** |")
say("")

say("## C4 — 符号反転は集中度で説明できるか（XAU vs US100・共通集中度帯）")
say("")
say("共通支持域 = 両資産の集中度の重なる帯（各資産の 10〜90 パーセンタイルの交差）で、ボラ勾配を再計算。")
say("")
lo = max(np.quantile(X["conc"], .10), np.quantile(D["US100"]["conc"], .10))
hi = min(np.quantile(X["conc"], .90), np.quantile(D["US100"]["conc"], .90))
say(f"共通帯 c ∈ [{lo:.4f}, {hi:.4f}]")
say("")
say("| 資産 | 時代 | ボラT1 | ボラT3 | 勾配 | W |")
say("|---|---|---|---|---|---|")
OUT["C4"] = dict(band=[float(lo), float(hi)])
for sym, S in D.items():
    sup = (S["conc"] >= lo) & (S["conc"] <= hi)
    for era, nm in [(~S["oos"], "IS"), (S["oos"], "OOS")]:
        e2 = era & sup; vb = terc(S["v"], e2)
        c1, c3 = ratio(S, e2 & (vb == 0)), ratio(S, e2 & (vb == 2))
        OUT["C4"][f"{sym}_{nm}"] = dict(T1=c1, T3=c3, grad=c1 - c3, W=int(e2.sum()))
        say(f"| {sym} | {nm} | {c1:.4f} | {c3:.4f} | **{c1-c3:+.4f}** | {int(e2.sum()):,} |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c118c_concentration_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c118c_concentration.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c118c_concentration_result.md")
