# -*- coding: utf-8 -*-
"""
[cycle123 補遺 c123c] 2026-12-18 — なぜ検出力が 0 なのか: 「雑音が多い」のか「2 モデルがそもそも離れない」のか。

雑音ゼロの決定論的計算: 真の DGP が「2020 に段差 δ」のとき、
在(2010-2022Q4)で当てはめた線形トレンド A は、外(2023Q1-2026Q2)で段差モデル B の予測と**どれだけ離れるか**。
離れないなら、これは検出力の問題ではなく**観測的同値（識別不能）**であり、データを増やしても期間を伸ばさない限り解けない。

T1 雑音ゼロの分離量 |pred_A − pred_B|（δ の関数）
T2 必要な追加年数: 分離量が較正閾値(≈0.05)を超えるのは外の帯が何年先か
T3 逆向き（真が純トレンドのとき、段差モデル B がどれだけ外すか）

読取りと分析のみ。既存 npz の時刻軸のみ使用。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/c123c_separation_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
IS_END = 2023.0; STEP_AT = 2020.0
THR = {"XAU": 0.0560, "US500": 0.0476, "US100": 0.0513}   # c123b S1 の較正閾値

say(f"# [c123c 補遺] 検出力ゼロの正体: 雑音か、観測的同値か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("**事後探索（憲章5条）**。c123 の判定語は変えない。")
say("")

# 実データの四半期グリッド（時刻軸だけ使う・κ は使わない）
GRIDS = {"XAU": np.arange(2010.125, 2026.5, 0.25),
         "US500": np.arange(2013.125, 2026.5, 0.25),
         "US100": np.arange(2013.125, 2026.5, 0.25)}


def fitA_predict(t_is, y_is, t_pred):
    tb = t_is.mean()
    X = np.column_stack([np.ones(len(t_is)), t_is - tb])
    b, *_ = np.linalg.lstsq(X, y_is, rcond=None)
    return b[0] + b[1] * (t_pred - tb), float(b[1])


say("## T1. 雑音ゼロの分離量（真 = 2020 に段差 δ・在で A を当てはめ、外 2023Q1-2026Q2 で比べる）")
say("")
say("| 資産 | δ=0.05 | δ=0.10 | δ=0.20 | δ=0.30 | **δ=0.30 の分離 / 較正閾値** |")
say("|---|---|---|---|---|---|")
T1 = {}
for s, g in GRIDS.items():
    t_is = g[g < IS_END]; t_oos = g[(g >= IS_END)]
    row = []
    for d in (0.05, 0.10, 0.20, 0.30):
        y_is = d * (t_is >= STEP_AT).astype(float)
        pa, slope = fitA_predict(t_is, y_is, t_oos)
        pb = d * np.ones(len(t_oos))
        row.append(float(np.sqrt(np.mean((pa - pb) ** 2))))
    T1[s] = dict(sep=row, ratio_at_030=row[3] / THR[s], n_is=len(t_is), n_oos=len(t_oos))
    say(f"| {s} | {row[0]:.4f} | {row[1]:.4f} | {row[2]:.4f} | {row[3]:.4f} | **{row[3]/THR[s]:.2f}x** |")
OUT["T1"] = T1
say("")
say("**読み方**: 分離量が較正閾値（XAU 0.0560 等）より小さいなら、**雑音がゼロでも 2 モデルは判別できない**")
say("＝ 検出力の問題ではなく **観測的同値**。データ点を増やしても（＝ W を増やしても）解けない。")
say("")

say("## T2. 何年先まで外を伸ばせば分離するか（真 = 2020 の段差 δ=0.20・在は 2010-2022Q4 で固定）")
say("")
say("| 資産 | 外の帯 | 分離量 | 較正閾値 | 超えたか |")
say("|---|---|---|---|---|")
T2 = {}
for s, g in GRIDS.items():
    t_is = g[g < IS_END]
    y_is = 0.20 * (t_is >= STEP_AT).astype(float)
    rec = []
    for y0 in range(2023, 2041, 2):
        t_o = np.arange(y0 + 0.125, y0 + 3.5, 0.25)
        pa, _ = fitA_predict(t_is, y_is, t_o)
        sep = float(np.sqrt(np.mean((pa - 0.20) ** 2)))
        rec.append((y0, sep, sep > THR[s]))
    T2[s] = rec
    first = next((r[0] for r in rec if r[2]), None)
    for y0, sep, ok in rec[:5]:
        say(f"| {s} | {y0}Q1-{y0+3}Q1 | {sep:.4f} | {THR[s]:.4f} | {'**はい**' if ok else 'いいえ'} |")
    say(f"| {s} | **分離が成立する最初の帯** | | | **{str(first)+'Q1〜' if first else '2040 までに成立せず'}** |")
OUT["T2"] = {s: [[int(a), float(b), bool(c)] for a, b, c in v] for s, v in T2.items()}
say("")

say("## T3. 逆向き（真 = 2010-2026 の純トレンド・総上昇 0.20）— 段差モデル B はどれだけ外すか")
say("")
say("| 資産 | B の外予測の誤差(RMSE) | 較正閾値 | 判別可能か |")
say("|---|---|---|---|")
T3 = {}
for s, g in GRIDS.items():
    t_is = g[g < IS_END]; t_oos = g[g >= IS_END]
    span = g.max() - g.min()
    f = lambda t: 0.20 * (t - g.min()) / span
    y_is = f(t_is)
    st_is = (t_is >= STEP_AT).astype(float)
    X = np.column_stack([np.ones(len(t_is)), st_is])
    b, *_ = np.linalg.lstsq(X, y_is, rcond=None)
    pb = b[0] + b[1] * (t_oos >= STEP_AT).astype(float)
    err = float(np.sqrt(np.mean((pb - f(t_oos)) ** 2)))
    T3[s] = dict(err=err, ok=bool(err > THR[s]))
    say(f"| {s} | {err:.4f} | {THR[s]:.4f} | {'**はい**' if err > THR[s] else 'いいえ'} |")
OUT["T3"] = T3
say("")
say(f"（所要 {time.time()-t0:.1f}s）")

with open(os.path.join(DATA, "c123c_separation_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c123c_separation.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c123c_separation_result.md")
