# -*- coding: utf-8 -*-
"""
[rf140c] T3: c140 §3(b)・方法論 471「最小 p = 2^(-w) ⇒ α=0.10 では w<4 は
効果がどれほど大きくても棄却できない」を壊す。
事前固定: data/rf140_prereg.md B3

2 本の攻撃:
 (1) 床の式は**悉皆列挙**の命題。実装は B=400 の MC で p̂=(X+1)/(B+1), X~Bin(B,2^-w)。
     下振れで α を割る ⇒ 「棄却できない」は実装としては偽。漏れ率を厳密二項で出す。
 (2) 申し送り #2「原子の値は縮退しないから床の式は近似」を検査する。
     窓内が全て正なら obs は 2^w 個の原子の**一意の最大値** ⇒ 床は厳密に 2^(-w)（近似ではない）。

読取のみ・発注ゼロ・MT5 非接続・書込は AUREL_RESEARCH/data のみ。
"""
import os, sys, json, time, math, itertools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
ALPHA = 0.10
t0 = time.time()


def lane_days(tag, fn):
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    R, DAYS = o["R"], o["DAY"]
    ok = np.isfinite(R); R, DAYS = R[ok], DAYS[ok]
    tdays = sorted(set(DAYS.tolist())); idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAYS], int); K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    return dict(tag=tag, n=len(R), K=K, S=S, nd=nd, tdays=tdays,
                N=float(np.sqrt((S ** 2).sum())))


L = lane_days("M5", "setup_ledger.jsonl")
print(f"[G0] M5 n={L['n']} K={L['K']} N={L['N']:.4f}")

# ---------------- (2) 原子の縮退（申し送り #2） ----------------
print("\n=== (2) 原子の値は縮退するか（申し送り #2） ===")
rng = np.random.default_rng(SEED)
DEG = {}
for w in (3, 4, 5, 6):
    # 実データの大きさをそのまま使う（位置を 200 通り試す）
    ndist, nall, unique_max = [], [], 0
    for _ in range(200):
        p = int(rng.integers(0, L["K"] - w + 1))
        v = L["S"][p:p + w].copy()
        # 「効果が無限大」の世界 = 窓内を全て正にする（符号のみ反転・大きさは実データ）
        v = np.abs(v)
        sums = np.array([float(np.dot(s, v)) for s in itertools.product((1.0, -1.0), repeat=w)])
        obs = float(v.sum())
        ndist.append(len(np.unique(np.round(sums, 10))))
        nall.append(2 ** w)
        if int((sums >= obs - 1e-12).sum()) == 1:
            unique_max += 1
    DEG[w] = dict(mean_distinct=float(np.mean(ndist)), atoms=2 ** w,
                  frac_obs_unique_max=unique_max / 200.0,
                  exact_floor=2.0 ** (-w))
    print(f"  w={w}: 相異なる原子値 {np.mean(ndist):.2f}/{2**w} | "
          f"obs が一意の最大 = {unique_max/200.0:.3f} | 厳密な床 = {2.0**(-w):.4f}")

# ---------------- (1) MC 漏れ（厳密二項） ----------------
print("\n=== (1) 実装（B=400 MC）の漏れ率: P(p̂ < α)  —— 窓内全正（効果∞）の下で ===")


def binom_cdf(k, n, p):
    """P(X <= k)・対数で安定に"""
    if k < 0:
        return 0.0
    k = min(k, n)
    s = 0.0
    lq = math.log1p(-p) if p < 1 else -math.inf
    lp = math.log(p)
    for i in range(k + 1):
        lc = math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
        s += math.exp(lc + i * lp + (n - i) * lq)
    return s


LEAK = {}
for B in (400, 600, 2000, 10000):
    row = {}
    for w in range(1, 8):
        p0 = 2.0 ** (-w)
        # p̂ = (X+1)/(B+1) < α  <=>  X < α(B+1) - 1
        kmax = math.ceil(ALPHA * (B + 1) - 1) - 1
        leak = binom_cdf(kmax, B, p0)
        row[w] = dict(floor=p0, kmax=kmax, leak=leak,
                      can_reject_exhaustive=(p0 < ALPHA))
    LEAK[B] = row
    s = "  ".join(f"w={w}:{row[w]['leak']:.4f}" for w in range(1, 7))
    print(f"  B={B:5d}  {s}")

# 実測で裏を取る（B=400・M=4000・実データの大きさ）
print("\n  [実測] B=400 の MC を 4000 回走らせて漏れを数える（窓内全正）")
EMP = {}
rng2 = np.random.default_rng(SEED + 3)
for w in (2, 3, 4, 5):
    rej = 0; M = 4000
    for _ in range(M):
        p = int(rng2.integers(0, L["K"] - w + 1))
        Sh = L["S"].copy()
        Sh[p:p + w] = np.abs(Sh[p:p + w]) * 50.0     # 効果∞（窓内を巨大な正に）
        mask = np.zeros(L["K"], bool); mask[p:p + w] = True
        N = float(np.sqrt((Sh ** 2).sum()))
        eps = rng2.integers(0, 2, size=(400, L["K"])) * 2 - 1
        nul = (eps * Sh[None, :])[:, mask].sum(axis=1) / N
        obs = Sh[mask].sum() / N
        if (np.sum(nul >= obs) + 1.0) / 401.0 < ALPHA:
            rej += 1
    EMP[w] = dict(M=M, rate=rej / M, predicted=LEAK[400][w]["leak"])
    print(f"    w={w}: 実測棄却率 {rej/M:.4f} vs 厳密二項の予測 {LEAK[400][w]['leak']:.4f}")

leak3 = LEAK[400][3]["leak"]
T3_verdict = ("BROKEN(実装のMC漏れ)" if leak3 > 0.01 else "SURVIVED")
print(f"\n  => w=3（2^-3=0.125 > α）での実装漏れ率 {leak3:.4f} -> 471 の絶対命題 = {T3_verdict}")
print(f"     prereg の B=600 なら {LEAK[600][3]['leak']:.4f}（＝ B を 600→400 に落とした逸脱が漏れを "
      f"{LEAK[400][3]['leak']/max(LEAK[600][3]['leak'],1e-12):.2f} 倍にした）")

out = dict(meta=dict(freeze=FREEZE, seed=SEED, alpha=ALPHA, secs=round(time.time() - t0, 1)),
           lane=dict(n=L["n"], K=L["K"], N=L["N"]),
           degeneracy=DEG, leak_exact={str(b): {str(w): v for w, v in r.items()} for b, r in LEAK.items()},
           leak_empirical={str(k): v for k, v in EMP.items()},
           verdict=dict(T3=T3_verdict, leak_w3_B400=leak3, leak_w3_B600=LEAK[600][3]["leak"]))
with open(os.path.join(DATA, "rf140c_floor_leak.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {time.time()-t0:.1f}s -> data/rf140c_floor_leak.json")
