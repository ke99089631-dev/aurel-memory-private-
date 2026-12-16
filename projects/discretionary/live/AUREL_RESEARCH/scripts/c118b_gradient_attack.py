# -*- coding: utf-8 -*-
"""
[c118b] 2026-12-17 — 本サイクルで唯一生き残った新事実「金のボラ勾配」を自分で壊しに行く（補遺 C）
A1 flat 率（圧縮量）との交絡: ボラ三分位 × flat 三分位の二元。勾配は flat 層内で生き残るか
A2 年ブロック bootstrap CI（勾配・時代差・2026）
A3 2026 の正体: 両モデルから外れた 250 窓は何か（ボラ bin 構成で説明できるか）
A4 指数で勾配が逆符号である事実の確認（金特異性 or 配信差）
読取専用・新規 scan ゼロ・MT5 非接続・発注ゼロ・R 不使用。出力: data/c118b_gradient_attack_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1180218)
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
    r = rec_count(X).astype(float); n2 = acc / B
    v = np.median(np.abs(X), axis=1)
    span = (T[:, -1] - T[:, 0]) / 300.0 + 1.0
    flat = 1.0 - (N / span)
    yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
    return dict(r=r, n2=n2, v=v, flat=flat, yr=yr, oos=T[:, 0] >= T_SPLIT, W=W)

def ratio(S, m):
    if m.sum() == 0: return float("nan")
    return float(S["r"][m].mean() / S["n2"][m].mean())

def terc(x, m=None):
    base = x if m is None else x[m]
    q = np.quantile(base, [1/3, 2/3])
    return np.searchsorted(q, x, side="right")

def yblock_ci(S, fn, reps=2000):
    """年ブロック bootstrap（年をリサンプリング）"""
    yrs = np.array(sorted(set(S["yr"].tolist())))
    byr = {y: np.flatnonzero(S["yr"] == y) for y in yrs}
    vals = []
    for _ in range(reps):
        pick = rng.choice(yrs, size=len(yrs), replace=True)
        ix = np.concatenate([byr[y] for y in pick])
        SS = dict(r=S["r"][ix], n2=S["n2"][ix], v=S["v"][ix], flat=S["flat"][ix],
                  yr=S["yr"][ix], oos=S["oos"][ix])
        try: vals.append(fn(SS))
        except Exception: pass
    v = np.array([x for x in vals if np.isfinite(x)])
    return float(np.quantile(v, 0.05)), float(np.quantile(v, 0.95)), float(v.mean())

say(f"# [c118b] 金のボラ勾配を自分で壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
X = build("XAU")
say(f"XAU n=128 / W = {X['W']:,} / 無条件 IS {ratio(X, ~X['oos']):.4f} / OOS {ratio(X, X['oos']):.4f}")
say("")

# ---------- A1: ボラ × flat の二元 ----------
say("## A1 — ★最重大反証の候補: 勾配は「flat 率（圧縮量）」の別名か")
say("")
say("低ボラ窓ほど flat 率が高い（c118 の表: IS で T1 0.025 → T3 0.011）。")
say("`obs/N2` は窓内置換なので |Δ| 水準には免疫だが、**どの bar を捨てたか**には免疫がない。")
say("⇒ 各時代の中で **flat 三分位 × ボラ三分位**に二元で切り、flat 層の内側でも勾配が残るかを見る。")
say("")
OUT["A1"] = {}
for era, nm in [(~X["oos"], "IS(2010-19)"), (X["oos"], "OOS(2020-26)")]:
    fb = terc(X["flat"], era); vb = terc(X["v"], era)
    say(f"### {nm}")
    say("")
    say("| flat三分位 | 中央flat率 | ボラT1 | ボラT2 | ボラT3 | 勾配 T1−T3 | W(T1/T2/T3) |")
    say("|---|---|---|---|---|---|---|")
    rows = []
    for i in range(3):
        m0 = era & (fb == i)
        cells = [ratio(X, m0 & (vb == j)) for j in range(3)]
        ws = [int((m0 & (vb == j)).sum()) for j in range(3)]
        g = cells[0] - cells[2]
        rows.append(dict(flat_bin=i, med_flat=float(np.median(X["flat"][m0])),
                         cells=cells, W=ws, grad=g))
        say(f"| F{i+1} | {np.median(X['flat'][m0]):.4f} | {cells[0]:.4f} | {cells[1]:.4f} | "
            f"{cells[2]:.4f} | **{g:+.4f}** | {ws[0]:,}/{ws[1]:,}/{ws[2]:,} |")
    say("")
    pos = sum(1 for r_ in rows if np.isfinite(r_["grad"]) and r_["grad"] > 0)
    say(f"**勾配が正（高ボラほど深い）の flat 層 = {pos}/3**")
    say("")
    OUT["A1"][nm] = rows

# ---------- A2: bootstrap CI ----------
say("## A2 — 年ブロック bootstrap 90%CI（2,000 本）")
say("")
def g_is(S):
    m = ~S["oos"]; vb = terc(S["v"], m)
    return (S["r"][m & (vb == 0)].mean() / S["n2"][m & (vb == 0)].mean()
            - S["r"][m & (vb == 2)].mean() / S["n2"][m & (vb == 2)].mean())
def g_oos(S):
    m = S["oos"]; vb = terc(S["v"], m)
    return (S["r"][m & (vb == 0)].mean() / S["n2"][m & (vb == 0)].mean()
            - S["r"][m & (vb == 2)].mean() / S["n2"][m & (vb == 2)].mean())
def gap_adj(S):
    vb = terc(S["v"]); num = 0.0; den = 0.0
    for j in range(3):
        mi = (~S["oos"]) & (vb == j); mo = (S["oos"]) & (vb == j)
        if mi.sum() < 50 or mo.sum() < 50: continue
        g = (S["r"][mo].mean()/S["n2"][mo].mean()) - (S["r"][mi].mean()/S["n2"][mi].mean())
        w = mi.sum() + mo.sum(); num += g * w; den += w
    return num / den if den else float("nan")
def gap_raw(S):
    return (S["r"][S["oos"]].mean()/S["n2"][S["oos"]].mean()
            - S["r"][~S["oos"]].mean()/S["n2"][~S["oos"]].mean())

say("| 量 | 点推定 | 90%CI | 1 を/0 を除外 |")
say("|---|---|---|---|")
for nm, fn, ref in [("勾配 T1−T3 (IS)", g_is, 0.0), ("勾配 T1−T3 (OOS)", g_oos, 0.0),
                    ("時代差 Δ_raw", gap_raw, 0.0), ("時代差 Δ_adj(ボラ調整後)", gap_adj, 0.0)]:
    pt = fn(X); lo, hi, mn = yblock_ci(X, fn)
    excl = (lo > ref) or (hi < ref)
    say(f"| {nm} | {pt:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {'YES' if excl else 'no'} |")
    OUT.setdefault("A2", {})[nm] = dict(point=pt, lo=lo, hi=hi, excl=bool(excl))
say("")

# ---------- A3: 2026 の正体 ----------
say("## A3 — 2026 は何者か（ボラモデル・年モデルの両方から外れた 250 窓）")
say("")
m26 = X["yr"] == 2026
vb_all = terc(X["v"])
say(f"2026: W = {int(m26.sum())} / obs/N2 = {ratio(X, m26):.4f} / "
    f"中央|Δlog| = {np.median(X['v'][m26])*1e4:.2f}bp / 中央 flat 率 = {np.median(X['flat'][m26]):.4f}")
comp = [float((m26 & (vb_all == j)).mean() / m26.mean()) for j in range(3)]
say(f"ボラ三分位の構成比 = T1 {comp[0]:.3f} / T2 {comp[1]:.3f} / T3 {comp[2]:.3f}（全体は 0.333 ずつ）")
say("")
say("**同じボラ bin の中で 2026 を OOS 他年と比べる**（構成比では説明できないかの直接検定）:")
say("")
say("| ボラ三分位 | 2026 obs/N2 | 2020-25 obs/N2 | 差 | W(2026) |")
say("|---|---|---|---|---|")
a3 = []
for j in range(3):
    ma = m26 & (vb_all == j); mb = X["oos"] & ~m26 & (vb_all == j)
    ra, rb = ratio(X, ma), ratio(X, mb)
    a3.append(dict(bin=j, r26=ra, r2025=rb, diff=ra - rb, W=int(ma.sum())))
    say(f"| T{j+1} | {ra:.4f} | {rb:.4f} | {ra-rb:+.4f} | {int(ma.sum()):,} |")
OUT["A3"] = dict(W=int(m26.sum()), ratio=ratio(X, m26), med_v=float(np.median(X["v"][m26])),
                 med_flat=float(np.median(X["flat"][m26])), composition=comp, cells=a3)
# 2026 の単純 bootstrap（窓ブートストラップ・年ブロック不可のため）
idx26 = np.flatnonzero(m26); bs = []
for _ in range(2000):
    s = rng.choice(idx26, size=len(idx26), replace=True)
    bs.append(X["r"][s].mean() / X["n2"][s].mean())
bs = np.array(bs)
say("")
say(f"2026 の窓 bootstrap 90%CI = [{np.quantile(bs,0.05):.4f}, {np.quantile(bs,0.95):.4f}]"
    f"（年ブロックは n=1 年のため不可＝**この CI は窓間独立を仮定しており過小**）")
OUT["A3"]["ci"] = [float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))]
say("")

# ---------- A4: 指数の逆符号 ----------
say("## A4 — 指数で勾配が逆符号（c118 P5 MISS）の確認と読み")
say("")
say("| 資産 | 時代 | ボラT1 | ボラT3 | 勾配 T1−T3 | flat率 T1 | flat率 T3 |")
say("|---|---|---|---|---|---|---|")
OUT["A4"] = {}
for sym in ["US500", "US100"]:
    Y = build(sym)
    for era, nm in [(~Y["oos"], "IS"), (Y["oos"], "OOS")]:
        vb = terc(Y["v"], era)
        c1 = ratio(Y, era & (vb == 0)); c3 = ratio(Y, era & (vb == 2))
        f1 = float(np.median(Y["flat"][era & (vb == 0)])); f3 = float(np.median(Y["flat"][era & (vb == 2)]))
        say(f"| {sym} | {nm} | {c1:.4f} | {c3:.4f} | **{c1-c3:+.4f}** | {f1:.4f} | {f3:.4f} |")
        OUT["A4"][f"{sym}_{nm}"] = dict(T1=c1, T3=c3, grad=c1-c3, flat_T1=f1, flat_T3=f3)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c118b_gradient_attack_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c118b_gradient_attack.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c118b_gradient_attack_result.md")
