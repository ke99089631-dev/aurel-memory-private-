# -*- coding: utf-8 -*-
"""
[c142c] c142b の MDE 注入が壊れていた疑いの検証と、妥当な MDE への置換。
  (a) R の同値（SL=-1.0 等の質量点）の割合を実測
  (b) 「δ→0 でも検出率 1」が同値破壊チャネルの人工物であることを示す（δ=1e-6 を走らせる）
  (c) 妥当な MDE: ① 帰無 sd から統計量単位の MDE80 ② 同値を壊さない注入（日内の順序づけ確率 q）
  (d) T1 と T2（clock 統制）の落差を帰無 sd つきで併記
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
ALPHA = 0.10 / 6
Z_CRIT = 2.3940    # 両側 alpha=1/60 の正規臨界値
Z_PWR = 0.8416     # 80% 検出力
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "alpha_bonf": ALPHA}


def groups_by_key(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def centered_within(vals, gs, min_n=2):
    c = np.zeros(len(vals))
    for g in gs.values():
        if len(g) >= min_n:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c


def t1(ORD, Y, gs):
    cX = centered_within(ORD, gs); cY = centered_within(Y, gs)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return (float((cX * cY).sum() / den) if den > 0 else np.nan), cX, cY


def t1_p(ORD, Y, gs, bylen, rng, B):
    obs, cX, cY = t1(ORD, Y, gs)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    blocks = [(np.stack([cX[g] for g in gl]), np.stack([cY[g] for g in gl])) for L, gl in bylen.items()]
    null = np.zeros(B); done = 0
    while done < B:
        c = min(2000, B - done); acc = np.zeros(c)
        for GX, GY in blocks:
            m, L = GY.shape
            acc += np.einsum("ml,cml->c", GX, rng.permuted(np.broadcast_to(GY, (c, m, L)), axis=2))
        null[done:done + c] = acc / den; done += c
    return obs, float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)), float(null.std())


T1_OBS = {"M5": 0.0989, "M15": 0.2150}
T1_SD = {"M5": 0.0490, "M15": 0.0950}
T2_OBS = {"M5": 0.0554, "M15": 0.0444}

for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R, DAY, ORD = o["R"][ok], o["DAY"][ok], o["ORD"][ok].astype(float)
    gs = groups_by_key(DAY)
    bylen = {}
    for g in gs.values():
        if len(g) >= 2:
            bylen.setdefault(len(g), []).append(g)
    res = {"tag": tag, "n": int(len(R)), "K": len(gs)}

    # ---- (a) 同値（質量点）の実測
    vals, cnt = np.unique(np.round(R, 6), return_counts=True)
    top = sorted(zip(cnt.tolist(), vals.tolist()), reverse=True)[:5]
    tied = int(cnt[cnt > 1].sum())
    # 日内で同値を持つ本数
    tied_in_day = 0
    for g in gs.values():
        v, c = np.unique(np.round(R[g], 6), return_counts=True)
        tied_in_day += int(c[c > 1].sum())
    res["ties"] = dict(n=int(len(R)), n_tied_global=tied, frac_tied_global=tied / len(R),
                       n_tied_within_day=tied_in_day, frac_tied_within_day=tied_in_day / len(R),
                       top_mass_points=[[int(c), float(v)] for c, v in top])
    print(f"=== {tag}  ties: global {tied}/{len(R)} = {tied/len(R):.3f} | within-day "
          f"{tied_in_day}/{len(R)} = {tied_in_day/len(R):.3f}  top={res['ties']['top_mass_points'][:3]}")

    # ---- (b) δ=1e-6 でも検出率が 1 なら、同値破壊の人工物
    _, cX, _ = t1(ORD, R, gs)
    sX = cX.std() if cX.std() > 0 else 1.0
    rr = np.random.default_rng(SEED + 701)
    OUTER, BIN = 200, 400
    hit = 0
    for _ in range(OUTER):
        Y = R.copy()
        for g in gs.values():
            if len(g) >= 2:
                Y[g] = R[g][rr.permutation(len(g))]
        Y = Y + 1e-6 * cX / sX
        _, p, _ = t1_p(ORD, Y, gs, bylen, rr, BIN)
        hit += int(p < ALPHA)
    res["b_tiebreak_artifact"] = dict(delta=1e-6, reject_rate=hit / OUTER, outer=OUTER, inner_B=BIN)
    print(f"  (b) delta=1e-6 reject rate = {hit/OUTER:.3f}  -> "
          f"{'ARTIFACT CONFIRMED (c142b MDE invalid)' if hit/OUTER > 0.5 else 'no artifact'}")

    # ---- (c1) 統計量単位の MDE80（帰無 sd ベース・同値に非依存）
    sd = T1_SD[tag]
    mde80 = (Z_CRIT + Z_PWR) * sd
    res["c1_mde_in_stat_units"] = dict(null_sd=sd, crit_abs=Z_CRIT * sd, MDE80=mde80,
                                       obs=T1_OBS[tag], obs_over_MDE80=T1_OBS[tag] / mde80,
                                       obs_over_crit=T1_OBS[tag] / (Z_CRIT * sd))
    print(f"  (c1) |T1| crit={Z_CRIT*sd:.4f}  MDE80={mde80:.4f}  obs={T1_OBS[tag]:.4f} "
          f"= {T1_OBS[tag]/mde80:.2f}x MDE80, {T1_OBS[tag]/(Z_CRIT*sd):.2f}x crit")

    # ---- (c2) 同値を壊さない注入: 確率 q でその日の R を位置の昇順に並べ替える
    q_curve = {}
    for q in (0.0, 0.05, 0.10, 0.20, 0.40):
        rq = np.random.default_rng(SEED + 800 + int(q * 100))
        hit = 0
        for _ in range(OUTER):
            Y = R.copy()
            for g in gs.values():
                if len(g) >= 2:
                    if rq.random() < q:
                        Y[g] = np.sort(R[g])          # 位置昇順＝完全な単調順序（同値は保存）
                    else:
                        Y[g] = R[g][rq.permutation(len(g))]
            _, p, _ = t1_p(ORD, Y, gs, bylen, rq, BIN)
            hit += int(p < ALPHA)
        q_curve[f"{q:.2f}"] = hit / OUTER
        print(f"  (c2) q={q:.2f} (perfectly ordered days) -> reject {hit/OUTER:.3f}")
    res["c2_q_injection"] = dict(outer=OUTER, inner_B=BIN, curve=q_curve,
                                 canary_q0=q_curve["0.00"])

    # ---- (d) T1 vs T2
    res["d_t1_vs_t2"] = dict(T1=T1_OBS[tag], T2=T2_OBS[tag],
                             shrink_frac=1.0 - T2_OBS[tag] / T1_OBS[tag])
    OUT[tag] = res

OUT["quote_forbidden"] = ("c142b の P5_canary_and_MDE の delta 注入曲線（delta>=0.05 で検出率 1.000）は "
                          "同値破壊チャネルの人工物であり、MDE としては引用禁止。"
                          "妥当な MDE は c142c (c1) の統計量単位と (c2) の q 注入を使う。")
OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c142c_mde_fix.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
