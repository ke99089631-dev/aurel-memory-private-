# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01 / D] **自分の反証を反証する**。
A 走 R6（奇月 −1.76 vs 偶月 −0.65）と C 走 T3（後方 donor −0.73 vs 全体 −1.18）で私は
「分割すると |t| が 2 を割る」を破断条件に書いた。**これは検出力交絡の典型**（n を半分にすれば se は √2 倍）。
正しい検定は**半分どうしの差に se を付ける**こと（候補 147 の正しい形）。差は同じ日クラスタを共有するので
影響関数を引き算してからクラスタ集約する（h_diff = h_A − h_B）。

== 事前固定（破断条件） ==
D1: 各分割（後方/前方 donor・奇/偶月・奇/偶年・低/高 flat）について Δ_A − Δ_B の クラスタ t を出す。
    **私の R6/T3 の「破断」を取り下げる条件 = 差の |t| < 2**（＝不安定でなく雑音）。
    **c75 を壊す条件 = 差の |t| ≥ 2**（＝主セルは設計の恣意に依存）。
D2: 後方 donor（双子足 < 親 entry）は**親の幾何が双子の未来から決まる＝ look-ahead を含む側**。
    前方 donor（双子足 > 親 entry）が look-ahead 清浄側。清浄側が弱いなら look-ahead 説は死ぬ。
D3: 参考（補遺 D2 厳守・**母数としてのみ**・edge の結論に流用しない）: 16 年プールの層化 Δx。
    T4 の置換帰無の中心 −0.946 を説明するために必要な量。
データ = A 走キャッシュのみ。発注なし・本番非編集。書込は data/refute_c75_splithalf.md のみ。
"""
import os, time
import numpy as np, pandas as pd, json

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c75_splithalf.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; x_tw = z["x_tw"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; mon_tw = z["mon_tw"]
near = z["near"]; ok = z["ok"]; dec_tw = z["dec_tw"]; u = z["u"]; PAR = z["PAR"]; f72_tw = z["f72_tw"]
BASE = dec_tw & ok
e = np.nanquantile(u[BASE], np.linspace(0, 1, 11)); e[0] = -np.inf; e[-1] = np.inf
Q = np.full(len(u), -1, np.int64); fin = np.isfinite(u)
Q[fin] = np.clip(np.searchsorted(e, u[fin], side="right") - 1, 0, 9)
d_ = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
tr = pd.DataFrame(d_["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
zz = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz")); TS = zz["ts"].astype(np.int64)
ixp = np.searchsorted(TS, tr["entry_time"].to_numpy(np.int64))
BACK = Jf < ixp[PAR]
thr = float(np.nanmedian(f72_tw[(yr_tw >= 2021) & BASE]))
LOWF = np.nan_to_num(f72_tw, nan=1.0) <= thr

def se_cl(h, cl=day_tw):
    use = np.flatnonzero(h != 0)
    if len(use) == 0: return np.nan
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    return float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))

def infl_strat(y, g, msk, strat, min_cell=10):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, h
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; g1, g0 = dq[L]
        m1 = yy[g1].mean(); m0 = yy[g0].mean(); delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    return delta, h

def infl(y, g, msk):
    yy = np.asarray(y, float); g1 = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(g1.sum()); n0 = int(g0.sum()); h = np.zeros(len(yy))
    if n1 < 10 or n0 < 10: return np.nan, h
    m1 = yy[g1].mean(); m0 = yy[g0].mean()
    h[g1] = (yy[g1] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    return m1 - m0, h

say(f"# [REFUTE c75 / D] 自分の R6/T3「破断」を検定する — 半分どうしの差に se を付ける（候補 147 の正しい形） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c75_splithalf_d.py・事前固定は docstring が正本・A 走キャッシュ)")
say("")
say("| 窓 | 推定子 | 分割 | A: Δx pp (t) | B: Δx pp (t) | **A − B pp** | 差の se | **差の t** | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
WINS = [("在 2010-2020", yr_tw <= 2020), ("2010-15", yr_tw <= 2015)]
SPLITS = [("後方 donor（look-ahead 含む）/ 前方 donor（清浄）", BACK, ~BACK),
          ("奇月 / 偶月", mon_tw % 2 == 1, mon_tw % 2 == 0),
          ("奇年 / 偶年", yr_tw % 2 == 1, yr_tw % 2 == 0),
          ("低 flat / 高 flat", LOWF, ~LOWF)]
for wn, wm in WINS:
    for nm in ("naive", "u 層化"):
        for sn, sa, sb in SPLITS:
            fn = (lambda m: infl(x_tw, near, m)) if nm == "naive" else (lambda m: infl_strat(x_tw, near, m, Q))
            dA, hA = fn(wm & BASE & sa); dB, hB = fn(wm & BASE & sb)
            if not (np.isfinite(dA) and np.isfinite(dB)): continue
            sA = se_cl(hA); sB = se_cl(hB)
            sD = se_cl(hA - hB)      # 日クラスタを共有する差の se
            td = (dA - dB) / sD
            jud = "**差は有意（c75 を壊す）**" if abs(td) >= 2 else "雑音（私の破断を取り下げ）"
            say(f"| {wn} | {nm} | {sn} | {100*dA:+.2f} ({dA/sA:+.2f}) | {100*dB:+.2f} ({dB/sB:+.2f}) | "
                f"**{100*(dA-dB):+.2f}** | {100*sD:.2f} | **{td:+.2f}** | {jud} |")

say("")
say("## 参考（補遺 D2: 母数としてのみ・edge の結論に流用しない）— T4 の帰無の中心 −0.946 の出所")
for nm in ("naive", "u 層化"):
    fn = (lambda m: infl(x_tw, near, m)) if nm == "naive" else (lambda m: infl_strat(x_tw, near, m, Q))
    dd, hh = fn(BASE); ss = se_cl(hh)
    say(f"- 16 年プール {nm}: Δx {100*dd:+.2f} pp・se {100*ss:.2f}・t {dd/ss:+.2f}（era 置換帰無の各セルはこの値を継ぐ＝中心が 0 でない理由）")
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
