# -*- coding: utf-8 -*-
"""
[c144] H198 — 日内順番 ORD の効果は「SL 到達率の 2 値チャネル」に宿るのか。
事前固定 data/c144_prereg.md（本スクリプトを書く前に保存済み・以後改変しない）。
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 20261226
B = 20000
NTEST = 6
ALPHA = 0.10 / NTEST
Z80 = 0.8416212335729143
t0 = time.time()
OUT = {"prereg": "data/c144_prereg.md", "freeze": FREEZE, "seed": SEED,
       "alpha_bonf": ALPHA, "B": B, "NTEST": NTEST}

G0_REF = {"M5": dict(n=584, K=71, meanR=0.04758),
          "M15": dict(n=186, K=39, meanR=0.07663)}


def readdates(fn):
    ds = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        next(f)
        for line in f:
            line = line.strip()
            if line:
                ds.append(line.split(",")[0])
    return set(ds)


FOMC = readdates("FOMC_dates.csv")


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


# ---------------- 道具（c142 と同一定義・改変禁止） ----------------
def groups_by_key(key):
    out = {}
    for v in np.unique(key):
        out[v] = np.where(key == v)[0]
    return out


def centered_within(vals, idx_groups, min_n=2):
    c = np.zeros(len(vals))
    for g in idx_groups.values():
        if len(g) >= min_n:
            r = rankdata(vals[g])
            c[g] = r - r.mean()
    return c


def perm_stat(cX, cY, idx_groups, rng, B, min_n=2, want_null=False):
    """群内で Y を置換したときの統計量の帰無分布と観測値。"""
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    obs = float((cX * cY).sum() / den) if den > 0 else np.nan
    gl = [g for g in idx_groups.values() if len(g) >= min_n]
    bylen = {}
    for g in gl:
        bylen.setdefault(len(g), []).append(g)
    blocks = []
    for L, gs in bylen.items():
        GX = np.stack([cX[g] for g in gs])
        GY = np.stack([cY[g] for g in gs])
        blocks.append((GX, GY))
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
    p = (np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)
    sd = float(null.std())
    r = dict(stat=obs, p_two=float(p), null_sd=sd, null_mean=float(null.mean()),
             z=(obs / sd if sd > 0 else np.nan),
             crit=float(np.quantile(np.abs(null), 1 - ALPHA)),
             n_groups=len(gl), n=int(sum(len(g) for g in gl)))
    r["MDE80_stat_units"] = r["crit"] + Z80 * sd
    r["obs_over_MDE80"] = abs(obs) / r["MDE80_stat_units"] if r["MDE80_stat_units"] > 0 else np.nan
    if want_null:
        r["_null"] = null
    return r


def simple_stat(cX, cY):
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def wd_stat(X, Y, DAYv, mask=None):
    """日内中心化相関（点推定のみ・置換なし）"""
    if mask is None:
        mask = np.ones(len(X), bool)
    dgx = groups_by_key(DAYv[mask])
    cx = centered_within(X[mask], dgx)
    cy = centered_within(Y[mask], dgx)
    return simple_stat(cx, cy), int(mask.sum()), len(dgx)


# ---------------- 本体 ----------------
for tag, fn in LANES:
    rows_all, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows_all, byday)
    ok = np.isfinite(o["R"])
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float)
    CLK = o["CLK"][ok]; mIS = o["mIS"][ok]
    rows = [r for r in rows_all if np.isfinite(r["R"])]
    SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rows])
    HOLD = np.array([r["hold"] for r in rows])
    SPR = np.array([r["spread_pt"] for r in rows])
    K = len(set(DAY.tolist()))

    res = {"tag": tag, "n": int(len(R)), "K": int(K), "sumR": float(R.sum()),
           "meanR": float(R.mean()), "n_SL": int(SL.sum()), "SL_rate": float(SL.mean())}

    # ---- G0 母数ゲート（n / K / meanR の 3 点）
    ref = G0_REF[tag]
    g0 = dict(n_ok=int(len(R)) == ref["n"], K_ok=K == ref["K"],
              mean_ok=abs(R.mean() - ref["meanR"]) < 5e-5)
    # 恒等式の確認: R == -1 <=> SL
    g0["identity_ok"] = bool(np.all((R == -1.0) == (SL == 1.0)))
    g0["PASS"] = all(g0.values())
    res["G0"] = g0
    print(f"=== {tag} n={len(R)} K={K} meanR={R.mean():+.5f} SLrate={SL.mean():.4f} G0={g0['PASS']}")
    if not g0["PASS"]:
        print("   !! G0 MISMATCH", g0, "ref=", ref)

    dg = groups_by_key(DAY)

    # ---- 参照量 T1R（主族の外）: ORD x R 日内中心化（c142 T1 の再計算）
    cO = centered_within(ORD, dg); cR = centered_within(R, dg)
    T1R = perm_stat(cO, cR, dg, np.random.default_rng(SEED + 1), B)
    res["T1R_reference_not_in_family"] = T1R

    # ---- T1b: ORD x 1{SL} 日内中心化
    cB = centered_within(SL, dg)
    T1b = perm_stat(cO, cB, dg, np.random.default_rng(SEED + 2), B)
    res["T1b"] = T1b

    # ---- T2b: clock 統制（3h ビン内中心化）
    bg = groups_by_key(clockbins(CLK, 8))
    T2b = perm_stat(centered_within(ORD, bg), centered_within(SL, bg), bg,
                    np.random.default_rng(SEED + 3), B)
    res["T2b"] = T2b

    # ---- T3b: 非 SL 建玉のみで ORD x R（大きさチャネル）
    nz = SL == 0.0
    dgw = groups_by_key(DAY[nz])
    T3b = perm_stat(centered_within(ORD[nz], dgw), centered_within(R[nz], dgw), dgw,
                    np.random.default_rng(SEED + 4), B)
    T3b["n_nonSL"] = int(nz.sum())
    res["T3b"] = T3b

    # ---- P2: 在/外（取引日の前半/後半）で T1b の符号
    sub = {}
    for name, m in (("IS", mIS), ("OOS", ~mIS)):
        s, nn, kk = wd_stat(ORD, SL, DAY, m)
        sub[name] = dict(stat=s, n=nn, K=kk)
    sub["sign_agree"] = bool(np.sign(sub["IS"]["stat"]) == np.sign(sub["OOS"]["stat"]))
    res["P2_is_oos"] = sub

    # ---- P4: 分解能の床
    log10perm = float(sum(np.log10(np.arange(1, len(g) + 1)).sum()
                          for g in dg.values() if len(g) >= 2))
    res["P4"] = dict(log10_total_perms=log10perm, min_attainable_p=1.0 / (B + 1.0),
                     PASS=bool(log10perm > 4 and 1.0 / (B + 1.0) < ALPHA))

    # ---- P5: チャネル分離（z 比較）
    res["P5"] = dict(z_T1b=T1b["z"], z_T1R=T1R["z"], z_T3b=T3b["z"],
                     binary_more_powerful=bool(abs(T1b["z"]) > abs(T1R["z"])),
                     binary_beats_magnitude=bool(abs(T1b["z"]) > abs(T3b["z"])))
    res["P5"]["PASS"] = bool(res["P5"]["binary_more_powerful"] and res["P5"]["binary_beats_magnitude"])

    # ================= §5 反証 =================
    atk = {}

    # A0: 媒介 ORD -> hold -> SL（日 x hold 四分位 の二重中心化）
    hok = np.isfinite(HOLD)
    hq = np.full(len(HOLD), -1)
    if hok.sum() > 8:
        qs = np.quantile(HOLD[hok], [0.25, 0.5, 0.75])
        hq[hok] = np.searchsorted(qs, HOLD[hok], side="right")
    key2 = np.array([f"{d}|{q}" for d, q in zip(DAY, hq)])
    dg2 = groups_by_key(key2[hok])
    a0 = perm_stat(centered_within(ORD[hok], dg2), centered_within(SL[hok], dg2), dg2,
                   np.random.default_rng(SEED + 10), B)
    a0["rho_ORD_hold_withinday"] = wd_stat(ORD, HOLD, DAY, hok)[0]
    a0["rho_hold_SL_withinday"] = wd_stat(HOLD, SL, DAY, hok)[0]
    a0["shrink_vs_T1b"] = (abs(a0["stat"]) / abs(T1b["stat"])) if T1b["stat"] else np.nan
    atk["A0_mediation_hold"] = a0

    # A1: 同値保存注入（順序づけ確率 q）— 2 値応答に対する正しい MDE
    rngq = np.random.default_rng(SEED + 11)
    gl = [g for g in dg.values() if len(g) >= 2]
    qcurve = {}
    for q in (0.05, 0.10, 0.20, 0.40):
        hit = 0
        REP = 200
        for _ in range(REP):
            Yq = SL.copy()
            for g in gl:
                # 日内で ORD 昇順に「遅いほど SL でない」方向へ確率 q で並べ替える
                vals = Yq[g].copy()
                if vals.max() == vals.min():
                    continue
                if rngq.random() < q:
                    vals = np.sort(vals)[::-1]   # 早い=SL / 遅い=非SL へ整列
                else:
                    rngq.shuffle(vals)
                Yq[g] = vals
            s = simple_stat(centered_within(ORD, dg), centered_within(Yq, dg))
            if abs(s) >= T1b["crit"]:
                hit += 1
        qcurve[f"q={q}"] = hit / REP
    # カナリア: q=0（完全帰無）での検出率は α 近傍であるべき
    hit0 = 0
    for _ in range(200):
        Yq = SL.copy()
        for g in gl:
            v = Yq[g].copy(); rngq.shuffle(v); Yq[g] = v
        if abs(simple_stat(centered_within(ORD, dg), centered_within(Yq, dg))) >= T1b["crit"]:
            hit0 += 1
    atk["A1_MDE"] = dict(crit_stat_units=T1b["crit"], null_sd=T1b["null_sd"],
                         MDE80_stat_units=T1b["MDE80_stat_units"],
                         obs=T1b["stat"], obs_over_MDE80=T1b["obs_over_MDE80"],
                         q_injection_power=qcurve, canary_q0=hit0 / 200.0)

    # A2: 日長の層別
    nd = {d: len(g) for d, g in dg.items()}
    med = float(np.median(list(nd.values())))
    strat = {}
    for name, sel in (("short_days", lambda v: v <= med), ("long_days", lambda v: v > med)):
        days = [d for d, v in nd.items() if sel(v) and v >= 2]
        if not days:
            strat[name] = None; continue
        dgx = {d: dg[d] for d in days}
        strat[name] = dict(stat=simple_stat(centered_within(ORD, dgx), centered_within(SL, dgx)),
                           days=len(days), n=int(sum(len(g) for g in dgx.values())))
    strat["median_nd"] = med
    strat["sign_agree"] = bool(strat["short_days"] and strat["long_days"] and
                               np.sign(strat["short_days"]["stat"]) == np.sign(strat["long_days"]["stat"]))
    atk["A2_nd_strata"] = strat

    # A3: プラセボ応答 = spread_pt（建玉時点で既知）
    sok = np.isfinite(SPR)
    if sok.sum() > 10:
        dgs = groups_by_key(DAY[sok])
        a3 = perm_stat(centered_within(ORD[sok], dgs), centered_within(SPR[sok], dgs), dgs,
                       np.random.default_rng(SEED + 12), B)
        a3["n_finite_spread"] = int(sok.sum())
        a3["z_ratio_vs_T1b"] = abs(a3["z"]) / abs(T1b["z"]) if T1b["z"] else np.nan
    else:
        a3 = dict(note="spread_pt が不足", n_finite_spread=int(sok.sum()))
    atk["A3_placebo_spread"] = a3

    # A4: 暦の交絡（c143 の前方被覆 100% ラベル）
    isf = np.array([d in FOMC for d in DAY])
    ismon = np.array([dow(d) == 0 for d in DAY])
    a4 = {}
    for name, m in (("drop_FOMC", ~isf), ("drop_MON", ~ismon),
                    ("drop_both", ~(isf | ismon))):
        s, nn, kk = wd_stat(ORD, SL, DAY, m)
        a4[name] = dict(stat=s, n=nn, K=kk)
    a4["n_FOMC_trades"] = int(isf.sum()); a4["n_MON_trades"] = int(ismon.sum())
    a4["sign_stable"] = bool(all(np.sign(v["stat"]) == np.sign(T1b["stat"])
                                 for k, v in a4.items() if isinstance(v, dict) and "stat" in v))
    atk["A4_calendar"] = a4

    res["attacks"] = atk

    # ---- 記述: ORD 別の SL 率
    res["desc_ord_SLrate"] = {str(k): [int((ORD == k).sum()), float(SL[ORD == k].mean())]
                              for k in range(0, 5) if (ORD == k).sum() > 0}
    res["desc_ord_SLrate"]["ge5"] = [int((ORD >= 5).sum()), float(SL[ORD >= 5].mean())]

    OUT[tag] = res
    print(f"  T1R(ref R)  stat={T1R['stat']:+.4f} p={T1R['p_two']:.4f} z={T1R['z']:+.3f}")
    print(f"  T1b(SL bin) stat={T1b['stat']:+.4f} p={T1b['p_two']:.4f} z={T1b['z']:+.3f} "
          f"HIT={T1b['p_two'] < ALPHA}  obs/MDE80={T1b['obs_over_MDE80']:.3f}")
    print(f"  T2b(clock)  stat={T2b['stat']:+.4f} p={T2b['p_two']:.4f} z={T2b['z']:+.3f} "
          f"HIT={T2b['p_two'] < ALPHA}")
    print(f"  T3b(mag)    stat={T3b['stat']:+.4f} p={T3b['p_two']:.4f} z={T3b['z']:+.3f} "
          f"HIT={T3b['p_two'] < ALPHA}  n={T3b['n_nonSL']}")
    print(f"  P2 IS={sub['IS']['stat']:+.4f}({sub['IS']['K']}d) OOS={sub['OOS']['stat']:+.4f}"
          f"({sub['OOS']['K']}d) agree={sub['sign_agree']}")
    print(f"  P5 |z|T1b={abs(T1b['z']):.3f} vs T1R={abs(T1R['z']):.3f} vs T3b={abs(T3b['z']):.3f} "
          f"PASS={res['P5']['PASS']}")
    print(f"  A0 mediation stat={a0['stat']:+.4f} p={a0['p_two']:.4f} shrink={a0['shrink_vs_T1b']:.3f} "
          f"rho(ORD,hold)={a0['rho_ORD_hold_withinday']:+.4f} rho(hold,SL)={a0['rho_hold_SL_withinday']:+.4f}")
    print(f"  A1 crit={T1b['crit']:.4f} MDE80={T1b['MDE80_stat_units']:.4f} canary_q0={atk['A1_MDE']['canary_q0']:.3f} "
          f"q={atk['A1_MDE']['q_injection_power']}")
    print(f"  A2 short={strat['short_days']['stat']:+.4f} long={strat['long_days']['stat']:+.4f} "
          f"agree={strat['sign_agree']}")
    if "stat" in a3:
        print(f"  A3 placebo spread stat={a3['stat']:+.4f} p={a3['p_two']:.4f} z={a3['z']:+.3f} "
              f"ratio={a3['z_ratio_vs_T1b']:.3f}")
    print(f"  A4 " + " ".join(f"{k}={v['stat']:+.4f}({v['K']}d)" for k, v in a4.items()
                              if isinstance(v, dict) and "stat" in v) + f" stable={a4['sign_stable']}")
    print(f"  desc SLrate by ORD: {res['desc_ord_SLrate']}")

# ---- 判定
hits = [f"{l}:{t}" for l in ("M5", "M15") for t in ("T1b", "T2b", "T3b")
        if OUT[l][t]["p_two"] < ALPHA]
V = dict(
    P1=bool([h for h in hits if h.endswith("T1b")]),
    P1_all_hits=hits,
    P2=bool(OUT["M5"]["P2_is_oos"]["sign_agree"] and OUT["M15"]["P2_is_oos"]["sign_agree"]),
    P3=bool(np.sign(OUT["M5"]["T1b"]["stat"]) == np.sign(OUT["M15"]["T1b"]["stat"])),
    P4=bool(OUT["M5"]["P4"]["PASS"] and OUT["M15"]["P4"]["PASS"]),
    P5=bool(OUT["M5"]["P5"]["PASS"]),
)
V["direction_as_predicted_negative"] = bool(OUT["M5"]["T1b"]["stat"] < 0 and OUT["M15"]["T1b"]["stat"] < 0)
V["CLAIM_ALLOWED"] = bool(OUT["M5"]["T1b"]["p_two"] < ALPHA and V["P2"] and V["P3"] and V["P5"])
OUT["verdict"] = V

# ---- 凍結後の fresh 窓（記述のみ）
fresh = {}
for tag, fn in LANES:
    r_all, _ = load_lane(fn, freeze=None)
    r_fz, _ = load_lane(fn, freeze=FREEZE)
    ids = {r["id"] for r in r_fz}
    nw = [r for r in r_all if r["id"] not in ids and np.isfinite(r["R"])]
    fresh[tag] = dict(n_new=len(nw), sumR=float(sum(r["R"] for r in nw)) if nw else 0.0,
                      n_SL=sum(1 for r in nw if r["reason"] == "SL"),
                      days=sorted({r["day"] for r in nw}))
OUT["fresh_after_freeze_descriptive_only"] = fresh
print("\nfresh after freeze (descriptive only):", json.dumps(fresh, ensure_ascii=False))
print("VERDICT:", json.dumps(V, ensure_ascii=False))

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "c144_sl_binary_channel.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"[done] {OUT['elapsed_s']}s -> {p}")
