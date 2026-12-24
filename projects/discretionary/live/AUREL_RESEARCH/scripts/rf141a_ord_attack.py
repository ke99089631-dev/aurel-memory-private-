# -*- coding: utf-8 -*-
"""
[rf141a] 反証レーン — c141 (findings/2026-12-25.md) を壊しにいく。
事前固定: data/rf141_prereg.md（本スクリプトを書く前に保存済み）

T1（主標的・申し送り #1）: 「ORD=0 が最悪 / ORD>=5 が最良」は日の長さとの交絡か。
  c141 (d) は p 値を 1 つも書いていない。正しい帰無（日内置換）・多重性（max 統計量）・
  外れ値・コスト倍・look-ahead（情報時刻）・在外・二レーン で殴る。
T2（#2）: 「M5 は合計・M15 は平均」は車線差か n_d 分布差か。
T4（#5）: A2 の下側検定。

読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import (load_lane, build, spearman, rankdata, setup_log_times,
                          jst_epoch, utcday, DATA, LANES, START_DAY)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

FREEZE = "2026-12-24 12:30:00"      # c141 と同一（G0 規約）
RF_SEED = 20261226                  # c141 の 20261225 とは別系列
B = 20000
C140_WIN = ("2026-11-17", "2026-12-04")
BUCKETS = [("0", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4), (">=5", 5, 10 ** 9)]
T0 = time.time()
OUT = {"freeze": FREEZE, "seed": RF_SEED, "B": B, "prereg": "data/rf141_prereg.md"}


# ---------------- 統計量（事前固定 §1.1） ----------------
def bucket_ids(ORD):
    bo = np.full(len(ORD), -1, int)
    for j, (_, lo, hi) in enumerate(BUCKETS):
        bo[(ORD >= lo) & (ORD <= hi)] = j
    return bo


def stats_from_sums(sums, cnt, gmean):
    """sums: (...,6) バケット R 合計 -> (Delta, M)"""
    mu = sums / cnt
    delta = mu[..., 5] - mu[..., 0]
    M = np.max(np.abs(mu - gmean), axis=-1)
    return delta, M


def within_day_perm_sums(R, g, bo, K, rng, B, chunk=2000):
    """日内置換（日を固定して R をシャッフル）での 6 バケット合計を (B,6) で返す。
    実装: 複合キー g+U[0,1) を argsort すると「群内ランダム順」になる性質を使う（完全ベクトル化）."""
    n = len(R)
    order0 = np.argsort(g, kind="mergesort")       # 群順（安定）= 置換先の位置
    bo0 = bo[order0]                                # 位置ごとのバケット（固定）
    onehot = np.zeros((n, 6))
    onehot[np.arange(n), bo0] = 1.0
    out = np.empty((B, 6))
    done = 0
    while done < B:
        m = min(chunk, B - done)
        comp = g[None, :].astype(float) + rng.random((m, n))
        pi = np.argsort(comp, axis=1, kind="stable")
        out[done:done + m] = R[pi] @ onehot
        done += m
    return out


def global_perm_sums(R, bo, rng, B, chunk=4000):
    n = len(R)
    onehot = np.zeros((n, 6))
    onehot[np.arange(n), bo] = 1.0
    out = np.empty((B, 6))
    done = 0
    while done < B:
        m = min(chunk, B - done)
        pi = np.argsort(rng.random((m, n)), axis=1, kind="stable")
        out[done:done + m] = R[pi] @ onehot
        done += m
    return out


def p_two(obs, null):
    return float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (len(null) + 1.0))


def p_upper(obs, null):
    return float((np.sum(null >= obs) + 1.0) / (len(null) + 1.0))


def p_lower(obs, null):
    return float((np.sum(null <= obs) + 1.0) / (len(null) + 1.0))


def delta_of(R, ORD):
    a, b = R[ORD >= 5], R[ORD == 0]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return float(a.mean() - b.mean())


# ================================================================= 読込 + G0
LANE = {}
print("=" * 78)
print("[G0] 母数ゲート（c141 の数字を独立実装で再現）")
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R, DAY, ORD = o["R"][ok], o["DAY"][ok], o["ORD"][ok].astype(int)
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    tdays = sorted(set(DAY.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAY], int)
    K = len(tdays)
    nd = np.zeros(K); S = np.zeros(K)
    np.add.at(nd, g, 1.0); np.add.at(S, g, R)
    L2 = np.array([float(len(byday.get(d, []))) for d in tdays])
    LANE[tag] = dict(fn=fn, rows=rows_ok, byday=byday, R=R, DAY=DAY, ORD=ORD, g=g, K=K,
                     tdays=tdays, nd=nd, S=S, L2=L2, mR=S / nd,
                     mIS=o["mIS"][ok], mOOS=o["mOOS"][ok],
                     n_detect=sum(len(v) for v in byday.values()))
    bo = bucket_ids(ORD)
    cnt = np.array([(bo == j).sum() for j in range(6)], float)
    mu = np.array([R[bo == j].mean() if (bo == j).sum() else np.nan for j in range(6)])
    LANE[tag].update(bo=bo, cnt=cnt, mu=mu)
    print(f"  {tag}: n={len(R)} K={K} meanR={R.mean():+.5f} detections={LANE[tag]['n_detect']}")
    print(f"       ORD counts={[int(c) for c in cnt]}  meanR={[round(float(x),3) for x in mu]}")

G0_REF = {"M5": dict(n=584, K=71, meanR=0.04758, det=798,
                     cnt=[42, 57, 47, 52, 45, 341],
                     mu=[-0.091, 0.158, 0.046, 0.079, -0.410, 0.102]),
          "M15": dict(n=186, K=39, meanR=0.07663, det=369)}
g0 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]; ref = G0_REF[tag]
    ok = (len(L["R"]) == ref["n"] and L["K"] == ref["K"]
          and abs(L["R"].mean() - ref["meanR"]) < 5e-5 and L["n_detect"] == ref["det"])
    if "cnt" in ref:
        ok = ok and [int(c) for c in L["cnt"]] == ref["cnt"] \
             and all(abs(float(a) - b) < 5e-4 for a, b in zip(L["mu"], ref["mu"]))
    g0[tag] = bool(ok)
    print(f"  [G0] {tag} exact-match = {ok}")
OUT["G0"] = g0
OUT["G0_pass"] = all(g0.values())
print(f"[G0] PASS = {OUT['G0_pass']}")

# ================================================================= T1
print("\n" + "=" * 78)
print("[T1] ORD 層別の主張を壊す（主標的）")
OUT["T1"] = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    R, ORD, g, K, bo, cnt = L["R"], L["ORD"], L["g"], L["K"], L["bo"], L["cnt"]
    gmean = float(R.mean())
    obs_delta, obs_M = stats_from_sums(L["mu"] * cnt, cnt, gmean)
    obs_delta = float(obs_delta); obs_M = float(obs_M)
    res = dict(obs_delta=obs_delta, obs_M=obs_M, gmean=gmean,
               bucket_n=[int(c) for c in cnt], bucket_mu=[float(x) for x in L["mu"]])

    # --- 分解能の床（事前固定 §1.4）
    nd_i = L["nd"][g]
    frac0_single = float((nd_i[ORD == 0] == 1).mean())
    log10_arr = sum(math.lgamma(int(x) + 1) for x in L["nd"]) / math.log(10)
    res["floor"] = dict(frac_ORD0_on_single_trade_days=frac0_single,
                        log10_within_day_arrangements=log10_arr,
                        n_days_nd1=int((L["nd"] == 1).sum()),
                        movable_bars=int((nd_i >= 2).sum()))

    # --- P-R1 / P-R1b: 日内置換（主） + 全体置換（診断）
    for key, fn_ in (("within", within_day_perm_sums), ("global", None)):
        rng = np.random.default_rng(RF_SEED + (11 if key == "within" else 12))
        if key == "within":
            sums = within_day_perm_sums(R, g, bo, K, rng, B)
        else:
            sums = global_perm_sums(R, bo, rng, B)
        nd_, nM_ = stats_from_sums(sums, cnt, gmean)
        res[f"p_{key}"] = dict(
            p_M=p_upper(obs_M, nM_), p_delta_two=p_two(obs_delta, nd_),
            p_delta_one=p_upper(obs_delta, nd_),
            null_M_q=[float(np.percentile(nM_, q)) for q in (50, 95, 99)],
            null_delta_q=[float(np.percentile(nd_, q)) for q in (5, 50, 95)],
            null_delta_sd=float(nd_.std()))

    # --- seed 感度（見出し判定のみ）
    rng2 = np.random.default_rng(777)
    s2 = within_day_perm_sums(R, g, bo, K, rng2, B)
    d2, m2 = stats_from_sums(s2, cnt, gmean)
    res["p_within_seed777"] = dict(p_M=p_upper(obs_M, m2), p_delta_two=p_two(obs_delta, d2))

    # --- P-R2: 外れ値頑健性
    med = float(np.median(R[ORD >= 5]) - np.median(R[ORD == 0]))
    lo, hi = np.percentile(R, [2.5, 97.5])
    Rw = np.clip(R, lo, hi)
    win = delta_of(Rw, ORD)
    drop = np.ones(len(R), bool); drop[int(np.argmax(np.abs(R)))] = False
    d_drop = delta_of(R[drop], ORD[drop])
    sgn = {np.sign(obs_delta), np.sign(med), np.sign(win), np.sign(d_drop)}
    res["PR2_outlier"] = dict(delta=obs_delta, median_diff=med, winsor2p5=win,
                              drop_max_absR=d_drop,
                              dropped_R=float(R[int(np.argmax(np.abs(R)))]),
                              signs_agree=bool(len(sgn) == 1))

    # --- P-R3: 日長で層化
    nd_med = float(np.median(L["nd"]))
    short = nd_i <= nd_med
    ds = delta_of(R[short], ORD[short]); dl = delta_of(R[~short], ORD[~short])
    res["PR3_daylen"] = dict(nd_median=nd_med, delta_short=ds, delta_long=dl,
                             n_short=int(short.sum()), n_long=int((~short).sum()),
                             n0_short=int(((ORD == 0) & short).sum()),
                             n0_long=int(((ORD == 0) & ~short).sum()),
                             n5_short=int(((ORD >= 5) & short).sum()),
                             n5_long=int(((ORD >= 5) & ~short).sum()),
                             signs_agree=bool(np.isfinite(ds) and np.isfinite(dl)
                                              and np.sign(ds) == np.sign(dl)))

    # --- P-R4: コスト倍（rf137d と同一のコスト定義）
    sp = np.array([r["spread_pt"] for r in L["rows"]], float)
    slp = np.array([r["slip_pt"] for r in L["rows"]], float)
    ep = np.array([r["entry_px"] for r in L["rows"]], float)
    slv = np.array([r["sl"] for r in L["rows"]], float)
    dist = np.abs(ep - slv)
    costR = (sp + slp) / np.where(dist > 0, dist, np.nan)
    okc = np.isfinite(costR)
    if okc.sum() >= 30:
        c = np.where(okc, costR, 0.0)
        res["PR4_cost"] = dict(n_cost=int(okc.sum()), mean_costR=float(np.nanmean(costR)),
                               delta_x0=delta_of(R, ORD),
                               delta_x1=delta_of(R - c, ORD),
                               delta_x2=delta_of(R - 2 * c, ORD),
                               meanR_x2=float((R - 2 * c).mean()),
                               sign_flip=bool(np.sign(delta_of(R - 2 * c, ORD)) != np.sign(obs_delta)))
    else:
        res["PR4_cost"] = dict(n_cost=int(okc.sum()), note="cost fields insufficient")

    # --- P-R5: look-ahead（情報時刻で ORD を数え直す）
    st = setup_log_times(L["fn"], FREEZE)
    byd = {}
    for sid, (bt, la) in st.items():
        d = utcday(bt)
        if d >= START_DAY:
            byd.setdefault(d, []).append((bt, jst_epoch(la)))
    for d in byd:
        byd[d].sort()
    ORD_rt1 = np.empty(len(R), int); ORD_rt2 = np.empty(len(R), int)
    lat = []
    for i, r in enumerate(L["rows"]):
        lst = byd.get(r["day"], [])
        own_la = jst_epoch(r["setup_logged"])
        ORD_rt1[i] = sum(1 for bt, la in lst if bt < r["bt"]
                         and np.isfinite(la) and la <= r["bt"])
        ORD_rt2[i] = sum(1 for bt, la in lst if bt < r["bt"]
                         and np.isfinite(la) and np.isfinite(own_la) and la <= own_la)
        if np.isfinite(own_la):
            lat.append(own_la - r["bt"])
    d_rt1 = delta_of(R, ORD_rt1); d_rt2 = delta_of(R, ORD_rt2)
    res["PR5_lookahead"] = dict(
        median_log_delay_s=float(np.median(lat)) if lat else None,
        frac_delay_gt_1h=float(np.mean(np.array(lat) > 3600)) if lat else None,
        ord_changed_frac=float(np.mean(ORD_rt1 != ORD)),
        n0_rt1=int((ORD_rt1 == 0).sum()), n5_rt1=int((ORD_rt1 >= 5).sum()),
        delta_rt1=d_rt1, delta_rt2=d_rt2,
        rel_shift_rt1=(abs(d_rt1 - obs_delta) / abs(obs_delta) if obs_delta else None),
        rho_ORDrt1_R=float(spearman(ORD_rt1.astype(float), R)),
        broken=bool((not np.isfinite(d_rt1)) or np.sign(d_rt1) != np.sign(obs_delta)
                    or abs(d_rt1 - obs_delta) / abs(obs_delta) > 0.5))

    # --- P-R6 / P-R7
    res["PR6_isoos"] = dict(delta_IS=delta_of(R[L["mIS"]], ORD[L["mIS"]]),
                            delta_OOS=delta_of(R[L["mOOS"]], ORD[L["mOOS"]]))
    a, b = res["PR6_isoos"]["delta_IS"], res["PR6_isoos"]["delta_OOS"]
    res["PR6_isoos"]["signs_agree"] = bool(np.isfinite(a) and np.isfinite(b)
                                           and np.sign(a) == np.sign(b))
    res["rho_ORD_R"] = float(spearman(ORD.astype(float), R))
    OUT["T1"][tag] = res

    print(f"\n--- {tag}  Delta={obs_delta:+.4f}  M={obs_M:+.4f}  rho(ORD,R)={res['rho_ORD_R']:+.4f}")
    print(f"   floor: ORD0 on 1-trade days = {frac0_single:.3f} | days nd=1: "
          f"{res['floor']['n_days_nd1']} | log10 arrangements = {log10_arr:.1f}")
    for key in ("within", "global"):
        v = res[f"p_{key}"]
        print(f"   N_{key:6s}: p(M)={v['p_M']:.4f}  p(Delta,two)={v['p_delta_two']:.4f} "
              f" sd(null Delta)={v['null_delta_sd']:.4f}")
    print(f"   seed777 : p(M)={res['p_within_seed777']['p_M']:.4f} "
          f"p(Delta)={res['p_within_seed777']['p_delta_two']:.4f}")
    o = res["PR2_outlier"]
    print(f"   PR2 outlier: median={o['median_diff']:+.4f} winsor={o['winsor2p5']:+.4f} "
          f"drop(|R|max={o['dropped_R']:+.2f})={o['drop_max_absR']:+.4f} agree={o['signs_agree']}")
    o = res["PR3_daylen"]
    print(f"   PR3 daylen : short={o['delta_short']} long={o['delta_long']} agree={o['signs_agree']}")
    o = res["PR4_cost"]
    print(f"   PR4 cost   : {o}")
    o = res["PR5_lookahead"]
    print(f"   PR5 LA     : delay_med={o['median_log_delay_s']}s changed={o['ord_changed_frac']:.3f} "
          f"Delta_rt1={o['delta_rt1']} rel={o['rel_shift_rt1']} BROKEN={o['broken']}")
    o = res["PR6_isoos"]
    print(f"   PR6 IS/OOS : {o['delta_IS']} / {o['delta_OOS']} agree={o['signs_agree']}")

# 事前固定の文面規則
v = OUT["T1"]["M5"]
OUT["T1_verdict_M5"] = dict(
    PR1=bool(v["p_within"]["p_M"] < 0.05),
    PR1b=bool(v["p_within"]["p_delta_two"] < 0.05),
    PR2=bool(v["PR2_outlier"]["signs_agree"]),
    PR5=bool(not v["PR5_lookahead"]["broken"]))
OUT["T1_verdict_M5"]["SURVIVED"] = all(OUT["T1_verdict_M5"].values())

# ================================================================= T2
print("\n" + "=" * 78)
print("[T2] 「M5 は合計・M15 は平均」は車線差か n_d 分布差か（n_d 3 分位内で測り直す）")
OUT["T2"] = {}


def fisher_mean(rs, ws):
    rs = np.asarray(rs, float); ws = np.asarray(ws, float)
    m = np.isfinite(rs) & (np.abs(rs) < 1)
    if m.sum() == 0:
        return np.nan
    z = np.arctanh(rs[m])
    return float(np.tanh((z * ws[m]).sum() / ws[m].sum()))


for tag in ("M5", "M15"):
    L = LANE[tag]
    ndv, L2, S, mR = L["nd"], L["L2"], L["S"], L["mR"]
    q = np.percentile(ndv, [100 / 3, 200 / 3])
    ter = np.digitize(ndv, q)
    cells = []
    for t in range(3):
        m = ter == t
        if m.sum() < 5:
            cells.append(dict(t=t, k=int(m.sum()), rho_S=np.nan, rho_m=np.nan))
            continue
        cells.append(dict(t=t, k=int(m.sum()),
                          nd_range=[float(ndv[m].min()), float(ndv[m].max())],
                          rho_S=float(spearman(L2[m], S[m])),
                          rho_m=float(spearman(L2[m], mR[m]))))
    rS = fisher_mean([c["rho_S"] for c in cells], [c["k"] for c in cells])
    rM = fisher_mean([c["rho_m"] for c in cells], [c["k"] for c in cells])
    A_full = abs(spearman(L2, S)) - abs(spearman(L2, mR))
    A_str = abs(rS) - abs(rM)
    OUT["T2"][tag] = dict(cells=cells, rho_bar_S=rS, rho_bar_m=rM,
                          A_full=float(A_full), A_strat=float(A_str),
                          nd_mean=float(ndv.mean()),
                          rho_full_S=float(spearman(L2, S)),
                          rho_full_m=float(spearman(L2, mR)))
    print(f"  {tag}: nd_mean={ndv.mean():.2f}  full rho(L2,S)={spearman(L2,S):+.4f} "
          f"rho(L2,mR)={spearman(L2,mR):+.4f}  A_full={A_full:+.4f}")
    for c in cells:
        print(f"      tertile {c['t']} k={c['k']} nd={c.get('nd_range')}: "
              f"rho_S={c['rho_S']:+.4f} rho_m={c['rho_m']:+.4f}")
    print(f"      stratified: rho_bar_S={rS:+.4f} rho_bar_m={rM:+.4f}  A_strat={A_str:+.4f}")

a5, a15 = OUT["T2"]["M5"]["A_strat"], OUT["T2"]["M15"]["A_strat"]
OUT["T2_verdict"] = dict(
    A_signs_still_opposite=bool(np.sign(a5) != np.sign(a15)),
    both_small=bool(abs(a5) < 0.05 and abs(a15) < 0.05),
    SURVIVED=bool(np.sign(a5) != np.sign(a15) and not (abs(a5) < 0.05 and abs(a15) < 0.05)))
print(f"  => c141 の「車線が割れた」 SURVIVED = {OUT['T2_verdict']['SURVIVED']}")

# ================================================================= T4
print("\n" + "=" * 78)
print("[T4] A2 の下側検定（L2 は 11 月 / c140 窓を*避ける*のか）")
OUT["T4"] = {}
rng = np.random.default_rng(RF_SEED + 1234)
for tag in ("M5", "M15"):
    L = LANE[tag]
    K = L["K"]
    size = int(round(K / 3.0))
    v = L["L2"]
    idx = np.argsort(-v, kind="mergesort")
    mask = np.zeros(K, bool); mask[idx[:size]] = True
    td = np.array(L["tdays"])
    refs = (("c140win", (td >= C140_WIN[0]) & (td <= C140_WIN[1])),
            ("nov2026", np.char.startswith(td.astype(str), "2026-11")))
    cell = {}
    for key, ref in refs:
        obs = int((mask & ref).sum())
        draws = np.array([int(ref[rng.choice(K, size=size, replace=False)].sum())
                          for _ in range(B)])
        cell[key] = dict(ref_days=int(ref.sum()), set_size=size, obs=obs,
                         rnd_mean=float(draws.mean()),
                         q05=float(np.percentile(draws, 5)), q95=float(np.percentile(draws, 95)),
                         p_lower=p_lower(obs, draws), p_upper=p_upper(obs, draws),
                         broken_lower=bool(p_lower(obs, draws) < 0.0125))
        c = cell[key]
        print(f"  {tag} L2 vs {key}: obs={obs} rnd={c['rnd_mean']:.2f} "
              f"[q05={c['q05']:.0f},q95={c['q95']:.0f}] p_lower={c['p_lower']:.4f} "
              f"p_upper={c['p_upper']:.4f} BROKEN={c['broken_lower']}")
    OUT["T4"][tag] = cell
OUT["T4_verdict_A2_broken"] = any(OUT["T4"][t][k]["broken_lower"]
                                  for t in OUT["T4"] for k in OUT["T4"][t])
print(f"  => A2 の言い切り BROKEN = {OUT['T4_verdict_A2_broken']}")

OUT["elapsed_s"] = round(time.time() - T0, 1)
p = os.path.join(DATA, "rf141a_ord_attack.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
