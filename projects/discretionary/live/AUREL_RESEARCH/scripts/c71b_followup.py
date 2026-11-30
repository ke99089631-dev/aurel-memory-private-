# -*- coding: utf-8 -*-
"""
[cycle71b] 2026-11-30 — c71 の 2 つの残務だけを決着させる（事前固定）。
(a) §4 格子の唯一の名目 **L=3 日 外 Δx +5.53 pp (t 3.01)** を、主検定と同じ基準で読む:
    ①在での符号（+0.41 t 0.27）＝在外一貫性 FAIL は既出 ②**同セルのオフセット プラセボ**（Δ=±0.5/±1.0·risk）
    ③14 セル格子のラベル置換 family-wise p（REP ラベルを暦日ブロックで置換 2000 回・max|t|）
    ④prev exit 分解 ⑤近年。PASS 条件は c71 本文と同じ（在 |t|≥2 ∧ 外 同符号 |t|≥1.5 ∧ プラセボ < 1/2）。
(b) c37 衛生 ③ の本番: 「幾何の遅い状態 = **同じレンジ**の再利用」を、水準の同一性(±0.25·risk)でなく
    **近傍に前の壁があるか(±1.0·risk / ±2.0·risk・28 日)** で切って週 lag1 を再計算する。
    c71 §7 は「同一水準」だけを落としたので、レンジ再利用の否定にはならない（過小主張）。
seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c71b_followup_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
P1 = np.where(s > 0, z["low"][ix] + tr["mae_bar0"].values * risk, z["high"][ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, z["high"][ix] - tr["mfe_bar0"].values * risk, z["low"][ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk
ft = FT / risk; dec = tr["exit"].isin(["SL", "TP"]).values
tp = (tr["exit"].values == "TP").astype(float); q = (1 - ft) / (1 + b)
x = tp - q; Rs = tr["R"].values + ft * dec
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}

def reuse(level, delta, Lday, offset_r=0.0, same_side=True, allow_same_day=False, ret_prev=False):
    n = np.zeros(len(level), np.int32); last = np.full(len(level), -1, np.int64)
    j_lo = np.searchsorted(te, te - Lday * 86400, "left")
    j_hi = np.searchsorted(te, te - (0 if allow_same_day else 86400), "right")
    tgt = level + offset_r * risk * s if offset_r != 0.0 else level
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a: continue
        m = np.abs(level[a:c] - tgt[i]) <= delta[i]
        m &= (s[a:c] == s[i]) if same_side else (s[a:c] != s[i])
        k = int(m.sum()); n[i] = k
        if k: last[i] = a + int(np.flatnonzero(m)[-1])
    return (n, last) if ret_prev else n

def clus(y, g, cl, msk):
    yy = y[msk]; gg = g[msk].astype(float); cc = cl[msk]
    if gg.sum() < 10 or (1 - gg).sum() < 10: return np.nan, np.nan, np.nan, int(gg.sum())
    X = np.column_stack([np.ones(len(yy)), gg]); inv = np.linalg.inv(X.T @ X)
    beta = inv @ (X.T @ yy); r = yy - X @ beta
    meat = np.zeros((2, 2))
    for cv in np.unique(cc):
        sel = cc == cv; h = X[sel].T @ r[sel]; meat += np.outer(h, h)
    se = np.sqrt(max((inv @ meat @ inv)[1, 1], 0))
    return beta[1], se, (beta[1] / se if se > 0 else np.nan), int(gg.sum())

dmain = 0.25 * risk
say(f"# [cycle71b] c71 の残務 2 件 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c71b_followup.py)")

# ---------- (a) L=3 セル ----------
n3, prev3 = reuse(T, dmain, 3, ret_prev=True)
rep3 = n3 >= 1
say("")
say("## (a) 格子の唯一の名目 L=3 日（prior は前日〜3 日前・同側・|ΔT|≤0.25·risk）")
say("| 窓 | Δx (pp) | se | t | MDE 2.80se | n_REP | Δμ (R) | t_μ | REP率 |")
say("|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    dx, sx, tx, n1 = clus(x, rep3, day, wm & dec)
    dm, sm, tm, _ = clus(Rs, rep3, day, wm)
    say(f"| {wn} | {100*dx:+.2f} | {100*sx:.2f} | {tx:+.2f} | {100*2.80*sx:.2f} | {n1} | {dm:+.4f} | {tm:+.2f} | {100*rep3[wm].mean():.1f}% |")
say("")
say("### 同セルのオフセット プラセボ（水準の同一性だけ壊す）")
say("| Δ (risk) | 在 Δx (pp) | t | 外 Δx (pp) | t | 近年 Δx (pp) | t | REP率(外) |")
say("|---|---|---|---|---|---|---|---|")
plmax = 0.0
for off in (+1.0, -1.0, +0.5, -0.5):
    npl = reuse(T, dmain, 3, offset_r=off); rp = npl >= 1
    row = []
    for wn in W:
        dx, sx, tx, _ = clus(x, rp, day, W[wn] & dec); row += [f"{100*dx:+.2f}", f"{tx:+.2f}"]
        if wn == "外 2021-26H1": plmax = max(plmax, abs(dx))
    say(f"| {off:+.1f} | " + " | ".join(row) + f" | {100*rp[W['外 2021-26H1']].mean():.1f}% |")
say(f"- 外のプラセボ最大 |Δx| = {100*plmax:.2f} pp vs 実測 +5.53 pp → プラセボ条件（実測 > 2×プラセボ）は "
    f"{'PASS' if 5.53 > 2*100*plmax else 'FAIL'}")

say("")
say("### prev exit 分解（反証 (2)）と n プロファイル")
pe = np.where(prev3 >= 0, tr["exit"].values[np.clip(prev3, 0, None)], "none")
say(f"- 外 REP(L=3) の prev exit: " + "／".join(f"{k} {v}" for k, v in pd.Series(pe[rep3 & W['外 2021-26H1']]).value_counts().items()))
for wn in ("在 2010-2020", "外 2021-26H1"):
    row = []
    for ek in ("TP", "SL", "TIME"):
        g = rep3 & (pe == ek); m = W[wn] & dec & (g | ~rep3)
        dx, sx, tx, n1 = clus(x, g, day, m)
        row.append(f"prev={ek} {100*dx:+.2f} pp (t {tx:+.2f}, n{n1})" if n1 >= 20 else f"prev={ek} n<20")
    say(f"- {wn}: " + "／".join(row))
row = []
for cond in (n3 == 0, n3 == 1, n3 >= 2):
    m = W["外 2021-26H1"] & dec & cond
    row.append(f"{100*x[m].mean():+.2f} (n{m.sum()})" if m.sum() >= 20 else "n<20")
say(f"- 外 x 群平均 n=0／n=1／n≥2: " + " | ".join(row))

say("")
say("### 14 セル格子の family-wise p（暦日ブロックで REP ラベルを置換・max|t| 2000 回）")
cells = [("L=14 δ0.25", reuse(T, dmain, 14)), ("L=3", n3), ("L=28", reuse(T, dmain, 28)),
         ("δ=1.0USD", reuse(T, np.full(len(T), 1.0), 14)), ("δ=0.10risk", reuse(T, 0.10 * risk, 14)),
         ("同日込み", reuse(T, dmain, 14, allow_same_day=True)), ("反対側", reuse(T, dmain, 14, same_side=False)),
         ("S 壁", reuse(P - s * risk, dmain, 14))]
wm = W["外 2021-26H1"] & dec
udays = np.unique(day[wm])
dix = np.searchsorted(udays, day[wm])
obs = []
for cn, nv in cells:
    dx, sx, tx, _ = clus(x, nv >= 1, day, wm); obs.append((cn, tx))
say("- 外の観測 |t|: " + "／".join(f"{c} {t:+.2f}" for c, t in obs))
maxt = []
labs = [(nv >= 1) for _, nv in cells]
xw = x[wm]; dayw = day[wm]
for it in range(2000):
    perm = rng.permutation(len(udays))
    # 日ブロック単位でラベルを入れ替える（同じ日の本はまとまって動く）
    newpos = perm[dix]
    order = np.argsort(newpos, kind="stable")
    mt = 0.0
    for lb in labs:
        g = lb[wm][order]
        dx, sx, tx, _ = clus(xw, g, dayw, np.ones(len(xw), bool))
        if np.isfinite(tx): mt = max(mt, abs(tx))
    maxt.append(mt)
maxt = np.array(maxt)
say(f"- 置換帰無 max|t| の 50/90/95/99% = {np.percentile(maxt,[50,90,95,99]).round(2)}")
say(f"- 観測 max|t| = {max(abs(t) for _,t in obs):.2f} → family-wise p = {(maxt>=max(abs(t) for _,t in obs)).mean():.3f}")

# ---------- (b) c37: レンジ再利用 ----------
say("")
say("## (b) c37 衛生 ③ の本番: 幾何の遅い状態は「同じレンジ（近傍の壁）の再利用」か")
say("c71 §7 は同一**水準**(±0.25·risk)だけを落とした＝レンジ再利用の否定には弱い。近傍幅を広げる。")
lrb = np.log(risk / P * 1e4)
wk = pd.PeriodIndex(pd.to_datetime(te, unit="s"), freq="W-SUN")
def lag1(mask):
    g = pd.DataFrame({"w": wk[mask], "v": lrb[mask]}).groupby("w")["v"].agg(["mean", "size"])
    g = g[g["size"] >= 5]["mean"]
    if len(g) < 20: return np.nan, 0
    return float(np.corrcoef(g.values[:-1], g.values[1:])[0, 1]), len(g) - 1
defs = [("全本", np.ones(len(T), bool)),
        ("同一水準なし (±0.25·risk, 14d)", reuse(T, dmain, 14) == 0),
        ("近傍なし (±1.0·risk, 28d)", reuse(T, 1.0 * risk, 28) == 0),
        ("近傍なし (±2.0·risk, 28d)", reuse(T, 2.0 * risk, 28) == 0),
        ("近傍なし 両側 (±2.0·risk, 28d)", (reuse(T, 2.0 * risk, 28) == 0) & (reuse(T, 2.0 * risk, 28, same_side=False) == 0))]
say("| 定義 | 在 r1 (週ペア) | 外 r1 | 近年 r1 | 残存率(外) |")
say("|---|---|---|---|---|")
for dn, keep in defs:
    row = []
    for wn in W:
        r1, npair = lag1(W[wn] & keep); row.append(f"{r1:+.3f} ({npair})")
    say(f"| {dn} | " + " | ".join(row) + f" | {100*keep[W['外 2021-26H1']].mean():.1f}% |")
say("- 注: 週平均は「その週に建玉した本の壁幅」なので、本を落とすと週の実効 n が減り r1 は減衰側に動く（下方バイアス）。")
say("  → 比較は『落とした分だけ減衰した』のか『持続が消えた』のかで読む。対照として無作為同数間引きを下に出す。")
say("| 無作為間引き（残存率一致・5 回平均） | 在 r1 | 外 r1 | 近年 r1 |")
say("|---|---|---|---|")
for dn, keep in defs[1:]:
    p = keep.mean(); rr = {wn: [] for wn in W}
    for rep_i in range(5):
        km = rng.random(len(T)) < p
        for wn in W:
            r1, _ = lag1(W[wn] & km); rr[wn].append(r1)
    say(f"| {dn} 相当 p={p:.2f} | " + " | ".join(f"{np.nanmean(rr[wn]):+.3f}" for wn in W) + " |")

say("")
say(f"所要 {time.time()-t0:.1f} s")
