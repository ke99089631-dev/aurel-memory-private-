# -*- coding: utf-8 -*-
"""
[cycle124] 2026-12-18 — 事前固定の前の衛生プローブ（結果量 kappa は一切見ない）

目的: H124-D（機構）の設計を組むために必要な「格子（tick）の実在と不変性」と
      「設計の識別力があるか（log rv と log P の独立変動）」だけを測る。
      kappa / 時代勾配 は本スクリプトでは計算しない（事前固定前に結果を見ないため）。

読取りと分析のみ。既存 npz のみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c124_probe.md
"""
import os, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

ASSETS = ["XAU", "US500", "US100"]

say(f"# [c124] 衛生プローブ（事前固定前・kappa 非計算） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

for s in ASSETS:
    z = np.load(os.path.join(MAC, f"{s}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    dp = np.diff(cl)
    nz = dp[dp != 0.0]
    yr = ts[1:].astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    say(f"## {s}  bars={len(cl)}  期間 {str(ts[0].astype('datetime64[s]'))[:10]} 〜 {str(ts[-1].astype('datetime64[s]'))[:10]}")
    say("")
    say("| 年 | bars | 零足率 | min|dP| | 2nd min|dP| | 中央|dP| | 中央 P | 中央|dP|/min|dP| |")
    say("|---|---|---|---|---|---|---|---|")
    for y in np.unique(yr):
        m = yr == y
        d = dp[m]; p = cl[1:][m]
        nzd = np.abs(d[d != 0.0])
        if len(nzd) < 50:
            continue
        u = np.unique(np.round(nzd, 8))
        mn = u[0]; mn2 = u[1] if len(u) > 1 else np.nan
        say(f"| {y} | {int(m.sum())} | {float((d==0).mean()):.3f} | {mn:.5f} | {mn2:.5f} | "
            f"{np.median(nzd):.4f} | {np.median(p):.1f} | {np.median(nzd)/mn:.1f} |")
    say("")

# 識別力: 窓単位で log(rv) と log(P) がどれだけ独立に動くか
say("## 設計の識別力（窓 N=128・非零足・GAP12 / c119-c123 と同一構築）")
say("")


def build(sym, n=128, gap=12):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); dp = np.diff(cl); px = cl[1:]
    td = ts[1:]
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
    return (td[sel].reshape(W, n)[:, 0], d[sel].reshape(W, n),
            np.abs(dp[sel]).reshape(W, n), px[sel].reshape(W, n))


say("| 資産 | 窓数 W | sd(log rv) | sd(log P) | corr(log rv, log P) | P 最小/最大(中央) | VIF |")
say("|---|---|---|---|---|---|---|")
for s in ASSETS:
    t, d, adp, px = build(s)
    rv = np.median(np.abs(d), axis=1)
    pm = np.median(px, axis=1)
    lrv = np.log(rv); lp = np.log(pm)
    c = float(np.corrcoef(lrv, lp)[0, 1])
    say(f"| {s} | {len(t)} | {lrv.std():.3f} | {lp.std():.3f} | {c:+.3f} | "
        f"{pm.min():.0f} / {pm.max():.0f} | {1/(1-c**2):.2f} |")
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "c124_probe.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE data/c124_probe.md")
