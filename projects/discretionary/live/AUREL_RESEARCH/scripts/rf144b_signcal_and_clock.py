# -*- coding: utf-8 -*-
"""
[rf144b] 反証レーン — 標的 2 本

RF3 (T-16): c144 一次事実 4「`ORD`→`1{SL}` の符号は負で **16/16 の部分集合に安定**」。
   16 区画はすべて**日単位の入れ子部分集合**（IS/OOS・日長・暦除外）なので、
   日内中心化は共通・分子分母の足し算が変わるだけ。独立な 16 証拠ではない。
   → 日内置換帰無のもとで「16/16 が同符号になる確率」を直接較正する。
   （c144 §11-5 が反証レーンに宿題として出した項目。）

RF4 (T-A3): c144 §5 の結論 (i)「プラセボ `ORD→spread` は clock の影だった」。
   根拠は day×3h ビン二重中心化での shrink 0.415（p=0.53）。
   しかし c144 は自認のとおり**この shrink に無作為層の対照を掛けていない**（c144b(4) は hold 側にしか掛けていない）。
   → ビンラベルを日内で置換した対照（群サイズ構造は完全保存・clock の同一性だけ破壊）で較正する。
   同じ対照を T2b（clock 統制で T1b が消えた＝「効果は時刻の影」）にも掛ける。

読取のみ・発注なし・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, time, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro")
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 777144
NDRAW = 20000        # RF3 の帰無描画数
NCTRL = 400          # RF4 の対照反復
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "NDRAW": NDRAW, "NCTRL": NCTRL}

FOMC = set()
with open(os.path.join(MAC, "FOMC_dates.csv"), encoding="utf-8") as f:
    next(f)
    for line in f:
        if line.strip():
            FOMC.add(line.strip().split(",")[0])


def dow(d):
    return datetime.datetime.strptime(d, "%Y-%m-%d").weekday()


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


# ============================ RF3 ============================
# 鍵: 16 区画はすべて「日の部分集合」なので、日内中心化後の cX,cY は共通。
# 部分集合の統計量 = sum_{S} cX*cY / sqrt(sum_S cX^2 * sum_S cY^2) で厳密に書ける。
# ゆえに日内置換（= 日ごとに cY を並べ替え）のもとで 16 区画すべてを一括ベクトル化できる。
print("=== RF3: 「16/16 同符号」の帰無較正")
sub_obs, PACK = {}, {}
for tag, fn in LANES:
    rows_all, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows_all, byday)
    ok = np.isfinite(o["R"])
    DAY = o["DAY"][ok]; ORDv = o["ORD"][ok].astype(float)
    CLK = o["CLK"][ok]; mIS = o["mIS"][ok]
    rws = [r for r in rows_all if np.isfinite(r["R"])]
    SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rws])
    R = o["R"][ok]
    dg = groups_by_key(DAY)
    cX = centered_within(ORDv, dg); cY = centered_within(SL, dg)

    nd = {d: len(g) for d, g in dg.items()}
    med = float(np.median(list(nd.values())))
    short = np.array([nd[d] <= med for d in DAY])
    isf = np.array([d in FOMC for d in DAY])
    ismon = np.array([dow(d) == 0 for d in DAY])
    masks = {               # ← c144 §4「16/16」の内訳（この lane 側 8 区画）
        "global": np.ones(len(DAY), bool),
        "IS": mIS, "OOS": ~mIS,
        "short_days": short, "long_days": ~short,
        "drop_FOMC": ~isf, "drop_MON": ~ismon, "drop_both": ~(isf | ismon),
    }
    # 全 16 区画のうち c144 が数えたのは global×2 + IS/OOS×2 + 日長×2 + 暦×3 = 8/lane
    M = np.stack([masks[k].astype(float) for k in masks])
    PACK[tag] = dict(cX=cX, cY=cY, M=M, keys=list(masks), dg=dg, DAY=DAY,
                     ORD=ORDv, SL=SL, CLK=CLK, R=R)
    sub_obs[tag] = {k: float(simple_stat(cX * masks[k], cY * masks[k])) for k in masks}
    print(f"  {tag} 観測 8 区画: " + " ".join(f"{k}={v:+.4f}" for k, v in sub_obs[tag].items()))

# 日内置換を両レーン同時に走らせ、16 区画の符号一致率を数える
rng = np.random.default_rng(SEED + 3000)
agree = np.zeros(NDRAW, bool)
glob_neg = np.zeros(NDRAW, bool)
glob_big = np.zeros(NDRAW, bool)
blocks = {}
for tag in ("M5", "M15"):
    P = PACK[tag]
    bylen = {}
    for g in P["dg"].values():
        if len(g) >= 2:
            bylen.setdefault(len(g), []).append(g)
    blocks[tag] = [(np.array(gs), L) for L, gs in bylen.items()]

CH = 1000
done = 0
while done < NDRAW:
    c = min(CH, NDRAW - done)
    sgn = []
    gneg = np.ones(c, bool); gbig = np.ones(c, bool)
    for tag in ("M5", "M15"):
        P = PACK[tag]
        cY = P["cY"]; cX = P["cX"]; M = P["M"]
        Yp = np.broadcast_to(cY, (c, len(cY))).copy()
        for gs, L in blocks[tag]:
            idx = gs                                   # (m, L)
            blk = Yp[:, idx]                           # (c, m, L)
            Yp[:, idx] = rng.permuted(blk, axis=2)
        # 16 区画（この lane の 8 区画）の統計量を一括で
        num = np.einsum("k n,c n->c k", M * cX, Yp)
        dX = np.einsum("k n->k", M * cX * cX)[None, :]
        dY = np.einsum("k n,c n->c k", M, Yp * Yp)
        st = num / np.sqrt(dX * dY)
        sgn.append(np.sign(st))
        gi = P["keys"].index("global")
        gneg &= st[:, gi] < 0
        gbig &= np.abs(st[:, gi]) >= abs(sub_obs[tag]["global"])
    S = np.concatenate(sgn, axis=1)                    # (c, 16)
    agree[done:done + c] = (np.abs(S.sum(axis=1)) == S.shape[1])
    glob_neg[done:done + c] = gneg
    glob_big[done:done + c] = gbig
    done += c

n_neg = int(glob_neg.sum()); n_big = int(glob_big.sum())
rf3 = dict(
    n_partitions=int(sum(len(PACK[t]["keys"]) for t in ("M5", "M15"))),
    P_all_same_sign_under_null=float(agree.mean()),
    P_all_same_sign_given_both_globals_negative=(float(agree[glob_neg].mean()) if n_neg else None),
    n_draws_both_globals_negative=n_neg,
    P_all_same_sign_given_globals_as_large_as_observed=(float(agree[glob_big].mean()) if n_big else None),
    n_draws_globals_as_large=n_big,
    naive_reading_2pow_minus_15=2.0 ** -15,
    observed_agreement="16/16 (c144 §4)",
    note="16 区画はすべて日単位の入れ子部分集合。日内中心化は共通なので独立証拠ではない。")
OUT["RF3_sign_agreement_calibration"] = rf3
print(f"  帰無で 16/16 同符号になる確率 = {rf3['P_all_same_sign_under_null']:.4f}"
      f"  （素朴な読み 2^-15 = {2.0**-15:.2e}）")
print(f"  両レーン global が負だった描画に限ると = {rf3['P_all_same_sign_given_both_globals_negative']}"
      f" (n={n_neg})")
print(f"  両 global が観測と同じ大きさ以上だった描画に限ると = "
      f"{rf3['P_all_same_sign_given_globals_as_large_as_observed']} (n={n_big})")

# ============================ RF4 ============================
print("\n=== RF4: clock 統制の shrink に無作為層の対照を掛ける（c144 自認の手落ち）")
rf4 = {}
for tag in ("M5", "M15"):
    P = PACK[tag]
    DAY, ORDv, SL, CLK = P["DAY"], P["ORD"], P["SL"], P["CLK"]
    BIN = clockbins(CLK, 8)
    r = {}

    # ---- (a) T2b: clock ビン内中心化で T1b が消えるのは「clock だから」か？
    base_T1b = wd(ORDv, SL, DAY)
    obs_T2b = wd(ORDv, SL, BIN.astype(str))
    rc = np.random.default_rng(SEED + 4100)
    ctrl = []
    for _ in range(NCTRL):
        lab = rc.permutation(BIN)                      # ビンサイズ構造は完全保存・clock 同一性のみ破壊
        ctrl.append(wd(ORDv, SL, lab.astype(str)))
    ctrl = np.array([x for x in ctrl if np.isfinite(x)])
    sh_obs = abs(obs_T2b) / abs(base_T1b)
    sh_ctrl = np.abs(ctrl) / abs(base_T1b)
    r["a_T2b_vs_random_groups"] = dict(
        T1b=base_T1b, T2b_clock=obs_T2b, shrink_obs=float(sh_obs),
        shrink_random_mean=float(sh_ctrl.mean()), shrink_random_sd=float(sh_ctrl.std(ddof=1)),
        shrink_random_q=[float(np.percentile(sh_ctrl, q)) for q in (2.5, 50, 97.5)],
        z_of_obs_vs_control=float((sh_obs - sh_ctrl.mean()) / sh_ctrl.std(ddof=1)),
        clock_explains_claim_supported=bool(sh_obs < np.percentile(sh_ctrl, 2.5)))
    print(f"  {tag} (a) T1b={base_T1b:+.4f} T2b={obs_T2b:+.4f} shrink={sh_obs:.3f}"
          f"  vs 無作為同サイズ層 {sh_ctrl.mean():.3f}±{sh_ctrl.std(ddof=1):.3f}"
          f"  → z={r['a_T2b_vs_random_groups']['z_of_obs_vs_control']:+.2f}"
          f"  claim_supported={r['a_T2b_vs_random_groups']['clock_explains_claim_supported']}")

    # ---- (b) A3: ORD→spread の day×bin 二重中心化（M5 のみ spread が存在）
    rws = None
    SPRpath = os.path.join(DATA, "rf144_probe.json")
    OUT.setdefault("_spread_lane", {})
    rf4[tag] = r
OUT["RF4_clock_control"] = rf4

# A3 の day×bin shrink 対照は spread がある M5 でのみ
rows_all, byday = load_lane("setup_ledger.jsonl", freeze=FREEZE)
o = build(rows_all, byday)
ok = np.isfinite(o["R"])
DAY = o["DAY"][ok]; ORDv = o["ORD"][ok].astype(float); CLK = o["CLK"][ok]
rws = [r for r in rows_all if np.isfinite(r["R"])]
SPR = np.array([r["spread_pt"] for r in rws])
sok = np.isfinite(SPR)
BIN = clockbins(CLK, 8)
base_a3 = wd(ORDv[sok], SPR[sok], DAY[sok])
key2 = np.array([f"{d}|{b}" for d, b in zip(DAY, BIN)])
obs_a3_dbl = wd(ORDv[sok], SPR[sok], key2[sok])
rc = np.random.default_rng(SEED + 4200)
dgd = groups_by_key(DAY[sok])
ctrl = []
for _ in range(NCTRL):
    lab = BIN[sok].copy()
    for g in dgd.values():                              # ★日内でビンラベルを置換
        lab[g] = rc.permutation(lab[g])                 #   = 日×層の群サイズ構造を完全保存
    k2 = np.array([f"{d}|{b}" for d, b in zip(DAY[sok], lab)])
    ctrl.append(wd(ORDv[sok], SPR[sok], k2))
ctrl = np.array([x for x in ctrl if np.isfinite(x)])
sh_obs = abs(obs_a3_dbl) / abs(base_a3)
sh_ctrl = np.abs(ctrl) / abs(base_a3)
a3 = dict(ORD_spread_withinday=base_a3, ORD_spread_day_x_clockbin=obs_a3_dbl,
          shrink_obs=float(sh_obs), c144_reported_shrink=0.415,
          shrink_random_mean=float(sh_ctrl.mean()), shrink_random_sd=float(sh_ctrl.std(ddof=1)),
          shrink_random_q=[float(np.percentile(sh_ctrl, q)) for q in (2.5, 50, 97.5)],
          z_of_obs_vs_control=float((sh_obs - sh_ctrl.mean()) / sh_ctrl.std(ddof=1)),
          clock_shadow_claim_supported=bool(sh_obs < np.percentile(sh_ctrl, 2.5)),
          n=int(sok.sum()))
OUT["RF4_A3_clock_shadow_control_M5"] = a3
print(f"  M5 (b) ORD→spread 日内={base_a3:+.4f} → 日×binで {obs_a3_dbl:+.4f} shrink={sh_obs:.3f}")
print(f"        無作為同サイズ層（日内ラベル置換）の shrink = {sh_ctrl.mean():.3f}±{sh_ctrl.std(ddof=1):.3f}"
      f"  q={[round(x,3) for x in a3['shrink_random_q']]}")
print(f"        → z={a3['z_of_obs_vs_control']:+.2f}  『clock の影』claim_supported="
      f"{a3['clock_shadow_claim_supported']}")

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "rf144b_signcal_and_clock.json")
json.dump(OUT, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
