# -*- coding: utf-8 -*-
"""
[rf137f] RF8c コスト 0×/1×/2×（SL 幅を代数的に復元）/ RF10 自分への反証: 私の帰無は較正されているか
読取のみ。出力: data/rf137f_cost_selfattack.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LIVE, LANES, load_lane, build, day_clock_arrays,
                          spearman, rankdata, pearson, clockbins, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
SEED = 20261224; FREEZE = "2026-12-24 00:33:00"
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf137f] RF8c コスト 0×/1×/2× / RF10 自分への反証（帰無の較正）")
say("")

# ============ RF8c ============
say("## RF8c — 補遺 C「コスト倍」: `gap` は損益に触れるのか")
say("")
say("台帳に `entry` 価格があるのは 153/580 行のみ。残りは **SL 幅を代数で復元**する:")
say("`R = (exit−entry)/|entry−sl|` を entry について解くと、BUY/SELL 共通で `entry = (exit + R·sl)/(1+R)`。")
say("`R ≈ −1`（SL 直撃）では分母が消えるので**復元不能 ⇒ 除外**し、除外率を明記する。")
say("スプレッドは `spread_log*.jsonl` の建玉時刻直近値。**往復 1 回分を 1× と定義**（片道ではない点に注意）。")
say("")
say("| 車線 | 建玉 | SL幅 復元可 | 復元不能(R≈−1) | 平均 spread(pt) | 平均SL幅(pt) | **平均コスト(R)** |")
say("|---|---|---|---|---|---|---|")
COST = {}
for lname, fn in LANES:
    sfn = "spread_log.jsonl" if lname == "M5" else "spread_log_15m.jsonl"
    ts, sp = [], []
    p = os.path.join(LIVE, sfn)
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if isinstance(d.get("ts"), (int, float)) and isinstance(d.get("spread_pt"), (int, float)):
                ts.append(int(d["ts"])); sp.append(float(d["spread_pt"]))
    ts = np.array(ts, float); sp = np.array(sp, float)
    o = np.argsort(ts); ts, sp = ts[o], sp[o]

    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    slv = np.array([r["sl"] for r in rows], float)
    epx = np.array([r["entry_px"] for r in rows], float)
    exv = np.array([r["exit_px"] for r in rows], float)
    Rv = np.array([r["R"] for r in rows], float)
    # entry: 台帳 -> 代数復元
    den = 1.0 + Rv
    alg = np.where(np.abs(den) > 0.05, (exv + Rv * slv) / np.where(np.abs(den) > 0.05, den, np.nan), np.nan)
    ent = np.where(np.isfinite(epx), epx, alg)
    dist = np.abs(ent - slv)
    dist = np.where(dist > 1e-6, dist, np.nan)
    tgt = np.array([(r["et"] if r["et"] is not None else r["bt"]) for r in rows], float)
    k = np.clip(np.searchsorted(ts, tgt, side="right") - 1, 0, len(ts) - 1)
    sval = np.where(np.abs(tgt - ts[k]) <= 3600, sp[k], np.nan)
    costR = sval / dist
    ok = np.isfinite(costR) & np.isfinite(D["GAP"]) & np.isfinite(D["R"])
    unrec = int((~np.isfinite(dist)).sum())
    say("| %s | %d | **%d (%.0f%%)** | %d | %.3f | %.2f | **%.3f R** |"
        % (lname, len(rows), int(np.isfinite(dist).sum()), 100 * np.isfinite(dist).mean(), unrec,
           float(np.nanmean(sval)), float(np.nanmean(dist)), float(np.nanmean(costR))))
    COST[lname] = dict(n=len(rows), n_dist=int(np.isfinite(dist).sum()), n_ok=int(ok.sum()),
                       unrec=unrec, mean_spread=float(np.nanmean(sval)),
                       mean_dist=float(np.nanmean(dist)), mean_costR=float(np.nanmean(costR)),
                       GAP=D["GAP"], R=D["R"], ok=ok, costR=costR, DAY=D["DAY"])
say("")
say("| 車線 | n | ρ(gap,R) 0× | 1× | 2× | 平均R 0× | 1× | 2× | 期待値>0 の維持 |")
say("|---|---|---|---|---|---|---|---|---|")
for lname, _ in LANES:
    c = COST[lname]; ok = c["ok"]
    if ok.sum() < 30:
        say("| %s | %d（不足） | — | — | — | — | — | — | — |" % (lname, int(ok.sum())))
        continue
    r0 = c["R"][ok]; c1 = c["costR"][ok]; G = c["GAP"][ok]
    rr = [r0 - k_ * c1 for k_ in (0, 1, 2)]
    say("| %s | %d | %+.4f | %+.4f | %+.4f | %+.3f | %+.3f | %+.3f | %s |"
        % (lname, int(ok.sum()), spearman(G, rr[0]), spearman(G, rr[1]), spearman(G, rr[2]),
           rr[0].mean(), rr[1].mean(), rr[2].mean(),
           "**維持**" if rr[2].mean() > 0 else "**喪失**"))
    COST[lname]["rho"] = [spearman(G, x) for x in rr]
    COST[lname]["meanR"] = [float(x.mean()) for x in rr]
for lname in COST:
    for k in ("GAP", "R", "ok", "costR", "DAY"):
        COST[lname].pop(k, None)
RES["RF8c"] = COST
say("")
say("**読み**: `gap` の符号は `hold`（＋）と `R`（M5 で −）で**逆**。`hold` が長いほど `R` が良いわけではない。")
say("")

# ============ RF10 自分への反証: 帰無の較正 ============
say("## RF10 — ★自分への反証: 私が RF1/RF11b で使った**ドナー日帰無は較正されているか**")
say("")
say("rf136 で私は「c136 の `n_i` 一致帰無は帰無分布を持っていない」と壊した。**同じ疑いを自分の道具に向ける。**")
say("人工データ: `hold` を **1 時間 clock ビン内で復元抽出**（＝時計依存は保つ・日効果は無い）。")
say("真の日効果ゼロなので、90% 帯の外に出る率は **名目 10%** であるべき。")
say("")
S = 300; BD = 500
say("| 車線 | 人工データ数 | ドナー日帰無 B | **棄却率（名目 10%）** | 判定 |")
say("|---|---|---|---|---|")
CAL = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    days, arrs = day_clock_arrays(byday)
    didx = {d: i for i, d in enumerate(days)}
    G, H, CLK, DAY = D["GAP"], D["HOLD"], D["CLK"], D["DAY"]
    m = np.isfinite(G) & np.isfinite(H)
    g_all = np.array([didx[d] for d in DAY], int)[m]
    Gm, Hm, Cm = G[m], H[m], CLK[m]
    bins = clockbins(Cm, 24)
    gs = [np.where(bins == b)[0] for b in np.unique(bins)]
    nd = len(arrs); grp = [np.where(g_all == i)[0] for i in range(nd)]
    rng = np.random.default_rng(SEED + 41)
    rej = 0; done = 0
    for s in range(S):
        HH = Hm.copy()
        for idx in gs:                      # 日効果ゼロの人工 hold
            HH[idx] = Hm[rng.choice(idx, len(idx), replace=True)]
        if np.std(HH) == 0:
            continue
        obs = spearman(Gm, HH)
        nl = []
        for _ in range(BD):
            pi = rng.permutation(nd); X = np.full(len(HH), np.nan)
            for i in range(nd):
                idx = grp[i]
                if not len(idx):
                    continue
                a = arrs[pi[i]]
                k = np.searchsorted(a, Cm[idx], side="left"); okk = k > 0
                X[idx[okk]] = Cm[idx[okk]] - a[k[okk] - 1]
            mm = np.isfinite(X)
            if mm.sum() >= 30 and np.std(X[mm]) > 0:
                nl.append(spearman(X[mm], HH[mm]))
        if len(nl) < 50:
            continue
        lo, hi = np.percentile(nl, 5), np.percentile(nl, 95)
        rej += int(obs < lo or obs > hi); done += 1
    rate = rej / max(done, 1)
    CAL[lname] = dict(S=done, B=BD, reject=rate)
    say("| %s | %d | %d | **%.1f%%** | %s |"
        % (lname, done, BD, 100 * rate,
           "較正されている" if 0.05 <= rate <= 0.17 else ("**過小棄却＝保守的**" if rate < 0.05 else "**過剰棄却＝私の破れ主張は弱い**")))
RES["RF10_calibration"] = CAL
say("")
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続" % (RES["elapsed_sec"], SEED))
with open(os.path.join(DATA, "rf137f_cost_selfattack.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137f_cost_selfattack.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137f_cost_selfattack.md / .json")
