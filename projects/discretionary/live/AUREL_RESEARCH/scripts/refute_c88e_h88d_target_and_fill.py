# -*- coding: utf-8 -*-
"""
[REFUTE] cycle88 — 攻撃 E: H88-D（符号反転点）の標的は存在するか ＋ 残った約定監査 2 件
=====================================================================================
攻撃 D の T-D2 表（在/外 × 密格子 12 点）が、c88 §8 実験 1 の前提を直撃した。
c88 §1⑤/§3 の主張: 「**m1 の符号は w/σ₁ ∈ (6, 12) で反転する**」（= H88-D）。
c88 §8 はこれを **次サイクル第一候補（high・30 s）** に指名し、
「sd(u)=sqrt(−Cov_lag1) から反転点を σ₁ 単位で予測して (6,12) 区間と突合する」と書いた。
ところが D の表では **外窓（2021-01-01..2026-07-01）の 12 点すべてが正**（w=6 でも t +0.72）。
符号反転は在窓（2010-2020）にしか無い。

標的 1 (T-E1・本命) = **H88-D の標的（「反転点」という量）が外窓に存在しない**
  事前固定の破壊条件（両方を満たしたら BROKEN）:
    E1-a 外窓の w 順の密格子で **符号反転が 0 回**
    E1-b w/σ₁=6 の 在 vs 外 の m1 差が **|t_diff| ≥ 2.0**（独立 2 窓・se は建玉日クラスタ）
  補助診断（判定には使わない・記述のみ）: 等本数 6 ブロックでの w=6 の m1、各窓で符号が
    初めて正に変わる w、小 w の負号の多重性（D の調整 p 0.185 を再掲）。

標的 2 (T-E2) = 約定監査の最後の穴（C の §5 で「ask 側の接触は未検証」と残した項目）
  bid の高安で ±w の接触を判定しているが、往復のどちらかの脚は ask で約定する。
  検定 = 片側バリアだけ スプレッド 0.16 USD ぶん遠くに置く（両方向）＋ 両側 0.08 広げる。
  事前固定の破壊条件: 主幾何で |Δm1| ≥ 25% または符号反転。

標的 3 (T-E3) = hmax=1440 という規約の恣意性
  検定 = hmax ∈ {720, 1440, 2880, 5760, 無制限} を主幾何で。
  事前固定の破壊条件: |Δm1| ≥ 25% または符号反転。

[母数・幾何] c88 と逐語同一。
"""
import os, time
import numpy as np
from datetime import datetime, timezone
from math import sqrt

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
OUT = os.path.join(BASE, "data", "refute_c88e_result.md")

HMAX = 1440
NROLL = 2000
SPREAD = 0.16
WDENSE = [6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 20.0, 24.1, 28.0, 32.0, 40.0, 48.0]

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


def chain_rolling(wvec, hmax=HMAX, i0=NROLL, du=0.0, dd=0.0):
    """du/dd = 上/下バリアを USD で外側へずらす量（約定模型の検定用）。"""
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8); ww = np.empty(cap)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w + du; dn = P - w - dd; end = min(i + 1 + hmax, n)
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


def cellof(wsig, hmax=HMAX, du=0.0, dd=0.0):
    ENT, EXT, Y, KD, WB = chain_rolling(wsig * SIG, hmax=hmax, du=du, dd=dd)
    TSE = TS[ENT]
    s = TSE < T_END
    Y, KD, TSE = Y[s], KD[s], TSE[s]
    x = Y[1:] * Y[:-1]
    d = (TSE // 86400)[1:]
    tt = TSE[1:]
    out = dict(w=wsig, x=x, day=d, tse=tt, n=len(x), m=float(x.mean()),
               se=se_day(x, d), time_rate=float((KD == 0).mean()))
    out["t"] = out["m"] / out["se"]
    for nm, mk in (("is", tt < T_OOS), ("os", tt >= T_OOS)):
        xx = x[mk]
        se = se_day(xx, d[mk])
        out[nm] = dict(n=len(xx), m=float(xx.mean()), se=se, t=float(xx.mean() / se))
    return out


say("# [REFUTE] cycle88 攻撃 E — H88-D の標的は存在するか ＋ 約定監査の残り 2 件")
say("")
say("生成: %s ／ 事前固定は本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- T-E1
say("## 1. ★T-E1（本命）: c88 §8 実験 1（H88-D・次サイクル第一候補）の標的は外窓に存在するか")
say("")
C = {w: cellof(w) for w in WDENSE}
say("| w/σ₁ | 全体 m1 (t) | **在 m1 (t)** | **外 m1 (t)** | 在→外 差 t_diff |")
say("|---|---|---|---|---|")
for w in WDENSE:
    c = C[w]; a = c["is"]; b = c["os"]
    td = (b["m"] - a["m"]) / sqrt(a["se"] ** 2 + b["se"] ** 2)
    say("| %.1f | %+.5f (%+.2f) | **%+.5f (%+.2f)** | **%+.5f (%+.2f)** | %+.2f |"
        % (w, c["m"], c["t"], a["m"], a["t"], b["m"], b["t"], td))
say("")
sgn_is = [np.sign(C[w]["is"]["m"]) for w in WDENSE]
sgn_os = [np.sign(C[w]["os"]["m"]) for w in WDENSE]
flip_is = sum(1 for a, b in zip(sgn_is[:-1], sgn_is[1:]) if a != b)
flip_os = sum(1 for a, b in zip(sgn_os[:-1], sgn_os[1:]) if a != b)
neg_os = [w for w in WDENSE if C[w]["os"]["m"] < 0]
neg_is = [w for w in WDENSE if C[w]["is"]["m"] < 0]
say("- 在窓: 負の w = %s ／ w 順の符号反転 **%d 回**"
    % (("、".join("%.0f" % w for w in neg_is) if neg_is else "なし"), flip_is))
say("- **外窓: 負の w = %s ／ w 順の符号反転 %d 回**"
    % (("、".join("%.0f" % w for w in neg_os) if neg_os else "**なし（12/12 が正）**"), flip_os))
c6 = C[6.0]
td6 = (c6["os"]["m"] - c6["is"]["m"]) / sqrt(c6["is"]["se"] ** 2 + c6["os"]["se"] ** 2)
say("- w/σ₁=6: 在 m1 **%+.5f**（t %+.2f・n %d）vs 外 m1 **%+.5f**（t %+.2f・n %d）→ **t_diff %+.2f**"
    % (c6["is"]["m"], c6["is"]["t"], c6["is"]["n"], c6["os"]["m"], c6["os"]["t"],
       c6["os"]["n"], td6))
e1a = (flip_os == 0)
e1b = (abs(td6) >= 2.0)
say("")
say("- E1-a（外窓の符号反転 0 回）= **%s** ／ E1-b（w=6 の t_diff ≥ 2）= **%s**（%+.2f）"
    % ("成立" if e1a else "不成立", "成立" if e1b else "不成立", td6))
say("- **T-E1 判定: %s**" % ("**破壊 BROKEN**" if (e1a and e1b) else "非破壊"))
say("")
say("### 1b. 補助診断（判定には使わない・記述のみ）")
say("")
b6 = C[6.0]
edges = np.linspace(0, b6["n"], 7).astype(int)
say("| w/σ₁=6 の等本数 6 ブロック | n | m1 | t |")
say("|---|---|---|---|")
for q in range(6):
    sl = slice(edges[q], edges[q + 1])
    xx = b6["x"][sl]; dd = b6["day"][sl]
    se = se_day(xx, dd)
    say("| B%d | %d | %+.5f | %+.2f |" % (q + 1, len(xx), xx.mean(), xx.mean() / se))
say("")
say("- 小 w の負号の多重性: 攻撃 D の step-down 調整 p は w=6 で **0.185**・w=8 で **0.599**")
say("  ＝ **「小 w で負」は 12 点格子の多重性を通すと有意でない**（D §3 の下側 片側 FW p 0.190 と整合）。")
say("")

# ---------------------------------------------------------------- T-E2
say("## 2. T-E2: 約定監査の残り — ask 側の接触（bid 高安で ±w を判定している）")
say("")
say("スプレッド = %.2f USD（c78 §4 の固定幅）。片側バリアだけ外側へずらす＝ ask 約定の分だけ接触が遅れる模型。" % SPREAD)
say("")
base = C[24.1]
say("| 模型 | du | dd | 賭け n | TIME 率 | m1 | se | t | c88 比 |")
say("|---|---|---|---|---|---|---|---|---|")
say("| c88（bid 対称） | 0.00 | 0.00 | %d | %.1f%% | %+.5f | %.5f | %+.2f | 1.00× |"
    % (base["n"] + 1, 100 * base["time_rate"], base["m"], base["se"], base["t"]))
E2 = []
for nm, du, dd in (("上だけ +spread", SPREAD, 0.0),
                   ("下だけ +spread", 0.0, SPREAD),
                   ("両側 +spread/2", SPREAD / 2, SPREAD / 2)):
    r = cellof(24.1, du=du, dd=dd)
    E2.append(r["m"] / base["m"])
    say("| %s | %.2f | %.2f | %d | %.1f%% | **%+.5f** | %.5f | **%+.2f** | **%.2f×** |"
        % (nm, du, dd, r["n"] + 1, 100 * r["time_rate"], r["m"], r["se"], r["t"],
           r["m"] / base["m"]))
say("")
worst2 = max(abs(v - 1.0) for v in E2)
say("- 最大の相対変化 = **%.1f%%**・符号 %s"
    % (100 * worst2, "不変" if all(v > 0 for v in E2) else "**反転**"))
say("- **T-E2 判定: %s**（事前固定: 25%% 以上 または 符号反転で破壊）"
    % ("**破壊 BROKEN**" if (worst2 >= 0.25 or any(v <= 0 for v in E2)) else "非破壊"))
say("")

# ---------------------------------------------------------------- T-E3
say("## 3. T-E3: hmax=1440 という規約の恣意性")
say("")
say("| hmax | 賭け n | TIME 率 | m1 | se | t | c88 比 |")
say("|---|---|---|---|---|---|---|")
E3 = []
for h in (720, 1440, 2880, 5760, n):
    r = cellof(24.1, hmax=h)
    E3.append(r["m"] / base["m"])
    say("| %s | %d | %.1f%% | %+.5f | %.5f | %+.2f | %.2f× |"
        % ("無制限" if h == n else str(h), r["n"] + 1, 100 * r["time_rate"],
           r["m"], r["se"], r["t"], r["m"] / base["m"]))
say("")
worst3 = max(abs(v - 1.0) for v in E3)
say("- 最大の相対変化 = **%.1f%%**・符号 %s"
    % (100 * worst3, "不変" if all(v > 0 for v in E3) else "**反転**"))
say("- **T-E3 判定: %s**（事前固定: 25%% 以上 または 符号反転で破壊）"
    % ("**破壊 BROKEN**" if (worst3 >= 0.25 or any(v <= 0 for v in E3)) else "非破壊"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
