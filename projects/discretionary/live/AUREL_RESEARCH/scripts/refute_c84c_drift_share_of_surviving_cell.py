# -*- coding: utf-8 -*-
"""
REFUTE 2026-12-04 15:30 — 第3部: 生き残ったセル（w≥21 腕C・在/外/近年 同符号）の
**最有力の別仮説 = 金の上昇ドリフト × 長期バイアス**（c83 の D 分解・候補 214）を当てる。

事前固定
--------------------------------------------------------------------
Z1 腕 C の平均 = s̄·E[y] + Cov(s,y)。**ドリフト項 s̄·E[y] が平均の 50% 以上**なら、
   このセルは「情報」でなく「上昇相場に長期バイアスが乗っただけ」。
   予測（敵対的）: 外 w=34 で drift share ≥ 0.50。
   私の負け条件: share < 0.25（＝ほぼ全部が Cov ＝条件づけの情報）。
Z2 Cov(s,y) 自身の t（日クラスタ）を印字。予測: |t| が 腕C の t より 1 以上小さい。
Z3 gap=1 / gap=12 でも Z1-Z2 を印字（第2部 Y4 の分解）。
Z4 非信号ベンチマーク（候補 214）: s をブロック巡回（長さ 50 賭け）で 1000 回回し、
   s̄ を保ったまま y との対応だけ壊す。予測: 実測 Cov が 95% 分位に届かないセルが過半。

安全: 読取り・既存 npz のみ・発注なし・書込は AUREL_RESEARCH 配下のみ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c84c_drift_share.md")
C_FIX = 0.16
HMAX = 1440
W_SET = [34.0, 21.0, 13.0]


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
    return float(x.std(ddof=1) / np.sqrt(n)), float(np.sqrt((g ** 2).sum()) / n)


z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi_a, lo_a, cl_a = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl_a) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi_a[idx]; LO = lo_a[idx]; CL = cl_a[idx]
R1 = np.diff(CL, prepend=CL[0])

say("# REFUTE 第3部 — 生き残ったセルの最有力の別仮説（ドリフト × バイアス）")
say("")
say("生成 %s ／ 有効本 %d" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx)))
say("")
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b)
    r = np.diff(CL[m])
    say("- 無条件ドリフト μ̂[%s] = %+.6f USD/有効本（終値 %.1f → %.1f）"
        % (nm, float(r.mean()), float(CL[m][0]), float(CL[m][-1])))
say("")


def chain(w, gap=0, hmax=HMAX):
    n = len(CL)
    cap = n // max(1, (1 + gap)) + 4
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64); yy = np.empty(cap)
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; v = 0.0; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                v = 1.0 if (bu[t] and not bl[t]) else -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w
        ent[k] = i; ext[k] = hit; yy[k] = v
        k += 1; i = hit + gap
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k]


rng = np.random.default_rng(777)
say("## Z1-Z2. 腕C の平均 = s̄·E[y] + Cov(s,y)（s = −sign(直前足)）")
say("")
say("| gap | w | 窓 | n | s̄ | E[y]=腕N | 腕C mean | 腕C t | drift 項 s̄·E[y] | **drift share** | Cov(s,y) | Cov t | 巡回 95% |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
summary = []
for gap in (0, 1, 12):
    for w in W_SET:
        ent, ext, y = chain(w, gap)
        s = -np.sign(R1[ent])
        for nm, a, b in WINDOWS:
            m = (TS[ent] >= a) & (TS[ent] < b)
            if m.sum() < 30:
                continue
            ss = s[m]; yy = y[m]; day = TS[ent[m]] // 86400
            x = ss * yy
            sbar = float(ss.mean()); ey = float(yy.mean())
            iid, clu = ses(x, day)
            cov = x - sbar * yy          # (s - s̄)·y  ＝ 平均が Cov(s,y)
            ci, cc = ses(cov, day)
            drift = sbar * ey
            share = drift / x.mean() if x.mean() != 0 else float("nan")
            # Z4 ブロック巡回（s̄ を保って対応を壊す）
            nb = len(ss)
            blk = 50
            pl = np.empty(1000)
            for q in range(1000):
                sh = int(rng.integers(1, max(2, nb // blk))) * blk
                pl[q] = float((np.roll(ss, sh) * yy).mean() - sbar * ey)
            q95 = float(np.percentile(np.abs(pl), 95))
            say("| %d | %g | %s | %d | %+.4f | %+.5f | %+.5f | %+.2f | %+.5f | **%+.2f** | %+.5f | %+.2f | %.5f%s |"
                % (gap, w, nm, int(m.sum()), sbar, ey, x.mean(), x.mean() / clu, drift, share,
                   float(cov.mean()), cov.mean() / cc, q95,
                   " ✔" if abs(cov.mean()) > q95 else " ✘"))
            if gap == 0:
                summary.append((w, nm, x.mean(), x.mean() / clu, share, float(cov.mean()), cov.mean() / cc))
say("")
say("## 要約（gap=0・門との比較つき）")
say("")
say("| w | 窓 | 腕C mean R | t | drift share | Cov | Cov t | 門 0.16/w | 門 0.26/w | \\|mean\\| と門の比 |")
say("|---|---|---|---|---|---|---|---|---|---|")
for (w, nm, mu, t, sh, cv, ct) in summary:
    say("| %g | %s | %+.5f | %+.2f | %+.2f | %+.5f | %+.2f | %.5f | %.5f | **%.1f×** |"
        % (w, nm, mu, t, sh, cv, ct, C_FIX / w, 0.26 / w, abs(mu) / (C_FIX / w)))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
