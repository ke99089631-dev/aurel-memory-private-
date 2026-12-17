# -*- coding: utf-8 -*-
"""
[c120c 研究レーン] 2026-12-17 — ★自分への最重大反証をコードで走らせる（補遺 C）。
「h=1 も h=2-8 も同じ微細構造ノイズ（スプレッド往復）の漏れで、振幅が時代とともに縮んだだけ」
を、この環境で唯一可能な識別＝ US100 のスプレッド史（2022-01〜2026-06）で検定する。
窓を「中央|ΔP| ÷ 中央スプレッド」五分位に切り、**帯別寄与**を五分位ごとに出す。
事前固定 = data/c120_prereg.md 追補 A（本スクリプトより先に保存済み）。
rf119d の突き合わせロジックをそのまま流用。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/c120c_band_vs_spread_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202219)
GAP = 12; N = 128
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]


def kap(k, n):
    return float(np.var(k, ddof=1)) / (0.25 / n)


def rho_profile(S):
    W, n = S.shape
    C = S - S.mean(); den = float((C * C).mean())
    r = np.empty(n); r[0] = 1.0
    for h in range(1, n):
        r[h] = float((C[:, :n - h] * C[:, h:]).mean()) / den
    return r, den


def bands(S):
    r, den = rho_profile(S)
    o = {}
    for a, b in BANDS:
        h = np.arange(a, b + 1)
        o[f"{a}-{b}"] = den * 2.0 * float(np.sum((1.0 - h / S.shape[1]) * r[a:b + 1]))
    return o


# --- rf119d と同一の窓作り・spread 突き合わせ ---
z = np.load(os.path.join(MAC, "US100_m5_close.npz"))
ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
d = np.diff(np.log(cl)); dp = np.abs(np.diff(cl)); td = ts[1:]; zero = (d == 0.0)
f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
grp = np.searchsorted(brk, np.arange(len(d)), side="right")
idx = np.flatnonzero(~zero); g = grp[idx]
cnt = np.bincount(g, minlength=grp[-1] + 1)
first = np.concatenate(([0], np.cumsum(cnt)))[g]
pos = np.arange(len(idx)) - first
keep = pos < (cnt[g] // N) * N
sel = idx[keep]; W = len(sel) // N
D = d[sel].reshape(W, N); T = td[sel].reshape(W, N); DP = dp[sel].reshape(W, N)

zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
sts = zs["ts"].astype(np.int64); smed = zs["sp_med"].astype(float); nop = zs["n_open"].astype(int)
ok = (nop > 0) & np.isfinite(smed) & (smed > 0)
look = {int(a): float(b) for a, b in zip(sts[ok], smed[ok])}
SP = np.array([[look.get(int(t), np.nan) for t in row] for row in T], dtype=float)
use = np.isfinite(SP).mean(axis=1) >= 0.9
S = np.where(D > 0, 1.0, -1.0)

say(f"# [c120c] ★最重大反証をコードで — 帯別寄与 × スプレッド分母（US100・外窓のみ） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"スプレッド史がそろう窓 = **{int(use.sum()):,} / {W:,}**"
    f"（{time.strftime('%Y-%m', time.gmtime(T[use][0,0]))}〜{time.strftime('%Y-%m', time.gmtime(T[use][-1,0]))}）。"
    f"**在窓（2010-19）のスプレッド史は存在しない ＝ 時代勾配そのものは検定できない（rf119 §5 と同じ needs data）。**")
say("")
Su = S[use]
r = np.nanmedian(DP[use], axis=1) / np.nanmedian(SP[use], axis=1)
say(f"この部分集合の κ = **{kap((Su>0).mean(axis=1), N):.4f}**、帯別 = "
    + " / ".join(f"h={k2} {v:+.4f}" for k2, v in bands(Su).items()))
say("")
OUT["subset"] = dict(W=int(use.sum()), kappa=kap((Su > 0).mean(axis=1), N), bands=bands(Su))

qs = np.quantile(r, [0.2, 0.4, 0.6, 0.8])
tb = np.searchsorted(qs, r, side="right")
say("## 1. 五分位（中央|ΔP| ÷ 中央スプレッド）× 帯別寄与")
say("")
say("| 五分位 | 中央比 | W | κ | h=1 | h=2-8 | h=9-32 | h=33-127 | h2-8 / h1 |")
say("|---|---|---|---|---|---|---|---|---|")
qres = []
for q in range(5):
    m = tb == q
    Sq = Su[m]
    b = bands(Sq); kk = kap((Sq > 0).mean(axis=1), N)
    ratio = b["2-8"] / b["1-1"] if b["1-1"] != 0 else float("nan")
    qres.append(dict(q=q + 1, med_ratio=float(np.median(r[m])), W=int(m.sum()), kappa=kk, bands=b, b28_over_b1=ratio))
    say(f"| Q{q+1} | {np.median(r[m]):.2f} | {m.sum():,} | {kk:.4f} | {b['1-1']:+.4f} | {b['2-8']:+.4f} | "
        f"{b['9-32']:+.4f} | {b['33-127']:+.4f} | {ratio:.2f} |")
OUT["quintiles"] = qres
say("")

# プラセボ: 同じ W の iid 符号で帯寄与の揺れ（五分位のサイズに合わせる）
nq = int(np.median([a["W"] for a in qres]))
pl = {f"{a}-{b}": [] for a, b in BANDS}
for _ in range(30):
    Sp = np.where(rng.random((nq, N)) < 0.5, 1.0, -1.0)
    bb = bands(Sp)
    for k2 in pl: pl[k2].append(bb[k2])
say(f"プラセボ（iid・W={nq:,}・30 本）の帯寄与 sd: "
    + " / ".join(f"h={k2} {np.std(v, ddof=1):.4f}" for k2, v in pl.items()))
OUT["placebo_sd"] = {k2: float(np.std(v, ddof=1)) for k2, v in pl.items()}
say("")

b1 = np.array([a["bands"]["1-1"] for a in qres]); b2 = np.array([a["bands"]["2-8"] for a in qres])
sd1 = float(np.std(pl["1-1"], ddof=1)); sd2 = float(np.std(pl["2-8"], ddof=1))
say("## 2. 判定")
say("")
mono1 = bool(np.all(np.diff(b1) >= -sd1))
say(f"- **P8**（h=1 が比とともに 0 へ縮む）: Q1 {b1[0]:+.4f} → Q5 {b1[4]:+.4f}、"
    f"Spearman 風の単調性（sd {sd1:.4f} 以内の揺れを許容）= **{'HIT' if (b1[4] > b1[0] + sd1) else 'MISS'}**")
say(f"- **P9**（h=2-8 も同じだけ縮む＝単一機構）: Q1 {b2[0]:+.4f} → Q5 {b2[4]:+.4f}、"
    f"縮み幅 h=1 {b1[4]-b1[0]:+.4f} vs h=2-8 {b2[4]-b2[0]:+.4f} → "
    f"**{'HIT' if (b2[4] > b2[0] + sd2) else 'MISS'}**")
say(f"- **P10**（Q5 で h=2-8 の残りが h=1 より大きい）: |h=2-8| {abs(b2[4]):.4f} vs |h=1| {abs(b1[4]):.4f} → "
    f"**{'HIT' if abs(b2[4]) > abs(b1[4]) else 'MISS'}**")
say("")
OUT["verdict"] = dict(b1=b1.tolist(), b2=b2.tolist(), sd1=sd1, sd2=sd2,
                      P8=bool(b1[4] > b1[0] + sd1), P9=bool(b2[4] > b2[0] + sd2),
                      P10=bool(abs(b2[4]) > abs(b1[4])))

# 補足: スプレッド水準そのものの時代推移（US100 の外窓内）でも帯が動くか（2022 vs 2025-26）
yr = np.array([int(time.strftime("%Y", time.gmtime(t))) for t in T[use][:, 0]])
say("## 3. 補足 — US100 外窓内の年別（スプレッド水準と帯）")
say("")
say("| 年 | W | 中央スプレッド | 中央比 | κ | h=1 | h=2-8 |")
say("|---|---|---|---|---|---|---|")
spm = np.nanmedian(SP[use], axis=1)
yrow = []
for y in sorted(set(yr.tolist())):
    m = yr == y
    if m.sum() < 150: continue
    Sq = Su[m]; b = bands(Sq)
    yrow.append(dict(y=int(y), W=int(m.sum()), spread=float(np.median(spm[m])), ratio=float(np.median(r[m])),
                     kappa=kap((Sq > 0).mean(axis=1), N), b1=b["1-1"], b28=b["2-8"]))
    say(f"| {y} | {m.sum():,} | {np.median(spm[m]):.2f} | {np.median(r[m]):.2f} | "
        f"{kap((Sq>0).mean(axis=1), N):.4f} | {b['1-1']:+.4f} | {b['2-8']:+.4f} |")
OUT["years"] = yrow
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c120c_band_vs_spread_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c120c_band_vs_spread.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c120c_band_vs_spread_result.md")
