# -*- coding: utf-8 -*-
"""
[rf118 反証レーン] 2026-12-17 — A11【追加】推定量の選択と外れ窓の影響
rf116 が c116 を壊した手口（SE/推定量の分解）を自分の標的にも当てる。
c118 の `ratio = mean(r)/mean(n2)` は**平均の比**。窓ごとの比の平均・中央値・winsor 版でも勾配は残るか。
さらに A1（時刻統制後）の勾配に年ブロック bootstrap CI を付け、OOS が薄い 2 セルに依存していないかを点検。
読みのみ / 新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/rf118d_result.md / .json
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

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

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
    return d[sel].reshape(W, N), td[sel].reshape(W, N)

def n2_mean(X, b=B):
    acc = np.zeros(X.shape[0])
    for _ in range(b):
        P = rng.random(X.shape).argsort(axis=1)
        acc += rec_count(np.take_along_axis(X, P, axis=1))
    return acc / b

YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])

X, T = build("XAU", 128)
r = rec_count(X).astype(float); n2 = n2_mean(X)
v = np.median(np.abs(X), axis=1)
t0w = T[:, 0]; yr = 2008 + np.searchsorted(YB, t0w, side="right") - 1
oos = t0w >= T_SPLIT; uh = ((t0w // 3600) % 24).astype(int)
b = np.searchsorted(np.quantile(v, [1/3, 2/3]), v, side="right")
Wn = len(r)
pw = r / n2                                   # 窓ごとの比

say(f"# [rf118d] 推定量の選択と外れ窓の影響 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("rf116 が c116 を壊した手口（推定量と SE の分解）を自分の標的に当てる。")
say(f"ゲート: W = {Wn:,} / 窓ごとの比 `r/n2` の分布: 中央 {np.median(pw):.4f} / "
    f"最小 {pw.min():.4f} / 最大 {pw.max():.4f} / n2 最小 {n2.min():.3f}")
say("")

# ---------- A11-a: 推定量の選択 ----------
say("## 1. A11-a — 推定量を 4 通りに変えて勾配を測り直す")
say("")
def est(m, kind):
    x = pw[m]
    if kind == "ratio_of_means": return float(r[m].mean()/n2[m].mean())
    if kind == "mean_of_ratios": return float(x.mean())
    if kind == "median_of_ratios": return float(np.median(x))
    if kind == "winsor5":
        lo, hi = np.quantile(x, [0.05, 0.95])
        return float(np.clip(x, lo, hi).mean())
say("| 推定量 | 勾配(IS) | 勾配(OOS) | 残存(IS) | 残存(OOS) |")
say("|---|---|---|---|---|")
base_I = est((~oos) & (b == 0), "ratio_of_means") - est((~oos) & (b == 2), "ratio_of_means")
base_O = est(oos & (b == 0), "ratio_of_means") - est(oos & (b == 2), "ratio_of_means")
OUT["A11a"] = {}
for kind, nm in [("ratio_of_means", "平均の比（c118 の採用）"), ("mean_of_ratios", "比の平均"),
                 ("median_of_ratios", "比の中央値"), ("winsor5", "比の 5% winsor 平均")]:
    gI = est((~oos) & (b == 0), kind) - est((~oos) & (b == 2), kind)
    gO = est(oos & (b == 0), kind) - est(oos & (b == 2), kind)
    OUT["A11a"][kind] = dict(grad_IS=gI, grad_OOS=gO,
                             retained_IS=gI/base_I, retained_OOS=gO/base_O)
    say(f"| {nm} | {gI:+.4f} | {gO:+.4f} | {gI/base_I*100:.1f}% | {gO/base_O*100:.1f}% |")
say("")

# ---------- A11-b: 外れ窓の影響（jackknife） ----------
say("## 2. A11-b — 少数の外れ窓が作っているか（最も効いている窓を落として再測）")
say("")
OUT["A11b"] = {}
for era, em in [("IS", ~oos), ("OOS", oos)]:
    m1 = em & (b == 0); m3 = em & (b == 2)
    g0 = r[m1].mean()/n2[m1].mean() - r[m3].mean()/n2[m3].mean()
    # 勾配への各窓の影響（T1 は上に押す窓、T3 は下に押す窓）を近似
    infl = np.zeros(Wn)
    infl[m1] = (pw[m1] - pw[m1].mean()) / m1.sum()
    infl[m3] = -(pw[m3] - pw[m3].mean()) / m3.sum()
    row = [g0]
    for k in [10, 50, 100]:
        drop = np.argsort(-infl)[:k]
        keep = np.ones(Wn, bool); keep[drop] = False
        a1 = m1 & keep; a3 = m3 & keep
        row.append(r[a1].mean()/n2[a1].mean() - r[a3].mean()/n2[a3].mean())
    OUT["A11b"][era] = dict(base=row[0], drop10=row[1], drop50=row[2], drop100=row[3])
    say(f"- **{era}**: 元 {row[0]:+.4f} → 影響上位 10 窓を除外 {row[1]:+.4f}"
        f"（{row[1]/row[0]*100:.0f}%）→ 50 窓 {row[2]:+.4f}（{row[2]/row[0]*100:.0f}%）"
        f"→ 100 窓 {row[3]:+.4f}（{row[3]/row[0]*100:.0f}%）")
say("")

# ---------- A11-c: 時刻統制後の勾配に年ブロック CI（A1 の OOS が薄い点検） ----------
say("## 3. A11-c — A1（時刻統制後）の勾配に年ブロック bootstrap CI")
say("")
say("A1 の OOS 残存 161.2% は**支持セルが 2 本（22 時・23 時）だけ**に乗っている。"
    "半分の OOS 窓（8・9 時台 = 1,607 窓）は T1 が 42/29 本しかなく寄与していない。自分の看板を点検する。")
say("")
def hour_ctrl_grad(mask, idxsel=None):
    gs = []; ws = []
    for h in range(24):
        cell = (uh == h) & mask
        if idxsel is not None:
            cell = cell & idxsel
        m1 = cell & (b == 0); m3 = cell & (b == 2)
        if m1.sum() < 50 or m3.sum() < 50: continue
        gs.append(r[m1].mean()/n2[m1].mean() - r[m3].mean()/n2[m3].mean())
        ws.append(m1.sum() + m3.sum())
    if not gs: return float("nan"), 0
    return float(np.average(gs, weights=ws)), len(gs)
NB = 2000
OUT["A11c"] = {}
for era, em in [("IS", ~oos), ("OOS", oos)]:
    ys = [y for y in sorted(set(yr[em].tolist())) if (em & (yr == y)).sum() >= 20]
    pts = []
    for _ in range(NB):
        pick = rng.choice(ys, size=len(ys), replace=True)
        sel = np.zeros(Wn, bool)
        for y in pick: sel |= (yr == y)
        g_, _n = hour_ctrl_grad(em, sel)
        if np.isfinite(g_): pts.append(g_)
    pts = np.array(pts)
    g_pt, ncell = hour_ctrl_grad(em)
    lo, hi = float(np.quantile(pts, 0.05)), float(np.quantile(pts, 0.95))
    OUT["A11c"][era] = dict(point=g_pt, lo=lo, hi=hi, n_cells=ncell, n_years=len(ys))
    say(f"- **{era}**: 時刻統制後の勾配 **{g_pt:+.4f}** / 年ブロック 90%CI **[{lo:+.4f}, {hi:+.4f}]** "
        f"/ 支持セル {ncell} / 年 {len(ys)} ⇒ {'0 を除外' if lo > 0 else '**0 を含む**'}")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・書込は AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "rf118d_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf118d_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf118d_result.md")
