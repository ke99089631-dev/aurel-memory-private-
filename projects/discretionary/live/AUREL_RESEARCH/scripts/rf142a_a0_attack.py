# -*- coding: utf-8 -*-
"""
[rf142a] 反証レーン — c142 (findings/2026-12-25.md) の §5 A0 を壊しにいく。
事前固定: data/rf142_prereg.md（本スクリプトを書く前に保存済み）

標的 C-A0: 「観測効果は MDE80 の 62-70% = 決着可能域のすぐ下」+「6/6 サブ集合同符号は
           『何も無い』世界の典型ではない」 => H195 は未決・2027 春に決着。
足は 2 本だけ: (足1) 効果量/MDE80、(足2) サブ集合の符号一致。

RF0 カナリア / RF1 条件付き符号一致 / RF2 勝者の呪い / RF3 look-ahead
RF4 コスト倍 / RF5 path 応答の従属 / RF6 外挿 / RF7 レジーム

読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import (load_lane, build, rankdata, clockbins, setup_log_times,
                          jst_epoch, utcday, DATA, LANES, START_DAY)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

FREEZE = "2026-12-24 12:30:00"      # c142 と同一（G0 規約）
RF_SEED = 20261227                  # c142 の 20261225 とは別系列
B = 20000
T0 = time.time()
OUT = {"freeze": FREEZE, "seed": RF_SEED, "B": B, "prereg": "data/rf142_prereg.md"}

# c142 §3 の観測値（破壊対象の数字）
C142 = {"M5":  dict(T1=0.0989, T2=0.0554, nullsd=0.0490, MDE80=0.1585, crit=0.1173,
                    n=584, K=71),
        "M15": dict(T1=0.2150, T2=0.0444, nullsd=0.0950, MDE80=0.3074, crit=0.2274,
                    n=186, K=39)}
Z80 = 0.8416
ALPHA = 0.10 / 6
ZCRIT = 2.3940                      # 両側 alpha=1/60 の正規臨界点


# ================================================================= 道具
def center_within(vals, groups, min_n=2):
    """群内で順位中心化（min_n 未満の群は 0）"""
    c = np.zeros(len(vals))
    for g in groups:
        if len(g) >= min_n:
            r = rankdata(vals[g])
            c[g] = r - r.mean()
    return c


def day_groups(DAY):
    return [np.where(DAY == d)[0] for d in sorted(set(DAY.tolist()))]


def stat_of(cX, cY, idx=None):
    """部分集合 idx 上での T1（分母もその部分集合で取り直す）"""
    if idx is not None:
        cX, cY = cX[idx], cY[idx]
    den = math.sqrt(float((cX * cX).sum()) * float((cY * cY).sum()))
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def analytic_null_sd(cX, cY, groups, min_n=2):
    """日内置換帰無のもとでの T1 の厳密な sd。
    Var(Σ cX·cY~) = Σ_d SXX_d·SYY_d/(n_d-1)（群内中心化済みのとき）"""
    num_var = 0.0
    sxx_t = 0.0; syy_t = 0.0
    for g in groups:
        if len(g) < min_n:
            continue
        sxx = float((cX[g] ** 2).sum()); syy = float((cY[g] ** 2).sum())
        num_var += sxx * syy / (len(g) - 1.0)
        sxx_t += sxx; syy_t += syy
    den = math.sqrt(sxx_t * syy_t)
    return math.sqrt(num_var) / den if den > 0 else np.nan


def blocks_by_len(groups, min_n=2):
    """日を長さごとに束ねる -> [(L, day_ids(m,), idx(m,L))]"""
    bl = {}
    for j, g in enumerate(groups):
        if len(g) >= min_n:
            bl.setdefault(len(g), []).append((j, g))
    out = []
    for L, items in bl.items():
        ids = np.array([j for j, _ in items], int)
        idx = np.stack([g for _, g in items])
        out.append((L, ids, idx))
    return out


def perm_day_numerators(cX, cY, groups, rng, B, chunk=2000, min_n=2):
    """日内で cY を置換したときの **日ごとの分子** を (B, K) で返す。
    部分集合統計量は『その部分集合の日の分子を足して固定分母で割る』だけで出せる。"""
    K = len(groups)
    bl = blocks_by_len(groups, min_n)
    out = np.zeros((B, K))
    done = 0
    while done < B:
        c = min(chunk, B - done)
        acc = np.zeros((c, K))
        for L, ids, idx in bl:
            GX = cX[idx]                                  # (m, L) 固定
            GY = cY[idx]                                   # (m, L) 置換対象
            P = rng.permuted(np.broadcast_to(GY, (c, GY.shape[0], L)), axis=2)
            acc[:, ids] = np.einsum("ml,cml->cm", GX, P)
            del P
        out[done:done + c] = acc
        done += c
    return out


def perm_day_numerators_joint(cX, YS, groups, rng, B, chunk=2000, min_n=2):
    """RF5 用: **建玉ごと束ねたまま**日内置換し、応答ごとの日分子を返す。
    YS: {name: 群内中心化済み配列}。全応答に**同一の置換**を当てる。"""
    K = len(groups)
    bl = blocks_by_len(groups, min_n)
    names = list(YS)
    out = {nm: np.zeros((B, K)) for nm in names}
    done = 0
    while done < B:
        c = min(chunk, B - done)
        acc = {nm: np.zeros((c, K)) for nm in names}
        for L, ids, idx in bl:
            m = idx.shape[0]
            GX = cX[idx]
            key = rng.random((c, m, L))
            pi = np.argsort(key, axis=2, kind="stable")    # 同一置換を全応答へ
            for nm in names:
                GY = np.broadcast_to(YS[nm][idx], (c, m, L))
                P = np.take_along_axis(GY, pi, axis=2)
                acc[nm][:, ids] = np.einsum("ml,cml->cm", GX, P)
            del key, pi
        for nm in names:
            out[nm][done:done + c] = acc[nm]
        done += c
    return out


# ================================================================= 読込 + G0
LANE = {}
print("=" * 78)
print("[G0] 母数ゲート（c142 §3 の数字を独立に再現できるか）")
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORD = o["ORD"][ok].astype(float)
    CLK = o["CLK"][ok]; A = o["A"][ok]; GAP = o["GAP"][ok]; OWN = o["OWN"][ok]
    mIS = o["mIS"][ok]
    groups = day_groups(DAY)
    cO = center_within(ORD, groups); cR = center_within(R, groups)
    t1 = stat_of(cO, cR)
    sd_a = analytic_null_sd(cO, cR, groups)
    LANE[tag] = dict(fn=fn, rows=rows_ok, byday=byday, R=R, DAY=DAY, ORD=ORD, CLK=CLK,
                     A=A, GAP=GAP, OWN=OWN, mIS=mIS, groups=groups, cO=cO, cR=cR,
                     T1=t1, sd_analytic=sd_a, K=len(groups), n=int(len(R)))
    ref = C142[tag]
    g0 = dict(n_ok=int(len(R)) == ref["n"], K_ok=len(groups) == ref["K"],
              T1_ok=abs(t1 - ref["T1"]) < 1e-3)
    g0["PASS"] = all(g0.values())
    LANE[tag]["G0"] = g0
    print(f"  {tag}: n={len(R)} K={len(groups)} T1={t1:+.4f} (c142={ref['T1']:+.4f}) "
          f"sd_analytic={sd_a:.4f} (c142_sim={ref['nullsd']:.4f})  G0={g0['PASS']}")
OUT["G0"] = {t: LANE[t]["G0"] for t in LANE}
OUT["G0_pass"] = all(LANE[t]["G0"]["PASS"] for t in LANE)
print(f"[G0] PASS = {OUT['G0_pass']}")

# ================================================================= RF0 カナリア
print("\n" + "=" * 78)
print("[RF0] 較正カナリア（解析式 sd vs 置換 sd / 条件付き機構の応答）")
OUT["RF0"] = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    rng = np.random.default_rng(RF_SEED + 1)
    nums = perm_day_numerators(L["cO"], L["cR"], L["groups"], rng, 4000)
    den = math.sqrt(float((L["cO"] ** 2).sum()) * float((L["cR"] ** 2).sum()))
    sim = nums.sum(axis=1) / den
    rel = abs(sim.std() - L["sd_analytic"]) / L["sd_analytic"]
    OUT["RF0"][tag] = dict(sd_sim=float(sim.std()), sd_analytic=L["sd_analytic"],
                           rel_err=float(rel), sd_sim_mean=float(sim.mean()),
                           c142_sim_sd=C142[tag]["nullsd"],
                           PASS=bool(rel < 0.05))
    print(f"  {tag}: sd_sim={sim.std():.5f} sd_analytic={L['sd_analytic']:.5f} "
          f"rel_err={rel:.4f} PASS={rel < 0.05}")
OUT["RF0"]["PASS"] = all(OUT["RF0"][t]["PASS"] for t in ("M5", "M15"))

# ================================================================= RF1 条件付き符号一致
print("\n" + "=" * 78)
print("[RF1] 条件付き符号一致 — 『6/6 同符号』は帰無でどれくらい普通か（主攻撃・足2）")
RF1 = {}
sub_signs = {}      # tag -> dict(name -> (B,) 符号)
full_abs = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    groups, cO, cR = L["groups"], L["cO"], L["cR"]
    rng = np.random.default_rng(RF_SEED + 11)
    nums = perm_day_numerators(cO, cR, groups, rng, B)       # (B, K)

    # 日マスク: A2（日長中央値）/ P2（取引日の前半後半）
    nd = np.array([len(g) for g in groups], float)
    med = float(np.median(nd))
    days_sorted = sorted(set(L["DAY"].tolist()))
    cut = (len(days_sorted) + 1) // 2
    is_day = np.array([d in set(days_sorted[:cut]) for d in days_sorted])
    masks = {"A2_short": nd <= med, "A2_long": nd > med,
             "P2_IS": is_day, "P2_OOS": ~is_day}
    # 各部分集合の固定分母（置換不変）と観測統計量
    cell = {}
    sg = {}
    for nm, dm in masks.items():
        idx = np.concatenate([groups[j] for j in range(len(groups)) if dm[j]])
        den = math.sqrt(float((cO[idx] ** 2).sum()) * float((cR[idx] ** 2).sum()))
        obs = stat_of(cO, cR, idx)
        nullv = nums[:, dm].sum(axis=1) / den if den > 0 else np.zeros(B)
        cell[nm] = dict(obs=obs, days=int(dm.sum()), n=int(len(idx)),
                        null_sd=float(nullv.std()))
        sg[nm] = np.sign(nullv)
    den_f = math.sqrt(float((cO ** 2).sum()) * float((cR ** 2).sum()))
    full_null = nums.sum(axis=1) / den_f
    sg["FULL"] = np.sign(full_null)
    cell["FULL"] = dict(obs=L["T1"], days=L["K"], n=L["n"], null_sd=float(full_null.std()))
    sub_signs[tag] = sg
    full_abs[tag] = np.abs(full_null)
    RF1[tag] = dict(cells=cell, median_nd=med)
    print(f"  {tag} 観測: " + "  ".join(f"{k}={v['obs']:+.4f}({v['days']}d)"
                                        for k, v in cell.items()))

# 条件付け: 両レーンで |T1_full| >= 観測
condA = full_abs["M5"] >= abs(LANE["M5"]["T1"])
condB = full_abs["M15"] >= abs(LANE["M15"]["T1"])
cond_both = condA & condB
print(f"  条件 |T1|>=obs : M5 {condA.mean():.4f} / M15 {condB.mean():.4f} "
      f"/ 同時 {cond_both.mean():.4f}  (n_cond={int(cond_both.sum())})")


def agree_prob(names_by_tag, cond):
    """指定セル群の符号が全て一致する確率（cond の中で）"""
    cols = []
    for tag, names in names_by_tag.items():
        for nm in names:
            cols.append(sub_signs[tag][nm][cond])
    Mx = np.vstack(cols)
    allpos = np.all(Mx > 0, axis=0)
    allneg = np.all(Mx < 0, axis=0)
    return float(np.mean(allpos | allneg)), int(Mx.shape[0]), int(Mx.shape[1])


variants = {
    # c142「6/6」の最も素直な解釈: A2 の 4 セル + レーン 2 つ
    "6cell_A2x4_plus_lanes2": {"M5": ["A2_short", "A2_long", "FULL"],
                               "M15": ["A2_short", "A2_long", "FULL"]},
    "4cell_A2_only":          {"M5": ["A2_short", "A2_long"],
                               "M15": ["A2_short", "A2_long"]},
    "4cell_P2_isoos":         {"M5": ["P2_IS", "P2_OOS"],
                               "M15": ["P2_IS", "P2_OOS"]},
    "2cell_lanes_only":       {"M5": ["FULL"], "M15": ["FULL"]},
    "10cell_everything":      {"M5": ["A2_short", "A2_long", "P2_IS", "P2_OOS", "FULL"],
                               "M15": ["A2_short", "A2_long", "P2_IS", "P2_OOS", "FULL"]},
}
RF1["agreement"] = {}
for vn, spec in variants.items():
    p_cond, ncell, nd_ = agree_prob(spec, cond_both)
    p_unc, _, _ = agree_prob(spec, np.ones(B, bool))
    naive = 2.0 ** (1 - ncell)
    RF1["agreement"][vn] = dict(cells=ncell, p_given_T1=p_cond, p_uncond=p_unc,
                                naive_2pow=naive, n_cond=nd_,
                                overstatement=float(p_cond / naive) if naive > 0 else None)
    print(f"  {vn:26s} cells={ncell:2d}  P(同符号|帰無,|T1|>=obs)={p_cond:.4f}  "
          f"素朴な 2^-(k-1)={naive:.4f}  誇張倍率={p_cond/naive:5.1f}x")

# レーン内だけ（レーンの符号一致 0.5 を分離して見る）
RF1["within_lane_given_T1"] = {}
for tag in ("M5", "M15"):
    c = condA if tag == "M5" else condB
    s = sub_signs[tag]
    ag = np.mean(np.sign(s["A2_short"][c]) == np.sign(s["A2_long"][c]))
    ag2 = np.mean(np.sign(s["P2_IS"][c]) == np.sign(s["P2_OOS"][c]))
    RF1["within_lane_given_T1"][tag] = dict(A2_pair=float(ag), P2_pair=float(ag2))
    print(f"  {tag}: P(A2 の 2 層が同符号 | |T1|>=obs) = {ag:.4f} / "
          f"P(在外 2 ブロックが同符号 | ...) = {ag2:.4f}   ← ほぼ自動なら証拠ではない")
lane_sign = float(np.mean(sub_signs["M5"]["FULL"] == sub_signs["M15"]["FULL"]))
RF1["lane_sign_agree_uncond"] = lane_sign
print(f"  P(M5 と M15 の符号が一致 | 帰無) = {lane_sign:.4f}  ← これだけが本物の 1 bit")

B1 = bool(RF1["agreement"]["6cell_A2x4_plus_lanes2"]["p_given_T1"] >= 0.50)
RF1["B1_fired"] = B1
OUT["RF1"] = RF1
print(f"  => B1（符号一致は証拠価値ゼロ）= {B1}")

# ================================================================= RF2 勝者の呪い
print("\n" + "=" * 78)
print("[RF2] 勝者の呪い — チャネル横断 max|T1| の帰無に対して観測はどこか（足1）")
RF2 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    groups = L["groups"]
    rows = L["rows"]
    SP = np.array([r["spread_pt"] for r in rows], float)
    SL = np.array([r["slip_pt"] for r in rows], float)
    chans = {"ORD": L["ORD"], "CLK": L["CLK"], "OWN": L["OWN"],
             "spread_pt": SP, "slip_pt": SL}
    # 全セルが有限なチャネルのみ（共通の index 集合 = 共通の置換スキーム）
    use = {k: v for k, v in chans.items() if np.isfinite(v).all()}
    dropped = [k for k in chans if k not in use]
    # A / GAP は ORD==0 で NaN なので別枠（自前の index 集合で単独報告）
    rng = np.random.default_rng(RF_SEED + 21)
    nums = perm_day_numerators(L["cO"], L["cR"], groups, rng, B)   # cY=R の置換は共通
    den_cache = {}
    null_mat = []
    obs_vec = {}
    for k, v in use.items():
        cX = center_within(np.asarray(v, float), groups)
        den = math.sqrt(float((cX ** 2).sum()) * float((L["cR"] ** 2).sum()))
        obs_vec[k] = stat_of(cX, L["cR"])
        # チャネルごとに cX が違うので分子を取り直す（同じ R 置換を使う）
        rng_k = np.random.default_rng(RF_SEED + 21)   # ★同一 seed = 同一 R 置換
        nk = perm_day_numerators(cX, L["cR"], groups, rng_k, B)
        null_mat.append(np.abs(nk.sum(axis=1) / den))
        den_cache[k] = den
    NM = np.vstack(null_mat)                     # (C, B)
    mx = NM.max(axis=0)
    obs = abs(L["T1"])
    p_sel = float((np.sum(mx >= obs) + 1.0) / (B + 1.0))
    rank_obs = sorted(obs_vec, key=lambda k: -abs(obs_vec[k]))
    RF2[tag] = dict(channels=list(use), dropped_nan_channels=dropped,
                    obs_by_channel={k: float(v) for k, v in obs_vec.items()},
                    channel_rank_by_absT1=rank_obs,
                    ORD_is_max=bool(rank_obs[0] == "ORD"),
                    max_null_median=float(np.median(mx)),
                    max_null_q=[float(np.percentile(mx, q)) for q in (50, 90, 95)],
                    obs_absT1=obs, p_selection_corrected=p_sel,
                    single_channel_p=float((np.sum(NM[list(use).index("ORD")] >= obs) + 1.0)
                                           / (B + 1.0)))
    print(f"  {tag}: チャネル={list(use)} (NaN 除外={dropped})")
    print(f"        観測 |T1| 順位: " + " > ".join(f"{k}({obs_vec[k]:+.4f})" for k in rank_obs))
    print(f"        max|T1| 帰無 中央値={np.median(mx):.4f} q95={np.percentile(mx,95):.4f} "
          f"/ 観測={obs:.4f}")
    print(f"        選択補正後 p = {p_sel:.4f}  (単独 p = {RF2[tag]['single_channel_p']:.4f})")
B2 = all(abs(LANE[t]["T1"]) <= RF2[t]["max_null_median"] for t in ("M5", "M15"))
RF2["B2_fired"] = bool(B2)
OUT["RF2"] = RF2
print(f"  => B2（選択の床と区別できない）= {B2}")

# ================================================================= RF3 look-ahead
print("\n" + "=" * 78)
print("[RF3] look-ahead — 因果 ORD（logged_at <= 自分の break_time）で T1/T2 を再計算（足1）")
RF3 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    st = setup_log_times(L["fn"], FREEZE)
    byd = {}
    for sid, (bt, la) in st.items():
        d = utcday(bt)
        if d >= START_DAY:
            byd.setdefault(d, []).append((bt, jst_epoch(la)))
    for d in byd:
        byd[d].sort()
    ORD_rt = np.empty(len(L["R"]))
    lat = []
    for i, r in enumerate(L["rows"]):
        lst = byd.get(r["day"], [])
        ORD_rt[i] = sum(1 for bt, la in lst
                        if bt < r["bt"] and np.isfinite(la) and la <= r["bt"])
        own = jst_epoch(r["setup_logged"])
        if np.isfinite(own):
            lat.append(own - r["bt"])
    groups = L["groups"]
    cOrt = center_within(ORD_rt, groups)
    t1_rt = stat_of(cOrt, L["cR"])
    sd_rt = analytic_null_sd(cOrt, L["cR"], groups)
    # T2（clock ビン内）も因果 ORD で
    bg = [np.where(clockbins(L["CLK"], 8) == b)[0] for b in np.unique(clockbins(L["CLK"], 8))]
    c2x = center_within(ORD_rt, bg); c2y = center_within(L["R"], bg)
    t2_rt = stat_of(c2x, c2y)
    shrink = abs(t1_rt) / abs(L["T1"]) - 1.0
    RF3[tag] = dict(T1_orig=L["T1"], T1_causal=t1_rt, rel_change=float(shrink),
                    sd_causal=sd_rt, obs_over_sd=float(abs(t1_rt) / sd_rt),
                    T2_causal=t2_rt, T2_orig=C142[tag]["T2"],
                    ord_changed_frac=float(np.mean(ORD_rt != L["ORD"])),
                    median_log_delay_s=float(np.median(lat)) if lat else None,
                    sign_flip=bool(np.sign(t1_rt) != np.sign(L["T1"])),
                    fired=bool(abs(t1_rt) <= 0.70 * abs(L["T1"])))
    print(f"  {tag}: T1 {L['T1']:+.4f} -> 因果 {t1_rt:+.4f} ({shrink*100:+.1f}%)  "
          f"obs/sd={abs(t1_rt)/sd_rt:.2f}  ORD 変化={RF3[tag]['ord_changed_frac']:.3f}  "
          f"T2 {C142[tag]['T2']:+.4f} -> {t2_rt:+.4f}  発火={RF3[tag]['fired']}")
B3 = all(RF3[t]["fired"] for t in ("M5", "M15"))
RF3["B3_fired_both"] = bool(B3)
RF3["B3_fired_any"] = bool(any(RF3[t]["fired"] for t in ("M5", "M15")))
OUT["RF3"] = RF3
print(f"  => B3（両レーンで >=30% 縮小）= {B3} / 片側のみ = {RF3['B3_fired_any']}")

# ================================================================= RF4 コスト倍
print("\n" + "=" * 78)
print("[RF4] コスト倍（生 + winsor の 2 本立て・方法論 477 を踏まえる）（足1）")
RF4 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; rows = L["rows"]; groups = L["groups"]
    sp = np.array([r["spread_pt"] for r in rows], float)
    slp = np.array([r["slip_pt"] for r in rows], float)
    ep = np.array([r["entry_px"] for r in rows], float)
    slv = np.array([r["sl"] for r in rows], float)
    dist = np.abs(ep - slv)
    costR = (sp + slp) / np.where(dist > 0, dist, np.nan)
    okc = np.isfinite(costR)
    if okc.sum() < 30:
        RF4[tag] = dict(n_cost=int(okc.sum()), note="cost fields absent in this lane",
                        testable=False, fired=False)
        print(f"  {tag}: コスト欄が無い（n_cost={int(okc.sum())}）⇒ B4 はこのレーンでは検定不能")
        continue
    craw = np.where(okc, costR, 0.0)
    hi = float(np.nanpercentile(costR[okc], 97.5))
    cwin = np.clip(craw, 0, hi)
    cell = {}
    for nm, c in (("raw", craw), ("winsor97.5", cwin)):
        for mult in (1, 2):
            Rc = L["R"] - mult * c
            cY = center_within(Rc, groups)
            cell[f"{nm}_x{mult}"] = stat_of(L["cO"], cY)
    base = L["T1"]
    worst = min(abs(cell["raw_x2"]), abs(cell["winsor97.5_x2"]))
    RF4[tag] = dict(mean_costR=float(np.nanmean(costR)), median_costR=float(np.nanmedian(costR)),
                    max_costR=float(np.nanmax(costR)), n_cost=int(okc.sum()),
                    T1_base=base, **{k: float(v) for k, v in cell.items()},
                    sign_flip=bool(np.sign(cell["raw_x2"]) != np.sign(base)
                                   or np.sign(cell["winsor97.5_x2"]) != np.sign(base)),
                    fired=bool(worst <= 0.70 * abs(base)
                               or np.sign(cell["raw_x2"]) != np.sign(base)))
    print(f"  {tag}: costR mean={np.nanmean(costR):.4f} med={np.nanmedian(costR):.4f} "
          f"max={np.nanmax(costR):.2f}")
    print(f"        T1: base={base:+.4f} | raw x1={cell['raw_x1']:+.4f} x2={cell['raw_x2']:+.4f}"
          f" | win x1={cell['winsor97.5_x1']:+.4f} x2={cell['winsor97.5_x2']:+.4f}"
          f"  発火={RF4[tag]['fired']}")
B4 = all(RF4[t].get("fired", False) for t in ("M5", "M15")
         if RF4[t].get("testable", True))
RF4["B4_fired"] = bool(B4)
OUT["RF4"] = RF4
print(f"  => B4 = {B4}")

# ================================================================= RF5 path 応答の従属
print("\n" + "=" * 78)
print("[RF5] path 応答（mfe/mae/hold）は独立な証拠か — 建玉単位の日内置換（§4 の 3/3）")
RF5 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; rows = L["rows"]; groups = L["groups"]
    MFE = np.array([r["mfe"] for r in rows], float)
    MAE = np.array([r["mae"] for r in rows], float)
    HOLD = np.array([r["hold"] for r in rows], float)
    finite_all = np.isfinite(MFE) & np.isfinite(MAE) & np.isfinite(HOLD)
    YS, dens, obs = {}, {}, {}
    for nm, Y in (("R", L["R"]), ("mfe", MFE), ("mae", MAE), ("hold", HOLD)):
        Yf = np.where(np.isfinite(Y), Y, np.nanmedian(Y))
        cY = center_within(Yf, groups)
        YS[nm] = cY
        dens[nm] = math.sqrt(float((L["cO"] ** 2).sum()) * float((cY ** 2).sum()))
        obs[nm] = stat_of(L["cO"], cY)
    rng = np.random.default_rng(RF_SEED + 51)
    jn = perm_day_numerators_joint(L["cO"], YS, groups, rng, B)
    nulls = {nm: jn[nm].sum(axis=1) / dens[nm] for nm in YS}
    cond = nulls["R"] >= obs["R"]            # 片側（観測は正）
    patt = (nulls["mfe"] > 0) & (nulls["mae"] < 0) & (nulls["hold"] > 0)
    p_cond = float(np.mean(patt[cond])) if cond.sum() > 0 else np.nan
    RF5[tag] = dict(obs={k: float(v) for k, v in obs.items()},
                    n_cond=int(cond.sum()),
                    p_pattern_given_T1R=p_cond,
                    p_pattern_uncond=float(np.mean(patt)),
                    naive=0.125,
                    corr_R_mfe=float(np.corrcoef(nulls["R"], nulls["mfe"])[0, 1]),
                    corr_R_mae=float(np.corrcoef(nulls["R"], nulls["mae"])[0, 1]),
                    corr_R_hold=float(np.corrcoef(nulls["R"], nulls["hold"])[0, 1]),
                    n_finite_all=int(finite_all.sum()),
                    fired=bool(np.isfinite(p_cond) and p_cond >= 0.50))
    print(f"  {tag}: 観測 R={obs['R']:+.4f} mfe={obs['mfe']:+.4f} mae={obs['mae']:+.4f} "
          f"hold={obs['hold']:+.4f}")
    print(f"        帰無での相関 corr(T1_R, T1_mfe)={RF5[tag]['corr_R_mfe']:+.3f} "
          f"mae={RF5[tag]['corr_R_mae']:+.3f} hold={RF5[tag]['corr_R_hold']:+.3f}")
    print(f"        P(mfe+ & mae- & hold+ | T1_R>=obs) = {p_cond:.4f} "
          f"(無条件 {RF5[tag]['p_pattern_uncond']:.4f} / 素朴 0.125) 発火={RF5[tag]['fired']}")
B5 = all(RF5[t]["fired"] for t in ("M5", "M15"))
RF5["B5_fired"] = bool(B5)
OUT["RF5"] = RF5
print(f"  => B5（path は R の言い換え）= {B5}")

# ================================================================= RF6 外挿の検査
print("\n" + "=" * 78)
print("[RF6] A0 の外挿（183 日 / 80 日で決着）は成立するか")
RF6 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; groups = L["groups"]; K = L["K"]
    rng = np.random.default_rng(RF_SEED + 61)
    sizes = [k for k in (15, 20, 25, 30, 40, 50, 60, 71) if k <= K]
    curve = []
    for k in sizes:
        sds = []
        for _ in range(60):
            pick = rng.choice(K, size=k, replace=False)
            gs = [groups[j] for j in pick]
            idx = np.concatenate(gs)
            # 部分集合内で中心化し直す（日は丸ごと入るので中心化は不変）
            sds.append(analytic_null_sd(L["cO"], L["cR"], gs))
        curve.append((k, float(np.mean(sds))))
    ks = np.array([c[0] for c in curve], float)
    vs = np.array([c[1] for c in curve], float)
    slope = float(np.polyfit(np.log(ks), np.log(vs), 1)[0])
    # 在外の効果比
    days_sorted = sorted(set(L["DAY"].tolist()))
    cut = (len(days_sorted) + 1) // 2
    isd = set(days_sorted[:cut])
    dm = np.array([d in isd for d in days_sorted])
    gi = [groups[j] for j in range(K) if dm[j]]
    go = [groups[j] for j in range(K) if not dm[j]]
    t_is = stat_of(L["cO"], L["cR"], np.concatenate(gi))
    t_oos = stat_of(L["cO"], L["cR"], np.concatenate(go))
    ratio = float(max(abs(t_is), abs(t_oos)) / max(min(abs(t_is), abs(t_oos)), 1e-9))
    # A0 の外挿を実測 slope でやり直す
    sd_now = L["sd_analytic"]
    need80 = (ZCRIT + Z80) * sd_now      # 現在の K での MDE80
    # 効果一定で |T1| が MDE80 に届く K
    K_need = K * (need80 / abs(L["T1"])) ** (-1.0 / slope) if slope < 0 else np.nan
    K_crit = K * (ZCRIT * sd_now / abs(L["T1"])) ** (-1.0 / slope) if slope < 0 else np.nan
    RF6[tag] = dict(sd_curve=curve, log_slope=slope,
                    slope_dev_from_half=float(abs(slope + 0.5)),
                    MDE80_recomputed=float(need80), MDE80_c142=C142[tag]["MDE80"],
                    K_for_80pct=float(K_need), K_for_critical=float(K_crit),
                    c142_claim_K80={"M5": 183, "M15": 80}[tag],
                    T1_IS=t_is, T1_OOS=t_oos, is_oos_ratio=ratio,
                    fired=bool(abs(slope + 0.5) > 0.15 or ratio > 3.0))
    print(f"  {tag}: sd の K 指数 = {slope:+.3f}（理想 -0.500 / ずれ {abs(slope+0.5):.3f}）")
    print(f"        MDE80 再計算={need80:.4f}（c142={C142[tag]['MDE80']:.4f}） "
          f"80% に要する K={K_need:.0f}（c142 の主張 {RF6[tag]['c142_claim_K80']}）")
    print(f"        在={t_is:+.4f} 外={t_oos:+.4f} 比={ratio:.2f}x  発火={RF6[tag]['fired']}")
B6 = all(RF6[t]["fired"] for t in ("M5", "M15"))
RF6["B6_fired"] = bool(B6)
RF6["B6_fired_any"] = bool(any(RF6[t]["fired"] for t in ("M5", "M15")))
OUT["RF6"] = RF6
print(f"  => B6 = {B6} / 片側 = {RF6['B6_fired_any']}")

# ================================================================= RF7 レジーム
print("\n" + "=" * 78)
print("[RF7] レジーム部分集合（補遺 D2: 近年窓のみ・16 年一括は使わない）")
RF7 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; groups = L["groups"]; K = L["K"]
    days_sorted = sorted(set(L["DAY"].tolist()))
    nd = np.array([len(g) for g in groups], float)
    cells = {}
    # 暦月
    for mo in sorted({d[:7] for d in days_sorted}):
        sel = [j for j, d in enumerate(days_sorted) if d[:7] == mo]
        if len(sel) < 5:
            continue
        gs = [groups[j] for j in sel]
        cells[f"month_{mo}"] = dict(stat=stat_of(L["cO"], L["cR"], np.concatenate(gs)),
                                    days=len(sel),
                                    sd=analytic_null_sd(L["cO"], L["cR"], gs))
    # n_d 3 分位
    q = np.percentile(nd, [100 / 3, 200 / 3])
    ter = np.digitize(nd, q)
    for t in range(3):
        sel = [j for j in range(K) if ter[j] == t and len(groups[j]) >= 2]
        if len(sel) < 5:
            continue
        gs = [groups[j] for j in sel]
        cells[f"nd_tertile{t}"] = dict(stat=stat_of(L["cO"], L["cR"], np.concatenate(gs)),
                                       days=len(sel),
                                       sd=analytic_null_sd(L["cO"], L["cR"], gs))
    sgn = [np.sign(v["stat"]) for v in cells.values() if np.isfinite(v["stat"])]
    RF7[tag] = dict(cells=cells, n_cells=len(sgn),
                    all_same_sign=bool(len(set(sgn)) == 1),
                    frac_positive=float(np.mean(np.array(sgn) > 0)))
    print(f"  {tag}: " + " | ".join(f"{k}={v['stat']:+.4f}({v['days']}d,{v['stat']/v['sd']:+.1f}sd)"
                                    for k, v in cells.items()))
    print(f"        同符号={RF7[tag]['all_same_sign']} 正の割合={RF7[tag]['frac_positive']:.2f}")
OUT["RF7"] = RF7

# ================================================================= RF8（★事後）
# RF4 で「コストを引くと T1 が上がる・x1 と x2 でほぼ動かない」を観測して追加した。
# 原因候補 = R の 68% が厳密に -1.0 の質量点で、順位は midrank 規約で決まっている。
# 無限小の摂動が同値を解く向きによって T1 が動くなら、A0 の「0.62x MDE80」という
# 精度の主張そのものに、帰無 sd とは別の第 2 の不確実性が乗る。
# ※ 事後。多重性族の外。p では主張しない（記述のみ）。
print("\n" + "=" * 78)
print("[RF8★事後] 同値（68% が R=-1.0）の解き方に対する T1 の感度")
RF8 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; groups = L["groups"]; R = L["R"]
    tie_frac = float(np.mean(R == -1.0))
    rng = np.random.default_rng(RF_SEED + 81)
    # (a) ランダムに同値を解く（対称）: T1 の分解能の床
    vals = []
    for _ in range(400):
        Rj = R + rng.uniform(-1e-6, 1e-6, size=len(R))
        vals.append(stat_of(L["cO"], center_within(Rj, groups)))
    vals = np.array(vals)
    # (b) 系統的に解く: コスト順 / hold 順 / ORD 自身の順（上界の目安）
    sys_cell = {}
    rows = L["rows"]
    sp = np.array([r["spread_pt"] for r in rows], float)
    slp = np.array([r["slip_pt"] for r in rows], float)
    ep = np.array([r["entry_px"] for r in rows], float)
    slv = np.array([r["sl"] for r in rows], float)
    dist = np.abs(ep - slv)
    costR = (sp + slp) / np.where(dist > 0, dist, np.nan)
    HOLD = np.array([r["hold"] for r in rows], float)
    for nm, key in (("by_cost", -np.where(np.isfinite(costR), costR, 0.0)),
                    ("by_hold", np.where(np.isfinite(HOLD), HOLD, 0.0)),
                    ("by_ORD", L["ORD"]), ("by_ORD_rev", -L["ORD"])):
        k = np.asarray(key, float)
        if np.allclose(k, 0):
            continue
        rk = (rankdata(k) / (len(k) + 1.0)) * 1e-6
        sys_cell[nm] = stat_of(L["cO"], center_within(R + rk, groups))
    RF8[tag] = dict(tie_frac_at_minus1=tie_frac,
                    midrank_T1=L["T1"], null_sd=L["sd_analytic"],
                    random_tiebreak_mean=float(vals.mean()),
                    random_tiebreak_sd=float(vals.std()),
                    random_tiebreak_range=[float(vals.min()), float(vals.max())],
                    systematic=({k: float(v) for k, v in sys_cell.items()}),
                    sys_spread=float(max(sys_cell.values()) - min(sys_cell.values()))
                    if sys_cell else None,
                    tiebreak_sd_over_null_sd=float(vals.std() / L["sd_analytic"]))
    print(f"  {tag}: R=-1.0 の割合={tie_frac:.3f}  midrank T1={L['T1']:+.4f}")
    print(f"        ランダム同値解き: mean={vals.mean():+.4f} sd={vals.std():.4f} "
          f"[{vals.min():+.4f},{vals.max():+.4f}]  sd/帰無sd={vals.std()/L['sd_analytic']:.3f}")
    print(f"        系統的同値解き: " + " ".join(f"{k}={v:+.4f}" for k, v in sys_cell.items())
          + f"  幅={RF8[tag]['sys_spread']:.4f}")
OUT["RF8_posthoc_tiebreak"] = RF8

# ================================================================= 評決
print("\n" + "=" * 78)
fired = dict(B1=B1, B2=bool(B2), B3_both=bool(B3), B3_any=RF3["B3_fired_any"],
             B4=bool(B4), B5=bool(B5), B6=bool(B6), B6_any=RF6["B6_fired_any"])
broken = bool((B1 and B2) or B3)
survived = bool(not any([B1, B2, B3, B4, B5]))
verdict = "BROKEN" if broken else ("SURVIVED" if survived else "INCONCLUSIVE")
OUT["fired"] = fired
OUT["verdict"] = verdict
OUT["canary_pass"] = OUT["RF0"]["PASS"]
print(f"[VERDICT] {verdict}   発火: {fired}")
print(f"  カナリア RF0 = {OUT['RF0']['PASS']}（落ちていたら結論を出さない）")

OUT["elapsed_s"] = round(time.time() - T0, 1)
p = os.path.join(DATA, "rf142a_a0_attack.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
