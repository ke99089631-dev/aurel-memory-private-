# -*- coding: utf-8 -*-
"""
[c142d] 事後の機構記述（★事前固定の主族の外・p 値で主張しない）。
A3 で hold_bars が ORD と最も強く揃った（+0.167 / +0.231）ことから、
「日内の順番 -> R」が **SL 到達（R=-1.0 の質量点）の多寡**に還元されるかを見る。
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
B = 20000
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED,
       "status": "POST-HOC mechanism description; NOT in the pre-registered family"}


def gk(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def cw(vals, gs):
    c = np.zeros(len(vals))
    for g in gs.values():
        if len(g) >= 2:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c


def t1p(ORD, Y, gs, rng, B):
    cX, cY = cw(ORD, gs), cw(Y, gs)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    obs = float((cX * cY).sum() / den) if den > 0 else np.nan
    bylen = {}
    for g in gs.values():
        if len(g) >= 2:
            bylen.setdefault(len(g), []).append(g)
    blocks = [(np.stack([cX[g] for g in gl]), np.stack([cY[g] for g in gl])) for L, gl in bylen.items()]
    null = np.zeros(B); done = 0
    while done < B:
        c = min(2000, B - done); acc = np.zeros(c)
        for GX, GY in blocks:
            m, L = GY.shape
            acc += np.einsum("ml,cml->c", GX, rng.permuted(np.broadcast_to(GY, (c, m, L)), axis=2))
        null[done:done + c] = acc / den; done += c
    return dict(stat=obs, p_two=float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)),
                null_sd=float(null.std()))


for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R, DAY, ORD = o["R"][ok], o["DAY"][ok], o["ORD"][ok].astype(float)
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    HOLD = np.array([r["hold"] for r in rows_ok])
    REASON = np.array([r["reason"] or "" for r in rows_ok])
    gs = gk(DAY)
    SLhit = (np.round(R, 6) == -1.0).astype(float)
    res = {"tag": tag, "n": int(len(R))}

    rng = np.random.default_rng(SEED + 901)
    res["T_SL"] = t1p(ORD, SLhit, gs, rng, B)
    res["T_hold"] = t1p(ORD, HOLD, gs, np.random.default_rng(SEED + 902), B)
    # R>-1 の勝ち側だけで順序効果が残るか（質量点を除く）
    m = np.round(R, 6) != -1.0
    gs2 = gk(DAY[m])
    res["T_R_excl_SL"] = t1p(ORD[m], R[m], gs2, np.random.default_rng(SEED + 903), B)
    res["n_excl_SL"] = int(m.sum())
    res["K_excl_SL"] = int(sum(1 for g in gs2.values() if len(g) >= 2))

    # 記述: ORD バケット別の SL 率・平均 hold・平均 R
    desc = {}
    for nm, sel in (("ORD=0", ORD == 0), ("1-2", (ORD >= 1) & (ORD <= 2)),
                    ("3-4", (ORD >= 3) & (ORD <= 4)), (">=5", ORD >= 5)):
        if sel.sum():
            desc[nm] = dict(n=int(sel.sum()), sl_rate=float(SLhit[sel].mean()),
                            mean_hold=float(np.nanmean(HOLD[sel])), mean_R=float(R[sel].mean()))
    res["desc"] = desc
    # 出口理由の分布
    u, c = np.unique(REASON, return_counts=True)
    res["exit_reasons"] = {str(a): int(b) for a, b in sorted(zip(u.tolist(), c.tolist()),
                                                             key=lambda z: -z[1])[:6]}
    OUT[tag] = res
    print(f"=== {tag} n={len(R)}")
    print(f"  T(ORD, SLhit)      = {res['T_SL']['stat']:+.4f} p={res['T_SL']['p_two']:.4f} "
          f"sd={res['T_SL']['null_sd']:.4f}")
    print(f"  T(ORD, hold_bars)  = {res['T_hold']['stat']:+.4f} p={res['T_hold']['p_two']:.4f}")
    print(f"  T(ORD, R | R!=-1)  = {res['T_R_excl_SL']['stat']:+.4f} p={res['T_R_excl_SL']['p_two']:.4f} "
          f"n={res['n_excl_SL']} K={res['K_excl_SL']}")
    for k, v in desc.items():
        print(f"    {k:6s} n={v['n']:4d} SL%={v['sl_rate']:.3f} hold={v['mean_hold']:7.1f} "
              f"meanR={v['mean_R']:+.4f}")
    print("    exits:", res["exit_reasons"])

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c142d_mechanism.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
