# -*- coding: utf-8 -*-
"""
[c117c 研究レーン] 2026-12-17 — c117/c117b の IS→OOS 断層の最大の対立仮説を測る
対立仮説: 「2010-19 は記録が少なく 2020-26 は多い」は市場でなく **配信の刻み（気配の最小単位）の変更**。
刻みが粗いと小さい動きが同点に落ちて圧縮系列から消え、記録の数え方が時代で変わる。
測るのは「価格」そのもの（log ではなく生値）の刻み。既存キャッシュの読みのみ。R 不使用。
出力: data/c117c_tick_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
T_SPLIT = 1577836800

say(f"# [c117c] 配信の刻み（最小気配単位）は時代で変わったか — {time.strftime('%Y-%m-%d %H:%M')}")
say("c117b §3 の断層（obs/N1 が IS<1 → OOS>1）に対する最大の対立仮説を、価格の刻みで直接測る。")
say("")
say("| 資産 | 時代 | bar | `Δ==0` 率 | 最小 非ゼロ |Δ価格| | 中央 |Δ| | |Δ|/刻み = 1 の割合 | 刻みの相異値数(上位) | 平均価格 |")
say("|---|---|---|---|---|---|---|---|---|")
for a, f in ASSETS.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    dp = np.diff(cl); td = ts[1:]
    for era, mk in [("IS", (td >= 1262304000) & (td < T_SPLIT)), ("OOS", td >= T_SPLIT)]:
        d = dp[mk]
        if len(d) < 1000: continue
        nz = np.abs(d[d != 0.0])
        nz = np.round(nz, 10)
        tick = float(nz.min())
        ratio = np.round(nz / tick, 6)
        n_uni = int(len(np.unique(np.round(nz, 6))))
        say(f"| {a} | {era} | {int(mk.sum()):,} | {(d == 0.0).mean():.4f} | {tick:.6g} | "
            f"{float(np.median(nz)):.6g} | {float((ratio == 1.0).mean()):.4f} | {n_uni:,} | "
            f"{float(np.mean(cl[1:][mk])):.1f} |")
        R[f"{a}|{era}"] = dict(bars=int(mk.sum()), zero=float((d == 0.0).mean()), tick=tick,
                               med_abs=float(np.median(nz)), share_1tick=float((ratio == 1.0).mean()),
                               n_unique=n_uni, px=float(np.mean(cl[1:][mk])))
say("")
say("## 読み方")
say("- **刻み（最小 非ゼロ |Δ価格|）が時代で同じ**なら、断層を「刻みの変更」では説明できない。")
say("- ただし価格水準が上がれば**無次元の刻み（tick/価格）は細かくなる**ので、その比も見る。")
say("")
say("| 資産 | tick/価格 (IS) | tick/価格 (OOS) | 比 | 中央|Δ|/tick (IS) | (OOS) |")
say("|---|---|---|---|---|---|")
for a in ASSETS:
    i, o = R.get(f"{a}|IS"), R.get(f"{a}|OOS")
    if not (i and o): continue
    ri, ro = i["tick"]/i["px"], o["tick"]/o["px"]
    say(f"| {a} | {ri:.3e} | {ro:.3e} | {ro/ri:.3f}× | {i['med_abs']/i['tick']:.2f} | {o['med_abs']/o['tick']:.2f} |")
    R[f"{a}|rel"] = dict(is_rel=ri, oos_rel=ro, ratio=ro/ri)
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 既存キャッシュの読みのみ・発注なし・R 不使用。")
open(os.path.join(DATA, "c117c_tick_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c117c_tick_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
