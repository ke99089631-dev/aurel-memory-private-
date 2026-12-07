# -*- coding: utf-8 -*-
"""
[REFUTE] cycle88 — 攻撃 A: barrier 族の「門」は保有時間比例コストを 1 行も含んでいない
=====================================================================================
標的 = c88 §7 の経済文
  「門 0.0071R に対し m1 0.045R（6.3 倍）で経済的には魅力的に見える」
および c88 §1⑤ の門の列（w/σ₁ 6→48 で 0.0391→0.0050 ＝「幅を広げると門は安くなる」）。

攻撃の論理（コードで検定する）:
  c88 の門は c78/c80 の **C_FIX = 0.16 USD（= 金 bid/ask スプレッド固定幅）÷ w** だけである。
  DATA_MAP の c78⑤ 逐語: 「コスト門 c = 0.16 USD ÷ 中央値価格」。これは **1 往復の定額**で、
  **保有時間に比例するコスト（CFD の資金調達／スワップ）を構造的に含めない**。
  ところが本族は E[T] = 392 本（≈ 32.7 時間）保有し、w を広げると E[T] ∝ w^1.87 で伸びる。
  → 定額門は 1/w で下がるが、保有比例門は w^0.87 で上がる。**門の w 依存の符号が逆の項が落ちている。**

理論の正直な整理（自分の攻撃を弱める方向も書く）:
  spot 等価 CFD の long は資金調達 r を払い、spot の期待ドリフト（forward−spot ≈ r·T）を受け取る。
  short は逆。**無裁定部分（r_USD − lease）は long/short 50:50 の混合で相殺する。**
  相殺しないのは **ブローカーのマークアップ m（両サイドに課される片道の上乗せ）** のみ。
  よって本攻撃は「r」ではなく **m [%/日/名目]** を 1 パラメータとして走らせる。

------------------------------------------------------------------------------------
事前固定（走る前に確定・以後変更しない）
------------------------------------------------------------------------------------
[母数・幾何] c88 と逐語同一: XAU_m5_ohlc.npz 有効足 1165690、ローリング σ₁（1.2533×mean|Δclose|・
  直前 N=2000 有効足・厳密に過去）、w_i = (w/σ₁)·σ₁(i)、hmax=1440、tie→y=−1、TIME→y=(close−P)/w、
  次建玉 = 直前決着足。賭け ts < 2026-07-01。在 < 2021-01-01 ／ 外 2021-01-01..2026-07-01。
  再現の合格条件: 主幾何 w/σ₁=24.1 で 賭け 2966・在 1966・外 1000・m1(全ペア) +0.04036。

[コスト模型]
  gate_spread(t) = 0.16 / w_t                                     （c88 と同一・1 往復）
  gate_carry(t)  = m_day × P_t × K_t / w_t
      P_t = CL[ENT_t]（建玉時の価格・実データ）
      K_t = 建玉から決着までに跨いだ **ロールオーバー境界の本数**（21:00 UTC = 17:00 NY 基準）
            ＝ 実際に課金される回数。端数日は切り捨て（保守＝攻撃を弱める側）。
      週中 3 倍スワップ慣行は無視（保守）。
  m_day の格子 = {0, 0.0027, 0.0055, 0.0082, 0.0137, 0.0274} %/日
      （= 年率 0 / 1 / 2 / 3 / 5 / 10 % を 365 で割った値。3% = 小売 CFD の典型マークアップ）

[判定規則（走る前に固定）]
  A1 破壊条件: m_day = 0.0082 %/日（年 3%）で **外の m1/総門 が 3.0 倍を下回る**なら、
     c88 §7 の「6.3 倍」は 2 倍以上の過大表示 ⇒ **経済文は破壊**。
  A2 破壊条件: 外の収支分岐マークアップ **m* < 0.0274 %/日（年 10%）** なら、
     定額門だけの c/w は本族には不完全 ⇒ **「門」の定義は破壊**（族の結論ではなく門の定義を壊す）。
  A3 破壊条件: w 格子で **年率 Sharpe（carry 込み・m=0.0082）を最大にする w ≠ t を最大にする w**
     なら、§1⑤ の t フロンティアは経済フロンティアではない ⇒ **「分解能は w で買えない」の経済的読替は破壊**。
  いずれも「c88 の null 判定（UNDECIDED）を覆す」ことは**できない**（検定でなくコストの話）。
     本攻撃が壊せるのは **数字と門の定義**だけであり、それを最初に宣言しておく。

[副検定] コスト倍（補遺 C 逐語「コスト倍」）: 定額門を ×1 / ×2 / ×4 して外の純 m1 の t を印字。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c88a_result.md")

C_FIX = 0.16
HMAX = 1440
NROLL = 2000
ROLL_OFF = 75600          # 21:00 UTC = 17:00 NY（ロールオーバー基準）
WGRID = [6.0, 12.0, 24.1, 48.0]
MGRID = [0.0, 0.0027, 0.0055, 0.0082, 0.0137, 0.0274]   # %/日

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_OOS = epoch(2021, 1, 1)
T_END = epoch(2026, 7, 1)

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

# ---------------------------------------------------------------- 母数（c88 と逐語同一）
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
assert len(idx) == 1165690, len(idx)
n = len(CL)

absd = np.abs(np.diff(CL))
cum = np.concatenate(([0.0], np.cumsum(absd)))
SIG = np.full(n, np.nan)
kk = np.arange(NROLL, n)
SIG[kk] = 1.2533 * (cum[kk] - cum[kk - NROLL]) / NROLL


def chain_rolling(wvec, hmax=HMAX, i0=NROLL):
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kd_ = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kd_ = 2
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; ww[kc] = w; kc += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]


def build(wsig):
    ENT, EXT, Y, KD, WB = chain_rolling(wsig * SIG)
    TSE = TS[ENT]
    s = TSE < T_END
    ENT, EXT, Y, KD, WB, TSE = ENT[s], EXT[s], Y[s], KD[s], WB[s], TSE[s]
    TSX = TS[EXT]
    PENT = CL[ENT]
    # 実際に課金されるロールオーバー回数（21:00 UTC 基準・端数切り捨て）
    K = ((TSX - ROLL_OFF) // 86400) - ((TSE - ROLL_OFF) // 86400)
    return dict(ENT=ENT, EXT=EXT, Y=Y, KD=KD, WB=WB, TSE=TSE, TSX=TSX,
                P=PENT, K=K.astype(float), bars=(EXT - ENT).astype(float),
                DAY=TSE // 86400)


say("# [REFUTE] cycle88 攻撃 A — barrier 族の「門」は保有時間比例コストを含まない")
say("")
say("生成: %s ／ 事前固定は本スクリプト docstring（走る前に確定）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- 0. 再現
B = {}
for wsig in WGRID:
    B[wsig] = build(wsig)
m = B[24.1]
xs24 = m["Y"][1:] * m["Y"][:-1]
say("## 0. 再現（c88 の主幾何・合格条件は docstring に事前印字）")
say("")
IS24 = m["TSE"] < T_OOS
say("- 賭け **%d**（c88: 2966）／在 **%d**（1966）／外 **%d**（1000）"
    % (len(m["Y"]), int(IS24.sum()), int((~IS24).sum())))
say("- 全ペア m1 = **%+.5f**（c88: +0.04036）・se %.5f・t %+.2f"
    % (xs24.mean(), se_day(xs24, m["DAY"][1:]), xs24.mean() / se_day(xs24, m["DAY"][1:])))
say("- TIME 率 %.1f%%（c88: 3.1%%）・tie 率 %.2f%%・平均 hold %.1f 本（c88: 392.3）"
    % (100 * (m["KD"] == 0).mean(), 100 * (m["KD"] == 2).mean(), m["bars"].mean()))
say("")

# ---------------------------------------------------------------- 1. 保有時間の実測
say("## 1. ★落ちている次元: 保有時間（門が 1/w で下がる一方、保有は w^1.87 で伸びる）")
say("")
say("| w/σ₁ | 賭け n | w USD 中位 | hold 本 平均 | 市場時間 日 | **暦日 平均** | **課金ロール回数 平均** | 価格 中位 |")
say("|---|---|---|---|---|---|---|---|")
for wsig in WGRID:
    b = B[wsig]
    say("| %.1f | %d | %.2f | %.1f | %.2f | %.2f | **%.2f** | %.0f |"
        % (wsig, len(b["Y"]), float(np.median(b["WB"])), b["bars"].mean(),
           b["bars"].mean() * 300 / 86400.0,
           float((b["TSX"] - b["TSE"]).mean() / 86400.0), b["K"].mean(),
           float(np.median(b["P"]))))
say("")
e_bars = np.log(B[48.0]["bars"].mean() / B[6.0]["bars"].mean()) / np.log(8.0)
e_k = np.log(B[48.0]["K"].mean() / B[6.0]["K"].mean()) / np.log(8.0)
say("- 弾性（6→48・8 倍）: hold 本 ∝ w^**%.2f**・課金ロール回数 ∝ w^**%.2f**"
    % (e_bars, e_k))
say("- 一方 定額門 ∝ w^**−1.00**（恒等式）。**門の w 依存には符号が逆の 2 項があり、c88 は片方しか印字していない。**")
say("")

# ---------------------------------------------------------------- 2. 主幾何のコスト分解
say("## 2. 主幾何（w/σ₁=24.1）のコスト分解と A1/A2 の判定")
say("")


def net_stats(b, m_day, spread_mult=1.0, mask=None):
    """純 m1 = mean(x_t − 定額門_t − carry_t) と日クラスタ se。"""
    Y = b["Y"]
    x = Y[1:] * Y[:-1]
    gs = spread_mult * C_FIX / b["WB"][1:]
    gc = (m_day / 100.0) * b["P"][1:] * b["K"][1:] / b["WB"][1:]
    d = b["DAY"][1:]
    mk = np.ones(len(x), dtype=bool) if mask is None else mask[1:]
    xx = x[mk] - gs[mk] - gc[mk]
    se = se_day(xx, d[mk])
    return dict(n=int(mk.sum()), gross=float(x[mk].mean()), gs=float(gs[mk].mean()),
                gc=float(gc[mk].mean()), net=float(xx.mean()), se=se,
                t=float(xx.mean() / se) if se > 0 else 0.0)


IS = m["TSE"] < T_OOS
OS = ~IS
say("| 窓 | m_day %%/日 | 年率 | gross m1 [R] | 定額門 [R] | **carry 門 [R]** | 総門 [R] | **m1/総門** | 純 m1 [R] | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
RATIO = {}
for wn, mk in (("在", IS), ("外", OS)):
    for md in MGRID:
        r = net_stats(m, md, mask=mk)
        tot = r["gs"] + r["gc"]
        RATIO[(wn, md)] = r["gross"] / tot
        say("| %s | %.4f | %.0f%% | %+.5f | %.5f | **%.5f** | %.5f | **%.2f×** | %+.5f | %+.2f |"
            % (wn, md, md * 365, r["gross"], r["gs"], r["gc"], tot,
               r["gross"] / tot, r["net"], r["t"]))
say("")
say("- c88 §7 の主張は「外 m1 0.045R / 門 0.0071R = **6.3 倍**」。上表 m_day=0 行で再現（%.2f 倍）。"
    % RATIO[("外", 0.0)])
r3 = RATIO[("外", 0.0082)]
say("- **m_day = 0.0082 %%/日（年 3%% = 小売 CFD の典型マークアップ）で 外の m1/総門 = %.2f 倍**。"
    % r3)
say("- **A1 判定: %s**（事前固定: 3.0 倍を下回れば破壊）" % ("**破壊 BROKEN**" if r3 < 3.0 else "非破壊"))
say("")

# 収支分岐マークアップ m*
say("### 2b. 収支分岐マークアップ m\\*（gross m1 を定額門と carry で丸ごと食い切る率）")
say("")
say("| 窓 | gross m1 | 定額門 | 残り | mean(P·K/w) | **m\\* %%/日** | **m\\* 年率** |")
say("|---|---|---|---|---|---|---|")
MSTAR = {}
for wn, mk in (("在", IS), ("外", OS), ("全体", np.ones(len(m["Y"]), dtype=bool))):
    Y = m["Y"]; x = Y[1:] * Y[:-1]
    gs = C_FIX / m["WB"][1:]
    base = m["P"][1:] * m["K"][1:] / m["WB"][1:]
    sel = mk[1:]
    g = float(x[sel].mean()); s_ = float(gs[sel].mean()); bb = float(base[sel].mean())
    mstar = 100.0 * (g - s_) / bb if bb > 0 else float("nan")
    MSTAR[wn] = mstar
    say("| %s | %+.5f | %.5f | %+.5f | %.2f | **%.4f** | **%.1f%%** |"
        % (wn, g, s_, g - s_, bb, mstar, mstar * 365))
say("")
say("- **A2 判定: %s**（事前固定: 外 m\\* < 0.0274 %%/日＝年 10%% なら門の定義は破壊）"
    % ("**破壊 BROKEN**" if MSTAR["外"] < 0.0274 else "非破壊"))
say("")

# ---------------------------------------------------------------- 3. コスト倍（補遺 C）
say("## 3. 副検定: コスト倍（定額門 ×1 / ×2 / ×4・補遺 C 逐語）")
say("")
say("| 窓 | 定額門倍率 | m_day=0 純 m1 (t) | m_day=0.0082 純 m1 (t) |")
say("|---|---|---|---|")
for wn, mk in (("在", IS), ("外", OS)):
    for sm in (1.0, 2.0, 4.0):
        a = net_stats(m, 0.0, sm, mk); c = net_stats(m, 0.0082, sm, mk)
        say("| %s | ×%.0f | %+.5f (%+.2f) | %+.5f (%+.2f) |"
            % (wn, sm, a["net"], a["t"], c["net"], c["t"]))
say("")

# ---------------------------------------------------------------- 4. w フロンティアの経済
say("## 4. ★A3: t を最大にする w は、経済（carry 込み）を最大にする w か")
say("")
say("m_day = 0.0082 %/日 固定。年率 Sharpe = 純 m1 × sqrt(賭け/年) / sd(x)。")
say("")
say("| w/σ₁ | n | gross m1 | **gross t**（コスト前） | 定額門 | carry 門 | 総門 | 純 m1 [R] | 純 t | sd(x) | 賭け/年 | **純 USD/年** | **年率 Sharpe** |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
ECO = {}
for wsig in WGRID:
    b = B[wsig]
    Y = b["Y"]; x = Y[1:] * Y[:-1]
    yrs = float(b["TSE"].max() - b["TSE"].min()) / (365.25 * 86400)
    se_g = se_day(x, b["DAY"][1:])
    t_gross = float(x.mean() / se_g)
    r = net_stats(b, 0.0082)
    sd = float(x.std(ddof=1))
    per_yr = len(x) / yrs
    usd = r["net"] * float(np.median(b["WB"])) * per_yr
    shp = r["net"] * sqrt(per_yr) / sd if sd > 0 else float("nan")
    ECO[wsig] = dict(t=t_gross, shp=shp, usd=usd, net=r["net"])
    say("| %.1f | %d | %+.5f | **%+.2f** | %.5f | %.5f | %.5f | %+.5f | %+.2f | %.3f | %.0f | **%+.0f** | **%+.3f** |"
        % (wsig, len(x), float(x.mean()), t_gross, r["gs"], r["gc"], r["gs"] + r["gc"],
           r["net"], r["t"], sd, per_yr, usd, shp))
say("")
w_t = max(WGRID, key=lambda k: ECO[k]["t"])
w_s = max(WGRID, key=lambda k: ECO[k]["shp"])
w_u = max(WGRID, key=lambda k: ECO[k]["usd"])
say("- t 最大 = w/σ₁ **%.1f** ／ 年率 Sharpe 最大 = **%.1f** ／ 純 USD/年 最大 = **%.1f**"
    % (w_t, w_s, w_u))
say("- **A3 判定: %s**（事前固定: Sharpe 最大 w ≠ t 最大 w なら破壊）"
    % ("**破壊 BROKEN**" if w_s != w_t else "非破壊"))
say("")

# ---------------------------------------------------------------- 5. 自分の攻撃に対する反証
say("## 5. 自分の攻撃に対する反証（この A は何を壊していないか）")
say("")
say("1. **無裁定部分は相殺する**: long が払う (r_USD − lease) は spot の期待ドリフトで戻る。")
say("   本攻撃が課しているのは**マークアップ m のみ**で、r_USD そのものではない。long/short 比を印字:")
Yp = m["Y"][:-1]
say("   - 張る向き（前の決着の符号）= long %.1f%% / short %.1f%%（50:50 なら方向非対称は 1 次で消える）"
    % (100 * (Yp > 0).mean(), 100 * (Yp < 0).mean()))
say("2. **K の端数切り捨ては攻撃を弱める側**（暦日平均 %.2f に対し課金回数平均 %.2f）。週中 3 倍も無視。"
    % (float((m["TSX"] - m["TSE"]).mean() / 86400.0), m["K"].mean()))
say("3. **m_day は会長の口座の実値ではない**（プロップ/口座は不読）。本表は**パラメータ走査と収支分岐点**であり、")
say("   「実際に赤字」とは主張しない。主張は「門の定義に項が欠けている」ことだけ。")
say("4. **c88 の統計判定（UNDECIDED）は動かない**。A はコストの話であり検出力の話ではない。")
say("5. **A3 の Sharpe 比較は打切りに汚染されている**: w/σ₁=48 の sd(x) = %.3f は TIME 決着（|y|<1）が"
    % float((B[48.0]["Y"][1:] * B[48.0]["Y"][:-1]).std(ddof=1)))
say("   %.1f%% を占めるため縮んでいる。**分散が小さいのは優位でなく hmax=1440 の強制決済規則の産物**。"
    % (100 * (B[48.0]["KD"] == 0).mean()))
say("   よって A3「非破壊」は**打切りに有利な方向のバイアスがかかった上での非破壊**＝私の攻撃の負けを過大評価しない。")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
