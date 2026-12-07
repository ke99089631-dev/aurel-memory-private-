# -*- coding: utf-8 -*-
"""
cycle88c (2026-12-07) — 自分の結論に対する最も重大な反証を**コードで**（憲章 4 条 / 補遺 C）
=====================================================================================
c88b §4 の w 格子で m1 は w と共に増え（−0.0097 → +0.0163 → +0.0404 → +0.0524）、
**最大の m1 は TIME 打切り率が最大のセル（w/σ₁=48・TIME 39.6%）で出た**。
TIME の払い出しは y = (close_exit − P)/w の**端数**であり、±1 のバリア決着とは別の量。
端数は「直前の賭けの方向に伸びかけたまま時間切れ」のとき同符号になりやすいので、
**m1 > 0 は打切り規約の人工物**かもしれない。これが本サイクルの結論に対する最強の反証。

事前固定（走る前）
  C1: 各 w で、**ペアの両脚が ±1 のバリア決着（kd ∈ {1,2}）である賭けだけ**で m1 を測り直す。
      予想（反証が当たる側）= 打切りを除くと m1 が半分以下になるか符号が消える。
      予想（反証が外れる側）= m1 はほぼ不変（低下 ≤ 25%）。
  C2: 逆に **TIME を含むペアだけ**で m1 を測り、純粋な寄与を分離する。
  C3: c88 の主表（在/外 × 三分位）も打切り除去で再計算し、H88-A の判定が動くか確認。
  C4: tie 規約（両側接触 → y=−1 の保守）の寄与: tie を除いた m1 も印字（c84/c85 の衛生）。
判定: C1 で低下 ≤ 25% かつ符号不変なら「反証は外れ（m1 は打切りの人工物ではない）」。
データ: 既存 npz と既存 CSV のみ・新規 scan なし。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
ERC = os.path.join(BASE, "data", "macro", "XAU_daily_er.csv")
OUT = os.path.join(BASE, "data", "c88c_time_censoring_counter.md")
C_FIX = 0.16; HMAX = 1440; NROLL = 2000; DELTA = 0.05761
RNG = np.random.default_rng(8803)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)
def epoch(y, m, d): return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
T_OOS = epoch(2021, 1, 1); T_END = epoch(2026, 7, 1)

z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi, lo, cl = (z[k].astype(np.float64) for k in ("high", "low", "close"))
keep = np.zeros(len(ts_all), dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl) != 0.0)
idx = np.flatnonzero(keep)
TS, HI, LO, CL = ts_all[idx], hi[idx], lo[idx], cl[idx]
n = len(CL)
absd = np.abs(np.diff(CL)); cum = np.concatenate(([0.0], np.cumsum(absd)))
SIG = np.full(n, np.nan); kk = np.arange(NROLL, n)
SIG[kk] = 1.2533 * (cum[kk] - cum[kk - NROLL]) / NROLL

def chain_rolling(mult, hmax=HMAX, i0=NROLL):
    wvec = mult * SIG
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
                if bu[t] and bl[t]: yv = -1.0; kd_ = 2
                else: yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; ww[kc] = w; kc += 1
        i = hit
        if i >= n - 1: break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc], ww[:kc]

def se_day(x, day):
    u, inv = np.unique(day, return_inverse=True)
    s = np.bincount(inv, weights=x - x.mean(), minlength=len(u))
    return float(np.sqrt((s ** 2).sum()) / len(x))

def stat(x, d):
    if len(x) < 40: return None
    mu = float(x.mean()); se = se_day(x, d)
    return mu, se, (mu / se if se > 0 else 0.0), len(x)

raw = np.genfromtxt(ERC, delimiter=",", names=True)
mk_ = raw["known"].astype(np.int64); me_ = raw["er20"].astype(np.float64)
ok = np.isfinite(me_); mk_, me_ = mk_[ok], me_[ok]
srt = np.argsort(mk_, kind="mergesort"); mk_, me_ = mk_[srt], me_[srt]
def meter_at(tsv):
    pos = np.searchsorted(mk_, tsv, side="right") - 1
    out = np.full(len(tsv), np.nan); g = pos >= 0; out[g] = me_[pos[g]]; return out

say("# cycle88c — 最も重大な反証を コードで: m1 > 0 は hmax 打切り（TIME の端数払い出し）の人工物か")
say("")
say("生成: %s ／ 事前固定は docstring（C1 の予想を走る前に両側で書いた）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 1. C1/C2 — w 格子で「両脚がバリア決着」のみ vs 「TIME を含むペア」")
say("")
say("| w/σ₁ | 全ペア n | 全 m1 | t | バリアのみ n | **m1** | t | 低下 | TIME 含む n | m1 | t |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
GR = [6.0, 12.0, 24.1, 48.0]
C1 = {}
for g in GR:
    e2, x2, y2, k2, w2 = chain_rolling(g)
    t2 = TS[e2]; s2 = t2 < T_END
    e2, x2, y2, k2, w2, t2 = e2[s2], x2[s2], y2[s2], k2[s2], w2[s2], t2[s2]
    d2 = (t2 // 86400)[1:]
    X = y2[1:] * y2[:-1]
    bar = (k2[1:] != 0) & (k2[:-1] != 0)
    a = stat(X, d2); b = stat(X[bar], d2[bar]); c = stat(X[~bar], d2[~bar])
    C1[g] = (a, b)
    def f(v): return ("%+.5f | %+.2f" % (v[0], v[2])) if v else "— | —"
    drop = ("%.0f%%" % (100 * (1 - b[0] / a[0])) ) if (a and b and a[0] != 0) else "—"
    say("| %.1f | %d | %s | %d | **%+.5f** | %+.2f | %s | %d | %s |"
        % (g, a[3], f(a), (b[3] if b else 0), (b[0] if b else float('nan')),
           (b[2] if b else float('nan')), drop, (c[3] if c else 0), f(c)))
say("")
say("## 2. C4 — tie 規約（両側接触 → y=−1）の寄与")
say("")
say("| w/σ₁ | tie を含むペア n | tie 除去後 n | m1（tie 除去） | t |")
say("|---|---|---|---|---|")
for g in GR:
    e2, x2, y2, k2, w2 = chain_rolling(g)
    t2 = TS[e2]; s2 = t2 < T_END
    e2, x2, y2, k2, w2, t2 = e2[s2], x2[s2], y2[s2], k2[s2], w2[s2], t2[s2]
    d2 = (t2 // 86400)[1:]
    X = y2[1:] * y2[:-1]
    notie = (k2[1:] != 2) & (k2[:-1] != 2)
    v = stat(X[notie], d2[notie])
    say("| %.1f | %d | %d | %+.5f | %+.2f |"
        % (g, int((~notie).sum()), v[3], v[0], v[2]))
say("")
say("## 3. C3 — c88 の主表（在/外 × ER 三分位）を「バリア決着のみ」で再計算（H88-A の判定が動くか）")
say("")
ENT, EXT, Y, KD, WB = chain_rolling(24.1)
TSE = TS[ENT]; s = TSE < T_END
ENT, EXT, Y, KD, WB, TSE = ENT[s], EXT[s], Y[s], KD[s], WB[s], TSE[s]
NB = len(Y); DAY = TSE // 86400; ER = meter_at(TSE)
IS = TSE < T_OOS; OS = ~IS
cut = np.nanpercentile(ER[IS][np.isfinite(ER[IS])], [100 / 3, 200 / 3])
BAND = np.full(NB, -1); fin = np.isfinite(ER)
BAND[fin & (ER <= cut[0])] = 0
BAND[fin & (ER > cut[0]) & (ER <= cut[1])] = 1
BAND[fin & (ER > cut[1])] = 2
BN = ["LOW (ER 低)", "MID", "HIGH (ER 高)"]
ti = np.arange(1, NB)
X = Y[ti] * Y[ti - 1]; dy = DAY[ti]; bd = BAND[ti]
bar = (KD[ti] != 0) & (KD[ti - 1] != 0)
say("| セル | 全 n | 全 m1 | t | バリアのみ n | m1 | t | MDE 2.8·se |")
say("|---|---|---|---|---|---|---|---|")
R2 = {}
for wn, wm in (("在", IS[ti]), ("外", OS[ti])):
    for b in range(3):
        m = wm & (bd == b)
        a = stat(X[m], dy[m]); q = stat(X[m & bar], dy[m & bar])
        R2["%s %d" % (wn, b)] = q
        say("| %s %s | %d | %+.5f | %+.2f | %d | %+.5f | %+.2f | %.5f |"
            % (wn, BN[b], a[3], a[0], a[2], q[3], q[0], q[2], 2.8 * q[1]))
    m = wm & (bd >= 0)
    a = stat(X[m], dy[m]); q = stat(X[m & bar], dy[m & bar])
    say("| %s 全体 | %d | %+.5f | %+.2f | %d | %+.5f | %+.2f | %.5f |"
        % (wn, a[3], a[0], a[2], q[3], q[0], q[2], 2.8 * q[1]))
say("")
isb = [R2["在 %d" % b][0] for b in range(3)]
bstar = int(np.argmax(isb))
o = R2["外 %d" % bstar]
say("- バリアのみで在の argmax = **%s**（在 m1 %+.5f）→ 外 m1 %+.5f・t %+.2f"
    % (BN[bstar], isb[bstar], o[0], o[2]))
say("- c88 の判定規則をそのまま当てると: (a) 外 t ≥ 2 → **%s** ／ (b) 外 m1 ≥ 0.5×在 → **%s** ⇒ **H88-A = %s**"
    % ("PASS" if o[2] >= 2.0 else "FAIL", "PASS" if o[0] >= 0.5 * isb[bstar] else "FAIL",
       "PASS" if (o[2] >= 2.0 and o[0] >= 0.5 * isb[bstar]) else "FAIL"))
say("")
a24 = C1[24.1][0]; b24 = C1[24.1][1]
dropped = 100 * (1 - b24[0] / a24[0])
say("## 4. 判定（事前固定の機械的な当てはめ）")
say("")
say("- w/σ₁=24.1（主幾何）: 全ペア m1 %+.5f（t %+.2f）→ バリアのみ **%+.5f（t %+.2f）**・低下 **%.0f%%**"
    % (a24[0], a24[2], b24[0], b24[2], dropped))
say("- 事前の規則「低下 ≤ 25%% かつ符号不変なら反証は外れ」→ **%s**"
    % ("反証は外れ（m1 は打切りの人工物ではない）" if (dropped <= 25 and b24[0] > 0)
       else "反証が当たる（m1 は打切り規約に依存）"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
