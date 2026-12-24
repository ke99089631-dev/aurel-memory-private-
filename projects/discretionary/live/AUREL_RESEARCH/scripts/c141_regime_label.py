# -*- coding: utf-8 -*-
"""
[c141] H194 — 台帳内在の「検出時ラベル」はレジーム位置を知っているか
事前固定: data/c141_prereg.md（本スクリプトを書く前に保存済み）

読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, rankdata, DATA, LANES  # 無改変（G0 規約）

FREEZE = "2026-12-24 12:30:00"      # c139/rf139/c140/rf140 と同一
FREEZE2 = "2026-12-25 00:30:00"     # 新鮮な尾（参考値のみ）
SEED = 20261225
B_PERM = 20000
B_FLIP = 20000
M_CAL = 2000
ALPHA = 0.10
NFAM = 7
ABON = ALPHA / NFAM                 # 0.0142857
EXPECT = {"M5": (584, 71), "M15": (186, 39)}
LABELS = {"M5": ["L1", "L2", "L3", "L4"], "M15": ["L1", "L2", "L4"]}
C140_WIN = ("2026-11-17", "2026-12-04")

t0 = time.time()
rng = np.random.default_rng(SEED)
OUT = {"prereg": "data/c141_prereg.md", "freeze": FREEZE, "seed": SEED,
       "alpha": ALPHA, "nfam": NFAM, "alpha_bonf": ABON}


def zc(x):
    x = np.asarray(x, float) - np.mean(x)
    s = np.sqrt((x * x).sum())
    return x / s if s > 0 else x * 0.0


def pval_one(obs, null):
    return float((np.sum(null >= obs) + 1.0) / (len(null) + 1.0))


def pval_two(obs, null):
    return float((np.sum(np.abs(null) >= abs(obs)) + 1.0) / (len(null) + 1.0))


# ------------------------------------------------ 台帳 -> 日次テーブル
def lane_table(tag, fn, freeze):
    rows, byday = load_lane(fn, freeze=freeze)
    o = build(rows, byday)
    R, DAY = o["R"], o["DAY"]
    ok = np.isfinite(R)
    R, DAY = R[ok], DAY[ok]
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    tdays = sorted(set(DAY.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAY], int)
    K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    # ---- ラベル（すべて検出時既知・R を含まない）
    L1 = np.array([np.mean([a for _, a in byday.get(d, []) if np.isfinite(a)])
                   if any(np.isfinite(a) for _, a in byday.get(d, [])) else np.nan for d in tdays])
    L2 = np.array([float(len(byday.get(d, []))) for d in tdays])
    sp = {d: [] for d in tdays}
    for r in rows_ok:
        if r["day"] in sp and np.isfinite(r["spread_pt"]):
            sp[r["day"]].append(r["spread_pt"])
    L3 = np.array([np.median(sp[d]) if len(sp[d]) else np.nan for d in tdays])
    L4 = np.concatenate([[np.nan], L1[:-1]])        # 前取引日の L1（厳密 ex-ante）
    return dict(tag=tag, n=len(R), K=K, S=S, nd=nd, R=R, tdays=tdays,
                N=float(np.sqrt((S ** 2).sum())), meanR=float(R.mean()),
                lab=dict(L1=L1, L2=L2, L3=L3, L4=L4))


LANE = {tag: lane_table(tag, fn, FREEZE) for tag, fn in LANES}
OUT["g0"] = {}
for tag, L in LANE.items():
    ok = (L["n"], L["K"]) == EXPECT[tag]
    OUT["g0"][tag] = dict(n=L["n"], K=L["K"], expect=list(EXPECT[tag]), pass_=bool(ok),
                          N=L["N"], meanR=L["meanR"])
    print(f"[G0] {tag}: n={L['n']} K={L['K']} expect={EXPECT[tag]} pass={ok} "
          f"N={L['N']:.4f} meanR={L['meanR']:+.5f}")

# ------------------------------------------------ 共有の置換行列（ランク空間）
# 無タイのラベルなら置換帰無分布はランク集合のみに依存 ⇒ 1 レーン 1 行列で足りる
PERM = {}
for tag, L in LANE.items():
    K = L["K"]
    base = rankdata(np.arange(K, dtype=float))          # 1..K
    P = np.empty((B_PERM, K))
    for i in range(B_PERM):
        P[i] = rng.permutation(base)
    PERM[tag] = np.apply_along_axis(zc, 1, P)
print(f"[perm] built  {time.time()-t0:.1f}s")


def rho_perm_test(tag, lab, S, two_sided):
    """spearman(lab, S) と、ラベル置換帰無での p。NaN 日は両方から落とす。"""
    m = np.isfinite(lab) & np.isfinite(S)
    if m.sum() < 8:
        return None
    if m.all():
        rl, rs = zc(rankdata(lab)), zc(rankdata(S))
        null = PERM[tag] @ rs
    else:
        ll, ss = lab[m], S[m]
        rl, rs = zc(rankdata(ll)), zc(rankdata(ss))
        k = int(m.sum())
        base = rankdata(np.arange(k, dtype=float))
        P = np.empty((B_PERM, k))
        for i in range(B_PERM):
            P[i] = rng.permutation(base)
        null = np.apply_along_axis(zc, 1, P) @ rs
    obs = float(rl @ rs)
    p = pval_two(obs, null) if two_sided else pval_one(obs, null)
    return dict(rho=obs, p_perm=p, k=int(m.sum()),
                null_q=[float(np.percentile(null, q)) for q in (5, 50, 95)])


def top_set(v, size):
    """v の上位 size 日（NaN は除外・タイは安定）"""
    idx = np.where(np.isfinite(v))[0]
    order = idx[np.argsort(-v[idx], kind="mergesort")]
    s = np.zeros(len(v), bool); s[order[:size]] = True
    return s


def set_contrast(S, mask):
    a, b = S[mask], S[~mask]
    if len(a) == 0 or len(b) == 0:
        return np.nan
    return float(a.mean() - b.mean())


def flip_test(S, mask, obs, two_sided, rng):
    eps = rng.integers(0, 2, size=(B_FLIP, len(S))) * 2 - 1
    Sf = eps * S[None, :]
    na, nb = mask.sum(), (~mask).sum()
    null = Sf[:, mask].sum(axis=1) / na - Sf[:, ~mask].sum(axis=1) / nb
    return (pval_two(obs, null) if two_sided else pval_one(obs, null),
            [float(np.percentile(null, q)) for q in (5, 50, 95)])


# ================================================= P1 / 主族
print("\n[P1] 主族 = ラベル x レーン（7 検定・Bonferroni alpha=%.6f）" % ABON)
OUT["P1"] = {}
best = {}
for tag, L in LANE.items():
    OUT["P1"][tag] = {}
    for nm in LABELS[tag]:
        two = (nm != "L1")                       # L1 のみ片側（正方向を事前宣言）
        r = rho_perm_test(tag, L["lab"][nm], L["S"], two)
        if r is None:
            OUT["P1"][tag][nm] = dict(status="undefined")
            print(f"   {tag} {nm}: 定義不能")
            continue
        size = int(round(r["k"] / 3.0))
        mask = top_set(L["lab"][nm], size)
        D = set_contrast(L["S"], mask)
        pf, qf = flip_test(L["S"], mask, D, two, np.random.default_rng(SEED + 7))
        r.update(two_sided=two, hit=bool(r["p_perm"] < ABON), set_size=size,
                 D=D, p_flip=pf, flip_null_q=qf)
        OUT["P1"][tag][nm] = r
        print(f"   {tag} {nm}: rho={r['rho']:+.4f} p_perm={r['p_perm']:.4f} "
              f"({'two' if two else 'one'}) HIT={r['hit']}  |T3|={size} D={D:+.4f} p_flip={pf:.4f}")
        if tag not in best or abs(r["rho"]) > abs(best[tag]["rho"]):
            best[tag] = dict(name=nm, **r)
OUT["P1_hit"] = any(v.get("hit") for t in OUT["P1"].values() for v in t.values())
OUT["best_label"] = {t: b["name"] for t, b in best.items()}
print(f"[P1] => {'HIT' if OUT['P1_hit'] else 'MISS'}")

# ================================================= P2 / 在外
print("\n[P2] 在/外（取引日の半割）")
OUT["P2"] = {}
for tag, L in LANE.items():
    K = L["K"]; cut = (K + 1) // 2
    rows = {}
    for nm in LABELS[tag]:
        lab, S = L["lab"][nm], L["S"]
        out = {}
        for half, sl in (("IS", slice(0, cut)), ("OOS", slice(cut, K))):
            lv, sv = lab[sl], S[sl]
            m = np.isfinite(lv) & np.isfinite(sv)
            out[half] = dict(rho=(float(spearman(lv[m], sv[m])) if m.sum() >= 8 else None),
                             k=int(m.sum()), sumR=float(np.nansum(sv)))
        rows[nm] = out
    ri = {nm: rows[nm]["IS"]["rho"] for nm in rows if rows[nm]["IS"]["rho"] is not None}
    bnm = max(ri, key=lambda k: abs(ri[k])) if ri else None
    agree = None
    if bnm and rows[bnm]["OOS"]["rho"] is not None:
        agree = bool(np.sign(rows[bnm]["IS"]["rho"]) == np.sign(rows[bnm]["OOS"]["rho"]))
    OUT["P2"][tag] = dict(cut=cut, is_days=L["tdays"][:cut][-1], oos_day0=L["tdays"][cut],
                          rows=rows, best_IS=bnm, sign_agree=agree)
    print(f"   {tag}: IS={cut}d OOS={K-cut}d  best_IS={bnm}  agree={agree}")
    for nm in rows:
        print(f"      {nm}: rho_IS={rows[nm]['IS']['rho']}  rho_OOS={rows[nm]['OOS']['rho']}")
OUT["P2_hit"] = all(v["sign_agree"] is True for v in OUT["P2"].values())
print(f"[P2] => {'HIT' if OUT['P2_hit'] else 'MISS'}")

# ================================================= P3 / oracle 比
print("\n[P3] oracle 比（事後最良 = S_d 上位 |T3| 日）")
OUT["P3"] = {}
for tag, b in best.items():
    L = LANE[tag]; size = b["set_size"]
    mo = top_set(L["S"], size)
    Do = set_contrast(L["S"], mo)
    frac = abs(b["D"]) / abs(Do) if Do else np.nan
    OUT["P3"][tag] = dict(label=b["name"], D_label=b["D"], D_oracle=Do,
                          frac=float(frac), hit=bool(frac >= 0.50))
    print(f"   {tag} best={b['name']}: D_label={b['D']:+.4f} D_oracle={Do:+.4f} "
          f"frac={frac:.3f} HIT={frac>=0.50}")
OUT["P3_hit"] = all(v["hit"] for v in OUT["P3"].values())

# ================================================= P4 / 床 assert
OUT["P4"] = {}
for tag, b in best.items():
    w = b["set_size"]
    OUT["P4"][tag] = dict(set_size=w, floor_flip=float(2.0 ** (-w)),
                          need=ABON, pass_=bool(2.0 ** (-w) < ABON))
print(f"\n[P4] 床 assert: " + " / ".join(
    f"{t}: 2^-{v['set_size']}={v['floor_flip']:.2e} < {ABON:.4f} -> {v['pass_']}"
    for t, v in OUT["P4"].items()))
OUT["P4_hit"] = all(v["pass_"] for v in OUT["P4"].values())

# ================================================= P5 / 較正カナリア
print("\n[P5] 較正カナリア（偽ラベル %d 本）" % M_CAL)
OUT["P5"] = {}
for tag, L in LANE.items():
    rs = zc(rankdata(L["S"]))
    null = PERM[tag] @ rs
    thr = float(np.percentile(np.abs(null), 100 * (1 - ABON)))
    base = rankdata(np.arange(L["K"], dtype=float))
    g = np.random.default_rng(SEED + 99)
    hits = 0
    for _ in range(M_CAL):
        hits += abs(zc(g.permutation(base)) @ rs) >= thr
    rate = hits / M_CAL
    OUT["P5"][tag] = dict(rate=float(rate), band=[0.005, 0.030],
                          pass_=bool(0.005 <= rate <= 0.030), thr=thr)
    print(f"   {tag}: 棄却率={rate:.4f} 帯=[0.005,0.030] PASS={OUT['P5'][tag]['pass_']}")
OUT["P5_hit"] = all(v["pass_"] for v in OUT["P5"].values())

# ================================================= A1 / 符号反転 vs 置換の乖離
print("\n[A1] 自己反証: 符号反転 p と置換 p の乖離")
OUT["A1"] = {}
for tag in LANE:
    rows = {}
    for nm, v in OUT["P1"][tag].items():
        if "p_perm" not in v:
            continue
        rows[nm] = dict(p_perm=v["p_perm"], p_flip=v["p_flip"],
                        flip_only=bool(v["p_flip"] < ABON and v["p_perm"] >= ABON))
        print(f"   {tag} {nm}: p_perm={v['p_perm']:.4f} p_flip={v['p_flip']:.4f} "
              f"flip_only={rows[nm]['flip_only']}")
    OUT["A1"][tag] = rows
OUT["A1_broken"] = any(r["flip_only"] for t in OUT["A1"].values() for r in t.values())
print(f"[A1] drift-shadow detected = {OUT['A1_broken']}")

# ================================================= A2 / c138 11月交絡
print("\n[A2] 自己反証: T3 と c140 事後最良窓 / 2026-11 の重なり")
OUT["A2"] = {}
g = np.random.default_rng(SEED + 1234)
for tag, b in best.items():
    L = LANE[tag]; size = b["set_size"]
    mask = top_set(L["lab"][b["name"]], size)
    td = np.array(L["tdays"])
    inwin = (td >= C140_WIN[0]) & (td <= C140_WIN[1])
    nov = np.char.startswith(td.astype(str), "2026-11")
    res = {}
    for key, ref in (("c140win", inwin), ("nov2026", nov)):
        obs = int((mask & ref).sum())
        rnd = np.array([int(ref[g.choice(L["K"], size=size, replace=False)].sum())
                        for _ in range(5000)])
        res[key] = dict(ref_days=int(ref.sum()), obs_overlap=obs,
                        rnd_mean=float(rnd.mean()), rnd_q95=float(np.percentile(rnd, 95)),
                        broken=bool(obs > np.percentile(rnd, 95)))
        print(f"   {tag} {b['name']} vs {key}: ref={int(ref.sum())}d overlap={obs} "
              f"rnd_mean={rnd.mean():.2f} q95={np.percentile(rnd,95):.1f} "
              f"BROKEN={res[key]['broken']}")
    OUT["A2"][tag] = dict(label=b["name"], set_size=size, **res)
OUT["A2_broken"] = any(v[k]["broken"] for v in OUT["A2"].values() for k in ("c140win", "nov2026"))

# ================================================= A3 / MDE80（決着可能域）
print("\n[A3] 自己反証: 本設計の MDE80（ラベル置換検定・T3 集合に注入）")
M_REP, B_SMALL = 200, 2000
OUT["A3"] = {}
for tag, b in best.items():
    L = LANE[tag]; size = b["set_size"]
    mask = top_set(L["lab"][b["name"]], size)
    nd, S0, K = L["nd"], L["S"], L["K"]
    rl = zc(rankdata(L["lab"][b["name"]]))
    base = rankdata(np.arange(K, dtype=float))
    gg = np.random.default_rng(SEED + 555)
    Pm = np.apply_along_axis(zc, 1, np.array([gg.permutation(base) for _ in range(B_SMALL)]))
    nw = nd[mask].sum()
    curve = {}
    mde = None
    for c in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.0, 10.0):
        theta = c * L["N"]                      # c140 と同じ予算単位
        d = np.zeros(K); d[mask] = theta * nd[mask] / nw if nw > 0 else 0.0
        rej = 0
        for _ in range(M_REP):
            eps = gg.integers(0, 2, size=K) * 2 - 1
            Sh = eps * S0 + d
            rs = zc(rankdata(Sh))
            nl = Pm @ rs
            obs = float(rl @ rs)
            p = (np.sum(np.abs(nl) >= abs(obs)) + 1.0) / (B_SMALL + 1.0)
            rej += (p < ABON)
        rate = rej / M_REP
        curve[c] = float(rate)
        print(f"   {tag} c={c:>4}: 棄却率={rate:.3f}")
        if mde is None and rate >= 0.80:
            mde = c
        if mde is not None:
            break
    obs_budget = abs(b["D"]) * size * (K - size) / K / L["N"]   # 効果の予算換算（近似）
    OUT["A3"][tag] = dict(label=b["name"], curve=curve, mde80_c=mde,
                          N=L["N"], obs_D=b["D"], obs_budget_c=float(obs_budget),
                          decidable=bool(mde is not None and obs_budget >= mde))
    print(f"   {tag}: MDE80 c={mde}  観測効果の予算換算 c={obs_budget:.3f} "
          f"-> 決着可能域内={OUT['A3'][tag]['decidable']}")
OUT["A3_broken"] = any(not v["decidable"] for v in OUT["A3"].values())

# ================================================= 新鮮な尾（参考値）
print("\n[tail] 凍結後の新鮮な尾（参考値のみ）")
OUT["tail"] = {}
for tag, fn in LANES:
    L2t = lane_table(tag, fn, FREEZE2)
    newd = [d for d in L2t["tdays"] if d not in set(LANE[tag]["tdays"])]
    extra_n = L2t["n"] - LANE[tag]["n"]
    OUT["tail"][tag] = dict(n_extra=int(extra_n), new_days=newd,
                            K_now=L2t["K"], n_now=L2t["n"])
    print(f"   {tag}: +{extra_n} 本 / 新日={newd}")

# ================================================= 外部ラベル可用性（H193 の結論）
OUT["H193_coverage"] = dict(
    macro_end={"DTWEXBGS": "2026-10-30", "DGS10": "2026-11-03", "VIXCLS": "2026-11-03",
               "DFII10": "2026-11-03", "DFF": "2026-11-06", "GVZCLS": "2026-11-09"},
    xau_m5_npz_end="2026-06-30 23:55", us500_m5_npz_end="2026-06-09 23:55",
    live_window=["2026-09-24", "2026-12-24"],
    verdict="H193 の外部ラベルはライブ窓を覆わない -> needs data")

OUT["verdict"] = dict(P1=OUT["P1_hit"], P2=OUT["P2_hit"], P3=OUT["P3_hit"],
                      P4=OUT["P4_hit"], P5=OUT["P5_hit"],
                      claim_allowed=bool(OUT["P1_hit"] and OUT["P2_hit"] and OUT["P5_hit"]),
                      A1_broken=OUT["A1_broken"], A2_broken=OUT["A2_broken"],
                      A3_broken=OUT["A3_broken"])
OUT["elapsed_s"] = round(time.time() - t0, 1)

p = os.path.join(DATA, "c141_regime_label.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
print("[VERDICT]", json.dumps(OUT["verdict"], ensure_ascii=False))
