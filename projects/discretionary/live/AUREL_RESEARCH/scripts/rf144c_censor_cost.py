# -*- coding: utf-8 -*-
"""
[rf144c] 反証レーン — 標的 3 本

RF5 (T-CENSOR / サバイバーシップ): c144 が一度も見ていない軸。
   台帳の `rows` は「終端（R + exit_reason）が凍結までに書かれた建玉」だけ。
   凍結時点で未決着の建玉（M5 58 本 / M15 34 本）は**丸ごと落ちている**。
   打ち切りは定義上 `ORD`（日内で遅いほど凍結までの残り時間が短い）および
   `hold_bars`（長く持つほど未決着になりやすい）と相関する。
   c144 自身が rho(ORD,hold)=+0.167 / rho(hold,SL)=−0.157 を報告しているので、
   **打ち切りは T1b の符号を作りうる経路を持つ。** → 最悪/最良の補完で T1b を挟む。

RF6 (T-COST / コスト倍): 補遺 C が要求する「コスト倍」。
   (a) 大きさチャネル: 非 SL の R から余分なスプレッド 1〜4 本分を引いて T1R / T3b を再計算。
   (b) ★再分類: `mae_R`（逆行幅）が 1 − cost_R 以上の非 SL 建玉は、
       スプレッドが 1 本広ければ SL に到達していた。→ SL へ付け替えて T1b を再計算。

RF4a-v2 (自己修正): rf144b の T2b 対照は「ラベルを全体で置換」だったため日構成も壊していた。
   日内でビンラベルを置換する対照（日構成を完全保存）に差し替えて測り直す。

読取のみ・発注なし・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIVE = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, utcday, DATA, LANES, START_DAY

FREEZE = "2026-12-24 12:30:00"
SEED = 777144
B = 20000
NCTRL = 400
ALPHA6, ALPHA12 = 0.10 / 6, 0.10 / 12
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "B": B, "alpha6": ALPHA6, "alpha12": ALPHA12}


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
    g = groups_by_key(gid)
    return simple_stat(centered_within(X, g), centered_within(Y, g))


def perm_p(X, Y, gid, rng, B=B, min_n=2):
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
    return dict(stat=obs, p_two=float(p), null_sd=float(null.std()), n=int(len(X)))


def census(fn, freeze):
    setups, has_entry, has_term = {}, set(), set()
    for line in open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        la = d.get("logged_at") or ""
        if freeze is not None and la and la > freeze:
            continue
        if d.get("kind") == "setup":
            bt = d.get("break_time")
            if isinstance(bt, (int, float)) and d.get("id"):
                setups[d["id"]] = int(bt)
        elif d.get("kind") == "update":
            t = d.get("target")
            if not t:
                continue
            if isinstance(d.get("entry"), (int, float)) or d.get("entry_time"):
                has_entry.add(t)
            if d.get("R") is not None and d.get("exit_reason"):
                has_term.add(t)
    return setups, has_entry, has_term


# ======================= RF5: 打ち切りで T1b を挟む =======================
print("=== RF5: 凍結時点の打ち切り（サバイバーシップ）で T1b を挟む")
rf5 = {}
for tag, fn in LANES:
    rows_all, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows_all, byday)
    ok = np.isfinite(o["R"])
    DAY = o["DAY"][ok]; ORDv = o["ORD"][ok].astype(float)
    rws = [r for r in rows_all if np.isfinite(r["R"])]
    SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rws])
    used_ids = {r["id"] for r in rws}

    setups, has_entry, has_term = census(fn, FREEZE)
    bylist = {}
    for sid, bt in setups.items():
        d = utcday(bt)
        if d >= START_DAY:
            bylist.setdefault(d, []).append((bt, sid))
    ordmap, daymap = {}, {}
    for d, lst in bylist.items():
        for i, (bt, sid) in enumerate(sorted(lst)):
            ordmap[sid] = i; daymap[sid] = d
    cens = [s for s in sorted(has_entry & set(setups))
            if s not in used_ids and s in daymap]
    cD = np.array([daymap[s] for s in cens]); cO = np.array([float(ordmap[s]) for s in cens])

    base = perm_p(ORDv, SL, DAY, np.random.default_rng(SEED + 500))
    X2 = np.concatenate([ORDv, cO]); D2 = np.concatenate([DAY, cD])
    bounds = {}
    for name, fill in (("all_censored_are_SL", 1.0), ("all_censored_are_nonSL", 0.0)):
        Y2 = np.concatenate([SL, np.full(len(cens), fill)])
        r = perm_p(X2, Y2, D2, np.random.default_rng(SEED + 501))
        bounds[name] = r
    # 基準率での無作為補完（100 反復）— 点推定の分布
    rngc = np.random.default_rng(SEED + 502)
    rate = float(SL.mean()); sims = []
    for _ in range(100):
        Y2 = np.concatenate([SL, (rngc.random(len(cens)) < rate).astype(float)])
        sims.append(wd(X2, Y2, D2))
    sims = np.array(sims)
    # 打ち切りは ORD と相関しているか（日内中心化した ORD の平均差）
    g_all = groups_by_key(D2)
    cX_all = centered_within(X2, g_all)
    iscens = np.concatenate([np.zeros(len(ORDv)), np.ones(len(cens))])
    rho_ord_cens = simple_stat(cX_all, centered_within(iscens, g_all))
    rf5[tag] = dict(
        n_closed=int(len(SL)), n_censored=len(cens),
        censored_frac=len(cens) / (len(SL) + len(cens)),
        base=base, bounds=bounds,
        baserate_imputation=dict(mean=float(sims.mean()), sd=float(sims.std(ddof=1)),
                                 q=[float(np.percentile(sims, q)) for q in (2.5, 50, 97.5)]),
        rho_ORD_vs_being_censored_withinday=float(rho_ord_cens),
        bound_interval_T1b=[min(bounds[k]["stat"] for k in bounds),
                            max(bounds[k]["stat"] for k in bounds)],
        sign_survives_both_bounds=bool(all(bounds[k]["stat"] < 0 for k in bounds)),
        alpha6_survives_both_bounds=bool(all(bounds[k]["p_two"] < ALPHA6 for k in bounds)),
        alpha12_survives_both_bounds=bool(all(bounds[k]["p_two"] < ALPHA12 for k in bounds)))
    r5 = rf5[tag]
    print(f"  {tag} closed={len(SL)} censored={len(cens)} ({r5['censored_frac']:.1%})"
          f"  rho(ORD, 打ち切り|日内)={rho_ord_cens:+.4f}")
    print(f"     base T1b={base['stat']:+.4f} p={base['p_two']:.4f}")
    for k, v in bounds.items():
        print(f"     {k:24s} T1b={v['stat']:+.4f} p={v['p_two']:.4f}"
              f" α6={'OK' if v['p_two']<ALPHA6 else 'LOST'} α12={'OK' if v['p_two']<ALPHA12 else 'LOST'}")
    print(f"     基準率補完: {sims.mean():+.4f}±{sims.std(ddof=1):.4f}"
          f"  / 符号は両端で保存={r5['sign_survives_both_bounds']}"
          f"  α6 両端で保存={r5['alpha6_survives_both_bounds']}")
OUT["RF5_censoring"] = rf5

# ======================= RF6: コスト倍 =======================
print("\n=== RF6: コスト倍（余分なスプレッドを課す / SL 再分類）")
rows_all, byday = load_lane("setup_ledger.jsonl", freeze=FREEZE)
o = build(rows_all, byday)
ok = np.isfinite(o["R"])
DAY = o["DAY"][ok]; ORDv = o["ORD"][ok].astype(float); R = o["R"][ok]
rws = [r for r in rows_all if np.isfinite(r["R"])]
SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rws])
MAE = np.array([r["mae"] for r in rws])
SPR = np.array([r["spread_pt"] for r in rws])
DIST = np.abs(np.array([r["entry_px"] for r in rws]) - np.array([r["sl"] for r in rws]))
costR = np.where(DIST > 1e-6, SPR / np.maximum(DIST, 1e-6), np.nan)
costR = np.clip(costR, 0.0, 0.25)      # 退化行（|entry-sl|→0）を 0.25R で頭打ち
rf6 = dict(costR_quantiles=[float(np.nanpercentile(costR, q)) for q in (5, 25, 50, 75, 95)])

base_T1R = perm_p(ORDv, R, DAY, np.random.default_rng(SEED + 601))
nz = SL == 0.0
base_T3b = perm_p(ORDv[nz], R[nz], DAY[nz], np.random.default_rng(SEED + 602))
base_T1b = perm_p(ORDv, SL, DAY, np.random.default_rng(SEED + 603))
rf6["base"] = dict(T1R=base_T1R, T3b=base_T3b, T1b=base_T1b)
print(f"  base  T1R={base_T1R['stat']:+.4f}(p={base_T1R['p_two']:.4f})"
      f" T3b={base_T3b['stat']:+.4f} T1b={base_T1b['stat']:+.4f}")

lev = {}
for k in (1, 2, 4):
    extra = k * np.nan_to_num(costR, nan=float(np.nanmedian(costR)))
    # (a) 大きさチャネル: 非 SL の R から余分コストを引く（SL は −1 のまま）
    Rc = R - np.where(SL == 0.0, extra, 0.0)
    t1r = perm_p(ORDv, Rc, DAY, np.random.default_rng(SEED + 610 + k))
    t3b = perm_p(ORDv[nz], Rc[nz], DAY[nz], np.random.default_rng(SEED + 620 + k))
    # (b) 再分類: mae が 1 − extra 以上の非 SL は、スプレッドが k 本広ければ SL していた
    flip = (SL == 0.0) & np.isfinite(MAE) & (MAE >= 1.0 - extra)
    SL2 = SL.copy(); SL2[flip] = 1.0
    t1b = perm_p(ORDv, SL2, DAY, np.random.default_rng(SEED + 630 + k))
    # 反転した建玉の ORD 偏り
    lev[f"x{k}"] = dict(
        extra_cost_R_median=float(np.median(extra)),
        T1R_after_cost=t1r, T3b_after_cost=t3b,
        n_reclassified_to_SL=int(flip.sum()),
        ORD_mean_of_flipped=(float(ORDv[flip].mean()) if flip.sum() else None),
        ORD_mean_overall=float(ORDv.mean()),
        T1b_after_reclass=t1b,
        new_SL_rate=float(SL2.mean()),
        z_T1b_vs_z_T1R=dict(z_T1b=t1b["stat"] / t1b["null_sd"],
                            z_T1R=t1r["stat"] / t1r["null_sd"],
                            binary_more_powerful=bool(abs(t1b["stat"] / t1b["null_sd"]) >
                                                      abs(t1r["stat"] / t1r["null_sd"]))))
    L = lev[f"x{k}"]
    print(f"  +{k}spread  T1R={t1r['stat']:+.4f}(p={t1r['p_two']:.4f})"
          f" T3b={t3b['stat']:+.4f}(p={t3b['p_two']:.4f})"
          f" | 再分類 {int(flip.sum())} 本 → T1b={t1b['stat']:+.4f}(p={t1b['p_two']:.4f})"
          f" |z|T1b>{'>' if L['z_T1b_vs_z_T1R']['binary_more_powerful'] else '<'}|z|T1R")
# 定数コスト版（退化行の影響を受けない）
for c in (0.05, 0.10):
    Rc = R - np.where(SL == 0.0, c, 0.0)
    t = perm_p(ORDv, Rc, DAY, np.random.default_rng(SEED + 640 + int(c * 100)))
    lev[f"flat{c}R"] = dict(T1R_after_cost=t)
    print(f"  flat {c}R   T1R={t['stat']:+.4f}(p={t['p_two']:.4f})")
rf6["levels"] = lev
OUT["RF6_cost"] = rf6

# ============ RF4a-v2: T2b の対照を「日内ラベル置換」に差し替え（自己修正） ============
print("\n=== RF4a-v2: T2b の clock 対照（日構成を保存する版）")
r4v2 = {}
for tag, fn in LANES:
    ra, bd = load_lane(fn, freeze=FREEZE)
    oo = build(ra, bd); k = np.isfinite(oo["R"])
    D = oo["DAY"][k]; O = oo["ORD"][k].astype(float); C = oo["CLK"][k]
    rr = [x for x in ra if np.isfinite(x["R"])]
    S = np.array([1.0 if x["reason"] == "SL" else 0.0 for x in rr])
    BIN = clockbins(C, 8)
    t1b = wd(O, S, D)
    t2b = wd(O, S, BIN.astype(str))
    dgd = groups_by_key(D)
    rc = np.random.default_rng(SEED + 700)
    ctrl = []
    for _ in range(NCTRL):
        lab = BIN.copy()
        for g in dgd.values():
            lab[g] = rc.permutation(lab[g])      # ★日内でビンラベルを置換 = 日構成を完全保存
        v = wd(O, S, lab.astype(str))
        if np.isfinite(v):
            ctrl.append(abs(v) / abs(t1b))
    ctrl = np.array(ctrl)
    sh = abs(t2b) / abs(t1b)
    r4v2[tag] = dict(T1b=t1b, T2b=t2b, shrink_obs=float(sh),
                     shrink_ctrl_mean=float(ctrl.mean()), shrink_ctrl_sd=float(ctrl.std(ddof=1)),
                     shrink_ctrl_q=[float(np.percentile(ctrl, q)) for q in (2.5, 50, 97.5)],
                     z=float((sh - ctrl.mean()) / ctrl.std(ddof=1)),
                     clock_explains_T1b_supported=bool(sh < np.percentile(ctrl, 2.5)))
    print(f"  {tag} shrink={sh:.3f} vs 日内ラベル置換対照 {ctrl.mean():.3f}±{ctrl.std(ddof=1):.3f}"
          f" q={[round(x,3) for x in r4v2[tag]['shrink_ctrl_q']]} → z={r4v2[tag]['z']:+.2f}"
          f" 『clock が説明』supported={r4v2[tag]['clock_explains_T1b_supported']}")
OUT["RF4a_v2_withinday_label_control"] = r4v2

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "rf144c_censor_cost.json")
json.dump(OUT, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
