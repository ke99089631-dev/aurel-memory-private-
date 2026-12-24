# -*- coding: utf-8 -*-
"""
[rf141c] ★事後診断の続き — rf141b B4 の「M5 の L2 効果は多忙日 29 日にしか無い」に p を付ける。
  (1) 上位 n_d 層 (k=29) と 下位 2 層 (k=42) で別々に置換 p。
  (2) レンジ切断の対照: 「ランダムに 29 日落とす」と「n_d 上位 29 日を落とす」の |rho| 減衰を比較。
反証専用・新しい主張の根拠にしない。読取のみ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
RF_SEED = 20261226
B = 20000
T0 = time.time()
OUT = {"freeze": FREEZE, "seed": RF_SEED, "B": B, "note": "POST-HOC only"}
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def perm_p(x, y, rng, B=B):
    m = np.isfinite(x) & np.isfinite(y)
    X, Y = x[m], y[m]
    k = len(X)
    obs = spearman(X, Y)
    null = np.empty(B)
    for i in range(B):
        null[i] = spearman(rng.permutation(X), Y)
    return dict(k=k, rho=float(obs), p=float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)))


for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    DAY = o["DAY"][ok]; R = o["R"][ok]
    tdays = sorted(set(DAY.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAY], int)
    K = len(tdays)
    nd = np.zeros(K); S = np.zeros(K)
    np.add.at(nd, g, 1.0); np.add.at(S, g, R)
    mR = S / nd
    L2 = np.array([float(len(byday.get(d, []))) for d in tdays])
    q = np.percentile(nd, [100 / 3, 200 / 3])
    ter = np.digitize(nd, q)
    top = ter == 2
    res = dict(K=K, nd_cut=[float(q[0]), float(q[1])], n_top=int(top.sum()), n_rest=int((~top).sum()))

    rng = np.random.default_rng(RF_SEED + 2001)
    res["full_S"] = perm_p(L2, S, rng)
    res["full_m"] = perm_p(L2, mR, rng)
    res["top_S"] = perm_p(L2[top], S[top], rng)
    res["top_m"] = perm_p(L2[top], mR[top], rng)
    res["rest_S"] = perm_p(L2[~top], S[~top], rng)
    res["rest_m"] = perm_p(L2[~top], mR[~top], rng)

    # レンジ切断の対照: ランダムに n_top 日落とす
    g2 = np.random.default_rng(RF_SEED + 3001)
    k_drop = int(top.sum())
    rnd_rho = np.empty(2000)
    for i in range(2000):
        keep = np.ones(K, bool)
        keep[g2.choice(K, size=k_drop, replace=False)] = False
        rnd_rho[i] = spearman(L2[keep], S[keep])
    res["range_control"] = dict(
        k_drop=k_drop,
        obs_drop_top_rho_S=float(spearman(L2[~top], S[~top])),
        rnd_mean=float(rnd_rho.mean()), rnd_sd=float(rnd_rho.std()),
        rnd_q05=float(np.percentile(rnd_rho, 5)), rnd_q95=float(np.percentile(rnd_rho, 95)),
        p_drop_top_vs_random=float((np.sum(rnd_rho >= spearman(L2[~top], S[~top])) + 1.0) / 2001.0))

    OUT[tag] = res
    print(f"--- {tag}  K={K}  n_d tertile cuts={np.round(q,2).tolist()}  top={int(top.sum())}d rest={int((~top).sum())}d")
    for nm in ("full_S", "full_m", "top_S", "top_m", "rest_S", "rest_m"):
        v = res[nm]
        print(f"    {nm:8s} k={v['k']:3d} rho={v['rho']:+.6f} p_perm={v['p']:.4f}")
    rc = res["range_control"]
    print(f"    range control: drop {k_drop} random days -> rho mean={rc['rnd_mean']:+.4f} "
          f"sd={rc['rnd_sd']:.4f} [q05={rc['rnd_q05']:+.3f}, q95={rc['rnd_q95']:+.3f}]")
    print(f"      vs dropping the n_d-top {k_drop} days -> rho={rc['obs_drop_top_rho_S']:+.6f}  "
          f"p(>= obs | random drop) = {rc['p_drop_top_vs_random']:.4f}")

OUT["elapsed_s"] = round(time.time() - T0, 1)
p = os.path.join(DATA, "rf141c_l2_locus.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
