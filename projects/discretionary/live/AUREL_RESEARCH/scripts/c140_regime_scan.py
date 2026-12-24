# -*- coding: utf-8 -*-
"""
[c140] H186 — レジーム集中型効果を「場所を知らずに」検出できるか
事前固定: data/c140_prereg.md（本スクリプトを書く前に保存済み）

読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, DATA, LANES  # 改変せず使う（G0 規約）

FREEZE = "2026-12-24 12:30:00"          # c139 / rf139 と同一
SEED = 20261224
W = (3, 7, 14, 30)                      # 事前固定の窓集合（取引日）
CGRID = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)
M_REP = 200
B_NULL = 400
B_REAL = 4000
ALPHA = 0.10
EXPECT = {"M5": (584, 71), "M15": (186, 39)}

t0 = time.time()
rng = np.random.default_rng(SEED)


# ---------------- 推定量（すべて日合計 S_d の関数・符号反転帰無と整合） ----------------
def win_max(Sfl, N, widths):
    """Sfl: (B,K) 符号付き日合計。全位置・全窓幅の最大窓和 / N。位相自由度なし（全走査）。"""
    Z = np.concatenate([np.zeros((Sfl.shape[0], 1)), np.cumsum(Sfl, axis=1)], axis=1)
    best = None
    for w in widths:
        if w > Sfl.shape[1]:
            continue
        d = Z[:, w:] - Z[:, :-w]
        m = d.max(axis=1)
        best = m if best is None else np.maximum(best, m)
    return best / N


def stats_all(S, N, widths, oracle_mask):
    """obs 側（1 本）。T_mean, T_scan, T_max1, T_oracle"""
    S2 = S[None, :]
    return dict(
        mean=float(S.sum() / N),
        scan=float(win_max(S2, N, widths)[0]),
        max1=float(S.max() / N),
        oracle=float(S[oracle_mask].sum() / N),
    )


def null_all(S, N, widths, oracle_mask, B, rng):
    eps = rng.integers(0, 2, size=(B, S.shape[0])) * 2 - 1
    Sfl = eps * S[None, :]
    return dict(
        mean=Sfl.sum(axis=1) / N,
        scan=win_max(Sfl, N, widths),
        max1=Sfl.max(axis=1) / N,
        oracle=Sfl[:, oracle_mask].sum(axis=1) / N,
    )


def pval(obs, null):
    return (np.sum(null >= obs) + 1.0) / (len(null) + 1.0)


# ---------------- 台帳 ----------------
def lane_days(tag, fn):
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    R, DAYS = o["R"], o["DAY"]
    ok = np.isfinite(R)
    R, DAYS = R[ok], DAYS[ok]
    tdays = sorted(set(DAYS.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    g = np.array([idx[d] for d in DAYS], int)
    K = len(tdays)
    S = np.zeros(K); nd = np.zeros(K)
    np.add.at(S, g, R); np.add.at(nd, g, 1.0)
    return dict(tag=tag, n=len(R), K=K, S=S, nd=nd, R=R,
                N=float(np.sqrt((S ** 2).sum())), meanR=float(R.mean()), sdR=float(R.std(ddof=1)))


LANE = {}
gate = {}
for tag, fn in LANES:
    L = lane_days(tag, fn)
    LANE[tag] = L
    gate[tag] = dict(n=L["n"], K=L["K"], expect=list(EXPECT[tag]),
                     pass_=(L["n"], L["K"]) == EXPECT[tag])
    print(f"[G0] {tag}: n={L['n']} K={L['K']} expect={EXPECT[tag]} "
          f"pass={gate[tag]['pass_']}  N={L['N']:.3f} meanR={L['meanR']:+.4f} sdR={L['sdR']:.3f}")

if not all(v["pass_"] for v in gate.values()):
    print("[G0] 母数不一致 — 事前固定どおり中止せずに続行するが、findings に明記する")


# ---------------- 注入 ----------------
def inject_delta(L, shape, theta, wstar, rng):
    """返り値: (delta_d, oracle_mask)  delta は日合計への加算"""
    K, nd, n = L["K"], L["nd"], L["n"]
    d = np.zeros(K); mask = np.zeros(K, bool)
    if shape == "A":
        d = theta * nd / n
        mask[:] = True
    else:
        if shape == "B":
            p = rng.integers(0, K - wstar + 1)
            sel = np.arange(p, p + wstar)
        else:                                   # C: 散在
            sel = rng.choice(K, size=wstar, replace=False)
        nw = nd[sel].sum()
        if nw > 0:
            d[sel] = theta * nd[sel] / nw
        mask[sel] = True
    return d, mask


def power_cell(L, shape, c, wstar, M, B, rng):
    """H0 世界 = 実 R の日単位符号反転。そこへ予算 Θ = c·N を注入し、本レーン判定規則を走らせる。"""
    S0 = L["S"]; K = L["K"]
    theta = c * L["N"]
    hit = {k: 0 for k in ("mean", "scan", "max1", "oracle")}
    for _ in range(M):
        eta = rng.integers(0, 2, size=K) * 2 - 1
        Sh = eta * S0
        delta, mask = inject_delta(L, shape, theta, wstar, rng)
        Sh = Sh + delta
        N = float(np.sqrt((Sh ** 2).sum()))
        obs = stats_all(Sh, N, W, mask)
        nul = null_all(Sh, N, W, mask, B, rng)
        for k in hit:
            if pval(obs[k], nul[k]) < ALPHA:
                hit[k] += 1
    return {k: hit[k] / M for k in hit}, theta


def mde80(cs, rates):
    """検出率 0.80 に達する最小の c（線形補間）。未到達なら None。"""
    for i, r in enumerate(rates):
        if r >= 0.80:
            if i == 0:
                return float(cs[0])
            r0, r1 = rates[i - 1], r
            if r1 == r0:
                return float(cs[i])
            return float(cs[i - 1] + (cs[i] - cs[i - 1]) * (0.80 - r0) / (r1 - r0))
    return None


# ---------------- §4 本体: 3 形 × 8 予算 × 2 車線 ----------------
print("\n=== §4 検出力の地図（M=%d, B=%d, α=%.2f） ===" % (M_REP, B_NULL, ALPHA))
POWER = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    wstar = int(round(0.10 * L["K"]))
    POWER[tag] = dict(wstar=wstar, N=L["N"], n=L["n"], K=L["K"], shapes={})
    for shape in ("A", "B", "C"):
        rows = []
        for c in CGRID:
            r, theta = power_cell(L, shape, c, wstar, M_REP, B_NULL, rng)
            rows.append(dict(c=c, theta_total_R=theta, **r))
            print(f"  {tag} shape={shape} c={c:.1f} Θ={theta:7.1f}R  "
                  f"mean={r['mean']:.3f} scan={r['scan']:.3f} max1={r['max1']:.3f} oracle={r['oracle']:.3f}"
                  f"   [{time.time()-t0:5.1f}s]")
        md = {k: mde80(CGRID, [x[k] for x in rows]) for k in ("mean", "scan", "max1", "oracle")}
        POWER[tag]["shapes"][shape] = dict(grid=rows, mde80_c=md)


# ---------------- §5 R1: 窓の誤特定 ----------------
print("\n=== §5 R1 窓の誤特定（M5・真の幅 2 / 7 / 21） ===")
R1 = {}
L = LANE["M5"]
for wt in (2, 7, 21):
    rows = []
    for c in CGRID:
        r, theta = power_cell(L, "B", c, wt, M_REP, B_NULL, rng)
        rows.append(dict(c=c, **r))
        print(f"  w_true={wt:2d} c={c:.1f} mean={r['mean']:.3f} scan={r['scan']:.3f} "
              f"oracle={r['oracle']:.3f}  [{time.time()-t0:5.1f}s]")
    R1[wt] = dict(grid=rows, mde80_c={k: mde80(CGRID, [x[k] for x in rows])
                                      for k in ("mean", "scan", "oracle")})


# ---------------- §5 R3: 符号反転帰無の対称性仮定 ----------------
print("\n=== §5 R3 帰無の妥当性（歪んだ平均 0 世界での実現サイズ） ===")
R3 = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    Sc = L["S"] - L["meanR"] * L["nd"]        # 1 本あたり平均を抜く ＝ 総優位 0・歪みは保存
    sk = float(((Sc - Sc.mean()) ** 3).mean() / (Sc.std() ** 3 + 1e-12))
    hit = {k: 0 for k in ("mean", "scan", "max1")}
    M2 = 400
    for _ in range(M2):
        Sb = Sc[rng.integers(0, L["K"], size=L["K"])]      # 日ブートストラップ（歪み保存）
        N = float(np.sqrt((Sb ** 2).sum()))
        mask = np.ones(L["K"], bool)
        obs = stats_all(Sb, N, W, mask); nul = null_all(Sb, N, W, mask, B_NULL, rng)
        for k in hit:
            if pval(obs[k], nul[k]) < ALPHA:
                hit[k] += 1
    R3[tag] = dict(skew_Sd=sk, size={k: hit[k] / M2 for k in hit}, M=M2)
    print(f"  {tag}: skew(S_d)={sk:+.3f}  realized size "
          f"mean={R3[tag]['size']['mean']:.3f} scan={R3[tag]['size']['scan']:.3f} "
          f"max1={R3[tag]['size']['max1']:.3f}  [{time.time()-t0:5.1f}s]")


# ---------------- §6 実データ（報告のみ） ----------------
print("\n=== §6 実データへの適用（報告のみ・主張しない） ===")
REAL = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    S = L["S"]; N = L["N"]; mask = np.ones(L["K"], bool)
    obs = stats_all(S, N, W, mask)
    nul = null_all(S, N, W, mask, B_REAL, rng)
    ps = {k: pval(obs[k], nul[k]) for k in ("mean", "scan", "max1")}
    # 最良窓の位置（記述）
    Z = np.concatenate([[0.0], np.cumsum(S)])
    bw, bp, bv = None, None, -1e18
    for w in W:
        if w > L["K"]:
            continue
        d = Z[w:] - Z[:-w]
        j = int(np.argmax(d))
        if d[j] > bv:
            bw, bp, bv = w, j, float(d[j])
    REAL[tag] = dict(obs={k: obs[k] for k in ("mean", "scan", "max1")}, p=ps,
                     p_bonf4={k: min(1.0, ps[k] * 4) for k in ("mean", "scan")},
                     best_window=dict(w=bw, start_idx=bp, sumR=bv),
                     sumR_total=float(S.sum()), meanR=L["meanR"], B=B_REAL)
    print(f"  {tag}: T_mean={obs['mean']:+.4f} p={ps['mean']:.4f} | "
          f"T_scan={obs['scan']:+.4f} p={ps['scan']:.4f} | T_max1={obs['max1']:+.4f} p={ps['max1']:.4f} "
          f"| best w={bw} start={bp} sumR={bv:+.2f}")


# ---------------- 判定 ----------------
def ratio(a, b):
    if a is None or b is None:
        return None
    return a / b


res = {}
m5 = POWER["M5"]["shapes"]; m15 = POWER["M15"]["shapes"]
mdeA, mdeB, mdeC = m5["A"]["mde80_c"], m5["B"]["mde80_c"], m5["C"]["mde80_c"]

p1_cells = []
for tag in ("M5", "M15"):
    for shape in ("A", "B", "C"):
        g0 = POWER[tag]["shapes"][shape]["grid"][0]
        for k in ("mean", "scan", "max1", "oracle"):
            p1_cells.append((tag, shape, k, g0[k]))
p1_bad = [x for x in p1_cells if abs(x[3] - 0.10) > 0.04]

rB = ratio(mdeB["scan"], mdeB["mean"])
rA = ratio(mdeA["scan"], mdeA["mean"])
rO = ratio(mdeB["scan"], mdeB["oracle"])
rB15 = ratio(m15["B"]["mde80_c"]["scan"], m15["B"]["mde80_c"]["mean"])
rC = ratio(mdeC["scan"], mdeC["mean"])
theta_pt_A = (mdeA["mean"] * LANE["M5"]["N"] / LANE["M5"]["n"]) if mdeA["mean"] else None

res["P1"] = dict(hit=len(p1_bad) == 0, n_bad=len(p1_bad),
                 bad=[dict(lane=a, shape=b, stat=c_, rate=d) for a, b, c_, d in p1_bad])
res["P2"] = dict(hit=(rB is not None and rB <= 0.70), ratio=rB,
                 mde_scan=mdeB["scan"], mde_mean=mdeB["mean"])
res["P3"] = dict(hit=(rA is not None and 1.00 < rA <= 2.00), ratio=rA)
res["P4"] = dict(hit=(rO is not None and rO <= 2.00), ratio=rO, mde_oracle=mdeB["oracle"])
res["P5"] = dict(hit=(rB15 is not None and rB15 < 1.00), ratio=rB15)
res["P6"] = dict(hit=(theta_pt_A is not None and 0.135 <= theta_pt_A <= 0.54),
                 theta_per_trade_R=theta_pt_A, predicted=0.27)
res["R1"] = dict(broken=any((R1[w]["mde80_c"]["scan"] is None) or
                            (R1[w]["mde80_c"]["mean"] is not None and
                             R1[w]["mde80_c"]["scan"] > R1[w]["mde80_c"]["mean"])
                            for w in (2, 21)),
                 detail={str(w): R1[w]["mde80_c"] for w in R1})
res["R2"] = dict(broken=(rC is None or rC > 1.00), ratio_C=rC)
res["R3"] = dict(broken=any(R3[t]["size"]["scan"] > 0.14 or R3[t]["size"]["mean"] > 0.14
                            for t in R3), detail=R3)
res["R4"] = dict(phase_free=True, note="win_max は全開始位置を走査（位相自由度なし）")

hits = sum(1 for k in ("P1", "P2", "P3", "P4", "P5", "P6") if res[k]["hit"])
res["HIT"] = f"{hits}/6"
res["verdict"] = ("建設的回答（検出器が1本できた）" if (res["P1"]["hit"] and res["P2"]["hit"])
                  else "scan でも買えない")

print("\n=== 判定 ===")
for k in ("P1", "P2", "P3", "P4", "P5", "P6"):
    print(f"  {k}: hit={res[k]['hit']}  {json.dumps({x: y for x, y in res[k].items() if x != 'bad'}, ensure_ascii=False)}")
print(f"  R1 broken={res['R1']['broken']} / R2 broken={res['R2']['broken']} / R3 broken={res['R3']['broken']}")
print(f"  HIT {res['HIT']} — {res['verdict']}")
print(f"  MDE80(c) M5: A mean={mdeA['mean']} scan={mdeA['scan']} | B mean={mdeB['mean']} scan={mdeB['scan']} "
      f"oracle={mdeB['oracle']} | C mean={mdeC['mean']} scan={mdeC['scan']}")

out = dict(meta=dict(freeze=FREEZE, seed=SEED, W=list(W), cgrid=list(CGRID),
                     M=M_REP, B=B_NULL, alpha=ALPHA, secs=round(time.time() - t0, 1)),
           gate=gate,
           lanes={t: {k: LANE[t][k] for k in ("n", "K", "N", "meanR", "sdR")} for t in LANE},
           power=POWER, R1=R1, R3=R3, real=REAL, verdict=res)
with open(os.path.join(DATA, "c140_regime_scan.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {time.time()-t0:.1f}s -> data/c140_regime_scan.json")
