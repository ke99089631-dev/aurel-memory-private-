# -*- coding: utf-8 -*-
"""
[cycle86b 研究レーン / 2026-12-07]【c86 の機構と「精度 vs 平均」の分解・記述のみ】
c86 の主判定（外 G_pair +0.045 bp = 門の 2.7%・閉鎖）は済。本スクリプトは機構の帰属だけを詰める（新しい判定はしない）。
問い 1: 比の負の自己共分散を担う項は窓で安定か（C_aa/C_bb = 各脚自身の反転 vs C_ab/C_ba = 1 本の先行遅行）。
  → 日クラスタ se つきで 4 項を印字し、外を暦で 2 分割（2021-23 / 2024-26H1・候補 229 に従い「独立な再現」とは呼ばない）。
問い 2: ペアは平均を増やすのか分散を減らすのか（共通因子の相殺）。→ sd と se の比を印字。
出力 data/c86b_mechanism_result.md。読取専用。
"""
import os, time, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MAC = os.path.join(ROOT, "data", "macro"); OUT = os.path.join(ROOT, "data", "c86b_mechanism_result.md"); L = []
NY = "America/New_York"
def say(s=""):
    print(s, flush=True); L.append(s)

def load(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    r = np.r_[np.nan, np.diff(np.log(cl))] * 1e4
    return ts, cl, r, np.isfinite(r) & (r != 0)

tsA, clA, rA, nfA = load("US100"); tsB, clB, rB, nfB = load("US500")
ts, iA, iB = np.intersect1d(tsA, tsB, assume_unique=True, return_indices=True)
rA, nfA = rA[iA], nfA[iA]; rB, nfB = rB[iB], nfB[iB]; N = len(ts)
tny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
hr = tny.hour.to_numpy(); mn = tny.minute.to_numpy(); wd = tny.weekday.to_numpy(); yr = tny.year.to_numpy()
dayid = pd.DatetimeIndex(tny.tz_localize(None).normalize()).to_numpy().astype("datetime64[D]").astype(np.int64)
trading = (wd <= 4) & ~(hr == 17) & ~((hr == 18) & (mn < 10))
dy = rA - rB
Eok = nfA & nfB & trading & (yr >= 2014) & np.isfinite(dy)
ok = Eok & np.r_[Eok[1:], False] & np.r_[np.diff(ts) == 300, False]
I = np.where(ok)[0]

def cluster_mean(u, g):
    u = np.asarray(u, float); n = len(u); m = u.mean()
    _, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=u - m); se = np.sqrt((S ** 2).sum()) / n
    return m, se, m / se

say(f"# AUREL [cycle86b] 機構の帰属と「精度 vs 平均」  {dt.datetime.now():%Y-%m-%d %H:%M}")
say("")
say("## 1. lag-1 共分散の 4 項（日クラスタ se つき・単位 bp²・符号は Cov そのもの）")
say("")
say("| 窓 | n | Cov(dy) [t] | C_aa 自脚US100 [t] | C_bb 自脚US500 [t] | C_ab US100→US500 [t] | C_ba US500→US100 [t] |")
say("|---|---|---|---|---|---|---|")
WINS = [("在 2014-20", 2014, 2020), ("外 2021-26H1", 2021, 2026), ("外前半 2021-23", 2021, 2023), ("外後半 2024-26H1", 2024, 2026)]
for lab, y0, y1 in WINS:
    s = I[(yr[I] >= y0) & (yr[I] <= y1)]
    g = dayid[s]
    def term(u, v):
        m, se, t = cluster_mean((u - u.mean()) * (v - v.mean()), g); return f"{m:+.3f} [{t:+.1f}]"
    say(f"| {lab} | {len(s)} | {term(dy[s], dy[s+1])} | {term(rA[s], rA[s+1])} | {term(rB[s], rB[s+1])} "
        f"| {term(rA[s], rB[s+1])} | {term(rB[s], rA[s+1])} |")
say("")
say("## 2. 同じ 4 項を相関で（c20 の |ρ|≤0.3% / MDE 0.46% と比較できる単位）")
say("")
say("| 窓 | ρ1(dy) | ρ1(a) | ρ1(b) | ρ(a_t,b_{t+1}) | ρ(b_t,a_{t+1}) |")
say("|---|---|---|---|---|---|")
for lab, y0, y1 in WINS:
    s = I[(yr[I] >= y0) & (yr[I] <= y1)]
    def rho(u, v): return np.corrcoef(u, v)[0, 1] * 100
    say(f"| {lab} | {rho(dy[s],dy[s+1]):+.2f}% | {rho(rA[s],rA[s+1]):+.2f}% | {rho(rB[s],rB[s+1]):+.2f}% "
        f"| {rho(rA[s],rB[s+1]):+.2f}% | {rho(rB[s],rA[s+1]):+.2f}% |")
say("")
say("## 3. 精度 vs 平均（共通因子の相殺はどちらを買うのか）")
say("")
say("| 窓 | sd(a) | sd(b) | sd(dy) | corr(a,b) | sd(dy)/sd(b) | 分散削減 |")
say("|---|---|---|---|---|---|---|")
for lab, y0, y1 in WINS:
    s = I[(yr[I] >= y0) & (yr[I] <= y1)]
    sa, sb, sd_ = np.std(rA[s]), np.std(rB[s]), np.std(dy[s]); c = np.corrcoef(rA[s], rB[s])[0, 1]
    say(f"| {lab} | {sa:.2f} | {sb:.2f} | {sd_:.2f} | {c:.3f} | {sd_/sb:.3f} | {1-(sd_/sb)**2:+.1%} |")
say("")
say(f"（所要 {time.time()-T0:.1f}s）")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
print("WROTE", OUT)
