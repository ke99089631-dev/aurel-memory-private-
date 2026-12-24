# -*- coding: utf-8 -*-
"""
rf139b — c139 §5 の機構を切り分ける（持続か / グリッド位相の偶然か）
AURELIAN 反証レーン rf139 / 2026-12-24 / 読取のみ

B1 位相掃引: c139c の block_perm はブロック境界を必ず index 0 から刻む。
   真に「連続 L 日の持続」が機構なら、グリッドの開始位相をずらしても症状は残る。
   位相依存なら、0.218 は「グリッド原点とデータの偶然の一致」である。
B2 ★陽性対照（rf138 申し送り #6 を c139 自身に適用）: 既知の AR(1) 持続を注入した合成日系列で
   同じ L プロファイルを測る。持続が機構なら profile は L について単調増加・飽和の形になる。
B3 曜日監査: 5 取引日 = 1 週。L=5 の共鳴が週（曜日）由来かを直接見る。
B4 ★分散インフレ係数 VIF(L) = Var_block(群1 の日合計) / Var_iid(同). 離散性・閾値から独立な連続量。
   短期記憶の持続なら VIF(L) は L について単調増加。
B5 CH-prop の日選択監査: c139 は「閉じた建玉が 1 本以上ある日」だけで建玉化率を測っている。
"""
import os, sys, json, time, datetime
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES
from rf138_common import load_full, make_byday, derive
from rf139a_blockdep_break import (daylevel_mine, STAT_KINDS, null_threshold,
                                   iid_perm_mat, variance_ratio, acf)

T0 = time.time()
FREEZE = "2026-12-24 12:30:00"
RNG = np.random.default_rng(1390002)
OUT = {}


def block_perm_phase(nd, L, M, rng, phase=0):
    """位相 phase からブロック境界を刻む（先頭の端数は 1 つのブロックとして扱う）。"""
    bounds = [0] if phase == 0 else [0, phase]
    a = phase if phase > 0 else 0
    while a < nd:
        a += L
        if a < nd:
            bounds.append(a)
    blocks = []
    bb = sorted(set(bounds))
    for i, a in enumerate(bb):
        b = bb[i + 1] if i + 1 < len(bb) else nd
        if b > a:
            blocks.append(np.arange(a, b))
    nb = len(blocks)
    O = np.empty((M, nd), dtype=np.int64)
    order = np.argsort(rng.random((M, nb)), axis=1)
    for i in range(M):
        O[i] = np.concatenate([blocks[j] for j in order[i]])
    return O, nb


def size_with(d, kind, nd, k, O, thr):
    t = np.abs(STAT_KINDS[kind](d, O, k))
    ok = np.isfinite(t)
    return float(np.mean(t[ok] >= thr))


def vif(values, nd, k, L, M, rng):
    """Var(群1 の合計) をブロック並べ替え / iid 置換 で比べる（閾値も検定も介さない）。"""
    O, nb = block_perm_phase(nd, L, M, rng, 0)
    vb = values[O][:, :k].sum(1).var(ddof=1)
    vi = []
    for P in iid_perm_mat(nd, M, rng):
        vi.append(values[P][:, :k].sum(1))
    vi = np.concatenate(vi).var(ddof=1)
    return float(vb / vi) if vi > 0 else np.nan, nb


def main():
    B_NULL = 200000
    M_REP = 20000

    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze=FREEZE)
        D = derive(ROWS, make_byday(S))
        days, s, sw, c, med, dm = daylevel_mine(D)
        nd = len(days); k = nd // 2
        d = dict(s=s, sw=sw, c=c, med=med, dm=dm)
        res = {}

        # ---------- B1: 位相掃引 ----------
        thr_raw, _ = null_threshold(d, "raw", nd, k, B_NULL, RNG)
        ph = {}
        for L in (3, 4, 5, 6, 10):
            row = []
            for p in range(L):
                O, nb = block_perm_phase(nd, L, M_REP, RNG, p)
                row.append(round(size_with(d, "raw", nd, k, O, thr_raw), 4))
            ph[f"L{L}"] = dict(sizes=row, mean=float(np.mean(row)),
                               min=float(min(row)), max=float(max(row)))
            print(f"[{time.time()-T0:6.1f}s] {lane} phase L={L:2d} " +
                  " ".join(f"{x:.3f}" for x in row) + f"   (mean {np.mean(row):.3f})", flush=True)
        res["B1_phase_raw"] = ph

        # ---------- B4: VIF(L)（連続量・閾値非依存） ----------
        vrow = {}
        for L in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12):
            v, nb = vif(s, nd, k, L, 20000, RNG)
            vrow[f"L{L}"] = dict(vif=v, n_blocks=nb)
        print(f"[{time.time()-T0:6.1f}s] {lane} VIF(daySumR): " +
              " ".join(f"L{L}={vrow[f'L{L}']['vif']:.3f}" for L in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12)),
              flush=True)
        res["B4_vif_daySumR"] = vrow

        # ---------- B3: 曜日監査 ----------
        wd = [datetime.datetime.strptime(x, "%Y-%m-%d").weekday() for x in days]
        wd = np.array(wd)
        # 5 日ブロックが週と揃っているか = 各ブロック内の曜日が {0..4} を 1 回ずつか
        aligned = 0; nb5 = 0
        for a in range(0, nd - 4, 5):
            nb5 += 1
            if len(set(wd[a:a + 5].tolist())) == 5:
                aligned += 1
        # 曜日効果（日平均 R）の置換検定
        fin = np.isfinite(dm)
        obs_f = float(np.nanvar([dm[fin & (wd == w)].mean() for w in range(5)
                                 if (fin & (wd == w)).sum() > 0]))
        nullf = []
        for _ in range(2000):
            pm = RNG.permutation(np.where(fin)[0])
            dmp = dm.copy(); dmp[np.where(fin)[0]] = dm[pm]
            nullf.append(np.nanvar([dmp[fin & (wd == w)].mean() for w in range(5)
                                    if (fin & (wd == w)).sum() > 0]))
        p_wd = float((np.sum(np.array(nullf) >= obs_f) + 1) / 2001)
        res["B3_weekday"] = dict(n_blocks5=nb5, n_week_aligned=aligned,
                                 counts={str(w): int((wd == w).sum()) for w in range(7)},
                                 dow_var_obs=obs_f, dow_perm_p=p_wd)
        print(f"[{time.time()-T0:6.1f}s] {lane} weekday: 5day-blocks aligned {aligned}/{nb5} "
              f"dow effect p={p_wd:.3f}", flush=True)

        # ---------- B5: CH-prop の日選択監査 ----------
        det_all, ent_all = {}, {}
        for sv in S.values():
            det_all[sv["day"]] = det_all.get(sv["day"], 0) + 1
            ent_all[sv["day"]] = ent_all.get(sv["day"], 0) + (1 if sv["has_entry"] else 0)
        closed_days = set(days)
        alld = sorted(det_all)
        excl = [x for x in alld if x not in closed_days]
        res["B5_prop_selection"] = dict(
            n_days_with_detect=len(alld), n_days_used=len(closed_days), n_days_excluded=len(excl),
            det_total=int(sum(det_all.values())),
            det_used=int(sum(det_all[x] for x in closed_days if x in det_all)),
            det_excluded=int(sum(det_all[x] for x in excl)),
            entrate_used=float(sum(ent_all[x] for x in closed_days if x in ent_all) /
                               max(sum(det_all[x] for x in closed_days if x in det_all), 1)),
            entrate_excluded=(float(sum(ent_all[x] for x in excl) /
                                    max(sum(det_all[x] for x in excl), 1)) if excl else None),
            excluded_days=excl[:20])
        b5 = res["B5_prop_selection"]
        print(f"[{time.time()-T0:6.1f}s] {lane} CH-prop selection: days {b5['n_days_used']}/"
              f"{b5['n_days_with_detect']} det {b5['det_used']}/{b5['det_total']} "
              f"entrate used={b5['entrate_used']:.3f} excluded={b5['entrate_excluded']}", flush=True)

        OUT[lane] = res

    # ---------- B2: 陽性対照（合成 AR(1)） ----------
    print(f"[{time.time()-T0:6.1f}s] --- B2 positive control (synthetic AR1) ---", flush=True)
    pc = {}
    nd, k = 71, 35
    for rho in (0.0, 0.2, 0.4, 0.6):
        # 20 本の合成世界で平均（データ 1 本依存を避ける）
        prof = {f"L{L}": [] for L in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12)}
        vprof = {f"L{L}": [] for L in (1, 2, 3, 4, 5, 6, 7, 8, 10, 12)}
        for rep in range(20):
            e = RNG.standard_normal(nd + 200)
            x = np.zeros(nd + 200)
            for i in range(1, nd + 200):
                x[i] = rho * x[i - 1] + e[i]
            x = x[200:]
            dd = dict(s=x, sw=x, c=np.ones(nd), med=x, dm=x)
            thr, _ = null_threshold(dd, "raw", nd, k, 40000, RNG)
            for L in prof:
                Lv = int(L[1:])
                O, nb = block_perm_phase(nd, Lv, 3000, RNG, 0)
                prof[L].append(size_with(dd, "raw", nd, k, O, thr))
                v, _ = vif(x, nd, k, Lv, 3000, RNG)
                vprof[L].append(v)
        pc[f"rho{rho}"] = dict(size={L: float(np.mean(v)) for L, v in prof.items()},
                               vif={L: float(np.mean(v)) for L, v in vprof.items()})
        print(f"[{time.time()-T0:6.1f}s] AR1 rho={rho}: size " +
              " ".join(f"L{L[1:]}={np.mean(prof[L]):.3f}" for L in prof), flush=True)
        print(f"[{time.time()-T0:6.1f}s] AR1 rho={rho}: VIF  " +
              " ".join(f"L{L[1:]}={np.mean(vprof[L]):.2f}" for L in vprof), flush=True)
    OUT["B2_positive_control_AR1"] = pc

    path = os.path.join(DATA, "rf139b_phase_control.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(freeze=FREEZE, B_null=B_NULL, M_rep=M_REP, lanes=OUT),
                  f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:6.1f}s] wrote {path}")


if __name__ == "__main__":
    main()
