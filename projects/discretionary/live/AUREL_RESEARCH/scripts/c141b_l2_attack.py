# -*- coding: utf-8 -*-
"""
[c141b] ★最も重大な反証 — 「L2（日次検出本数）が S_d と負相関」は
        レジームか、それとも既知の日内順序効果（c136/c137 の ORD/P チャネル）の日次集計か。

事前固定 data/c141_prereg.md §5 の A1〜A3 に加え、P1 の HIT が L1 ではなく L2 に出たため
「HIT の中身を壊す」攻撃を同一サイクル内で追加する（結果を見てから設計したので、
これは確証ではなく反証専用であり、新しい主張の根拠には使わない）。

読取のみ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, rankdata, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
B = 20000
ALPHA_B = 0.10 / 7
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "note": "post-hoc refutation of the P1 HIT (L2)"}


def zc(x):
    x = np.asarray(x, float) - np.mean(x)
    s = np.sqrt((x * x).sum())
    return x / s if s > 0 else x * 0.0


def perm_p(lab, y, rng, two=True):
    m = np.isfinite(lab) & np.isfinite(y)
    L, Y = lab[m], y[m]
    k = len(L)
    if k < 8:
        return None
    rl, ry = zc(rankdata(L)), zc(rankdata(Y))
    base = rankdata(np.arange(k, dtype=float))
    null = np.empty(B)
    for i in range(B):
        null[i] = zc(rng.permutation(base)) @ ry
    obs = float(rl @ ry)
    p = ((np.sum(np.abs(null) >= abs(obs)) if two else np.sum(null >= obs)) + 1.0) / (B + 1.0)
    return dict(rho=obs, p=float(p), k=k)


for tag, fn in LANES:
    rng = np.random.default_rng(SEED + 31)
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R, DAY, ORD = o["R"][ok], o["DAY"][ok], o["ORD"][ok]
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    tdays = sorted(set(DAY.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAY], int)
    K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    L2 = np.array([float(len(byday.get(d, []))) for d in tdays])
    mR = S / nd
    conv = nd / L2

    res = {"tag": tag, "K": K, "n": len(R)}

    # ---- (a) 機械性の確認: 本数チャネルの素の相関
    res["a_mechanics"] = dict(
        rho_L2_nd=float(spearman(L2, nd)),
        rho_nd_S=float(spearman(nd, S)),
        rho_L2_S=float(spearman(L2, S)),
        rho_L2_meanR=float(spearman(L2, mR)),
        rho_L2_conv=float(spearman(L2, conv)),
    )

    # ---- (b) 日次平均 R（本数で割る＝「多いほど合計が伸びる」機械効果を消す）
    res["b_meanR"] = perm_p(L2, mR, np.random.default_rng(SEED + 41))

    # ---- (c) ★決定的: その日の「1 本目の建玉だけ」で測る（日内順序効果を構造的に排除）
    first = {}
    for i in range(len(R)):
        d = DAY[i]
        if d not in first or ORD[i] < first[d][0]:
            first[d] = (ORD[i], R[i])
    Rf = np.array([first[d][1] for d in tdays])
    res["c_first_only"] = perm_p(L2, Rf, np.random.default_rng(SEED + 51))
    res["c_first_only"]["mean_R_first"] = float(Rf.mean())

    # ---- (d) 日内順序効果そのもの（c136/c137 の ORD チャネルを本レーンで再測）
    res["d_ord_effect"] = dict(
        rho_ORD_R=float(spearman(ORD.astype(float), R)),
        meanR_by_ord={str(k): [int((ORD == k).sum()), float(R[ORD == k].mean())]
                      for k in range(0, 5) if (ORD == k).sum() > 0},
        meanR_ord_ge5=([int((ORD >= 5).sum()), float(R[ORD >= 5].mean())]
                       if (ORD >= 5).sum() else None),
    )

    # ---- (e) 日内順序を固定した層内検定: ORD==0 の建玉だけを日次平均にしても残るか（c と同義の別実装）
    m0 = ORD == 0
    S0 = np.zeros(K); n0 = np.zeros(K)
    np.add.at(S0, g[m0], R[m0]); np.add.at(n0, g[m0], 1.0)
    mR0 = np.where(n0 > 0, S0 / np.maximum(n0, 1), np.nan)
    res["e_ord0_meanR"] = perm_p(L2, mR0, np.random.default_rng(SEED + 61))

    # ---- (f) 後続建玉を落とした「残り」が全部: ORD>=1 の日次平均
    m1 = ORD >= 1
    S1 = np.zeros(K); n1 = np.zeros(K)
    np.add.at(S1, g[m1], R[m1]); np.add.at(n1, g[m1], 1.0)
    mR1 = np.where(n1 > 0, S1 / np.maximum(n1, 1), np.nan)
    res["f_ord1plus_meanR"] = perm_p(L2, mR1, np.random.default_rng(SEED + 71))

    OUT[tag] = res
    print(f"--- {tag}  K={K} n={len(R)}")
    for k, v in res["a_mechanics"].items():
        print(f"   (a) {k:14s} = {v:+.4f}")
    for key in ("b_meanR", "c_first_only", "e_ord0_meanR", "f_ord1plus_meanR"):
        v = res[key]
        if v:
            print(f"   ({key[0]}) {key:16s} rho={v['rho']:+.4f} p={v['p']:.4f} k={v['k']} "
                  f"HIT={v['p'] < ALPHA_B}")
    print(f"   (d) rho(ORD,R) = {res['d_ord_effect']['rho_ORD_R']:+.4f}  "
          f"meanR by ORD: {res['d_ord_effect']['meanR_by_ord']}  "
          f">=5: {res['d_ord_effect']['meanR_ord_ge5']}")

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c141b_l2_attack.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
