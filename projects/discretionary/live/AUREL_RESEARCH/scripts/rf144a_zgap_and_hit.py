# -*- coding: utf-8 -*-
"""
[rf144a] 反証レーン — 標的 2 本（コードで壊す）

RF1 (T-Z): c144 §3(c) / 一次事実 2・3 の核心
   「M5 では R が最強の測定器（z 2.024 > 1.770 > 1.212）」「M15 では 2 値が最強」
   = 同じ 584/186 本から出した 2 つの z を**標本誤差ゼロ扱いで大小比較**している。
   日クラスタブートストラップで Δ|z| の分布を出し、比較が偶然と区別できるか測る。
   これは事前固定の関門 P5 そのものでもあるので、壊れれば「H198=null」の根拠も壊れる。

RF2 (T-HIT): 唯一の α 通過 `M15:T1b p=0.008300`。
   (a) 置換乱数(seed)を替えたときの p のばらつき = Monte Carlo 誤差
   (b) c144 自身が §4-1 で認めた「実質 12 検定」の Bonferroni 境界 0.0083333 との距離
   (c) 日の leave-one-out / ブートストラップ

読取のみ・発注なし・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 777144           # c144 の SEED=20261226 とは別（独立実装の原則）
B = 20000
NB = 4000               # 日ブートストラップ反復
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "B": B, "NBOOT": NB,
       "target": "c144 §3(c) 一次事実2/3（z 比較）と唯一の HIT M15:T1b"}


def groups_by_key(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def centered_within(vals, idx_groups, min_n=2):
    c = np.zeros(len(vals))
    for g in idx_groups.values():
        if len(g) >= min_n:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c


def simple_stat(cX, cY):
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def wd(X, Y, gid):
    """群内順位中心化相関（c137/c142/c144 と同一定義・改変禁止）"""
    g = groups_by_key(gid)
    return simple_stat(centered_within(X, g), centered_within(Y, g))


def perm_p(X, Y, gid, rng, B=B, min_n=2):
    """日内置換帰無（c144 と同一設計）。p・sd・crit を返す。"""
    g = groups_by_key(gid)
    cX = centered_within(X, g); cY = centered_within(Y, g)
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    obs = float((cX * cY).sum() / den) if den > 0 else np.nan
    gl = [gg for gg in g.values() if len(gg) >= min_n]
    bylen = {}
    for gg in gl:
        bylen.setdefault(len(gg), []).append(gg)
    blocks = [(np.stack([cX[x] for x in gs]), np.stack([cY[x] for x in gs]))
              for L, gs in bylen.items()]
    null = np.zeros(B); done = 0
    while done < B:
        c = min(2000, B - done); acc = np.zeros(c)
        for GX, GY in blocks:
            m, L = GY.shape
            P = rng.permuted(np.broadcast_to(GY, (c, m, L)), axis=2)
            acc += np.einsum("ml,cml->c", GX, P)
        null[done:done + c] = acc; done += c
    null = null / den if den > 0 else null
    p = (np.sum(np.abs(null) >= abs(obs)) + 1.0) / (B + 1.0)
    return dict(stat=obs, p_two=float(p), null_sd=float(null.std()),
                crit_6=float(np.quantile(np.abs(null), 1 - 0.10 / 6)),
                n_ge=int(np.sum(np.abs(null) >= abs(obs))))


# =========================================================================
LANE = {}
for tag, fn in LANES:
    rows_all, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows_all, byday)
    ok = np.isfinite(o["R"])
    rws = [r for r in rows_all if np.isfinite(r["R"])]
    LANE[tag] = dict(
        R=o["R"][ok], DAY=o["DAY"][ok], ORD=o["ORD"][ok].astype(float),
        SL=np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rws]))

for tag in ("M5", "M15"):
    L = LANE[tag]
    R, DAY, ORDv, SL = L["R"], L["DAY"], L["ORD"], L["SL"]
    days = sorted(set(DAY.tolist()))
    didx = {d: np.where(DAY == d)[0] for d in days}
    res = {"n": int(len(R)), "K": len(days)}

    # ---- 観測の 3 統計量 + 置換 sd（独立 seed で再計算）
    rng = np.random.default_rng(SEED)
    base = {}
    base["T1R"] = perm_p(ORDv, R, DAY, np.random.default_rng(SEED + 1))
    base["T1b"] = perm_p(ORDv, SL, DAY, np.random.default_rng(SEED + 2))
    nz = SL == 0.0
    base["T3b"] = perm_p(ORDv[nz], R[nz], DAY[nz], np.random.default_rng(SEED + 3))
    for k, v in base.items():
        v["z"] = v["stat"] / v["null_sd"]
    res["base_independent_reimpl"] = base
    print(f"=== {tag} n={len(R)} K={len(days)}")
    for k in ("T1R", "T1b", "T3b"):
        v = base[k]
        print(f"   {k:4s} stat={v['stat']:+.6f} p={v['p_two']:.6f} sd={v['null_sd']:.6f} z={v['z']:+.4f}")

    sd1R, sd1b, sd3b = base["T1R"]["null_sd"], base["T1b"]["null_sd"], base["T3b"]["null_sd"]

    # =================== RF1: 日クラスタブートストラップで Δ|z| ===================
    rb = np.random.default_rng(SEED + 100)
    d1R = np.full(NB, np.nan); d1b = np.full(NB, np.nan); d3b = np.full(NB, np.nan)
    for b in range(NB):
        pick = rb.integers(0, len(days), len(days))
        Xs, Rs, Ss, Gs = [], [], [], []
        for j, pi in enumerate(pick):
            ix = didx[days[pi]]
            Xs.append(ORDv[ix]); Rs.append(R[ix]); Ss.append(SL[ix])
            Gs.append(np.full(len(ix), j))          # 同じ日を 2 回引いたら別群（標準の cluster bootstrap）
        X = np.concatenate(Xs); Rr = np.concatenate(Rs)
        S = np.concatenate(Ss); G = np.concatenate(Gs)
        d1R[b] = wd(X, Rr, G)
        d1b[b] = wd(X, S, G)
        m = S == 0.0
        d3b[b] = wd(X[m], Rr[m], G[m]) if m.sum() > 4 else np.nan

    def q(a, qs=(2.5, 50, 97.5)):
        a = a[np.isfinite(a)]
        return [float(np.percentile(a, x)) for x in qs]

    # Δ|z| = |z(T1b)| - |z(T1R)|  （P5 第1節: >0 なら「2 値化で検出力が上がる」）
    dz_bR = np.abs(d1b) / sd1b - np.abs(d1R) / sd1R
    dz_b3 = np.abs(d1b) / sd1b - np.abs(d3b) / sd3b
    fin = np.isfinite(dz_bR)
    boot = dict(
        NB=NB,
        stat_ci={"T1R": q(d1R), "T1b": q(d1b), "T3b": q(d3b)},
        sign_stability={"T1R_pos": float(np.mean(d1R[np.isfinite(d1R)] > 0)),
                        "T1b_neg": float(np.mean(d1b[np.isfinite(d1b)] < 0)),
                        "T3b_pos": float(np.mean(d3b[np.isfinite(d3b)] > 0))},
        dz_T1b_minus_T1R=dict(obs=float(abs(base["T1b"]["z"]) - abs(base["T1R"]["z"])),
                              ci=q(dz_bR),
                              P_binary_more_powerful=float(np.mean(dz_bR[fin] > 0))),
        dz_T1b_minus_T3b=dict(obs=float(abs(base["T1b"]["z"]) - abs(base["T3b"]["z"])),
                              ci=q(dz_b3[np.isfinite(dz_b3)]),
                              P_binary_beats_magnitude=float(np.mean(dz_b3[np.isfinite(dz_b3)] > 0))),
    )
    res["RF1_day_bootstrap"] = boot
    print(f"   RF1 boot: P(|z|T1b > |z|T1R) = {boot['dz_T1b_minus_T1R']['P_binary_more_powerful']:.3f}"
          f"  Δ|z| CI={['%+.3f'%v for v in boot['dz_T1b_minus_T1R']['ci']]}")
    print(f"       sign stability: T1R>0 {boot['sign_stability']['T1R_pos']:.3f} /"
          f" T1b<0 {boot['sign_stability']['T1b_neg']:.3f} /"
          f" T3b>0 {boot['sign_stability']['T3b_pos']:.3f}")

    # ---- leave-one-day-out jackknife（どの 1 日が比較を支えているか）
    jk = []
    for d in days:
        keep = DAY != d
        s1R = wd(ORDv[keep], R[keep], DAY[keep])
        s1b = wd(ORDv[keep], SL[keep], DAY[keep])
        jk.append((d, s1b, s1R, abs(s1b) / sd1b - abs(s1R) / sd1R, int(len(didx[d]))))
    jk.sort(key=lambda t: t[3])
    res["RF1_jackknife"] = dict(
        dz_min=dict(day=jk[0][0], dz=jk[0][3], n=jk[0][4]),
        dz_max=dict(day=jk[-1][0], dz=jk[-1][3], n=jk[-1][4]),
        n_days_flipping_P5sec1=int(sum(1 for t in jk if t[3] > 0)),
        T1b_jk_range=[float(min(t[1] for t in jk)), float(max(t[1] for t in jk))],
        worst_day_for_T1b=max(jk, key=lambda t: t[1])[0])
    print(f"   RF1 jackknife: Δ|z| range [{jk[0][3]:+.3f},{jk[-1][3]:+.3f}];"
          f" 1 日抜きで P5§1 が反転する日数 = {res['RF1_jackknife']['n_days_flipping_P5sec1']}/{len(days)}")
    OUT[tag] = res

# =================== RF2: 唯一の HIT（M15:T1b）の安定性 ===================
L = LANE["M15"]
R, DAY, ORDv, SL = L["R"], L["DAY"], L["ORD"], L["SL"]
days = sorted(set(DAY.tolist()))
ALPHA6, ALPHA12 = 0.10 / 6, 0.10 / 12
ps = []
for s in range(24):
    ps.append(perm_p(ORDv, SL, DAY, np.random.default_rng(90000 + 37 * s))["p_two"])
ps = np.array(ps)
rf2 = dict(
    c144_reported_p=0.008300,
    alpha_6tests=ALPHA6, alpha_12tests_c144_own_admission=ALPHA12,
    seed_resample=dict(n_seeds=len(ps), p_mean=float(ps.mean()), p_sd=float(ps.std(ddof=1)),
                       p_min=float(ps.min()), p_max=float(ps.max()),
                       frac_below_alpha6=float(np.mean(ps < ALPHA6)),
                       frac_below_alpha12=float(np.mean(ps < ALPHA12)),
                       all_p=[float(x) for x in ps]),
    mc_se_at_p0083=float(np.sqrt(0.0083 * (1 - 0.0083) / B)),
    distance_to_alpha12_in_mc_se=float((ALPHA12 - 0.008300) / np.sqrt(0.0083 * (1 - 0.0083) / B)),
)
# leave-one-day-out で p を再計算（1 日が HIT を作っていないか）
lo = []
for d in days:
    k = DAY != d
    r = perm_p(ORDv[k], SL[k], DAY[k], np.random.default_rng(55000 + hash(d) % 9999), B=4000)
    lo.append((d, r["p_two"], r["stat"], int((DAY == d).sum())))
lo.sort(key=lambda t: -t[1])
rf2["leave_one_day_out"] = dict(
    B_used=4000,
    worst=[dict(day=t[0], p=t[1], stat=t[2], n=t[3]) for t in lo[:5]],
    n_days_losing_alpha6=int(sum(1 for t in lo if t[1] >= ALPHA6)),
    n_days_losing_alpha12=int(sum(1 for t in lo if t[1] >= ALPHA12)),
    K=len(days))
OUT["RF2_M15_HIT_stability"] = rf2
print("\n=== RF2 M15:T1b の HIT 安定性")
print(f"   seed を替えた p: mean={ps.mean():.5f} sd={ps.std(ddof=1):.5f} [{ps.min():.5f},{ps.max():.5f}]")
print(f"   α(6)={ALPHA6:.7f} を下回る割合 = {rf2['seed_resample']['frac_below_alpha6']:.3f}")
print(f"   α(12)={ALPHA12:.7f}（c144 自認の実質族）を下回る割合 = {rf2['seed_resample']['frac_below_alpha12']:.3f}")
print(f"   報告 p=0.008300 は α(12) から {rf2['distance_to_alpha12_in_mc_se']:+.2f} MC-se しか離れていない")
print(f"   LOO: α(6) を失う日 {rf2['leave_one_day_out']['n_days_losing_alpha6']}/{len(days)},"
      f" α(12) を失う日 {rf2['leave_one_day_out']['n_days_losing_alpha12']}/{len(days)}")
print(f"   最悪の 1 日: {lo[0][0]} 抜きで p={lo[0][1]:.4f} (n={lo[0][3]})")

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "rf144a_zgap_and_hit.json")
json.dump(OUT, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
