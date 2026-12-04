# -*- coding: utf-8 -*-
"""
cycle84b (2026-12-04) — c84 の 3 つの FAIL を機構に帰属させる（同サイクル内の自己反証）

c84 の事前固定の結果: A2 PASS（sd(R) は w 不変）／A3 PASS（ρ ∝ w^1.73-1.82）
  A1 **FAIL**（E[T] の傾き +1.46〜+1.72 < 1.75）
  H84-C **FAIL**（腕 N の e/μ̂ = +0.62／−1.35／−1.37・符号まで違う）
  H84-B: 21 セル中 2 つが事前規則（外 t>2 かつ 在と同符号）を通過（w=21/34 腕 M）

本スクリプトの 3 つの検定（c84 の走行結果を見てから書いたので **新しい仮説**として扱う）
 B1 「H84-C の FAIL は同足両抜け（tie）を保守的に負けにした規約の人工物」
    → 同じチェーンで tie を (a) 負け（c84 規約）(b) 勝ち (c) 除外 の 3 通りに付け替え、
      腕 N の e(w)/μ̂ を比べる。予測: (c) では e/μ̂ ∈ [0.7,1.4] に戻る（= 機構は tie 規約）。
      定量予測: 腕 N の下方バイアス ≈ −(tie 率)（tie の真の向きが 50/50 なら）。
 B2 「A1 の FAIL は 5 分足の粒度による打ち切り（E[T] の床 1 本）」
    → ① E[T]/(w/σ)²（拡散の水準つき予測）を w ごとに印字 ② 傾きを w ≥ 8 に限って再測。
      予測: ratio は w ↑ で 1 に近づき、w ≥ 8 の傾きは [1.75,2.25] に入る。
 B3 「通過した 2 セル（腕 M・大きい w）は c83 の非信号成分 D = s̄·E[y] の別名」
    → 恒等式 mean(s·y) = s̄·E[y] + Cov(s,y) を印字し、Cov 成分だけの日クラスタ t を出す。
      あわせて 21 セル族の Bonferroni / BH。
"""
import os, sys, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "c84b_tie_rule_and_flagged_cells.md")
C_FIX = 0.16
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]

L = []
def say(s=""):
    print(s, flush=True)
    L.append(s)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi[idx]; LO = lo[idx]; CL = cl[idx]
R1 = np.diff(CL, prepend=CL[0])
cum = np.concatenate(([0.0], np.cumsum(R1)))
MOM_L = 12

say("# cycle84b — tie 規約・粒度打ち切り・通過 2 セルの帰属")
say("")
say("生成 %s ／ 有効本 %d" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(idx)))
say("")
MU = {}
SIG = {}
for nm, a, b in WINDOWS:
    m = (TS >= a) & (TS < b)
    r = np.diff(CL[m])
    MU[nm] = float(r.mean()); SIG[nm] = float(r.std(ddof=1))
    say("- %s: μ̂ %+.6f USD/本 ／ σ̂ %.5f USD/本 ／ 価格中央値 %.1f"
        % (nm, MU[nm], SIG[nm], float(np.median(CL[m]))))
say("")

def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64); ext = np.empty_like(ent)
    yv = np.empty(len(ent)); tie = np.zeros(len(ent), dtype=bool); tm = np.zeros(len(ent), dtype=bool)
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; v = 0.0; tt = False; isT = False
        ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    tt = True; v = -1.0
                elif bu[t]:
                    v = 1.0
                else:
                    v = -1.0
                break
            j = kk
        if hit < 0:
            hit = end - 1; v = (CL[hit] - p) / w; isT = True
        ent[k] = i; ext[k] = hit; yv[k] = v; tie[k] = tt; tm[k] = isT; k += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yv[:k], tie[:k], tm[:k]

def cl_se(x, day):
    n = len(x); mu = x.mean()
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    return float(np.sqrt((g ** 2).sum()) / n), float(mu), len(u)

# ---------------- B1 / B2 ----------------
say("## B1. tie 規約の付け替え（腕 N = 常に買い・非信号ベンチマーク）")
say("")
say("> e(w) = mean(y)·w/E[T] [USD/本]。(a) tie→負け（c84 規約）／(b) tie→勝ち／(c) tie 除外。")
say("")
store = {}
for w in W_GRID:
    ent, ext, y, tie, tmask = chain(w)
    hold = (ext - ent).astype(float)
    store[w] = (ent, ext, y, tie, tmask, hold)

for nm, a, b in WINDOWS:
    say("**%s**（μ̂ %+.6f）" % (nm, MU[nm]))
    say("")
    say("| w | tie 率 | E[T] | e_a (tie=負) | e_b (tie=勝) | e_c (tie 除外) | e_c/μ̂ | bias_a = e_a−e_c | −tie率·w/E[T] |")
    say("|---|---|---|---|---|---|---|---|---|")
    ec_rat = []
    for w in W_GRID:
        ent, ext, y, tie, tmask, hold = store[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        ET = hold[m].mean(); tr = tie[m].mean()
        ya = y[m].copy()
        yb = ya.copy(); yb[tie[m]] = +1.0
        mc = m & (~tie)
        yc = y[mc]; ETc = hold[mc].mean()
        e_a = ya.mean() * w / ET
        e_b = yb.mean() * w / ET
        e_c = yc.mean() * w / ETc
        pred = -tr * w / ET          # tie が真に 50/50 なら e_a − e_c ≈ −tie率·w/E[T]
        ec_rat.append(e_c / MU[nm])
        say("| %g | %.3f%% | %.1f | %+.6f | %+.6f | %+.6f | %+.3f | %+.6f | %+.6f |"
            % (w, 100 * tr, ET, e_a, e_b, e_c, e_c / MU[nm], e_a - e_c, pred))
    ok = "PASS" if 0.7 <= float(np.median(ec_rat)) <= 1.4 else "**FAIL**"
    say("")
    say("- **tie 除外版の e_c/μ̂ 中央値 = %+.3f（c84 の tie=負 版は %s）→ H84-C 合否 %s**"
        % (float(np.median(ec_rat)), "下記 B1 要約参照", ok))
    say("")

say("## B2. A1（E[T] ∝ w²）の FAIL は粒度の打ち切りか")
say("")
say("> 拡散の水準つき予測: 対称 ±w の先着は E[T] ≈ (w/σ)² 本。ratio = E[T]/(w/σ)²。")
say("")
def slope(xs, ys):
    xs = np.log(np.asarray(xs, float)); ys = np.log(np.asarray(ys, float))
    A = np.vstack([xs, np.ones_like(xs)]).T
    bb = np.linalg.lstsq(A, ys, rcond=None)[0]
    pred = A @ bb
    tot = float(((ys - ys.mean()) ** 2).sum())
    return float(bb[0]), (1 - float(((ys - pred) ** 2).sum()) / tot if tot > 0 else np.nan)

for nm, a, b in WINDOWS:
    rows = []
    for w in W_GRID:
        ent, ext, y, tie, tmask, hold = store[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        rows.append((w, hold[m].mean(), (w / SIG[nm]) ** 2))
    say("**%s**（σ̂ %.5f）" % (nm, SIG[nm]))
    say("")
    say("| w | E[T] | (w/σ)² | ratio |")
    say("|---|---|---|---|")
    for w, et, pr in rows:
        say("| %g | %.2f | %.2f | **%.3f** |" % (w, et, pr, et / pr))
    ws = [r[0] for r in rows]; ets = [r[1] for r in rows]
    s_all, r2a = slope(ws, ets)
    big = [(w, e) for w, e in zip(ws, ets) if w >= 8]
    s_big, r2b = slope([x[0] for x in big], [x[1] for x in big])
    say("")
    say("- 傾き 全 w %+.3f (R² %.3f) ／ **w ≥ 8 に限ると %+.3f (R² %.3f)** → 事前閾値 [1.75,2.25] は %s"
        % (s_all, r2a, s_big, r2b, "PASS" if 1.75 <= s_big <= 2.25 else "**FAIL**"))
    say("")

# ---------------- B3 ----------------
say("## B3. 通過した 2 セル（腕 M・w=21/34）の帰属: mean(s·y) = s̄·E[y] + Cov(s,y)")
say("")
say("> c83/候補 214 の非信号ベンチマーク。Cov 成分 = (s_i − s̄)·y_i の平均（日クラスタ se）。")
say("")
say("| 窓 | w | 腕 | n | s̄ | E[y] | D = s̄·E[y] | Cov | mean | D share | Cov の t | 門 g |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
tstats = []
for nm, a, b in WINDOWS:
    for w in W_GRID:
        ent, ext, y, tie, tmask, hold = store[w]
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        day = TS[ent[m]] // 86400
        S = {"N": np.ones(m.sum()),
             "C": -np.sign(R1[ent[m]]),
             "M": np.sign(cum[ent[m] + 1] - cum[np.maximum(ent[m] + 1 - MOM_L, 0)])}
        for ar in ("N", "C", "M"):
            s = S[ar]; yy = y[m]
            sb = float(s.mean()); Ey = float(yy.mean())
            D = sb * Ey
            covv = (s - sb) * yy
            se_c, mc, _ = cl_se(covv, day)
            tot = float((s * yy).mean())
            se_t, _, _ = cl_se(s * yy, day)
            if nm == "OOS 2021-26H1":
                tstats.append((w, ar, tot / se_t))
            if (ar == "M" and w in (21.0, 34.0)) or ar == "N":
                say("| %s | %g | %s | %d | %+.4f | %+.5f | %+.5f | %+.5f | %+.5f | %.2f | %+.2f | %.4f |"
                    % (nm, w, ar, m.sum(), sb, Ey, D, mc, tot,
                       (D / tot if tot != 0 else np.nan), mc / se_c if se_c > 0 else np.nan, C_FIX / w))
say("")
# 族補正
tstats_sorted = sorted(tstats, key=lambda x: -abs(x[2]))
from math import erfc, sqrt
def p2(t):
    return erfc(abs(t) / sqrt(2.0))
say("### 外 21 セル族の多重検定（|t| 降順・上位 6）")
say("")
say("| w | 腕 | t | 両側 p | Bonferroni α=0.05/21 = 0.00238 | BH q=0.10 の閾値 |")
say("|---|---|---|---|---|---|")
mm = len(tstats_sorted)
ps = sorted(p2(t[2]) for t in tstats_sorted)
bh_thr = None
for i, p in enumerate(ps, 1):
    if p <= 0.10 * i / mm:
        bh_thr = (i, p)
for i, (w, ar, t) in enumerate(tstats_sorted[:6], 1):
    p = p2(t)
    say("| %g | %s | %+.2f | %.4f | %s | %s |"
        % (w, ar, t, p, "通過" if p <= 0.05 / mm else "不通過",
           "rank %d・閾値 %.4f" % (i, 0.10 * i / mm)))
say("")
say("- BH q=0.10 で棄却される仮説: **%s**" % ("%d 本（最大 p %.4f）" % bh_thr if bh_thr else "0 本"))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
