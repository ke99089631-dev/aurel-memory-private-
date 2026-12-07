# -*- coding: utf-8 -*-
"""
[REFUTE] cycle88 — 攻撃 B: 「分解能の保存則 t ∝ w^0.33〜0.37」と「全ての w で約 2 倍 標本不足」
=====================================================================================
標的 1 (T-B1) = c88 §1⑥ / §2.1 「**n_req = n·(2.8·se/m1)² が全ての w で約 2 倍**」
  攻撃の論理（代数）: n_req/n = (2.8·se/m1)² = 7.84/t²。
  ⇒ 「全ての w で n_req/n ≈ 2」は **「全ての w で |t| ≈ 1.98」と厳密に同値**であり、
     §1⑤ の t 列を単位を変えて書き直しただけ。**新しい事実 ⑥ の情報量はゼロ**という主張。
  検定 = 4 セルで n_req/n と 7.84/t² を小数 4 桁まで突合（恒等式なら完全一致）。
  さらに n_req は **t² の逆数**なので、|t| < 2.8 のセルでは 95% 区間の上側が **+∞** になる。
  Fieller 型の区間（m1 の 95% 下限が 0 を含むか）を印字する。

標的 2 (T-B2) = c88 §1⑤ / H88-C 「clean 区間で |m1| ∝ w^1.30〜1.60・se ∝ w^0.97・t ∝ w^0.33〜0.37」
  攻撃の論理: この弾性は **2 点の対数差**（12→24.1 と 24.1→48）で、自由度 0。
  分子 m1 は t ≈ 1.75〜2.68 ＝ 相対 se 37〜57%。log の差の se は √(0.37²+0.57²) ≈ 0.68 で、
  log(24.1/12) = 0.697 なので **弾性 1 単位あたりの雑音がほぼ 1**。
  検定 = **建玉日ブロック ブートストラップ**（同一 bootstrap draw で全 w を再計算 → 弾性の分布）。
  H88-C 自身の事前登記した反証条件は「t の弾性が **0.8 を超える**こと」。
  ⇒ ブートストラップ 95% 区間が 0.8 を**含む**なら、H88-C は**別資産を持ってくる前に判定不能**。

標的 3 (T-B3) = w 格子の多重性
  c88 は 4 つの w を試し、最大 |t| = 2.68（w=48）を「弾性則の端点」として使っている。
  検定 = **巡回シフト帰無を w 格子全体に同時適用**し、max_w |t| の族全体の分布を作る
        （候補 213 準拠・y の構造を保存）。family-wise p を印字。

標的 4 (T-B4) = 密な格子（c88 §8 実験 3 が「mid」に落とした実験を反証レーンが先に走らせる）
  w/σ₁ ∈ {8, 10, 12, 14, 16, 20, 24.1, 28, 32, 40, 48} で m1/se/t と逐次弾性を印字。
  ⇒ 「法則」なら逐次弾性は安定するはず。符号が暴れるなら法則は雑音への当てはめ。

------------------------------------------------------------------------------------
事前固定（走る前に確定・以後変更しない）
------------------------------------------------------------------------------------
[母数・幾何] c88 と逐語同一（有効足 1165690・ローリング σ₁ N=2000・hmax=1440・tie→−1・TIME→端数）。
  再現の合格条件: w/σ₁ = 6/12/24.1/48 で m1 = −0.00969/+0.01634/+0.04036/+0.05235（c88 §1⑤）。
[ブートストラップ] 建玉日クラスタ ブロック ブートストラップ 2000 draw。
  **同一 draw で全 w を再計算**（w 間の相関を保つ＝弾性の se を正しくする）。seed 8802。
[判定規則]
  B1 破壊条件: n_req/n と 7.84/t² が全 4 セルで小数 4 桁一致 ⇒ ⑥ は **ゼロ情報**（破壊）。
  B2 破壊条件: t 弾性（12→24.1 と 24.1→48 の両方）の bootstrap 95% 区間が **0.8 を含む**
     ⇒ H88-C は現データで判定不能 ⇒ c88 §8 実験 2（high）は走る前に零情報（破壊）。
  B3 破壊条件: w 格子の family-wise p（max|t|）> 0.05 ⇒ 格子上に帰無と区別できるセルは 1 つも無い（破壊）。
  B4 破壊条件: 密格子の逐次 t 弾性の符号が 1 回以上反転 ⇒ 「保存則」という呼称は不適（破壊）。
  いずれも c88 の null 判定（UNDECIDED）を覆さない。壊せるのは「新事実」「法則」「次の実験」の 3 つ。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c88b_result.md")

HMAX = 1440
NROLL = 2000
NBOOT = 2000
NSHIFT = 400
RNG = np.random.default_rng(8802)
WC88 = [6.0, 12.0, 24.1, 48.0]
WDENSE = [8.0, 10.0, 12.0, 14.0, 16.0, 20.0, 24.1, 28.0, 32.0, 40.0, 48.0]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_END = epoch(2026, 7, 1)

def p2(zv):
    return erfc(abs(zv) / sqrt(2.0))

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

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


def cellof(wsig):
    ENT, EXT, Y, KD, WB = chain_rolling(wsig * SIG)
    TSE = TS[ENT]
    s = TSE < T_END
    Y, KD, TSE = Y[s], KD[s], TSE[s]
    x = Y[1:] * Y[:-1]
    d = (TSE // 86400)[1:]
    se = se_day(x, d)
    return dict(w=wsig, Y=Y, x=x, day=d, n=len(x), m=float(x.mean()), se=se,
                t=float(x.mean() / se), time_rate=float((KD == 0).mean()))


say("# [REFUTE] cycle88 攻撃 B — 「約 2 倍 標本不足」と「t ∝ w^0.33」の情報量")
say("")
say("生成: %s ／ 事前固定は本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

C = {w: cellof(w) for w in WC88}
say("## 0. 再現（合格条件は docstring に事前印字）")
say("")
say("| w/σ₁ | n | m1 | c88 の m1 | 差 | se | t | c88 の t | TIME 率 |")
say("|---|---|---|---|---|---|---|---|---|")
C88M = {6.0: -0.00969, 12.0: 0.01634, 24.1: 0.04036, 48.0: 0.05235}
C88T = {6.0: -2.02, 12.0: 1.75, 24.1: 2.21, 48.0: 2.68}
for w in WC88:
    c = C[w]
    say("| %.1f | %d | %+.5f | %+.5f | %+.1e | %.5f | %+.2f | %+.2f | %.1f%% |"
        % (w, c["n"], c["m"], C88M[w], c["m"] - C88M[w], c["se"], c["t"], C88T[w],
           100 * c["time_rate"]))
say("")

# ---------------------------------------------------------------- B1 恒等式
say("## 1. ★T-B1: 「全ての w で約 2 倍 標本不足」= 「全ての w で |t| ≈ 2」の言い換え（恒等式）")
say("")
say("| w/σ₁ | t | **n_req/n = (2.8·se/m1)²** | **7.84/t²** | 一致 | c88 が書いた倍率 |")
say("|---|---|---|---|---|---|")
C88R = {6.0: 1.92, 12.0: 2.55, 24.1: 1.61, 48.0: 1.09}
allmatch = True
for w in WC88:
    c = C[w]
    a = (2.8 * c["se"] / c["m"]) ** 2
    b = 7.84 / c["t"] ** 2
    ok = abs(a - b) < 1e-4
    allmatch &= ok
    say("| %.1f | %+.2f | %.4f | %.4f | %s | %.2f× |"
        % (w, c["t"], a, b, "**完全一致**" if ok else "不一致", C88R[w]))
say("")
say("- **B1 判定: %s**（n_req/n ≡ 7.84/t² は代数恒等式。⑥ は §1⑤ の t 列の単位換算）"
    % ("**破壊 BROKEN = ゼロ情報**" if allmatch else "非破壊"))
say("")
say("### 1b. n_req には上側の区間が無い（|t| < 2.8 のセルでは +∞）")
say("")
say("n_req/n = 7.84/t² は t² の逆数なので、t の 95% 区間が 0 を跨ぐセルでは n_req の上限は発散する。")
say("")
say("| w/σ₁ | m1 95% 下限 | m1 95% 上限 | 0 を含む | **n_req/n の 95% 区間** |")
say("|---|---|---|---|---|")
for w in WC88:
    c = C[w]
    lo_ = c["m"] - 1.96 * c["se"]; hi_ = c["m"] + 1.96 * c["se"]
    cross = (lo_ <= 0.0 <= hi_)
    if cross:
        iv = "[%.2f, **+∞**)" % (7.84 / (abs(c["t"]) + 1.96) ** 2)
    else:
        iv = "[%.2f, %.2f]" % (7.84 / (abs(c["t"]) + 1.96) ** 2, 7.84 / (abs(c["t"]) - 1.96) ** 2)
    say("| %.1f | %+.5f | %+.5f | %s | %s |" % (w, lo_, hi_, "**はい**" if cross else "いいえ", iv))
say("")

# ---------------------------------------------------------------- B2 弾性の分解能
say("## 2. ★T-B2: 弾性（H88-C）の分解能 — 建玉日ブロック ブートストラップ %d draw" % NBOOT)
say("")
# 共通の日プールで同一 draw を全 w に適用
days_all = np.unique(np.concatenate([C[w]["day"] for w in WC88]))
D2I = {d: i for i, d in enumerate(days_all)}
IDXMAP = {w: np.array([D2I[d] for d in C[w]["day"]], dtype=np.int64) for w in WC88}
# 日→賭けインデックスの逆引き（高速化のため sort 済みのグループ）
GRP = {}
for w in WC88:
    o = np.argsort(IDXMAP[w], kind="mergesort")
    gi = IDXMAP[w][o]
    starts = np.searchsorted(gi, np.arange(len(days_all)), side="left")
    ends = np.searchsorted(gi, np.arange(len(days_all)), side="right")
    GRP[w] = (o, starts, ends)

ND = len(days_all)
CUMX = {}
for w in WC88:
    o, st, en = GRP[w]
    CUMX[w] = np.concatenate(([0.0], np.cumsum(C[w]["x"][o])))
BM = {w: np.empty(NBOOT) for w in WC88}
for b in range(NBOOT):
    pick = RNG.integers(0, ND, size=ND)
    for w in WC88:
        o, st, en = GRP[w]
        cnt = int((en - st)[pick].sum())
        if cnt == 0:
            BM[w][b] = np.nan; continue
        BM[w][b] = float((CUMX[w][en[pick]] - CUMX[w][st[pick]]).sum()) / cnt

say("| 区間 | 量 | 実測（点） | bootstrap 平均 | bootstrap sd | **95% 区間** | 0.8 を含む |")
say("|---|---|---|---|---|---|---|")
PAIRS = [(12.0, 24.1), (24.1, 48.0)]
B2 = {}
for (wa, wb) in PAIRS:
    lw = np.log(wb / wa)
    # m1 弾性
    ea = np.log(np.abs(BM[wb]) / np.abs(BM[wa])) / lw
    sgn = np.sign(BM[wa]) == np.sign(BM[wb])
    ea = np.where(sgn, ea, np.nan)
    # se 弾性（bootstrap 間でほぼ決定的なので点のみ）
    e_se = np.log(C[wb]["se"] / C[wa]["se"]) / lw
    # t 弾性 = m1 弾性 − se 弾性
    et = ea - e_se
    pt_m = np.log(abs(C[wb]["m"]) / abs(C[wa]["m"])) / lw
    pt_t = pt_m - e_se
    for nm, arr, pt in (("|m1| 弾性", ea, pt_m), ("t 弾性", et, pt_t)):
        v = arr[np.isfinite(arr)]
        ql, qh = (np.nanpercentile(v, [2.5, 97.5]) if len(v) > 20 else (np.nan, np.nan))
        inc = (ql <= 0.8 <= qh)
        if nm == "t 弾性":
            B2[(wa, wb)] = (ql, qh, inc, float(np.isfinite(arr).mean()))
        say("| %.0f→%.1f | %s | %+.2f | %+.2f | %.2f | **[%+.2f, %+.2f]** | %s |"
            % (wa, wb, nm, pt, float(np.nanmean(arr)), float(np.nanstd(arr, ddof=1)),
               ql, qh, "**はい**" if inc else "いいえ"))
    say("| %.0f→%.1f | se 弾性（決定的） | %+.2f | — | — | — | — |" % (wa, wb, e_se))
    say("| %.0f→%.1f | 符号が保たれた draw の割合 | %.1f%% | — | — | — | — |"
        % (wa, wb, 100 * float(np.isfinite(ea).mean())))
say("")
both_inc = all(B2[p][2] for p in PAIRS)
say("- **B2 判定: %s**（事前固定: 両区間が 0.8 を含めば H88-C は現データで判定不能）"
    % ("**破壊 BROKEN**" if both_inc else "非破壊"))
for p in PAIRS:
    ql, qh, inc, frac = B2[p]
    say("  - %.0f→%.1f: t 弾性 95%% = [%+.2f, %+.2f]（幅 %.2f）・符号保存 draw %.1f%%"
        % (p[0], p[1], ql, qh, qh - ql, 100 * frac))
say("")

# ---------------------------------------------------------------- B3 多重性
say("## 3. T-B3: w 格子の多重性 — 巡回シフト帰無を格子全体に同時適用（max_w |t|）")
say("")
MAXT = np.empty(NSHIFT)
TN = {w: np.empty(NSHIFT) for w in WC88}
for q in range(NSHIFT):
    row = []
    for w in WC88:
        Y = C[w]["Y"]
        off = int(RNG.integers(3, len(Y) - 3))
        Yr = np.roll(Y, off)
        xs = Y[1:] * Yr[:-1]
        se = se_day(xs, C[w]["day"])
        tt = xs.mean() / se if se > 0 else 0.0
        TN[w][q] = tt
        row.append(abs(tt))
    MAXT[q] = max(row)
obs_max = max(abs(C[w]["t"]) for w in WC88)
fw_p = float((MAXT >= obs_max).mean())
say("| w/σ₁ | 実測 t | 帰無 t 平均 | 帰無 t sd | 単独 p（帰無分布） |")
say("|---|---|---|---|---|")
for w in WC88:
    pv = float((np.abs(TN[w]) >= abs(C[w]["t"])).mean())
    say("| %.1f | %+.2f | %+.2f | %.2f | %.3f |"
        % (w, C[w]["t"], float(TN[w].mean()), float(TN[w].std(ddof=1)), pv))
say("")
say("- 実測 max_w |t| = **%.2f**（w/σ₁ = %.1f）／帰無 max_w |t| の平均 %.2f・95 分位 %.2f"
    % (obs_max, max(WC88, key=lambda w: abs(C[w]["t"])), MAXT.mean(),
       float(np.percentile(MAXT, 95))))
say("- **family-wise p = %.3f**（%d シフト draw）" % (fw_p, NSHIFT))
say("- **B3 判定: %s**（事前固定: FW p > 0.05 なら格子上に帰無と区別できるセルは無い）"
    % ("**破壊 BROKEN**" if fw_p > 0.05 else "非破壊"))
say("")

# ---------------------------------------------------------------- B4 密格子
say("## 4. ★T-B4: 密な w 格子（c88 §8 実験 3 を反証レーンが先に走らせる）")
say("")
CD = {}
for w in WDENSE:
    CD[w] = C[w] if w in C else cellof(w)
say("| w/σ₁ | n | TIME 率 | m1 | se | **t** | 逐次 \\|m1\\| 弾性 | 逐次 se 弾性 | **逐次 t 弾性** |")
say("|---|---|---|---|---|---|---|---|---|")
prev = None
ELAS = []
for w in WDENSE:
    c = CD[w]
    if prev is None:
        em = es = et = float("nan")
    else:
        lw = np.log(w / prev)
        if np.sign(c["m"]) == np.sign(CD[prev]["m"]):
            em = np.log(abs(c["m"]) / abs(CD[prev]["m"])) / lw
        else:
            em = float("nan")
        es = np.log(c["se"] / CD[prev]["se"]) / lw
        et = em - es
        ELAS.append(et)
    say("| %.1f | %d | %.1f%% | %+.5f | %.5f | **%+.2f** | %s | %+.2f | %s |"
        % (w, c["n"], 100 * c["time_rate"], c["m"], c["se"], c["t"],
           ("%+.2f" % em) if np.isfinite(em) else "符号反転",
           es if np.isfinite(es) else float("nan"),
           ("**%+.2f**" % et) if np.isfinite(et) else "—"))
    prev = w
say("")
fin = [e for e in ELAS if np.isfinite(e)]
flips = sum(1 for a, b in zip(fin[:-1], fin[1:]) if a * b < 0)
say("- 逐次 t 弾性（有限 %d 本）: 最小 **%+.2f** / 最大 **%+.2f** / 中位 %+.2f / 符号反転 **%d 回**"
    % (len(fin), min(fin), max(fin), float(np.median(fin)), flips))
say("- 0.8 を超えた逐次区間 = **%d / %d 本**" % (sum(1 for e in fin if e > 0.8), len(fin)))
say("- **B4 判定: %s**（事前固定: 符号反転 1 回以上で「保存則」の呼称は不適）"
    % ("**破壊 BROKEN**" if flips >= 1 else "非破壊"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
