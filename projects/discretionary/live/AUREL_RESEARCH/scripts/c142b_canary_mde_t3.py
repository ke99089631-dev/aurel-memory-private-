# -*- coding: utf-8 -*-
"""
[c142b] 事前固定 data/c142_prereg.md の残り:
  (0) G0 母数ゲートの訂正（c141 の "N" = sqrt(Σ S_d^2) であり ΣR ではない）
  (1) T3 の**文字通りの事前固定版** T3a = mean R(ORD==0) - mean R(ORD>=1)（c142 本体は
      「その日の最初の建玉」で実装していた＝逸脱。両方を出して差を記録する）
  (2) P5 較正カナリア（δ=0）と MDE 注入曲線（憲章補遺 ⑦: null には MDE を添える）
  (3) A1 の分解: 日内 T1 と 同時刻 T2 の識別可能性
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, rankdata, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
ALPHA = 0.10 / 6
t0 = time.time()
OUT = {"prereg": "data/c142_prereg.md", "freeze": FREEZE, "seed": SEED, "alpha_bonf": ALPHA}
G0_REF = {"M5": (584, 71, 57.99376605291296, 0.04758047945205482),
          "M15": (186, 39, 23.170014328869115, 0.07663440860215052)}


def groups_by_key(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def centered_within(vals, gs, min_n=2):
    c = np.zeros(len(vals))
    for g in gs.values():
        if len(g) >= min_n:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c


def blocks_for(gs, min_n=2):
    bylen = {}
    for g in gs.values():
        if len(g) >= min_n:
            bylen.setdefault(len(g), []).append(g)
    return bylen


def t1_stat(ORD, Y, gs):
    cX = centered_within(ORD, gs); cY = centered_within(Y, gs)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return (float((cX * cY).sum() / den) if den > 0 else np.nan), cX, cY


def t1_perm_p(ORD, Y, gs, bylen, rng, B):
    obs, cX, cY = t1_stat(ORD, Y, gs)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    null = np.zeros(B); done = 0
    blocks = [(np.stack([cX[g] for g in gl]), np.stack([cY[g] for g in gl]))
              for L, gl in bylen.items()]
    while done < B:
        c = min(2000, B - done)
        acc = np.zeros(c)
        for GX, GY in blocks:
            m, L = GY.shape
            acc += np.einsum("ml,cml->c", GX, rng.permuted(np.broadcast_to(GY, (c, m, L)), axis=2))
        null[done:done + c] = acc / den
        done += c
    return obs, float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0))


for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R, DAY, ORD, CLK = o["R"][ok], o["DAY"][ok], o["ORD"][ok].astype(float), o["CLK"][ok]
    gs = groups_by_key(DAY)
    res = {"tag": tag, "n": int(len(R)), "K": len(gs)}

    # ---------- (0) G0 訂正 ----------
    days = sorted(gs)
    S = np.array([R[gs[d]].sum() for d in days])
    n_, K_, N_, mr_ = G0_REF[tag]
    res["G0_corrected"] = dict(
        n=int(len(R)), K=len(gs), sumR=float(R.sum()),
        N_l2_of_daily_sums=float(np.sqrt((S ** 2).sum())), meanR=float(R.mean()),
        ref_N=N_,
        PASS=bool(len(R) == n_ and len(gs) == K_
                  and abs(np.sqrt((S ** 2).sum()) - N_) < 1e-6 and abs(R.mean() - mr_) < 1e-9))
    print(f"=== {tag} G0(corrected) PASS={res['G0_corrected']['PASS']}  "
          f"n={len(R)} K={len(gs)} sumR={R.sum():.4f} N=sqrt(S^2)={np.sqrt((S**2).sum()):.4f}")

    # ---------- (3) 識別可能性: 日内で ORD は clock 順位と一致するか ----------
    same = []
    for g in gs.values():
        if len(g) >= 2:
            same.append(bool(np.all(np.argsort(ORD[g]) == np.argsort(CLK[g]))))
    res["identifiability"] = dict(days_checked=len(same), ord_equals_clockrank_frac=float(np.mean(same)))

    # ---------- (1) T3a: 文字通りの ORD==0 vs ORD>=1 ----------
    bylen = blocks_for(gs)
    m0 = ORD == 0
    # 日内置換帰無: ORD==0 の位置は「その日の最小 ORD の建玉」かつ ORD が 0 の日のみ
    d_has0 = [d for d in days if len(gs[d]) >= 2 and (ORD[gs[d]] == 0).any()]
    rng = np.random.default_rng(SEED + 201)
    if d_has0:
        f_obs = np.array([R[gs[d]][np.argmin(ORD[gs[d]])] for d in d_has0])
        rest = np.concatenate([np.delete(R[gs[d]], np.argmin(ORD[gs[d]])) for d in d_has0])
        obs = float(f_obs.mean() - rest.mean())
        mats = {}
        for d in d_has0:
            mats.setdefault(len(gs[d]), []).append(R[gs[d]])
        blocks = [(np.stack(v), L) for L, v in mats.items()]
        nf = len(f_obs); nr = len(rest)
        B3 = 20000; null = np.zeros(B3); done = 0
        while done < B3:
            c = min(2000, B3 - done); sf = np.zeros(c); sr = np.zeros(c)
            for M, L in blocks:
                P = rng.permuted(np.broadcast_to(M, (c, M.shape[0], L)), axis=2)
                sf += P[:, :, 0].sum(axis=1); sr += P[:, :, 1:].sum(axis=(1, 2))
            null[done:done + c] = sf / nf - sr / nr; done += c
        res["T3a_literal_ORD0"] = dict(
            D0=obs, p_two=float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B3 + 1.0)),
            days=len(d_has0), n_first=nf, n_rest=nr,
            mean_ORD0=float(f_obs.mean()), mean_rest=float(rest.mean()),
            pooled_mean_ORD0_allays=float(R[m0].mean()), n_ORD0_all=int(m0.sum()))
        print(f"  T3a literal ORD==0: D0={obs:+.4f} p={res['T3a_literal_ORD0']['p_two']:.4f} "
              f"days={len(d_has0)} meanORD0={f_obs.mean():+.4f} rest={rest.mean():+.4f} "
              f"| pooled ORD==0 over ALL days = {R[m0].mean():+.4f} (n={int(m0.sum())})")

    # ---------- (2) P5 カナリア + MDE 注入 ----------
    _, cX, _ = t1_stat(ORD, R, gs)
    sX = cX.std() if cX.std() > 0 else 1.0
    OUTER, BIN = 300, 400
    deltas = [0.0, 0.05, 0.10, 0.20, 0.40]
    mde = {}
    for dlt in deltas:
        rr = np.random.default_rng(SEED + 300 + int(dlt * 1000))
        hit = 0
        for _ in range(OUTER):
            Y = R.copy()
            for g in gs.values():          # 帰無世界を作る（日内置換）
                if len(g) >= 2:
                    Y[g] = R[g][rr.permutation(len(g))]
            Y = Y + dlt * cX / sX          # 単調順序効果を注入
            _, p = t1_perm_p(ORD, Y, gs, bylen, rr, BIN)
            hit += int(p < ALPHA)
        mde[f"{dlt:.2f}"] = hit / OUTER
        print(f"  inject delta={dlt:.2f} R/sd -> reject rate {hit/OUTER:.3f} "
              f"({'canary' if dlt == 0 else 'power'})")
    res["P5_canary_and_MDE"] = dict(outer=OUTER, inner_B=BIN, alpha=ALPHA, curve=mde,
                                    canary_PASS=bool(0.005 <= mde["0.00"] <= 0.035))
    OUT[tag] = res

# 探索的（事前固定外・ラベル付き）: 2 レーン独立の T1 p を Fisher 合成
import math
p5 = 0.0430; p15 = 0.0229          # c142 本体の T1 両側 p（再計算せず引用）
chi = -2 * (math.log(p5) + math.log(p15))
OUT["exploratory_fisher_T1"] = dict(
    note="NOT pre-registered; 2 lanes are not fully independent (same instrument family)",
    p_M5=p5, p_M15=p15, chi2_df4=chi,
    p_combined=float(math.exp(-chi / 2) * (1 + chi / 2)))
print(f"\n[exploratory] Fisher chi2={chi:.3f} p_comb={OUT['exploratory_fisher_T1']['p_combined']:.5f}")

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c142b_canary_mde_t3.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
