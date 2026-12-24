# -*- coding: utf-8 -*-
"""
[rf140d] T4: c140 §3(d) の実データ最良窓（M5 2026-11-17〜12-04・窓内 110 本 +64.38R /
窓外 474 本 −36.59R）が、c138 の「2026 年 11 月は別の計測器」（δ_log 家族 B）の影でないかを測る。
事前固定: data/rf140_prereg.md B4

δ_log = jst_epoch(setup の logged_at) − break_time(UTC epoch)。c138 の 3 点混合:
  A = 実時間（≈ 1 バー）／B = 3600s + ちょうど 1 バー（M5 ≈ 3900s・IQR 10s）／C = バックフィル（日単位）

読取のみ・発注ゼロ・MT5 非接続・書込は AUREL_RESEARCH/data のみ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, DATA, jst_epoch, BAR_SEC

FREEZE = "2026-12-24 12:30:00"
SEED = 20261225
W = (3, 7, 14, 30)
B_PERM = 4000
t0 = time.time()
rng = np.random.default_rng(SEED)

rows, byday = load_lane("setup_ledger.jsonl", freeze=FREEZE)
o = build(rows, byday)
ok = np.isfinite(o["R"])
R = o["R"][ok]; DAYS = o["DAY"][ok]
rws = [r for r, k in zip(rows, ok) if k]
bar = BAR_SEC["M5"]

# ---------- δ_log と家族分類（c138 の定義） ----------
dlog = np.array([jst_epoch(r["setup_logged"]) - r["bt"] for r in rws], float)
fin = np.isfinite(dlog)
famB = fin & (np.abs(dlog - (3600.0 + bar)) <= 120.0)
famC = fin & (dlog > 86400.0)
famA = fin & ~famB & ~famC
print(f"[G0] n={len(R)} | δ_log 有効 {int(fin.sum())} | A {int(famA.sum())} "
      f"B {int(famB.sum())} C {int(famC.sum())}")
print(f"     家族 B の δ_log: median={np.median(dlog[famB]):.1f}s "
      f"IQR={np.percentile(dlog[famB],75)-np.percentile(dlog[famB],25):.1f}s "
      f"(c138: 3908s / IQR 10s)")

tdays = sorted(set(DAYS.tolist()))
K = len(tdays)
idx = {d: i for i, d in enumerate(tdays)}
g = np.array([idx[d] for d in DAYS], int)
S = np.zeros(K); nd = np.zeros(K); nB = np.zeros(K)
np.add.at(S, g, R); np.add.at(nd, g, 1.0); np.add.at(nB, g, famB.astype(float))

# ---------- 最良窓（c140 と同一手続き） ----------
Z = np.concatenate([[0.0], np.cumsum(S)])
bw, bp, bv = None, None, -1e18
for w in W:
    if w > K:
        continue
    d = Z[w:] - Z[:-w]
    j = int(np.argmax(d))
    if d[j] > bv:
        bw, bp, bv = w, j, float(d[j])
inm = np.zeros(K, bool); inm[bp:bp + bw] = True
print(f"[G0b] best w={bw} {tdays[bp]}..{tdays[bp+bw-1]} sumR_in={S[inm].sum():+.2f} "
      f"({int(nd[inm].sum())} 本) / out={S[~inm].sum():+.2f} ({int(nd[~inm].sum())} 本)")

shareB_in = float(nB[inm].sum() / max(nd[inm].sum(), 1))
shareB_out = float(nB[~inm].sum() / max(nd[~inm].sum(), 1))
obs_diff = shareB_in - shareB_out
print(f"\n=== B4: 家族 B 比率 窓内 {shareB_in:.4f} vs 窓外 {shareB_out:.4f}  Δ={obs_diff:+.4f} ===")

# ---------- 帰無1: 同じ幅の窓を全位置に置く（位置の帰無） ----------
pos_diffs = []
for p in range(K - bw + 1):
    m = np.zeros(K, bool); m[p:p + bw] = True
    a = nB[m].sum() / max(nd[m].sum(), 1)
    b = nB[~m].sum() / max(nd[~m].sum(), 1)
    pos_diffs.append(float(a - b))
pos_diffs = np.array(pos_diffs)
pos_rank = float((pos_diffs >= obs_diff).mean())
print(f"  [帰無1 位置] 全 {len(pos_diffs)} 位置の Δ: "
      f"min={pos_diffs.min():+.4f} med={np.median(pos_diffs):+.4f} max={pos_diffs.max():+.4f} "
      f"| 観測の順位 p={pos_rank:.4f}")

# ---------- 帰無2: 日ラベル置換（家族 B 比率を日に貼り直す） ----------
perm_diffs = np.empty(B_PERM)
for i in range(B_PERM):
    pr = rng.permutation(K)
    nBp, ndp = nB[pr], nd[pr]
    perm_diffs[i] = (nBp[inm].sum() / max(ndp[inm].sum(), 1)) - (nBp[~inm].sum() / max(ndp[~inm].sum(), 1))
lo, hi = np.percentile(perm_diffs, [2.5, 97.5])
p_two = float((np.abs(perm_diffs) >= abs(obs_diff)).mean())
outside = not (lo <= obs_diff <= hi)
print(f"  [帰無2 日置換 B={B_PERM}] 95% 帯 [{lo:+.4f}, {hi:+.4f}] | 観測 {obs_diff:+.4f} "
      f"| 両側 p={p_two:.4f} | 帯の外={outside}")

# ---------- プラセボ: 窓内の +64.38R はどの家族から来ているか ----------
inrow = inm[g]
fam_split = {}
for name, fm in (("A", famA), ("B", famB), ("C", famC)):
    for where, wm in (("in", inrow), ("out", ~inrow)):
        sel = fm & wm
        fam_split[f"{name}_{where}"] = dict(n=int(sel.sum()),
                                            sumR=float(R[sel].sum()),
                                            meanR=float(R[sel].mean()) if sel.sum() else None)
print("\n  [プラセボ] 窓内外 × 家族の R 分解")
for k, v in fam_split.items():
    print(f"    {k:6s} n={v['n']:4d} ΣR={v['sumR']:+8.2f} meanR="
          f"{('%+.4f' % v['meanR']) if v['meanR'] is not None else '  n/a'}")

# 窓内の優位を家族 A だけで再計算（家族 B を落としても残るか）
onlyA = famA
SA = np.zeros(K); ndA = np.zeros(K)
np.add.at(SA, g[onlyA], R[onlyA]); np.add.at(ndA, g[onlyA], 1.0)
inA = float(SA[inm].sum()); outA = float(SA[~inm].sum())
print(f"\n  [家族 A のみ] 窓内 ΣR={inA:+.2f} ({int(ndA[inm].sum())} 本・平均 "
      f"{inA/max(ndA[inm].sum(),1):+.4f}) / 窓外 ΣR={outA:+.2f} "
      f"({int(ndA[~inm].sum())} 本・平均 {outA/max(ndA[~inm].sum(),1):+.4f})")

# 家族 A だけで scan 検定をやり直す（窓の位置も選び直す）
def win_max(Sfl, N, widths):
    Zc = np.concatenate([np.zeros((Sfl.shape[0], 1)), np.cumsum(Sfl, axis=1)], axis=1)
    best = None
    for w in widths:
        if w > Sfl.shape[1]:
            continue
        d = Zc[:, w:] - Zc[:, :-w]
        m = d.max(axis=1)
        best = m if best is None else np.maximum(best, m)
    return best / N


NA = float(np.sqrt((SA ** 2).sum()))
obsA = dict(mean=float(SA.sum() / NA), scan=float(win_max(SA[None, :], NA, W)[0]))
eps = rng.integers(0, 2, size=(B_PERM, K)) * 2 - 1
Sfl = eps * SA[None, :]
nulA = dict(mean=Sfl.sum(axis=1) / NA, scan=win_max(Sfl, NA, W))
pA = {k: float((np.sum(nulA[k] >= obsA[k]) + 1.0) / (B_PERM + 1.0)) for k in obsA}
ZA = np.concatenate([[0.0], np.cumsum(SA)])
bwA, bpA, bvA = None, None, -1e18
for w in W:
    d = ZA[w:] - ZA[:-w]
    j = int(np.argmax(d))
    if d[j] > bvA:
        bwA, bpA, bvA = w, j, float(d[j])
print(f"  [家族 A のみで再検定] T_mean={obsA['mean']:+.4f} p={pA['mean']:.4f} | "
      f"T_scan={obsA['scan']:+.4f} p={pA['scan']:.4f} | best w={bwA} "
      f"{tdays[bpA]}..{tdays[bpA+bwA-1]} ΣR={bvA:+.2f}")

# ---------- 日次の家族 B 比率と日次 R の相関（帯つき） ----------
shB_d = nB / np.maximum(nd, 1)
m_ok = nd > 0
c_obs = float(np.corrcoef(shB_d[m_ok], S[m_ok])[0, 1])
cn = np.empty(B_PERM)
for i in range(B_PERM):
    cn[i] = np.corrcoef(shB_d[m_ok], rng.permutation(S[m_ok]))[0, 1]
clo, chi = np.percentile(cn, [2.5, 97.5])
print(f"\n  [相関] corr(日次 家族B比率, 日次 ΣR) = {c_obs:+.4f} | 帰無 95% 帯 "
      f"[{clo:+.4f}, {chi:+.4f}] | 帯の外={not (clo <= c_obs <= chi)}")

T4_verdict = ("BROKEN(汚染)" if (outside or not (clo <= c_obs <= chi)) else "SURVIVED")
print(f"\n  => T4 = {T4_verdict}")

out = dict(meta=dict(freeze=FREEZE, seed=SEED, W=list(W), B_perm=B_PERM,
                     secs=round(time.time() - t0, 1)),
           lane=dict(n=int(len(R)), K=K,
                     famA=int(famA.sum()), famB=int(famB.sum()), famC=int(famC.sum()),
                     famB_median_dlog=float(np.median(dlog[famB])) if famB.sum() else None),
           best_window=dict(w=bw, start=tdays[bp], end=tdays[bp + bw - 1],
                            sumR_in=float(S[inm].sum()), sumR_out=float(S[~inm].sum()),
                            n_in=int(nd[inm].sum()), n_out=int(nd[~inm].sum())),
           shareB=dict(inside=shareB_in, outside=shareB_out, diff=obs_diff,
                       pos_null=dict(n=len(pos_diffs), min=float(pos_diffs.min()),
                                     med=float(np.median(pos_diffs)), max=float(pos_diffs.max()),
                                     p_rank=pos_rank),
                       perm_null=dict(lo=float(lo), hi=float(hi), p_two=p_two, outside=bool(outside))),
           fam_split=fam_split,
           famA_only=dict(sumR_in=inA, sumR_out=outA,
                          n_in=int(ndA[inm].sum()), n_out=int(ndA[~inm].sum()),
                          T_mean=obsA["mean"], p_mean=pA["mean"],
                          T_scan=obsA["scan"], p_scan=pA["scan"],
                          best=dict(w=bwA, start=tdays[bpA], end=tdays[bpA + bwA - 1], sumR=bvA)),
           corr_shareB_R=dict(obs=c_obs, lo=float(clo), hi=float(chi)),
           verdict=T4_verdict)
with open(os.path.join(DATA, "rf140d_window_contamination.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=float)
print(f"\n[done] {time.time()-t0:.1f}s -> data/rf140d_window_contamination.json")
