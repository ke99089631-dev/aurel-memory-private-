# -*- coding: utf-8 -*-
"""
[REFUTE c76 / C] B 走で私のプラセボが **逆に c76 を強化した**ので、攻め口を機構に移す。読取専用。

B 走の結果（私の予測の失敗を含む）
  - 標的ずらしプラセボ 10 腕: t 平均 +0.10・sd 1.06・max|t| 2.16 に対し Δ=0 の観測 t −3.55
    → 「m は尺度の別名」は **棄却**。効果は標的の位置に局在し、クラスタ se は較正済み（t sd 1.06）。
  - 在−外 の差は m≥1 で t −1.90（p 0.058）＝「外は 0」も示されていない。プール t −3.04。
  - Holm（族 18）で 在 m≥2 / m≥1 / m≥1(b10) の 3 本が棄却される。

→ 残る攻め口は「機構の空間プロファイル」と「識別・経済規模」。走る前の予測（事前固定）
  C1 予測: m≥1 の効果は **6h/24h 極値族**が担っており、**50 グリッド族単独では 0**。
     もしそうなら c76 §5 の「3 水準族のどれかがバリアに乗っていること」への上限という読みは
     正しいが、**生きている信号は c76 の問い（キリ番）ではなく c72/c73 の壁近傍の再出現**であり、
     c76 の新規性は 0 になる（§9 の「継続（記述のみ）」は c72/c73 の既存項目に統合すべき）。
  C2 予測（本命・機構の矛盾）: 「注文集積が跳ね返す」なら、**entry と T の間にある極値も**
     経路を塞ぐので到達率を下げなければならない。B 走は Δ=−0.75/−1.0·risk（＝標的より手前に
     水準）で t +0.56/+0.31 ＝ **ゼロ**だった。深さ φ = (順方向 6h 極値 − ent)/(b·risk) の
     連続プロファイルを引けば、斥力なら φ∈(0,1) 全域で x̄ < 0、そうでなければ **φ≈1 だけの
     デルタ関数**になる。予測は後者 → 「守られた水準（斥力）」機構は反証される。
  C3 予測: 決着率差 +1.08 pp は効果 −1.26 pp と同桁。中立埋め（未決着を 0.5−q）で測り直すと
     在の |t| は 2 を割る。
  C4 予測: −1.26 pp は R 換算 **−0.022 R** で、FEED_TOL/risk（中央値 0.028 R）より小さい。
     ＝ 真でも実弾では識別不能（補遺 D の「スプレッドに食われる」の 9 例目）。

データ = data/refute_c75_twins.npz ＋ data/macro/XAU_m5_ohlc.npz のみ。
  **M5 scan 無し・MT5 無し・外部通信無し・発注無し・本番ファイル非編集。**
  書込は data/refute_c76_grid_phase_c.md のみ。seed 20261202。
"""
import os, time
import numpy as np
import pandas as pd
from scipy import stats as st

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c76_grid_phase_c.md")
rng = np.random.default_rng(20261202)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]
x_tw = z["x_tw"]; q_f = z["q_f"]; b_f = z["b_f"]; rk_f = z["rk_f"]; sg_f = z["sg_f"]; ft_f = z["ft_f"]
T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; u = z["u"]; ok = z["ok"]; dec_tw = z["dec_tw"]; R6 = z["R6"]
N = len(Jf)
zo = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
HI = zo["high"]; LO = zo["low"]; CL = zo["close"]
h24 = pd.Series(HI).rolling(288).max().shift(1).to_numpy()[Jf]
l24 = pd.Series(LO).rolling(288).min().shift(1).to_numpy()[Jf]
ent_tw = CL[Jf]
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
IN0 = (yr_tw <= 2020) & OKM & dec_tw
OUT0 = (yr_tw >= 2021) & OKM & dec_tw

say(f"# [REFUTE c76 / C] 生きている信号の機構・識別・経済規模 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c76_grid_phase_c.py・事前固定は docstring が正本・seed 20261202・既存キャッシュのみ・読取専用)")
say("")


def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q


def strat_diff(y, g, msk, strat, cl, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[stt[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0.0
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[L]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return float(delta), float(se), float(delta / se), tot / max(int(mm.sum()), 1)


dd = 0.25 * rk_f
QB = dec10(b_f, OKM & dec_tw); QU = dec10(u, OKM & dec_tw)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
ZERO = np.zeros(N, np.int64)
f6 = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= dd) & ok
f24 = (np.minimum(np.abs(T_tw - h24), np.abs(T_tw - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
d50 = np.minimum(np.mod(T_tw, 50.0), 50.0 - np.mod(T_tw, 50.0))
frd = d50 <= dd
M0 = f6.astype(int) + f24.astype(int) + frd.astype(int)

# ================= C1 水準族の分解 =================
say("## C1 — 生きている信号はどの水準族か（c76 の問い＝キリ番は寄与しているか）")
say("")
say("各族単独 vs 「どの族も近くない」（m=0）。層化は c76b と同じ b×u 100 セル。")
say("")
say("| 窓 | 族 | 該当率 % | n | Δx pp | se pp | t | 層化なし t |")
say("|---|---|---|---|---|---|---|---|")
FAMD = {}
for wn, wm0 in (("在", IN0), ("外", OUT0)):
    for fn, ff in (("6h 極値のみ", f6 & ~f24 & ~frd), ("24h 極値のみ", f24 & ~f6 & ~frd),
                   ("**50 グリッドのみ**", frd & ~f6 & ~f24), ("6h または 24h（グリッド除く）", (f6 | f24) & ~frd),
                   ("グリッド（他族の有無を問わず）", frd)):
        sub = wm0 & (ff | (M0 == 0))
        d_, s_, t_, _ = strat_diff(x_tw, ff, sub, CELL, day_tw)
        d0, s0, t0_, _ = strat_diff(x_tw, ff, sub, ZERO, day_tw)
        FAMD[(wn, fn)] = (d_, s_, t_)
        say(f"| {wn} | {fn} | {100*float(ff[wm0].mean()):.2f} | {int((sub&ff).sum())} | {100*d_:+.3f} | "
            f"{100*s_:.3f} | **{t_:+.2f}** | {t0_:+.2f} |")
say("")

# ================= C2 機構の空間プロファイル =================
say("## C2 — [本命] 斥力機構の空間プロファイル検定（水準が経路の途中にあると塞ぐか）")
say("")
say("順方向 6h 極値の深さ φ = (順方向極値 − ent) / (b·risk)。φ<1 = 水準が **entry と T の間**（経路上）・")
say("φ≈1 = 水準が **ちょうど T**・φ>1 = 水準は T の先（経路を塞げない）。")
say("注文集積が跳ね返す機構なら **φ∈(0,1) 全域で x̄ < 0** でなければならない。")
say("")
fav = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx)      # 順方向 6h 極値までの距離（USD・負なら極値は逆側）
phi = fav / (b_f * rk_f)
say("| φ 帯 | 在 n | **在 x̄ pp** | se pp | t | 外 n | 外 x̄ pp | t |")
say("|---|---|---|---|---|---|---|---|")
EDG = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 0.9), (0.9, 1.1), (1.1, 1.2),
       (1.2, 1.4), (1.4, 1.8), (1.8, 3.0)]
PROF = {}
for lo, hi in EDG:
    g = (phi >= lo) & (phi < hi) & np.isfinite(phi)
    row = [f"| [{lo:.1f},{hi:.1f}) "]
    for wn, wm0 in (("在", IN0), ("外", OUT0)):
        sel = wm0 & g
        n = int(sel.sum())
        if n < 50:
            row.append("| — | — | — " if wn == "在" else "| — | — ")
            continue
        yv = x_tw[sel]
        _, inv = np.unique(day_tw[sel], return_inverse=True)
        h = (yv - 0.0) / n
        se = float(np.sqrt((np.bincount(inv, weights=h) ** 2).sum()))
        mu = float(yv.mean()); PROF[(lo, wn)] = (mu, se, n)
        if wn == "在":
            row.append(f"| {n} | **{100*mu:+.3f}** | {100*se:.3f} | **{mu/se:+.2f}** ")
        else:
            row.append(f"| {n} | {100*mu:+.3f} | {mu/se:+.2f} ")
    say("".join(row) + "|")
say("")
say("注: x̄ は RW 基準からの差なので **水準なし群の水準（在 m=0 で +0.025 pp）が比較基準**。")
say("")
# 経路上（φ∈[0.1,0.85]）vs ちょうど T（φ∈[0.9,1.1]）を m=0 対照と比べる
say("| 窓 | 処置 | Δx vs m=0 pp | se | **t** | 斥力機構の予測 |")
say("|---|---|---|---|---|---|")
pathg = (phi >= 0.1) & (phi <= 0.85) & np.isfinite(phi)
atTg = (phi >= 0.9) & (phi <= 1.1) & np.isfinite(phi)
beyondg = (phi > 1.2) & np.isfinite(phi)
for wn, wm0 in (("在", IN0), ("外", OUT0)):
    for gn, g, pred in (("経路上 φ∈[0.1,0.85]", pathg, "**負でなければならない**"),
                        ("ちょうど T φ∈[0.9,1.1]", atTg, "負"),
                        ("T の先 φ>1.2", beyondg, "0（塞げない）")):
        sub = wm0 & (g | (M0 == 0))
        d_, s_, t_, _ = strat_diff(x_tw, g, sub, CELL, day_tw)
        say(f"| {wn} | {gn} | {100*d_:+.3f} | {100*s_:.3f} | **{t_:+.2f}** | {pred} |")
say("")

# ================= C3 脱落（決着率差）の効果 =================
say("## C3 — 決着率差 +1.08 pp は効果 −1.26 pp を説明しうるか（中立埋め・候補 163）")
say("")
yneu = np.where(dec_tw, x_tw, 0.5 - q_f)
ypes = np.where(dec_tw, x_tw, -q_f)
yopt = np.where(dec_tw, x_tw, 1.0 - q_f)
say("| 窓 | 対比 | 決着のみ（c76） | **中立埋め 0.5−q** | t | 悲観 −q | 楽観 1−q |")
say("|---|---|---|---|---|---|---|")
for wn, wmA in (("在", (yr_tw <= 2020) & OKM), ("外", (yr_tw >= 2021) & OKM)):
    for lab, g in (("m≥1 − m=0", M0 >= 1), ("m≥2 − m=0", M0 >= 2)):
        subD = wmA & dec_tw & (g | (M0 == 0))
        dD, sD, tD, _ = strat_diff(x_tw, g, subD, CELL, day_tw)
        subA = wmA & (g | (M0 == 0))
        dN, sN, tN, _ = strat_diff(yneu, g, subA, CELL, day_tw)
        dP, _, tP, _ = strat_diff(ypes, g, subA, CELL, day_tw)
        dO, _, tO, _ = strat_diff(yopt, g, subA, CELL, day_tw)
        say(f"| {wn} | {lab} | {100*dD:+.3f} ({tD:+.2f}) | **{100*dN:+.3f}** | **{tN:+.2f}** | "
            f"{100*dP:+.3f} ({tP:+.2f}) | {100*dO:+.3f} ({tO:+.2f}) |")
say("")

# ================= C4 経済規模とコスト =================
say("## C4 — 経済規模（R 換算）とコスト（補遺 D の既定を適用）")
say("")
say("μ(R) = p(1+b) − 1 なので dμ/dp = (1+b)。Δp = −1.26 pp を R に換算する。")
say("")
bm1 = float(b_f[IN0 & (M0 >= 1)].mean()); bm0 = float(b_f[IN0 & (M0 == 0)].mean())
say("| 項目 | 値 |")
say("|---|---|")
say(f"| 在 m≥1 群の b̄ | {bm1:.4f} |")
say(f"| 在 m=0 群の b̄ | {bm0:.4f} |")
for lab, dp in (("m≥1 − m=0（層化 −1.262 pp）", -0.01262), ("m≥2 − m=0（層化 −2.320 pp）", -0.02320),
                ("在外プール（−0.827 pp）", -0.00827)):
    say(f"| {lab} → Δμ(R) | **{dp*(1+bm1):+.4f} R** |")
say(f"| FEED_TOL / risk（= ft_f）中央値 | {float(np.median(ft_f[IN0])):.4f} R |")
say(f"| 同 平均 | {float(ft_f[IN0].mean()):.4f} R |")
say(f"| risk 中央値 | {float(np.median(rk_f[IN0])):.2f} USD |")
say(f"| 片道 0.20 USD のスプレッドを R 換算（risk 中央値） | {0.20/float(np.median(rk_f[IN0])):.4f} R |")
say(f"| 同 往復 0.40 USD | {0.40/float(np.median(rk_f[IN0])):.4f} R |")
say("")
say(f"- 最大の在の点推定（m≥2・−2.320 pp）でも Δμ = {-0.02320*(1+bm1):+.4f} R。")
say(f"- 往復スプレッド 0.40 USD = {0.40/float(np.median(rk_f[IN0])):.4f} R を引くと符号は**負のまま拡大**（＝回避側に使うしかない）。")
say("- 回避側（m≥1 の双子を取らない）に使うと、これは **入口の単発フィルタ**（補遺 D で再発明禁止の類）。")
say("")
say(f"実行 {time.time()-t0:.1f} s")
