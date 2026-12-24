# -*- coding: utf-8 -*-
"""
rf139d — 追撃: c139 方法論 465 の「系」= winsor と日等重みの 2 本で機構（裾 か 非交換性 か）を
         切り分けられる（M5 = 非交換性 / M15 = 裾）という主張。
AURELIAN 反証レーン rf139 / 2026-12-24 / 読取のみ

D1 腕 × 位相: 3 腕（raw / winsor / daymean）を L=5 の全位相で測る。
   「M5 では winsor が効かない・M15 では効く」が位相 0 固有なら、機構の切り分けは成立しない。
D2 退化の定量: ブロック並べ替えで obs が取り得る相異なる値の数（L が大きいほど少ない）。
   realized size はその有限集合上の階段関数 ⇒ 二項 SE（c139d の ±0.012）は不確かさではない。
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES
from rf138_common import load_full, make_byday, derive
from rf139a_blockdep_break import daylevel_mine, STAT_KINDS, null_threshold
from rf139b_phase_control import block_perm_phase, size_with

T0 = time.time()
FREEZE = "2026-12-24 12:30:00"
RNG = np.random.default_rng(1390004)
OUT = {}


def main():
    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze=FREEZE)
        D = derive(ROWS, make_byday(S))
        days, s, sw, c, med, dm = daylevel_mine(D)
        nd = len(days); k = nd // 2
        d = dict(s=s, sw=sw, c=c, med=med, dm=dm)
        res = {}

        # ---- D1: 腕 × 位相（L=5） ----
        arms = {}
        for kind in ("raw", "winsor", "daymean"):
            thr, _ = null_threshold(d, kind, nd, k, 200000, RNG)
            row = []
            for p in range(5):
                O, nb = block_perm_phase(nd, 5, 20000, RNG, p)
                row.append(round(size_with(d, kind, nd, k, O, thr), 4))
            arms[kind] = dict(sizes=row, mean=float(np.mean(row)))
            print(f"[{time.time()-T0:5.1f}s] {lane} L5 {kind:8s} phases " +
                  " ".join(f"{x:.3f}" for x in row) + f"  mean={np.mean(row):.3f}", flush=True)
        # 「winsor が効く」= raw - winsor の差。位相ごとに符号が変わるか。
        diffs = [round(arms["raw"]["sizes"][p] - arms["winsor"]["sizes"][p], 4) for p in range(5)]
        res["D1_arms_phase_L5"] = dict(arms=arms, raw_minus_winsor=diffs,
                                       n_phases_positive=int(sum(1 for x in diffs if x > 0)))
        print(f"[{time.time()-T0:5.1f}s] {lane} raw-winsor by phase: {diffs} "
              f"(positive in {sum(1 for x in diffs if x>0)}/5)", flush=True)

        # ---- D2: 退化（相異なる obs の個数） ----
        deg = {}
        for L in (1, 3, 5, 7, 10, 12):
            O, nb = block_perm_phase(nd, L, 20000, RNG, 0)
            t = STAT_KINDS["raw"](d, O, k)
            deg[f"L{L}"] = dict(n_blocks=nb, n_unique_obs=int(len(np.unique(np.round(t, 12)))))
        print(f"[{time.time()-T0:5.1f}s] {lane} degeneracy: " +
              " ".join(f"L{L}:{deg[f'L{L}']['n_unique_obs']}uniq/{deg[f'L{L}']['n_blocks']}blk"
                       for L in (1, 3, 5, 7, 10, 12)), flush=True)
        res["D2_degeneracy"] = deg
        OUT[lane] = res

    path = os.path.join(DATA, "rf139d_arms_phase.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(freeze=FREEZE, lanes=OUT), f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:5.1f}s] wrote {path}")


if __name__ == "__main__":
    main()
