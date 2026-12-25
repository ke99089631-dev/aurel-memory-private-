# -*- coding: utf-8 -*-
"""
[c144b] §5 追撃 — A3（プラセボ応答 spread_pt が T1b より強かった）の始末。
問い: ORD→spread_pt は (i) 単なる日内時刻の影か (ii) ORD→SL を説明するか。
主族の外・探索的（p で主張しない）。読取のみ・新規 scan ゼロ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261227
B = 20000
ALPHA = 0.10 / 6
Z80 = 0.8416212335729143


# ---- 道具（c144 と同一定義・import するとモジュールが再実行されるので複製） ----
def groups_by_key(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def centered_within(vals, idx_groups, min_n=2):
    c = np.zeros(len(vals))
    for g in idx_groups.values():
        if len(g) >= min_n:
            r = rankdata(vals[g])
            c[g] = r - r.mean()
    return c


def simple_stat(cX, cY):
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def perm_stat(cX, cY, idx_groups, rng, B, min_n=2):
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    obs = float((cX * cY).sum() / den) if den > 0 else np.nan
    gl = [g for g in idx_groups.values() if len(g) >= min_n]
    bylen = {}
    for g in gl:
        bylen.setdefault(len(g), []).append(g)
    blocks = [(np.stack([cX[g] for g in gs]), np.stack([cY[g] for g in gs]))
              for L, gs in bylen.items()]
    null = np.zeros(B)
    CH, done = 2000, 0
    while done < B:
        c = min(CH, B - done)
        acc = np.zeros(c)
        for GX, GY in blocks:
            m, L = GY.shape
            P = rng.permuted(np.broadcast_to(GY, (c, m, L)), axis=2)
            acc += np.einsum("ml,cml->c", GX, P)
        null[done:done + c] = acc
        done += c
    null = null / den if den > 0 else null
    sd = float(null.std())
    return dict(stat=obs, p_two=float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)),
                null_sd=sd, z=(obs / sd if sd > 0 else np.nan),
                crit=float(np.quantile(np.abs(null), 1 - ALPHA)),
                n_groups=len(gl), n=int(sum(len(g) for g in gl)))
t0 = time.time()
OUT = {"parent": "data/c144_sl_binary_channel.json", "freeze": FREEZE, "seed": SEED,
       "note": "探索的・主族の外・p で主張しない"}

for tag, fn in LANES:
    rows_all, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows_all, byday)
    ok = np.isfinite(o["R"])
    DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float); CLK = o["CLK"][ok]
    rows = [r for r in rows_all if np.isfinite(r["R"])]
    SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rows])
    SPR = np.array([r["spread_pt"] for r in rows])
    m = np.isfinite(SPR)
    res = {"tag": tag, "n_finite_spread": int(m.sum())}
    if m.sum() < 30:
        res["note"] = "spread_pt が不足（この計器はこのレーンに無い）"
        OUT[tag] = res
        print(f"=== {tag}: spread_pt finite={m.sum()} -> skip")
        continue

    D, O, S, Y, C = DAY[m], ORD[m], SPR[m], SL[m], CLK[m]
    dg = groups_by_key(D)

    # (1) ORD->spread は clock の影か: 日内 vs (日 x 3h ビン) 二重中心化
    cb = clockbins(C, 8)
    key2 = np.array([f"{d}|{b}" for d, b in zip(D, cb)])
    dg2 = groups_by_key(key2)
    s_day = simple_stat(centered_within(O, dg), centered_within(S, dg))
    s_dayclk = perm_stat(centered_within(O, dg2), centered_within(S, dg2), dg2,
                         np.random.default_rng(SEED + 1), B)
    res["ORD_spread_withinday"] = s_day
    res["ORD_spread_withinday_x_clock"] = s_dayclk
    res["spread_shrink_by_clock"] = abs(s_dayclk["stat"]) / abs(s_day) if s_day else np.nan

    # (2) spread->SL（日内）: そもそも spread は SL を予測するのか
    res["spread_SL_withinday"] = simple_stat(centered_within(S, dg), centered_within(Y, dg))

    # (3) ORD->SL を spread 四分位で統制（日 x spread 四分位の二重中心化）
    qs = np.quantile(S, [0.25, 0.5, 0.75])
    sq = np.searchsorted(qs, S, side="right")
    key3 = np.array([f"{d}|{q}" for d, q in zip(D, sq)])
    dg3 = groups_by_key(key3)
    a = perm_stat(centered_within(O, dg3), centered_within(Y, dg3), dg3,
                  np.random.default_rng(SEED + 2), B)
    res["ORD_SL_withinday_x_spreadQ"] = a
    base = simple_stat(centered_within(O, dg), centered_within(Y, dg))
    res["ORD_SL_withinday_base"] = base
    res["SL_shrink_by_spread"] = abs(a["stat"]) / abs(base) if base else np.nan

    # (4) 対照: 同じ分解能の損失を無作為な 4 層で測る（二重中心化そのものの代償）
    rng = np.random.default_rng(SEED + 3)
    sham = []
    for _ in range(50):
        fq = rng.integers(0, 4, size=len(S))
        k = np.array([f"{d}|{q}" for d, q in zip(D, fq)])
        sham.append(simple_stat(centered_within(O, groups_by_key(k)),
                                centered_within(Y, groups_by_key(k))))
    res["sham_4strata_shrink"] = dict(mean=float(np.mean(np.abs(sham)) / abs(base)) if base else np.nan,
                                      sd=float(np.std(np.abs(sham)) / abs(base)) if base else np.nan,
                                      reps=50)

    # 記述: spread の日内プロファイル
    res["spread_by_clockbin"] = {int(b): [int((cb == b).sum()), float(S[cb == b].mean())]
                                 for b in np.unique(cb)}
    res["spread_by_ord"] = {str(k): [int((O == k).sum()), float(S[O == k].mean())]
                            for k in range(0, 5) if (O == k).sum() > 0}
    res["spread_by_ord"]["ge5"] = [int((O >= 5).sum()), float(S[O >= 5].mean())]

    OUT[tag] = res
    print(f"=== {tag} n_spread={m.sum()}")
    print(f"  (1) ORD->spread  withinday={s_day:+.4f}  +clock={s_dayclk['stat']:+.4f} "
          f"p={s_dayclk['p_two']:.4f}  shrink={res['spread_shrink_by_clock']:.3f}")
    print(f"  (2) spread->SL   withinday={res['spread_SL_withinday']:+.4f}")
    print(f"  (3) ORD->SL      base={base:+.4f}  +spreadQ={a['stat']:+.4f} p={a['p_two']:.4f} "
          f"shrink={res['SL_shrink_by_spread']:.3f}")
    print(f"  (4) sham 4-strata shrink = {res['sham_4strata_shrink']['mean']:.3f} "
          f"+- {res['sham_4strata_shrink']['sd']:.3f}")
    print(f"  spread by clockbin: {res['spread_by_clockbin']}")
    print(f"  spread by ORD:      {res['spread_by_ord']}")

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c144b_spread_locus.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
