# -*- coding: utf-8 -*-
"""
REFUTE 2026-12-04 15:30 — 第5部: 生き残ったセルの**1 パラメータ人工物モデル**を検定する。

第2部 Y4 の事実: 建玉を 1 本ずらすと |t| が半分（外 w=34: −3.31 → −1.70）、12 本で −1.07。
「1.6 日 地平の継続」が 5 分で半減することはない。だから情報は**建玉足の終値そのもの**にある。

機構（stale / 行き足りない bid 終値）
  真値 p* に対し記録終値 p = p* − δ（δ = λ·lag1 ＝ その足の動きの一部だけ反映）。
  バリアは p から ±w に置かれるので、真値から見ると近い側が δ だけ近い。
  無ドリフト RW の二重バリア先着確率は P(up) = 1/2 + δ/(2w) なので
      A(w) ≡ mean(sign(lag1)·y) = λ·E[|lag1|] / w
  **λ は w に依らない定数**。これが本モデルの検定可能な予測。

事前固定
  V1 λ(w) = A(w)·w / E[|lag1|] を 7×3 格子で印字。
     予測: 外 と 近年 では λ(w) が w=8..34 で ±30% 以内に収まる（＝1 パラメータで説明できる）。
     私の負け条件: λ(w) が w をまたいで 3 倍以上ばらつく（＝置き場の人工物では説明できない）。
  V2 λ の符号が 在（小 w で平均回帰）と 外 で逆になることを確認し、
     「在は真の負の自己相関 + 置き場、外は置き場が支配」という読みが成立するか印字。
  V3 直接の確認: 建玉足の **(CL − (HI+LO)/2)/w**（終値が足の真ん中からどちらに寄っているか）で
     y を条件づける。置き場の人工物なら、この量は sign(lag1) より**強い**予測子になるはず。
     予測: 外 w=34 で |t| が 腕C（3.31）より大きい。

安全: 読取り・既存 npz のみ・発注なし・書込は AUREL_RESEARCH 配下のみ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c84e_stale_close.md")
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]
L = []


def say(s=""):
    print(s, flush=True); L.append(s)


def ses(x, day):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    return float(np.sqrt((g ** 2).sum()) / n)


z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi_a, lo_a, cl_a = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl_a) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi_a[idx]; LO = lo_a[idx]; CL = cl_a[idx]
R1 = np.diff(CL, prepend=CL[0])

say("# REFUTE 第5部 — 1 パラメータ人工物モデル（stale な建玉終値 × バリアの置き場）")
say("")
say("生成 %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")


def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64); ext = np.empty_like(ent); yy = np.empty(len(ent))
    itm = np.zeros(len(ent), bool)
    k = 0; i = 0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n); j = i + 1; hit = -1; v = 0.0; ci = 0; it = False
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn; bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                v = 1.0 if (bu[t] and not bl[t]) else -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w; it = True
        ent[k] = i; ext[k] = hit; yy[k] = v; itm[k] = it
        k += 1; i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], itm[:k]


CH = {w: chain(w) for w in W_GRID}
say("- チェーン %.1f s" % (time.time() - T0))
say("")
say("## V1-V2. λ(w) = A(w)·w / E[|lag1|]（A = mean(sign(lag1)·y)）")
say("")
say("| 窓 | 量 | " + " | ".join("w=%g" % w for w in W_GRID) + " | 最大/最小 (w≥8) |")
say("|---|---|" + "---|" * (len(W_GRID) + 1))
for nm, a, b in WINDOWS:
    rowA = []; rowE = []; rowL = []
    for w in W_GRID:
        ent, ext, y, itm = CH[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        lag = R1[ent[m]]
        A = float((np.sign(lag) * y[m]).mean())
        E = float(np.abs(lag).mean())
        rowA.append(A); rowE.append(E); rowL.append(A * w / E)
    sub = [rowL[i] for i, w in enumerate(W_GRID) if w >= 8]
    sp = (max(sub) / min(sub)) if min(sub) > 0 else float("nan")
    say("| %s | A(w) | %s | — |" % (nm, " | ".join("%+.5f" % v for v in rowA)))
    say("| %s | E\\|lag1\\| USD | %s | — |" % (nm, " | ".join("%.3f" % v for v in rowE)))
    say("| %s | **λ(w)** | %s | **%.2f** |" % (nm, " | ".join("**%+.4f**" % v for v in rowL), sp))
say("")
say("## V3. 置き場の直接の予測子 u = (CL − (HI+LO)/2)/w で y を条件づける")
say("")
say("> 人工物なら、終値が足のどちら寄りで引けたか（u）が sign(lag1) より強い予測子になる。")
say("")
say("| 窓 | w | 腕C \\|t\\| | 腕 u（s=sign(u)）mean | t | corr(u, y) | t(corr) | E\\|u\\| |")
say("|---|---|---|---|---|---|---|---|")
for nm, a, b in WINDOWS:
    for w in (34.0, 21.0, 13.0, 8.0, 2.0):
        ent, ext, y, itm = CH[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        day = TS[ent[m]] // 86400
        u = (CL[ent[m]] - 0.5 * (HI[ent[m]] + LO[ent[m]])) / w
        yy = y[m]
        xc = -np.sign(R1[ent[m]]) * yy
        tc = abs(xc.mean() / ses(xc, day))
        xu = np.sign(u) * yy
        tu = xu.mean() / ses(xu, day)
        pr = u * yy
        tp = pr.mean() / ses(pr, day)
        say("| %s | %g | %.2f | %+.5f | **%+.2f** | %+.6f | **%+.2f** | %.4f |"
            % (nm, w, tc, xu.mean(), tu, pr.mean(), tp, float(np.abs(u).mean())))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
