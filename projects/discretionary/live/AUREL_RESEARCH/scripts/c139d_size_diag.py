# -*- coding: utf-8 -*-
"""
c139d — c139c の副産物の診断: CH-muR の**実現サイズ**が公称 0.10 を超えるのはなぜか
AURELIAN 研究レーン cycle139 / 2026-12-24 / 読取のみ・★事前固定外（c139c の結果を見てから）

候補: (1) `R` の裾（日合計が 1 本の大当たりに支配される）
      (2) 統計量が**プール平均**（日の本数で重み付け）であること
腕: raw / winsor(±2R) / 日単位の等重み平均（本数で重み付けしない）
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES
from rf138_common import load_full, make_byday, derive
from c139c_blockdep import daylevel, block_perm, test_iid, st_mu, st_med, ALPHA

T0 = time.time()
RNG = np.random.default_rng(139000)
M_REP = 600
B = 300


def st_daymean(g1, g0, axis=None):
    """日単位の等重み平均の差（各日 = 1 票）。"""
    if axis is None:
        return float(np.nanmean(g1[0]) - np.nanmean(g0[0]))
    return np.nanmean(g1[0], axis=axis) - np.nanmean(g0[0], axis=axis)


def main():
    res = {"alpha": ALPHA, "M_rep": M_REP, "lanes": {}}
    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze="2026-12-24 12:30:00")
        D = derive(ROWS, make_byday(S))
        days, s, c, med = daylevel(D)
        nd = len(days); k = nd // 2
        # winsor: 取引単位で ±2R に切ってから日合計を作り直す
        idx = {d: i for i, d in enumerate(days)}
        sw = np.zeros(nd)
        for j in range(len(D["DAY"])):
            if np.isfinite(D["R"][j]):
                sw[idx[D["DAY"][j]]] += float(np.clip(D["R"][j], -2.0, 2.0))
        dm = np.where(c > 0, s / np.maximum(c, 1e-9), np.nan)     # 日平均 R
        arms = {}
        for L in (1, 5):
            a = {"raw": 0, "winsor": 0, "daymean": 0}
            for _ in range(M_REP):
                o = block_perm(nd, L, RNG)
                a["raw"] += (test_iid(st_mu, (s[o], c[o]), k, RNG, B) < ALPHA)
                a["winsor"] += (test_iid(st_mu, (sw[o], c[o]), k, RNG, B) < ALPHA)
                a["daymean"] += (test_iid(st_daymean, (dm[o],), k, RNG, B) < ALPHA)
            arms[f"L{L}"] = {kk: v / M_REP for kk, v in a.items()}
            print(f"[{time.time()-T0:6.1f}s] {lane} L={L} " +
                  " ".join(f"{kk}={v/M_REP:.3f}" for kk, v in a.items()), flush=True)
        # 裾の記述
        R = D["R"][np.isfinite(D["R"])]
        top = np.sort(np.abs(R))[::-1]
        res["lanes"][lane] = dict(n_days=nd, arms=arms,
                                  sd_R=float(R.std(ddof=1)), kurt=float(((R - R.mean()) ** 4).mean() /
                                                                        (R.var() ** 2)),
                                  top5_absR=[float(x) for x in top[:5]],
                                  share_top1_of_abs=float(top[0] / np.abs(R).sum()))
    out = os.path.join(DATA, "c139d_size_diag.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {out}")


if __name__ == "__main__":
    main()
