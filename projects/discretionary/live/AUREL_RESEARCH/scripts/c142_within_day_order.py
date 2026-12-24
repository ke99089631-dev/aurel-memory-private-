# -*- coding: utf-8 -*-
"""
[c142] H195 — 日内の「順番」は、日を固定しても情報を持つか。
事前固定 data/c142_prereg.md（本スクリプトを書く前に保存済み）。
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, rankdata, partial, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
B = 20000
NTEST = 6
ALPHA = 0.10 / NTEST
t0 = time.time()
OUT = {"prereg": "data/c142_prereg.md", "freeze": FREEZE, "seed": SEED,
       "alpha_bonf": ALPHA, "B": B}

G0_REF = {"M5": dict(n=584, K=71, N=57.9938, meanR=0.04758),
          "M15": dict(n=186, K=39, N=23.1700, meanR=0.07663)}


# ---------------- 道具 ----------------
def groups_by_key(key):
    """key 配列 -> {値: index配列}"""
    out = {}
    for v in np.unique(key):
        out[v] = np.where(key == v)[0]
    return out


def centered_within(vals, idx_groups, min_n=2):
    """群内で順位中心化した配列（min_n 未満の群は 0）"""
    c = np.zeros(len(vals))
    for g in idx_groups.values():
        if len(g) >= min_n:
            r = rankdata(vals[g])
            c[g] = r - r.mean()
    return c


def perm_stat(cX, cY, idx_groups, rng, B, min_n=2):
    """群内で Y を置換したときの統計量（分子のみ変動）の帰無分布と観測値。"""
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    obs = float((cX * cY).sum() / den) if den > 0 else np.nan
    gl = [g for g in idx_groups.values() if len(g) >= min_n]
    # 群長ごとに行列化してベクトル置換
    bylen = {}
    for g in gl:
        bylen.setdefault(len(g), []).append(g)
    blocks = []
    for L, gs in bylen.items():
        GX = np.stack([cX[g] for g in gs])     # (m, L)
        GY = np.stack([cY[g] for g in gs])
        blocks.append((GX, GY))
    null = np.zeros(B)
    CH = 2000
    done = 0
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
    p = (np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)
    p1 = (np.sum(null >= obs) + 1.0) / (B + 1.0)
    return dict(stat=obs, p_two=float(p), p_one_pos=float(p1),
                null_sd=float(null.std()), null_mean=float(null.mean()))


def d0_perm(R, idx_groups, rng, B):
    """T3: D0 = mean R(ORD=0) - mean R(ORD>=1) （n_d>=2 の日のみ）/ 日内置換"""
    gl = [g for g in idx_groups.values() if len(g) >= 2]  # g は ORD 昇順である前提で並べ替える
    first_obs, rest_obs = [], []
    bylen = {}
    for g in gl:
        first_obs.append(R[g[0]]); rest_obs.extend(R[g[1:]].tolist())
        bylen.setdefault(len(g), []).append(R[g])
    obs = float(np.mean(first_obs) - np.mean(rest_obs))
    nf = len(first_obs); nr = len(rest_obs)
    blocks = [(np.stack(v), L) for L, v in bylen.items()]
    null = np.zeros(B)
    CH = 2000
    done = 0
    while done < B:
        c = min(CH, B - done)
        sf = np.zeros(c); sr = np.zeros(c)
        for M, L in blocks:
            P = rng.permuted(np.broadcast_to(M, (c, M.shape[0], L)), axis=2)
            sf += P[:, :, 0].sum(axis=1)
            sr += P[:, :, 1:].sum(axis=(1, 2))
        null[done:done + c] = sf / nf - sr / nr
        done += c
    p = (np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)
    return dict(stat=obs, p_two=float(p), n_first=nf, n_rest=nr,
                mean_first=float(np.mean(first_obs)), mean_rest=float(np.mean(rest_obs)),
                null_sd=float(null.std()))


# ---------------- 本体 ----------------
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float)
    CLK = o["CLK"][ok]; MFE = o["MFE"][ok] if "MFE" in o else None
    mIS = o["mIS"][ok]
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    MFE = np.array([r["mfe"] for r in rows_ok]); MAE = np.array([r["mae"] for r in rows_ok])
    HOLD = np.array([r["hold"] for r in rows_ok])
    K = len(set(DAY.tolist()))
    res = {"tag": tag, "n": int(len(R)), "K": int(K),
           "N_R": float(R.sum()), "meanR": float(R.mean())}

    # ---- G0 母数ゲート
    ref = G0_REF[tag]
    g0 = dict(n_ok=int(len(R)) == ref["n"], K_ok=K == ref["K"],
              N_ok=abs(R.sum() - ref["N"]) < 5e-4,
              mean_ok=abs(R.mean() - ref["meanR"]) < 5e-5)
    g0["PASS"] = all(g0.values())
    res["G0"] = g0
    print(f"=== {tag}  n={len(R)} K={K} N={R.sum():.4f} meanR={R.mean():+.5f}  G0={g0['PASS']}")
    if not g0["PASS"]:
        print("   !! G0 MISMATCH", g0, "ref=", ref)

    dg = groups_by_key(DAY)
    # 日内の index は bt 昇順（rows は bt でソート済み）＝ ORD 昇順。念のため確認。
    ordered = all(np.all(np.diff(ORD[g]) > 0) for g in dg.values() if len(g) >= 2)
    res["day_index_is_ord_sorted"] = bool(ordered)

    # ---- T1: 日内中心化順位相関
    cO = centered_within(ORD, dg); cR = centered_within(R, dg)
    T1 = perm_stat(cO, cR, dg, np.random.default_rng(SEED + 101), B)
    res["T1"] = T1

    # ---- T2: clock 統制（3h ビン内中心化）
    cb = clockbins(CLK, 8)
    bg = groups_by_key(cb)
    cO2 = centered_within(ORD, bg); cR2 = centered_within(R, bg)
    T2 = perm_stat(cO2, cR2, bg, np.random.default_rng(SEED + 102), B)
    T2["partial_ref"] = float(partial(ORD, R, CLK, nbin=8))
    res["T2"] = T2

    # ---- T3: D0 = mean R(ORD=0) - mean R(ORD>=1)
    T3 = d0_perm(R, dg, np.random.default_rng(SEED + 103), B)
    res["T3"] = T3

    # ---- P2: 在/外（取引日の前半/後半）で T1 の符号
    sub = {}
    for name, m in (("IS", mIS), ("OOS", ~mIS)):
        dgx = groups_by_key(DAY[m])
        Rx, Ox = R[m], ORD[m]
        cx = centered_within(Ox, dgx); cy = centered_within(Rx, dgx)
        den = np.sqrt((cx * cx).sum() * (cy * cy).sum())
        sub[name] = dict(stat=(float((cx * cy).sum() / den) if den > 0 else np.nan),
                         n=int(m.sum()), K=len(dgx))
    sub["sign_agree"] = bool(np.sign(sub["IS"]["stat"]) == np.sign(sub["OOS"]["stat"]))
    res["P2_is_oos"] = sub

    # ---- P4: 分解能の床（日内置換の総数）
    log10perm = float(sum(np.log10(np.arange(1, len(g) + 1)).sum() for g in dg.values() if len(g) >= 2))
    res["P4"] = dict(log10_total_perms=log10perm, min_attainable_p=1.0 / (B + 1.0),
                     PASS=bool(log10perm > 4 and 1.0 / (B + 1.0) < ALPHA))

    # ---- A2: n_d 層内（日長の中央値で 2 分割）
    nd = {d: len(g) for d, g in dg.items()}
    med = float(np.median([v for v in nd.values()]))
    strat = {}
    for name, sel in (("short_days", lambda v: v <= med), ("long_days", lambda v: v > med)):
        days = [d for d, v in nd.items() if sel(v) and v >= 2]
        if not days:
            strat[name] = None; continue
        idx = np.concatenate([dg[d] for d in days])
        dgx = {d: dg[d] for d in days}
        cx = centered_within(ORD, dgx); cy = centered_within(R, dgx)
        den = np.sqrt((cx * cx).sum() * (cy * cy).sum())
        strat[name] = dict(stat=(float((cx * cy).sum() / den) if den > 0 else np.nan),
                           days=len(days), n=int(len(idx)))
    strat["median_nd"] = med
    res["A2_nd_strata"] = strat

    # ---- A3: 応答を path 量に差し替え
    a3 = {}
    for nm, Y in (("mfe_R", MFE), ("mae_R", MAE), ("hold_bars", HOLD)):
        m = np.isfinite(Y)
        dgx = groups_by_key(DAY[m])
        cx = centered_within(ORD[m], dgx); cy = centered_within(Y[m], dgx)
        den = np.sqrt((cx * cx).sum() * (cy * cy).sum())
        a3[nm] = dict(stat=(float((cx * cy).sum() / den) if den > 0 else np.nan), n=int(m.sum()))
    res["A3_path_response"] = a3

    # ---- 記述: ORD 別
    res["desc_ord"] = {str(k): [int((ORD == k).sum()), float(R[ORD == k].mean())]
                       for k in range(0, 5) if (ORD == k).sum() > 0}
    res["desc_ord"]["ge5"] = [int((ORD >= 5).sum()), float(R[ORD >= 5].mean())]

    # ---- §5 探索的（H196）: n_d の逆説・分散スケーリング・ICC
    days = sorted(dg)
    nd_arr = np.array([len(dg[d]) for d in days], float)
    S_arr = np.array([R[dg[d]].sum() for d in days])
    m_arr = S_arr / nd_arr
    q = np.quantile(nd_arr, [0.25, 0.5, 0.75])
    quart = {}
    for i, (lo, hi) in enumerate([(-1, q[0]), (q[0], q[1]), (q[1], q[2]), (q[2], 1e9)]):
        sel = (nd_arr > lo) & (nd_arr <= hi)
        if sel.sum():
            quart[f"Q{i+1}"] = dict(days=int(sel.sum()), nd_mean=float(nd_arr[sel].mean()),
                                    S_sum=float(S_arr[sel].sum()), S_mean=float(S_arr[sel].mean()),
                                    meanR=float(S_arr[sel].sum() / nd_arr[sel].sum()))
    # var(S_d) の n_d 依存: log var ~ a + b log n （b=1 独立, b=2 完全従属）
    lo_m = nd_arr <= np.median(nd_arr)
    v_lo = float(S_arr[lo_m].var()); v_hi = float(S_arr[~lo_m].var())
    n_lo = float(nd_arr[lo_m].mean()); n_hi = float(nd_arr[~lo_m].mean())
    b = float(np.log(v_hi / v_lo) / np.log(n_hi / n_lo)) if v_lo > 0 and n_hi > n_lo else np.nan
    # ICC（1元配置）
    gm = R.mean()
    ssb = float(sum(len(g) * (R[g].mean() - gm) ** 2 for g in dg.values()))
    ssw = float(sum(((R[g] - R[g].mean()) ** 2).sum() for g in dg.values()))
    kk = len(dg); nn = len(R)
    msb = ssb / (kk - 1); msw = ssw / (nn - kk)
    n0 = (nn - sum(len(g) ** 2 for g in dg.values()) / nn) / (kk - 1)
    icc = float((msb - msw) / (msb + (n0 - 1) * msw)) if (msb + (n0 - 1) * msw) != 0 else np.nan
    res["H196_exploratory"] = dict(nd_quartiles=quart, var_scaling_b=b,
                                   var_lo=v_lo, var_hi=v_hi, nd_lo=n_lo, nd_hi=n_hi,
                                   ICC=icc, rho_nd_S=float(spearman(nd_arr, S_arr)),
                                   rho_nd_m=float(spearman(nd_arr, m_arr)))

    OUT[tag] = res
    print(f"  T1 (within-day)   stat={T1['stat']:+.4f} p2={T1['p_two']:.4f} "
          f"HIT={T1['p_two'] < ALPHA}  nullsd={T1['null_sd']:.4f}")
    print(f"  T2 (clock-ctrl)   stat={T2['stat']:+.4f} p2={T2['p_two']:.4f} "
          f"HIT={T2['p_two'] < ALPHA}  partial_ref={T2['partial_ref']:+.4f}")
    print(f"  T3 (D0 first-rest) D0={T3['stat']:+.4f} p2={T3['p_two']:.4f} "
          f"HIT={T3['p_two'] < ALPHA}  first={T3['mean_first']:+.4f}({T3['n_first']}) "
          f"rest={T3['mean_rest']:+.4f}({T3['n_rest']})")
    print(f"  P2  IS={sub['IS']['stat']:+.4f}({sub['IS']['K']}d) OOS={sub['OOS']['stat']:+.4f}"
          f"({sub['OOS']['K']}d) agree={sub['sign_agree']}")
    print(f"  A2  short={strat['short_days']['stat']:+.4f}({strat['short_days']['days']}d) "
          f"long={strat['long_days']['stat']:+.4f}({strat['long_days']['days']}d) med_nd={med}")
    print(f"  A3  " + "  ".join(f"{k}={v['stat']:+.4f}" for k, v in a3.items()))
    print(f"  H196 b(var scaling)={b:+.3f} ICC={icc:+.4f} rho(nd,S)={res['H196_exploratory']['rho_nd_S']:+.4f} "
          f"rho(nd,meanR)={res['H196_exploratory']['rho_nd_m']:+.4f}")
    print(f"  quart: " + " | ".join(f"{k}:nd{v['nd_mean']:.1f} Ssum{v['S_sum']:+.1f} mR{v['meanR']:+.3f}"
                                    for k, v in quart.items()))

# ---- P3: レーン間符号一致
OUT["P3_lane_agree"] = bool(np.sign(OUT["M5"]["T1"]["stat"]) == np.sign(OUT["M15"]["T1"]["stat"]))

# ---- 判定
hits = [(t, l) for l in ("M5", "M15") for t in ("T1", "T2", "T3")
        if OUT[l][t]["p_two"] < ALPHA]
OUT["verdict"] = dict(
    P1=bool(hits), hits=[f"{l}:{t}" for t, l in hits],
    P2=OUT["M5"]["P2_is_oos"]["sign_agree"],
    P3=OUT["P3_lane_agree"],
    P4=OUT["M5"]["P4"]["PASS"],
)
claim = (OUT["M5"]["T1"]["p_two"] < ALPHA and OUT["verdict"]["P2"]
         and OUT["verdict"]["P3"] and OUT["M5"]["T2"]["p_two"] < ALPHA)
OUT["verdict"]["CLAIM_ALLOWED"] = bool(claim)

# ---- 凍結後の fresh 窓（記述のみ）
fresh = {}
for tag, fn in LANES:
    r_all, _ = load_lane(fn, freeze=None)
    r_fz, _ = load_lane(fn, freeze=FREEZE)
    ids = {r["id"] for r in r_fz}
    nw = [r for r in r_all if r["id"] not in ids and np.isfinite(r["R"])]
    fresh[tag] = dict(n_new=len(nw), sumR=float(sum(r["R"] for r in nw)) if nw else 0.0,
                      days=sorted({r["day"] for r in nw}))
OUT["fresh_after_freeze_descriptive_only"] = fresh
print("\nfresh after freeze (descriptive only):", json.dumps(fresh, ensure_ascii=False))
print("VERDICT:", json.dumps(OUT["verdict"], ensure_ascii=False))

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c142_within_day_order.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
