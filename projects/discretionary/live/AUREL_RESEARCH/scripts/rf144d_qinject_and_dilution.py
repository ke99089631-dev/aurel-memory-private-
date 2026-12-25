# -*- coding: utf-8 -*-
"""
[rf144d] 反証レーン — 標的 2 本（1 本は自分の攻撃への自己攻撃）

RF7 (T-Q): c144 方法論 483（恒久）「2 値／質量点応答の MDE は順序づけ確率 q の注入で出す。
   q は同値構造を保存するので単調な power 曲線になる」。
   c144 の q は「確率 q でその日の値を完全整列、さもなくばシャッフル」＝
   **『一部の日が完全に整列した世界』**という特異な対立仮説。
   → q の定義を替えて追試（不一致ペアを確率 q で入れ替える滑らかな傾斜）。
   さらに、各 q で**実際に達成された |stat|** を記録し、
   A1 の「MDE80（統計量単位）= 0.1622」と整合するかを突き合わせる。

RF5-ctrl (自己攻撃): rf144c の打ち切り境界は、定数補完が同値を増やすため
   **機械的に減衰する**。「減衰したから打ち切りが効いている」とは言えない。
   → 真の応答を持つ建玉を 34/58 本だけ「補完したことにする」対照で、
   純粋な希釈だけでどれだけ減衰するかを測り、自分の RF5 を較正する。

読取のみ・発注なし・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
SEED = 777144
REP = 300
ALPHA6 = 0.10 / 6
t0 = time.time()
OUT = {"freeze": FREEZE, "seed": SEED, "REP": REP}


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


LANE = {}
for tag, fn in LANES:
    ra, bd = load_lane(fn, freeze=FREEZE)
    o = build(ra, bd); k = np.isfinite(o["R"])
    rr = [x for x in ra if np.isfinite(x["R"])]
    LANE[tag] = dict(DAY=o["DAY"][k], ORD=o["ORD"][k].astype(float),
                     SL=np.array([1.0 if x["reason"] == "SL" else 0.0 for x in rr]),
                     R=o["R"][k])

# c144 が使った臨界値（統計量単位・α=0.0167）
CRIT = {"M5": 0.12017, "M15": 0.22395}
MDE80 = {"M5": 0.16219, "M15": 0.30347}   # c144 A1 報告値（= crit + 0.8416*null_sd）

# ======================= RF7: q 注入の追試 =======================
print("=== RF7: q 注入（方法論 483）を別定義で追試 + 達成 |stat| との整合")
rf7 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    ORDv, SL, DAY = L["ORD"], L["SL"], L["DAY"]
    dg = groups_by_key(DAY)
    cO = centered_within(ORDv, dg)
    gl = [g for g in dg.values() if len(g) >= 2]
    crit = CRIT[tag]
    rng = np.random.default_rng(SEED + 800)

    def run(defn, q):
        hits, stats = 0, []
        for _ in range(REP):
            Y = SL.copy()
            for g in gl:
                v = Y[g].copy()
                if v.max() == v.min():
                    continue
                if defn == "c144_whole_day_sort":
                    # c144 の定義: 確率 q で日まるごと完全整列、さもなくば一様シャッフル
                    if rng.random() < q:
                        v = np.sort(v)[::-1]
                    else:
                        rng.shuffle(v)
                else:
                    # 別定義: まず一様シャッフルし、不一致ペアを確率 q で入れ替える滑らかな傾斜
                    rng.shuffle(v)
                    oo = ORDv[g]
                    order = np.argsort(oo, kind="mergesort")
                    for a in range(len(order)):
                        for b in range(a + 1, len(order)):
                            ia, ib = order[a], order[b]
                            if v[ia] < v[ib] and rng.random() < q:   # 早い=非SL / 遅い=SL を解消
                                v[ia], v[ib] = v[ib], v[ia]
                Y[g] = v
            s = simple_stat(cO, centered_within(Y, dg))
            stats.append(abs(s))
            if abs(s) >= crit:
                hits += 1
        stats = np.array(stats)
        return dict(power=hits / REP, mean_abs_stat=float(stats.mean()),
                    q90_abs_stat=float(np.percentile(stats, 90)))

    out = {}
    for defn in ("c144_whole_day_sort", "pairwise_swap"):
        cur = {}
        for q in (0.0, 0.05, 0.10, 0.20, 0.40, 0.70):
            cur[f"q={q}"] = run(defn, q)
        pw = [cur[f"q={q}"]["power"] for q in (0.0, 0.05, 0.10, 0.20, 0.40, 0.70)]
        cur["monotone_in_q"] = bool(all(pw[i] <= pw[i + 1] + 0.02 for i in range(len(pw) - 1)))
        cur["canary_q0_vs_alpha"] = dict(canary=pw[0], alpha=ALPHA6,
                                         ok=bool(abs(pw[0] - ALPHA6) < 0.025))
        out[defn] = cur
        print(f"  {tag} [{defn}] power: " +
              " ".join(f"{q}→{cur[f'q={q}']['power']:.3f}" for q in (0.0, 0.05, 0.10, 0.20, 0.40, 0.70)) +
              f"  単調={cur['monotone_in_q']} canary={pw[0]:.3f}(α={ALPHA6:.4f})")
        print(f"       達成 mean|stat|: " +
              " ".join(f"{q}→{cur[f'q={q}']['mean_abs_stat']:.4f}" for q in (0.0, 0.05, 0.10, 0.20, 0.40, 0.70)) +
              f"   (A1 の MDE80 = {MDE80[tag]:.4f})")
    # 内部整合: power≈0.8 を与える q での達成 |stat| と A1 の MDE80 の比
    cons = {}
    for defn, cur in out.items():
        qs = [0.0, 0.05, 0.10, 0.20, 0.40, 0.70]
        pw = [cur[f"q={q}"]["power"] for q in qs]
        st = [cur[f"q={q}"]["mean_abs_stat"] for q in qs]
        hit80 = [i for i, p in enumerate(pw) if p >= 0.80]
        if hit80:
            i = hit80[0]
            cons[defn] = dict(q_at_power80=qs[i], mean_abs_stat_there=st[i],
                              A1_MDE80=MDE80[tag], ratio=st[i] / MDE80[tag])
        else:
            cons[defn] = dict(q_at_power80=None, note="power 0.8 に到達せず（q<=0.70 の範囲で）",
                              max_power=max(pw), stat_at_max=st[int(np.argmax(pw))],
                              A1_MDE80=MDE80[tag])
    out["internal_consistency_vs_A1_MDE80"] = cons
    rf7[tag] = out
    print(f"  {tag} 整合: " + json.dumps(cons, ensure_ascii=False, default=lambda x: round(float(x), 4)))
OUT["RF7_q_injection_retest"] = rf7

# ======================= RF5-ctrl: 希釈だけの減衰を測る（自己攻撃） =======================
print("\n=== RF5-ctrl: 定数補完による純粋な希釈だけで T1b がどれだけ減衰するか（自分の RF5 の較正）")
rf5c = {}
NCENS = {"M5": 58, "M15": 34}
for tag in ("M5", "M15"):
    L = LANE[tag]
    ORDv, SL, DAY = L["ORD"], L["SL"], L["DAY"]
    base = wd(ORDv, SL, DAY)
    m = NCENS[tag]
    rng = np.random.default_rng(SEED + 900)
    att_const, att_resample = [], []
    for _ in range(400):
        pick = rng.choice(len(SL), m, replace=False)
        # (a) 定数補完と同型: 選んだ m 本の応答を「全部 SL」に潰す（rf144c の上端と同じ操作）
        Y = SL.copy(); Y[pick] = 1.0
        att_const.append(abs(wd(ORDv, Y, DAY)) / abs(base))
        # (b) 不偏補完: その日の観測分布から引き直す（関係を平均的に保存）
        Y2 = SL.copy()
        for i in pick:
            g = np.where(DAY == DAY[i])[0]
            Y2[i] = SL[rng.choice(g)]
        att_resample.append(abs(wd(ORDv, Y2, DAY)) / abs(base))
    ac = np.array(att_const); ar = np.array(att_resample)
    # rf144c で実測した境界の減衰率
    OBS_BOUND = {"M5": abs(-0.0759) / abs(base), "M15": abs(-0.1651) / abs(base)}
    rf5c[tag] = dict(
        base_T1b=base, n_treated=m,
        attenuation_constant_fill=dict(mean=float(ac.mean()), sd=float(ac.std(ddof=1)),
                                       q=[float(np.percentile(ac, q)) for q in (2.5, 50, 97.5)]),
        attenuation_unbiased_resample=dict(mean=float(ar.mean()), sd=float(ar.std(ddof=1)),
                                           q=[float(np.percentile(ar, q)) for q in (2.5, 50, 97.5)]),
        observed_bound_attenuation=float(OBS_BOUND[tag]),
        z_vs_pure_dilution=float((OBS_BOUND[tag] - ac.mean()) / ac.std(ddof=1)),
        censoring_specific_effect_shown=bool(OBS_BOUND[tag] < np.percentile(ac, 2.5)))
    r = rf5c[tag]
    print(f"  {tag} base={base:+.4f}  観測境界の減衰率={OBS_BOUND[tag]:.3f}")
    print(f"     純粋希釈（定数潰し {m} 本）の減衰率 = {ac.mean():.3f}±{ac.std(ddof=1):.3f}"
          f" q={[round(x,3) for x in r['attenuation_constant_fill']['q']]} → z={r['z_vs_pure_dilution']:+.2f}")
    print(f"     不偏補完の減衰率 = {ar.mean():.3f}±{ar.std(ddof=1):.3f}"
          f"  → 打ち切り固有の効果が示されたか = {r['censoring_specific_effect_shown']}")
OUT["RF5_ctrl_dilution_selfattack"] = rf5c

OUT["elapsed_s"] = round(time.time() - t0, 1)
p = os.path.join(DATA, "rf144d_qinject_and_dilution.json")
json.dump(OUT, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
