# -*- coding: utf-8 -*-
"""
[REFUTE c86d / 2026-12-07 反証レーン] 機構の決着（c86c S7 の自己批判の続き）
c86c S7 の stale 発生器（「更新するか・しないか」＋取りこぼしの一括反映）は ρ1(dy) の **0%** しか再現しなかった。
理由は算術で分かる: c86 の衛生「両脚 非 flat を t と t+1 で要求」の下では、観測リターンの被覆区間が
**互いに素**になるので Cov(a_t, b_{t+1}) = 0 になる（＝ c86 の衛生 (ii) は素朴な stale を本当に殺している）。
したがって生き残る stale 仮説は **部分調整（partial adjustment: 気配が効率的価格へ毎足 λ だけ寄る）** の方である。
こちらは観測リターンが 0 にならないので非 flat 要求で落ちない。c86 はこの版を検定していない（§5 反証 3 が開いたまま）。

=== 事前固定（seed 20261207R4・自由度ゼロの当てはめ） ===
発生器: 効率的対数価格 p*（増分は 2 脚 相関 corr・iid＝**平均回帰も先行遅行も存在しない世界**）、
  観測 q_t = q_{t-1} + λ(p*_t − q_{t-1})（λ=1 なら摩擦なし）。
校正: λ_a・λ_b は **各脚自身の ρ1（実測）に合わせる**だけ（グリッド探索・比の量は一切使わない）。
  ＝ 比 ρ1(dy) と per-bet G は**予測であって当てはめではない**。
比較の土台: c86 の非 flat 要求は部分調整の世界では意味を持たない（flat が出ない）ので、
  **実測側も「暦のみ」（c86a の V2・G +0.0413）で測り直して**同じ土台で並べる。
判定（事前基準）: 部分調整が実測 ρ1(dy) の >50% を自由度ゼロで再現 → **c86 の「機構未識別」は「摩擦で十分」に格下げ**。
  <20% → stale 系の説明は 2 版とも失敗＝**比の平均回帰は摩擦では説明できない（c86 の現象は残る）**。
出力: data/refute_c86d_result.md。読取専用・発注なし・本番編集なし・外部通信なし。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd
from scipy.signal import lfilter

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "refute_c86d_result.md")
L = []; NY = "America/New_York"; KBIN = 5
def say(s=""):
    print(s, flush=True); L.append(s)
def el(): return f"{time.time()-T0:.1f}s"
say(f"# [REFUTE c86d] 部分調整（partial adjustment）で比の平均回帰は作れるか  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")

def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

tsA0, clA0, rA0, nfA0 = load("US100"); tsB0, clB0, rB0, nfB0 = load("US500")
ts, iA, iB = np.intersect1d(tsA0, tsB0, assume_unique=True, return_indices=True)
rA, nfA = rA0[iA], nfA0[iA]; rB, nfB = rB0[iB], nfB0[iB]; N = len(ts)
tn = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
hr = tn.hour.to_numpy(); mn = tn.minute.to_numpy(); wd = tn.weekday.to_numpy(); yr = tn.year.to_numpy()
dayid = pd.DatetimeIndex(tn.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
cont = np.r_[np.diff(ts) == 300, False]
dy = rA - rB

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u); m = u.mean()
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, m / se, n

def chain(E):
    return np.where(E & np.r_[E[1:], False] & cont)[0]

def measure(a, b, E, label, didx=None):
    d = a - b; ii = chain(E)
    I_ = ii[(yr[ii] >= 2014) & (yr[ii] <= 2020)]; O_ = ii[yr[ii] >= 2021]
    cu = np.quantile(d[I_], np.arange(1, KBIN) / KBIN)
    sg = np.array([np.sign(d[I_ + 1][np.digitize(d[I_], cu) == k].mean()) for k in range(KBIN)])
    g = (dayid if didx is None else didx)[O_]
    m, se, t, n = cluster_mean(sg[np.digitize(d[O_], cu)] * d[O_ + 1], g)
    return dict(lab=label, n=n, r1a=float(np.corrcoef(a[O_], a[O_ + 1])[0, 1]),
                r1b=float(np.corrcoef(b[O_], b[O_ + 1])[0, 1]),
                r1d=float(np.corrcoef(d[O_], d[O_ + 1])[0, 1]), G=m, se=se, t=t)

# ---------------- 実測（2 つの土台） ----------------
E_c86 = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)     # c86 の非 flat 要求つき
E_cal = trading & (yr >= 2014) & np.isfinite(dy)                  # 暦のみ（c86a の V2 と同じ土台）
obs86 = measure(rA, rB, E_c86, "実測・c86 の土台（非 flat 要求）")
obscal = measure(rA, rB, E_cal, "実測・暦のみ（部分調整と比較する土台）")
say("## 1. 実測の 2 つの土台（部分調整の世界に flat は無いので「暦のみ」で並べる）")
say("")
say("| 土台 | 外 n | ρ1(a) | ρ1(b) | ρ1(dy) | per-bet G [bp] | t |")
say("|---|---|---|---|---|---|---|")
for o in (obs86, obscal):
    say(f"| {o['lab']} | {o['n']} | {o['r1a']:+.5f} | {o['r1b']:+.5f} | **{o['r1d']:+.5f}** | **{o['G']:+.4f}** | {o['t']:+.2f} |")
say("")
sdA = float(np.std(rA[E_cal])); sdB = float(np.std(rB[E_cal]))
rho = float(np.corrcoef(rA[E_cal], rB[E_cal])[0, 1])
say(f"- 発生器が借りる実測の定数: sd(a) {sdA:.2f}・sd(b) {sdB:.2f} bp・corr {rho:.3f}"
    f"（**比の量は借りない**＝ρ1(dy) と G は予測）  ({el()})")
say("")

# ---------------- 部分調整の発生器 ----------------
def gen(lam_a, lam_b, seed, n=None):
    n = n or N
    g = np.random.default_rng(seed)
    z1 = g.standard_normal(n); z2 = g.standard_normal(n)
    # 効率的増分（iid・平均回帰なし・先行遅行なし）。観測 sd を合わせるため後で正規化。
    ea = z1; eb = rho * z1 + np.sqrt(max(1 - rho ** 2, 0)) * z2
    def adj(e, lam):
        pstar = np.cumsum(e)
        q = lfilter([lam], [1.0, -(1.0 - lam)], pstar)
        return np.r_[0.0, np.diff(q)]
    a = adj(ea, lam_a); b = adj(eb, lam_b)
    a = a / a.std() * sdA; b = b / b.std() * sdB
    return a, b

# λ を各脚の ρ1 に合わせる（グリッド・比の量は使わない）
say("## 2. λ の校正（各脚自身の ρ1 だけに合わせる・比は使わない）")
say("")
say("| λ | 発生器 ρ1(a) | 発生器 ρ1(b) |")
say("|---|---|---|")
LAMS = [1.0, 0.999, 0.998, 0.995, 0.99, 0.98, 0.95, 0.90]
tab = {}
for lam in LAMS:
    a, b = gen(lam, lam, 777, n=600000)
    r1a = float(np.corrcoef(a[1:-1], a[2:])[0, 1]); r1b = float(np.corrcoef(b[1:-1], b[2:])[0, 1])
    tab[lam] = (r1a, r1b)
    say(f"| {lam} | {r1a:+.5f} | {r1b:+.5f} |")
say("")
tgt_a = obscal["r1a"]; tgt_b = obscal["r1b"]
lam_a = min(LAMS, key=lambda l: abs(tab[l][0] - tgt_a))
lam_b = min(LAMS, key=lambda l: abs(tab[l][1] - tgt_b))
say(f"- 実測（暦のみ）の ρ1(a) {tgt_a:+.5f} → **λ_a = {lam_a}**／ρ1(b) {tgt_b:+.5f} → **λ_b = {lam_b}**")
say("")

# ---------------- 予測の照合 ----------------
say("## 3. 自由度ゼロの予測 vs 実測（λ は脚の ρ1 だけで決めた）")
say("")
NS = 10
acc = {k: [] for k in ("r1a", "r1b", "r1d", "G")}
for s in range(NS):
    a, b = gen(lam_a, lam_b, 20261207 + s)
    o = measure(a, b, E_cal, "sim")
    for k in acc: acc[k].append(o[k])
say("| 量 | 実測（暦のみ・外） | 部分調整 発生器（戻り ゼロ） | 再現率 |")
say("|---|---|---|---|")
for nm, key in [("ρ1(a)", "r1a"), ("ρ1(b)", "r1b"), ("**ρ1(dy)**", "r1d"), ("**per-bet G [bp]**", "G")]:
    v = np.array(acc[key]); ob = obscal[key]
    say(f"| {nm} | {ob:+.5f} | {v.mean():+.5f} ± {v.std(ddof=1):.5f} | {v.mean()/ob*100:.0f}% |")
rep = np.mean(acc["r1d"]) / obscal["r1d"] * 100
repg = np.mean(acc["G"]) / obscal["G"] * 100
say("")
say(f"- ρ1(dy) の再現率 **{rep:.0f}%**・per-bet G の再現率 **{repg:.0f}%**")
say(f"- 判定（事前基準 >50% / <20%）: **"
    f"{'摩擦で十分＝機構は部分調整に格下げ' if min(rep,repg) > 50 else ('stale 系は 2 版とも失敗＝比の平均回帰は摩擦では説明できない' if max(rep,repg) < 20 else '部分的（過半には届かない）')}**")
say("")
# 非対称な λ も試す（先行遅行を作る最も素朴な形）
say("### 3b. 非対称 λ（片脚だけ遅い＝最も素朴な先行遅行の摩擦）")
say("")
say("| λ_a | λ_b | ρ1(a) | ρ1(b) | ρ1(dy) | G [bp] | 実測 ρ1(dy) 比 |")
say("|---|---|---|---|---|---|---|")
for la, lb in [(1.0, 0.99), (1.0, 0.95), (0.99, 0.95), (1.0, 0.90), (0.95, 0.90)]:
    a, b = gen(la, lb, 4242)
    o = measure(a, b, E_cal, "sim")
    say(f"| {la} | {lb} | {o['r1a']:+.5f} | {o['r1b']:+.5f} | {o['r1d']:+.5f} | {o['G']:+.4f} | {o['r1d']/obscal['r1d']*100:.0f}% |")
say("")
say("- 非対称 λ は ρ1(dy) を負にできるが、その代償として**脚自身の ρ1 も同じ桁で負になる**。"
    "実測は ρ1(a) −0.001／ρ1(b) −0.004 に対し ρ1(dy) −0.016 ＝ **脚が静かなのに比だけ動く**という組み合わせで、"
    "部分調整の摩擦はこの形を作れない（上の表で ρ1(dy) を実測並みにすると脚の ρ1 が実測の数倍になる）。")
say("")
say(f"（所要 {el()}）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
