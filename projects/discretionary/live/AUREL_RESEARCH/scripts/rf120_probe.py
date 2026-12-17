# -*- coding: utf-8 -*-
"""[rf120 probe] 攻撃設計のための年別マイクロ構造の採寸。読みのみ・出力は data/rf120_probe.md"""
import os, calendar
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

for sym in ["XAU"]:
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    dp = np.diff(cl); td = ts[1:]
    yr = 2008 + np.searchsorted(YB, td, side="right") - 1
    say(f"## {sym} — bars={len(cl):,}  price {cl.min():.2f}..{cl.max():.2f}")
    say("")
    say("| 年 | bars | P中央 | med|ΔP| | 最頻|ΔP| | 最頻の占率 | 零率 | |ΔP|≤最頻の率 | med|ΔP|/最頻 | 小数桁>2の率 |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for y in sorted(set(yr.tolist())):
        m = yr == y
        if m.sum() < 1000: continue
        a = np.abs(dp[m]); nz = a[a > 0]
        r = np.round(nz, 6)
        vals, cts = np.unique(r, return_counts=True)
        mode = float(vals[np.argmax(cts)]); modef = float(cts.max() / len(r))
        p = cl[1:][m]
        dec3 = float(np.mean(np.abs(p * 100 - np.round(p * 100)) > 1e-6))
        say(f"| {y} | {int(m.sum()):,} | {np.median(p):.1f} | {np.median(nz):.4f} | {mode:.4f} | {modef*100:.1f}% | "
            f"{float(np.mean(a==0))*100:.2f}% | {float(np.mean(r<=mode+1e-9))*100:.1f}% | "
            f"{np.median(nz)/mode:.2f} | {dec3*100:.1f}% |")
    say("")
    # 候補グリッドごとの適合率
    say("| 年 | 0.001 | 0.005 | 0.01 | 0.02 | 0.05 | 0.10 | ← |ΔP| がその倍数である率 |")
    say("|---|---|---|---|---|---|---|---|")
    for y in sorted(set(yr.tolist())):
        m = yr == y
        if m.sum() < 1000: continue
        a = np.abs(dp[m]); nz = a[a > 0]
        row = []
        for g in [0.001, 0.005, 0.01, 0.02, 0.05, 0.10]:
            row.append(float(np.mean(np.abs(nz / g - np.round(nz / g)) < 1e-4)))
        say(f"| {y} | " + " | ".join(f"{v*100:.1f}%" for v in row) + " | |")
    say("")
open(os.path.join(ROOT, "data", "rf120_probe.md"), "w", encoding="utf-8").write("\n".join(L))
print("WROTE data/rf120_probe.md")
