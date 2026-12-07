# -*- coding: utf-8 -*-
"""
[研究 cycle91b] 自分の事前固定の誤りを先に直す ＋ 主セルの脆さを数値化
=====================================================================================
■ c91 の P3 は**事前固定の時点で誤っていた**（走ってから気づいた・正直に記録する）
  P3 は「net の t に巡回シフト帰無を当てて max_w |t| の FW p を取る」と書いた。しかし帰無の下では
  E[net_null] = E[y·sign_shuffled] − 門 ≈ **−門** であって 0 ではない（候補 213 = c83 の再発）。
  その結果 |t_null| は **門/SE に支配される**: w=6 は 門/SE = 0.0334/0.00954 = **3.5**、w=40 は 0.58。
  つまり max_w |t_null| は「情報」ではなく「小 w セルの門の大きさ」を測っており、
  実測 max|t| 3.56（金 w=6・**負**の t）と比べた FW p 0.403 は**何の検定でもない**。
  ⇒ **新しい方法論の教訓（候補 258）**: 族のセルごとに**決定論的なコスト オフセットの大きさが違う**とき、
     max|t| 型の族統計量はオフセットに支配される。族統計量は**中心化した（ピボット的な）量**で取れ。
     本件の正しい中心化は `t_c = (net − E_null[net])/SE = (net + 門)/SE = m1t/SE` ＝ **gross の t**。

■ 本スクリプトの事前固定（走る前・c91 の判定を変えない範囲で「補う」だけ）
  B1 訂正した族多重性: 外 の **max_w |t_m1t|（gross・中心 0）** に巡回シフト帰無（回転率 f 共通・候補 251）
     800 draw。帰無平均が 0 の近傍にあることを**印字して確認**（中心の検算・候補 213）。
     判定: FW p <= 0.05 なら「外 に継続情報が在る（門の前）」／> 0.05 なら「情報の主張は外では立たない」。
  B2 side 中立: net を 賭けロング/賭けショート の**等重み平均**で取り直す（ドリフトの 1 次を機械的に落とす）。
     併せて **長短スプレッド（long net − short net）とその日クラスタ SE** を印字。
     判定: side 中立 net <= 0 なら、c91 §4 の「ドリフト中立 net > 0」は μ̂ 模型の選択に依存する。
  B3 1 エピソード検査（c62 の教訓）: 外 の **暦年別 net**（n つき）。
     判定: 正の寄与の 50% 超が 1 年に乗っていれば「1 エピソード」とラベルする。
  B4 陽性対照（候補 211 を避ける向き）: sign(y₋₁) を真の y_i の符号に置換（完全予知）した net を印字。
     門を払っても大きく正になることを確認＝門の記帳が正しい向きである検算。
  対象セル: 金 w=40（c91 の 1 自由度 w\*）と 金 w=28（外 で t 最大の近傍セル）。3 銘柄は B1 のみ。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・本番/プロップ不触・外部通信なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c91_barrier_gate_zero_oos.py")
with open(_SRC, encoding="utf-8") as _f:
    # 先頭に改行を付けた marker で切る（c91 の prefix は同じ文字列を**リテラルとして**含むので
    # 改行なしで split すると文字列の途中で切れて SyntaxError になる）
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c91_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
cell, agg, load_sym, sigma1, se_day = _NS["cell"], _NS["agg"], _NS["load_sym"], _NS["sigma1"], _NS["se_day"]
WDENSE, T_BEG, T_END, T_OOS = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"]
SPREAD_BP, M_DAY = _NS["SPREAD_BP"], _NS["M_DAY"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "c91b_centered_null_fragility_result.md")
NSH = 800
RNG = np.random.default_rng(91102)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def dayse(v, ts):
    u, inv = np.unique(ts // 86400, return_inverse=True)
    return se_day(v, inv, len(u))


say("# [研究 cycle91b] 事前固定の誤りの訂正（中心化した族帰無）＋ 主セルの脆さ")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D, SP = {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    px = float(np.median(CL))
    SP[nm] = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * px

C = {nm: {w: cell(D[nm], w, False, SP[nm]) for w in WDENSE} for nm in ("XAU", "US500", "US100")}

# ------------------------------------------------------------------ B0 中心の検算
say("## 0. B0 — c91 P3 が測っていたもの（中心の検算・候補 213）")
say("")
say("| 銘柄 | w | 門/SE（＝帰無 t の中心の絶対値） | 実測 t_net | 実測 t_m1t |")
say("|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    for w in (6.0, 40.0):
        c = C[nm][w]; a = agg(c, c["ts"] >= T_OOS)
        say("| %s | %.1f | **%.2f** | %+.2f | %+.2f |" % (nm, w, a["gate"] / a["se"], a["t"], a["t_m1"]))
say("")
say("- 小 w セルの 門/SE は 3 を超える。**max_w |t_net| 型の族統計量はこのオフセットに支配される**")
say("  ので、c91 §3 の FW p（金 0.403・US500 0.978・US100 1.000）は**情報の検定ではない**。以下が訂正版。")
say("")

# ------------------------------------------------------------------ B1
say("## 1. B1 — 訂正した族多重性: 外 の max_w |t_m1t|（gross・中心 0）に巡回シフト帰無 %d draw" % NSH)
say("")
say("| 銘柄 | 外 max_w\\|t_m1t\\| | その w | **帰無平均（0 の検算）** | 帰無 95 分位（床） | **FW p** | MC sd | 判定 |")
say("|---|---|---|---|---|---|---|---|")
B1 = {}
for nm in ("XAU", "US500", "US100"):
    pre = {}
    for w in WDENSE:
        c = C[nm][w]; m = c["ts"] >= T_OOS
        if m.sum() < 40:
            continue
        ts = c["ts"][m]
        u, inv = np.unique(ts // 86400, return_inverse=True)
        pre[w] = (c["xt"][m] * c["sgn"][m], c["sgn"][m], inv, len(u))
    ws = sorted(pre.keys())
    MAXT = np.empty(NSH); MEAN = np.empty(NSH)
    for q in range(NSH):
        f = RNG.uniform(0.02, 0.98)
        best = 0.0; acc = []
        for w in ws:
            cos, sgn, inv, nu = pre[w]
            off = max(3, int(f * len(sgn)))
            xn = cos * np.roll(sgn, off)
            se = se_day(xn, inv, nu)
            tv = xn.mean() / se if se > 0 else 0.0
            acc.append(tv)
            if abs(tv) > best:
                best = abs(tv)
        MAXT[q] = best; MEAN[q] = float(np.mean(acc))
    obs = {w: agg(C[nm][w], C[nm][w]["ts"] >= T_OOS)["t_m1"] for w in ws}
    wmx = max(ws, key=lambda w: abs(obs[w]))
    fwp = float((MAXT >= abs(obs[wmx])).mean())
    mcsd = float(np.sqrt(max(fwp * (1 - fwp), 1e-9) / NSH))
    B1[nm] = dict(fwp=fwp, wmx=wmx, maxt=abs(obs[wmx]))
    say("| %s | **%.2f** | %.1f | %+.3f | %.2f | **%.3f** | %.3f | %s |"
        % (nm, abs(obs[wmx]), wmx, float(MEAN.mean()), float(np.percentile(MAXT, 95)), fwp, mcsd,
           "**外に継続情報あり（門の前）**" if fwp <= 0.05 else "情報の主張は外では立たない"))
say("")

# ------------------------------------------------------------------ B2 / B3 / B4
say("## 2. B2 — side 中立 net（ドリフトの 1 次を機械的に落とす）と長短スプレッド")
say("")
say("| 銘柄 | w | 外 net | long net (n) | short net (n) | **side 中立 net = 平均** | 長短スプレッド | そのSE | その t | 判定 |")
say("|---|---|---|---|---|---|---|---|---|---|")
TARG = [("XAU", 40.0), ("XAU", 28.0), ("US100", 20.0), ("US500", 32.0)]
B2 = {}
for nm, w in TARG:
    c = C[nm][w]; m = c["ts"] >= T_OOS
    net, sgn, ts = c["net"][m], c["sgn"][m], c["ts"][m]
    lo_ = sgn > 0; sh_ = ~lo_
    nl, ns = float(net[lo_].mean()), float(net[sh_].mean())
    sn = 0.5 * (nl + ns)
    # 長短スプレッドの SE: 符号で重み付けした対比 2*(sgn - mean(sgn)) 版の平均に日クラスタ SE
    wgt = np.where(lo_, 1.0 / lo_.mean(), -1.0 / sh_.mean()) * 0.5
    contr = net * wgt * 2.0
    se = dayse(contr, ts)
    B2[(nm, w)] = dict(sn=sn, spread=nl - ns, se=se)
    say("| %s | %.1f | %+.5f | %+.5f (%d) | %+.5f (%d) | **%+.5f** | %+.5f | %.5f | %+.2f | %s |"
        % (nm, w, float(net.mean()), nl, int(lo_.sum()), ns, int(sh_.sum()), sn, nl - ns, se,
           (nl - ns) / se if se > 0 else 0.0, "side 中立でも正" if sn > 0 else "**side 中立で消える**"))
say("")
say("- 長短スプレッドが大きく有意なら、**その正は「継続」ではなく「その窓でロングだったこと」**に乗っている。")
say("")

say("## 3. B3 — 1 エピソード検査（外 の暦年別 net・c62 の教訓）")
say("")
for nm, w in (("XAU", 40.0), ("XAU", 28.0)):
    c = C[nm][w]; m = c["ts"] >= T_OOS
    net, ts = c["net"][m], c["ts"][m]
    yr = np.array([datetime.fromtimestamp(int(t), tz=timezone.utc).year for t in ts])
    say("**%s w=%.1f**（外 全体 net %+.5f・n %d）" % (nm, w, float(net.mean()), len(net)))
    say("")
    say("| 暦年 | n | net | Σnet（寄与） | 寄与シェア |")
    say("|---|---|---|---|---|")
    tot = float(net.sum())
    sh = {}
    for y in sorted(set(yr.tolist())):
        k = yr == y
        s = float(net[k].sum())
        sh[y] = s / tot if tot != 0 else float("nan")
        say("| %d | %d | %+.5f | %+.3f | %+.1f%% |" % (y, int(k.sum()), float(net[k].mean()), s, 100 * sh[y]))
    mx = max(sh, key=lambda y: sh[y])
    say("")
    say("- 最大寄与年 = **%d（%.1f%%）** → %s" % (mx, 100 * sh[mx],
        "**1 エピソード（50% 超が 1 年）**" if sh[mx] > 0.5 else "単年集中ではない"))
    say("")

say("## 4. B4 — 陽性対照（門の記帳の向きの検算）: sign(y₋₁) を完全予知 sign(y_i) に置換")
say("")
say("| 銘柄 | w | 外 net（実測） | 外 net（完全予知） | 平均門 | 予知 net ≈ E\\|y\\| − 門 か |")
say("|---|---|---|---|---|---|")
for nm, w in (("XAU", 40.0), ("US500", 32.0), ("US100", 20.0)):
    c = C[nm][w]; m = c["ts"] >= T_OOS
    cur = c["xt"][m] * c["sgn"][m]
    g = c["g"][m]
    perf = np.abs(cur) - g
    say("| %s | %.1f | %+.5f | **%+.5f** | %.5f | %.5f vs %.5f |"
        % (nm, w, float(c["net"][m].mean()), float(perf.mean()), float(g.mean()),
           float(np.abs(cur).mean()) - float(g.mean()), float(perf.mean())))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
