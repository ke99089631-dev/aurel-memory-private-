# -*- coding: utf-8 -*-
"""
[rf118 反証レーン] 2026-12-17 — A3/A4/A5/A7/A9
A3 = 帰無の作り直し（巡回シフト / 日ブロック置換 / (時代×時刻)層化置換）
A4 = タイ・量子化（厳密 > と弱 >= の差 ＋ ディザ）
A5 = 三分位カットの先読み（拡大窓分位）
A7 = 分割半・B=480
A9 = 【A1 の副産物から追加】「不足」と呼べるのか — 水準の年ブロック CI（T1(OOS) は 1 を超える疑い）
事前固定 = data/rf118_prereg.md（A9 のみ A1 の結果を見た後の追加・本文で明示）
読みのみ / 新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf118b_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(11180217)
GAP = 12; T_SPLIT = 1577836800; B = 120

def rec_count(X, weak=False):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S >= prev).sum(axis=1) if weak else (S > prev).sum(axis=1)

def build(sym, N):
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
    sess = g[keep].reshape(W, N)[:, 0]
    return X, T, sess, cl[1:][sel].reshape(W, N)

def n2_mean(X, b=B):
    acc = np.zeros(X.shape[0])
    for _ in range(b):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / b

def ratio(r, n2, m):
    if m.sum() == 0: return float("nan")
    return float(r[m].mean() / n2[m].mean())

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

say(f"# [rf118b] 帰無の作り直し・タイ・先読み・分割半 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("標的 = c118 §9「金の記録不足は窓ボラとともに深まる」。A1（時刻統制）は**標的を壊せなかった**"
    "（残存 106.5%/161.2%）。本スクリプトは残りの攻撃。")
say("")

X, T, sess, PX = build("XAU", 128)
r = rec_count(X).astype(float); rw = rec_count(X, weak=True).astype(float)
n2 = n2_mean(X)
v = np.median(np.abs(X), axis=1)
t0w = T[:, 0]
yr = 2008 + np.searchsorted(YB, t0w, side="right") - 1
oos = t0w >= T_SPLIT
uh = ((t0w // 3600) % 24).astype(int)
Wn = len(r)
q = np.quantile(v, np.linspace(0, 1, 4)[1:-1])
b = np.searchsorted(q, v, side="right")
gi = ratio(r, n2, (~oos) & (b == 0)) - ratio(r, n2, (~oos) & (b == 2))
go = ratio(r, n2, oos & (b == 0)) - ratio(r, n2, oos & (b == 2))
g_all = ratio(r, n2, b == 0) - ratio(r, n2, b == 2)
say(f"ゲート再確認: W = {Wn:,} / 勾配 IS {gi:+.4f} / OOS {go:+.4f} / 全窓 {g_all:+.4f}"
    f"（c118: +0.0516 / +0.1104 / +0.0465）")
say("")
OUT["gate"] = dict(W=int(Wn), grad_IS=gi, grad_OOS=go, grad_all=g_all)

def grad_from_labels(bl):
    m1 = bl == 0; m3 = bl == 2
    if m1.sum() == 0 or m3.sum() == 0: return float("nan")
    return r[m1].mean()/n2[m1].mean() - r[m3].mean()/n2[m3].mean()

# ================================================================= A3: 帰無の作り直し
say("## 1. A3 — プラセボの作り直し（c118 の (F3) は帰無が狭すぎる疑い）")
say("")
say("c118 の (F3) は全期間で無作為置換 ⇒ `sim_sd = 0.0094`。"
    "ボラのクラスタリングと `obs/N2` の時間構造（**A1 で判明: 開始時刻だけで 0.58〜1.03**）を両方壊す。")
say("")
NS = 1000
ordr = np.argsort(t0w, kind="stable")
inv = np.empty(Wn, int); inv[ordr] = np.arange(Wn)
A3 = {}

# (A3-a) 時代内 巡回シフト
sims = np.empty(NS)
era_idx = {e: ordr[oos[ordr] == e] for e in [False, True]}
for it in range(NS):
    bl = b.copy()
    for e in [False, True]:
        ii = era_idx[e]; k = int(rng.integers(1, len(ii)))
        bl[ii] = b[np.roll(ii, k)]
    sims[it] = grad_from_labels(bl)
A3["shift"] = dict(obs=g_all, p=float((sims >= g_all).mean()), sd=float(sims.std()),
                   mean=float(sims.mean()), q90=float(np.quantile(sims, 0.90)))

# (A3-b) 日（セッション）ブロック置換
us, sidx = np.unique(sess, return_inverse=True)
blocks = [np.flatnonzero(sidx == k) for k in range(len(us))]
bl_era = np.array([oos[bk[0]] for bk in blocks])
sims = np.empty(NS)
for it in range(NS):
    bl = np.empty(Wn, int)
    for e in [False, True]:
        kk = np.flatnonzero(bl_era == e); perm = rng.permutation(kk)
        for src, dst in zip(perm, kk):
            tgt = blocks[dst]; srcb = blocks[src]
            lab = b[srcb]
            if len(lab) < len(tgt):
                lab = np.resize(lab, len(tgt))
            bl[tgt] = lab[:len(tgt)]
    sims[it] = grad_from_labels(bl)
A3["block"] = dict(obs=g_all, p=float((sims >= g_all).mean()), sd=float(sims.std()),
                   mean=float(sims.mean()), q90=float(np.quantile(sims, 0.90)))

# (A3-c) (時代 x 開始時刻) 層化置換 ＝ 最も鋭い帰無（A1 の結果を受けた追加・標的に有利な方向）
cells = {}
for e in [False, True]:
    for h in range(24):
        ii = np.flatnonzero((oos == e) & (uh == h))
        if len(ii): cells[(e, h)] = ii
sims = np.empty(NS)
for it in range(NS):
    bl = b.copy()
    for ii in cells.values():
        bl[ii] = b[ii][rng.permutation(len(ii))]
    sims[it] = grad_from_labels(bl)
A3["strat"] = dict(obs=g_all, p=float((sims >= g_all).mean()), sd=float(sims.std()),
                   mean=float(sims.mean()), q90=float(np.quantile(sims, 0.90)))

say("| 帰無 | 保存するもの | sim 平均 | sim SD | 90%ile | 実測 | p(片側) |")
say("|---|---|---|---|---|---|---|")
for k, nm, keep in [("shift", "(A3-a) 時代内 巡回シフト", "ラベル系列の時間構造"),
                    ("block", "(A3-b) 日ブロック置換", "日内のラベル構造"),
                    ("strat", "(A3-c) (時代×時刻) 層化置換", "時代構成 + 時刻構成")]:
    a = A3[k]
    say(f"| {nm} | {keep} | {a['mean']:+.4f} | {a['sd']:.4f} | {a['q90']:+.4f} | "
        f"{a['obs']:+.4f} | **{a['p']:.4f}** |")
say(f"| (参考) c118 (F3) | 時代構成のみ | -0.0245 | 0.0094 | -0.0124 | +0.0465 | 0.0000 |")
say("")
A3_break = any(A3[k]["p"] >= 0.10 for k in ["shift", "block"])
say(f"**(A3-BREAK) = {'FIRED' if A3_break else 'not fired'}**"
    f"（(A3-a)/(A3-b) のどちらかで p >= 0.10 なら BROKEN）")
say("")
OUT["A3"] = A3; OUT["A3_break"] = bool(A3_break)

# ================================================================= A4: タイ・量子化
say("## 2. A4 — タイ／量子化（低ボラ窓ほど厳密タイが多く、勾配を人工的に作りうるか）")
say("")
say("`rec_count` は厳密 `>`。弱 `>=` との差 = 累積和が過去最高値と**厳密に一致**した回数。")
say("")
tie = rw - r
say("| ボラ三分位 | W | 平均 厳密記録 r | 平均 弱記録 | 平均タイ数 | タイ率/窓 | 中央価格 | 1tick(bp) |")
say("|---|---|---|---|---|---|---|---|")
for i in range(3):
    m = b == i
    say(f"| T{i+1} | {int(m.sum()):,} | {r[m].mean():.3f} | {rw[m].mean():.3f} | {tie[m].mean():.3f} | "
        f"{tie[m].mean()/128*100:.2f}% | {np.median(PX[m]):.1f} | "
        f"{0.01/np.median(PX[m])*1e4:.3f} |")
say("")
# ディザ: 1 tick の 3% 相当の一様ノイズでタイを壊す
tick_log = 0.01 / np.median(PX, axis=1)
Xd = X + (rng.random(X.shape) - 0.5) * tick_log[:, None] * 0.03
rd = rec_count(Xd).astype(float); n2d = n2_mean(Xd)
gid = ratio(rd, n2d, (~oos) & (b == 0)) - ratio(rd, n2d, (~oos) & (b == 2))
god = ratio(rd, n2d, oos & (b == 0)) - ratio(rd, n2d, oos & (b == 2))
# 上界: 弱記録（タイを全部記録として数える）で測った勾配
giw = ratio(rw, n2, (~oos) & (b == 0)) - ratio(rw, n2, (~oos) & (b == 2))
gow = ratio(rw, n2, oos & (b == 0)) - ratio(rw, n2, oos & (b == 2))
say(f"- **ディザ後の勾配**: IS **{gid:+.4f}**（元 {gi:+.4f} / 残存 {gid/gi*100:.1f}%）/ "
    f"OOS **{god:+.4f}**（元 {go:+.4f} / 残存 {god/go*100:.1f}%）")
say(f"- **弱記録 `>=` で測った勾配（タイ効果の上界）**: IS {giw:+.4f} / OOS {gow:+.4f}")
A4_break = (gid <= 0.50*gi) and (god <= 0.50*go)
say(f"- **(A4-BREAK) = {'FIRED' if A4_break else 'not fired'}**")
say("")
OUT["A4"] = dict(grad_dither_IS=gid, grad_dither_OOS=god, grad_weak_IS=giw, grad_weak_OOS=gow,
                 tie_per_window={f"T{i+1}": float(tie[b == i].mean()) for i in range(3)},
                 break_=bool(A4_break))

# ================================================================= A5: 先読み
say("## 3. A5 — 三分位カットの先読み（c118 は全 17 年プールの大域分位で 2010 年の窓を分類）")
say("")
MINP = 500
bl = np.full(Wn, -1)
vs = v[ordr]
for j in range(MINP, Wn):
    qq = np.quantile(vs[:j], [1/3, 2/3])
    bl[ordr[j]] = int(np.searchsorted(qq, vs[j], side="right"))
m_ok = bl >= 0
gi5 = (ratio(r, n2, m_ok & (~oos) & (bl == 0)) - ratio(r, n2, m_ok & (~oos) & (bl == 2)))
go5 = (ratio(r, n2, m_ok & oos & (bl == 0)) - ratio(r, n2, m_ok & oos & (bl == 2)))
say(f"拡大窓（過去のみ・最低 {MINP} 窓）分位で割り直し: 使用窓 {int(m_ok.sum()):,} / {Wn:,}")
say(f"- 勾配 IS **{gi5:+.4f}**（元 {gi:+.4f} / 残存 {gi5/gi*100:.1f}%）/ "
    f"OOS **{go5:+.4f}**（元 {go:+.4f} / 残存 {go5/go*100:.1f}%）")
A5_break = (gi5 <= 0.50*gi) and (go5 <= 0.50*go)
say(f"- **(A5-BREAK) = {'FIRED' if A5_break else 'not fired'}**")
say("")
OUT["A5"] = dict(grad_IS=gi5, grad_OOS=go5, W_used=int(m_ok.sum()), break_=bool(A5_break))

# ================================================================= A7: 分割半・B=480
say("## 4. A7 — 分割半（奇数/偶数セッション）と N2 精度 4 倍（B=480）")
say("")
half = (sidx % 2) == 0
say("| 分割 | W | 勾配(IS) | 勾配(OOS) |")
say("|---|---|---|---|")
hres = {}
for nm, hm in [("偶数セッション", half), ("奇数セッション", ~half)]:
    a = ratio(r, n2, hm & (~oos) & (b == 0)) - ratio(r, n2, hm & (~oos) & (b == 2))
    c_ = ratio(r, n2, hm & oos & (b == 0)) - ratio(r, n2, hm & oos & (b == 2))
    hres[nm] = dict(grad_IS=a, grad_OOS=c_, W=int(hm.sum()))
    say(f"| {nm} | {int(hm.sum()):,} | {a:+.4f} | {c_:+.4f} |")
n2b = n2_mean(X, 480)
gi48 = ratio(r, n2b, (~oos) & (b == 0)) - ratio(r, n2b, (~oos) & (b == 2))
go48 = ratio(r, n2b, oos & (b == 0)) - ratio(r, n2b, oos & (b == 2))
say("")
say(f"- **B = 480**: 勾配 IS **{gi48:+.4f}** / OOS **{go48:+.4f}**（B=120 では {gi:+.4f} / {go:+.4f}）")
sign_ok = all(x["grad_IS"] > 0 and x["grad_OOS"] > 0 for x in hres.values())
A7_break = (not sign_ok) or ((gi48 <= 0.50*gi) and (go48 <= 0.50*go))
say(f"- **(A7-BREAK) = {'FIRED' if A7_break else 'not fired'}**")
say("")
OUT["A7"] = dict(halves=hres, grad_B480_IS=gi48, grad_B480_OOS=go48, break_=bool(A7_break))

# ================================================================= A9: 「不足」と呼べるのか
say("## 5. A9【追加・A1 の副産物】— そもそも T1 は「不足」しているのか（水準の年ブロック CI）")
say("")
say("A1 で OOS の T1 が **1.03** と判明。c118 の表でも OOS T1 = **1.0190**。"
    "`obs/N2 > 1` は**記録の過剰**であって不足ではない。「不足が深まる」という看板が成り立つか。")
say("")
years = sorted(set(yr.tolist()))
NB = 2000
def yblock_ci(mask):
    """年ブロック bootstrap（c118 と同じ流儀）で水準の 90%CI"""
    ys = [y for y in years if (mask & (yr == y)).sum() >= 20]
    if not ys: return float("nan"), float("nan"), float("nan")
    pts = []
    for _ in range(NB):
        pick = rng.choice(ys, size=len(ys), replace=True)
        num = 0.0; den = 0.0
        for y in pick:
            mm = mask & (yr == y)
            num += r[mm].sum(); den += n2[mm].sum()
        pts.append(num/den)
    pts = np.array(pts)
    return float(np.quantile(pts, 0.05)), float(np.quantile(pts, 0.95)), float(np.mean(pts))
say("| セル | W | obs/N2 | 年ブロック 90%CI | 1 を含むか |")
say("|---|---|---|---|---|")
OUT["A9"] = {}
for nm, mask in [("IS T1", (~oos) & (b == 0)), ("IS T2", (~oos) & (b == 1)), ("IS T3", (~oos) & (b == 2)),
                 ("OOS T1", oos & (b == 0)), ("OOS T2", oos & (b == 1)), ("OOS T3", oos & (b == 2))]:
    lo, hi, mn = yblock_ci(mask)
    inc = bool(lo <= 1.0 <= hi)
    OUT["A9"][nm] = dict(W=int(mask.sum()), ratio=ratio(r, n2, mask), lo=lo, hi=hi, includes_1=inc)
    say(f"| {nm} | {int(mask.sum()):,} | {ratio(r, n2, mask):.4f} | [{lo:.4f}, {hi:.4f}] | "
        f"{'YES' if inc else 'NO'} |")
say("")
o1 = OUT["A9"]["OOS T1"]
say(f"⇒ OOS T1 = {o1['ratio']:.4f}, 90%CI [{o1['lo']:.4f}, {o1['hi']:.4f}] ⇒ "
    f"{'1 を含む（不足とも過剰とも言えない）' if o1['includes_1'] else ('**1 を上回る＝過剰**' if o1['lo'] > 1 else '**1 を下回る＝不足**')}")
say("")

say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf118b_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf118b_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf118b_result.md")
