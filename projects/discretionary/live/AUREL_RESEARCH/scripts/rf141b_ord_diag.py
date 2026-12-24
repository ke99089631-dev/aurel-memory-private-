# -*- coding: utf-8 -*-
"""
[rf141b] ★事後診断（data/rf141_prereg_B_posthoc.md）— 反証専用。
B1 MDE80（火を噴いた統計量と同じ対立で・方法論 475）/ B2 コスト構造 / B3 fat tail / B4 L2 の集中。
新しい主張の根拠には使わない。読取のみ・書込は AUREL_RESEARCH/data 配下のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, spearman, DATA, LANES

FREEZE = "2026-12-24 12:30:00"
RF_SEED = 20261226
T0 = time.time()
OUT = {"freeze": FREEZE, "seed": RF_SEED, "note": "POST-HOC diagnostics only (rf141_prereg_B_posthoc.md)"}
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def within_perm_delta(R, g, is0, is5, rng, B):
    """日内置換での Delta = mean(ORD>=5) - mean(ORD==0) の帰無分布 (B,)"""
    n = len(R)
    order0 = np.argsort(g, kind="mergesort")
    w = np.zeros((n, 2))
    w[np.arange(n), 0] = is5[order0] / max(is5.sum(), 1)
    w[np.arange(n), 1] = is0[order0] / max(is0.sum(), 1)
    out = np.empty(B); done = 0
    while done < B:
        m = min(2000, B - done)
        pi = np.argsort(g[None, :].astype(float) + rng.random((m, n)), axis=1, kind="stable")
        s = R[pi] @ w
        out[done:done + m] = s[:, 0] - s[:, 1]
        done += m
    return out


LANE = {}
for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    rows_ok = [r for r in rows if np.isfinite(r["R"])]
    DAY = o["DAY"][ok]
    tdays = sorted(set(DAY.tolist()))
    idx = {d: i for i, d in enumerate(tdays)}
    LANE[tag] = dict(fn=fn, rows=rows_ok, byday=byday, R=o["R"][ok], ORD=o["ORD"][ok].astype(int),
                     DAY=DAY, g=np.array([idx[d] for d in DAY], int), tdays=tdays, K=len(tdays))

# ============================================================ B1: MDE80
print("=" * 78)
print("[B1] MDE80 — 火を噴いた統計量（Delta = バケット位置シフト）と同じ対立で測る")
M_REP, B_SMALL = 200, 2000
DELTAS = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5]
OUT["B1_mde"] = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    R, g, ORD = L["R"], L["g"], L["ORD"]
    is0 = (ORD == 0).astype(float); is5 = (ORD >= 5).astype(float)
    obs = float(R[ORD >= 5].mean() - R[ORD == 0].mean())
    rows_out = {}
    for d in DELTAS:
        rng = np.random.default_rng(RF_SEED + 500 + int(d * 1000))
        rej = 0
        for _ in range(M_REP):
            # H1 世界: 日内置換で R を一度ならし（帰無世界を作る）→ ORD>=5 に δ を注入
            pi = np.argsort(g.astype(float) + rng.random(len(R)), kind="stable")
            ordr = np.argsort(g, kind="mergesort")
            Rw = np.empty_like(R); Rw[ordr] = R[pi]
            Rw = Rw + d * is5
            o2 = float(Rw[ORD >= 5].mean() - Rw[ORD == 0].mean())
            null = within_perm_delta(Rw, g, is0, is5, rng, B_SMALL)
            p = (np.sum(np.abs(null) >= abs(o2)) + 1.0) / (B_SMALL + 1.0)
            rej += (p < 0.05)
        rows_out[f"{d:.2f}"] = rej / M_REP
        print(f"   {tag} delta={d:.2f}R -> rejection={rej / M_REP:.3f}")
    mde = next((float(k) for k, v in rows_out.items() if v >= 0.80), None)
    OUT["B1_mde"][tag] = dict(obs_delta=obs, rejection=rows_out, mde80=mde,
                              canary_d0=rows_out["0.00"])
    print(f"   {tag}: obs Delta={obs:+.4f}  MDE80 ~ {mde}R  (canary d=0: {rows_out['0.00']:.3f}, nominal 0.05)")
    if mde:
        print(f"   => 観測は MDE80 の {obs / mde:.2f} 倍。決着可能域の {'中' if obs >= mde else '外（下）'}")

# ============================================================ B2: コスト構造
print("\n" + "=" * 78)
print("[B2] コスト構造 — P-R4 で Delta が増えた理由")
OUT["B2_cost"] = {}
for tag in ("M5",):
    L = LANE[tag]
    rows = L["rows"]; ORD = L["ORD"]; R = L["R"]
    sp = np.array([r["spread_pt"] for r in rows], float)
    slp = np.array([r["slip_pt"] for r in rows], float)
    ep = np.array([r["entry_px"] for r in rows], float)
    slv = np.array([r["sl"] for r in rows], float)
    dist = np.abs(ep - slv)
    costR = (sp + slp) / np.where(dist > 0, dist, np.nan)
    cell = {}
    for nm, m in (("ORD==0", ORD == 0), ("ORD>=5", ORD >= 5), ("all", np.ones(len(R), bool))):
        c = costR[m]
        cell[nm] = dict(n=int(m.sum()), mean=float(np.nanmean(c)), median=float(np.nanmedian(c)),
                        p95=float(np.nanpercentile(c, 95)), max=float(np.nanmax(c)),
                        mean_dist=float(np.nanmean(dist[m])), median_dist=float(np.nanmedian(dist[m])))
        print(f"   {tag} {nm:8s} n={cell[nm]['n']:4d} costR mean={cell[nm]['mean']:.4f} "
              f"med={cell[nm]['median']:.4f} p95={cell[nm]['p95']:.4f} max={cell[nm]['max']:.3f} "
              f"| |entry-sl| med={cell[nm]['median_dist']:.3f}")
    cell["rho_ORD_costR"] = float(spearman(ORD.astype(float), np.nan_to_num(costR, nan=0.0)))
    cell["mean_cost_gap_0_minus_5"] = float(np.nanmean(costR[ORD == 0]) - np.nanmean(costR[ORD >= 5]))
    cell["median_cost_gap_0_minus_5"] = float(np.nanmedian(costR[ORD == 0]) - np.nanmedian(costR[ORD >= 5]))
    print(f"   rho(ORD, costR) = {cell['rho_ORD_costR']:+.4f}  "
          f"mean gap(0 - >=5) = {cell['mean_cost_gap_0_minus_5']:+.4f}  "
          f"median gap = {cell['median_cost_gap_0_minus_5']:+.4f}")
    OUT["B2_cost"][tag] = cell

# ============================================================ B3: fat tail
print("\n" + "=" * 78)
print("[B3] fat tail — Delta を運んでいるのは何本か")
OUT["B3_tail"] = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    R, ORD, g, K = L["R"], L["ORD"], L["g"], L["K"]
    obs = float(R[ORD >= 5].mean() - R[ORD == 0].mean())
    order = np.argsort(-np.abs(R))
    drops = {}
    for k in (1, 2, 3, 5, 10):
        keep = np.ones(len(R), bool); keep[order[:k]] = False
        drops[str(k)] = float(R[keep & (ORD >= 5)].mean() - R[keep & (ORD == 0)].mean())
    clip = {}
    for c in (3.0, 5.0, 10.0):
        Rc = np.clip(R, -c, c)
        clip[str(c)] = float(Rc[ORD >= 5].mean() - Rc[ORD == 0].mean())
    # 日ブロック・ブートストラップ（日が単位）
    rng = np.random.default_rng(RF_SEED + 900)
    gs = [np.where(g == i)[0] for i in range(K)]
    bs = []
    for _ in range(5000):
        pick = rng.integers(0, K, K)
        idx = np.concatenate([gs[i] for i in pick])
        a, b = R[idx][ORD[idx] >= 5], R[idx][ORD[idx] == 0]
        if len(a) and len(b):
            bs.append(a.mean() - b.mean())
    bs = np.array(bs)
    OUT["B3_tail"][tag] = dict(obs_delta=obs, drop_topk_absR=drops, clip=clip,
                               boot_ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                               boot_frac_negative=float((bs < 0).mean()),
                               max_absR=float(np.abs(R).max()),
                               share_of_sumR_top1=float(np.abs(R).max() / abs(R.sum())))
    o = OUT["B3_tail"][tag]
    print(f"   {tag} Delta={obs:+.4f}  drop top-k |R|: {{" +
          ", ".join(f"{k}:{v:+.3f}" for k, v in drops.items()) + "}")
    print(f"        clip +-3/5/10: " + ", ".join(f"{k}:{v:+.3f}" for k, v in clip.items()))
    print(f"        day-block boot CI95 = [{o['boot_ci95'][0]:+.3f}, {o['boot_ci95'][1]:+.3f}]  "
          f"P(Delta<0) = {o['boot_frac_negative']:.3f}  (max |R| = {o['max_absR']:.2f} "
          f"= {100*o['share_of_sumR_top1']:.0f}% of |sum R|)")

# ============================================================ B4: L2 の集中
print("\n" + "=" * 78)
print("[B4] L2 の効果は 1 つの n_d 層に集中しているか（leave-one-tertile-out）")
OUT["B4_l2"] = {}
for tag in ("M5", "M15"):
    L = LANE[tag]
    R, g, K, tdays, byday = L["R"], L["g"], L["K"], L["tdays"], L["byday"]
    nd = np.zeros(K); S = np.zeros(K)
    np.add.at(nd, g, 1.0); np.add.at(S, g, R)
    mR = S / nd
    L2 = np.array([float(len(byday.get(d, []))) for d in tdays])
    q = np.percentile(nd, [100 / 3, 200 / 3])
    ter = np.digitize(nd, q)
    cell = dict(full_S=float(spearman(L2, S)), full_m=float(spearman(L2, mR)), loo={})
    for t in range(3):
        m = ter != t
        cell["loo"][str(t)] = dict(k=int(m.sum()), rho_S=float(spearman(L2[m], S[m])),
                                   rho_m=float(spearman(L2[m], mR[m])))
        c = cell["loo"][str(t)]
        print(f"   {tag} drop tertile {t}: k={c['k']} rho(L2,S)={c['rho_S']:+.4f} "
              f"rho(L2,mR)={c['rho_m']:+.4f}")
    OUT["B4_l2"][tag] = cell
    print(f"   {tag} full: rho(L2,S)={cell['full_S']:+.4f} rho(L2,mR)={cell['full_m']:+.4f}")

OUT["elapsed_s"] = round(time.time() - T0, 1)
p = os.path.join(DATA, "rf141b_ord_diag.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {OUT['elapsed_s']}s -> {p}")
