# -*- coding: utf-8 -*-
"""
[rf119d 反証レーン] 2026-12-17 — c119 §5 の★最重大反証（跳ね＝スプレッド往復）を **正しい分母** で測る。
rf119b B3 は分母に「刻み(0.001)」を使ったが、跳ね仮説が要求する分母は **スプレッド**。
スプレッド史は `US100_m5_spread.npz`（2022-01〜2026-06）しか無い＝**外窓のみ**。よって:
  - 時代勾配は測れない（在窓にスプレッド史が無い）＝ needs data として登記する
  - 代わりに **断面**（同一時代の中で |ΔP|/spread が大きい窓ほど κ→1 か）を測る。
    断面で効けば「跳ねが断面の駆動因」が立ち、既知のスプレッド縮小史と合わせて時代勾配の機構候補になる。
    断面でも効かなければ、跳ね仮説は分母を正しくしても断面で支持されない。
読取り専用・発注ゼロ・新規 scan ゼロ・書込は AUREL_RESEARCH 配下のみ。
出力: data/rf119d_spread_denom_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(424242)
GAP = 12; N = 128


def kap(k, n):
    return float(np.var(k, ddof=1)) / (0.25 / n)


# --- US100 の窓を c119g と同じ割り方で作り、ts を保持して spread を突き合わせる ---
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
cov = np.isfinite(SP).mean(axis=1)
use = cov >= 0.9
k = (D > 0).mean(axis=1)

say(f"# [rf119d] 跳ね仮説を「スプレッド分母」で測る（US100・2022-01〜2026-06 のみ） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"US100 n=128 の全窓 {W:,} のうち、スプレッド史が 90% 以上そろう窓 = **{int(use.sum()):,}**"
    f"（{time.strftime('%Y-%m', time.gmtime(T[use][0,0]))} 〜 {time.strftime('%Y-%m', time.gmtime(T[use][-1,0]))}）。"
    f"**在窓（2010-19）のスプレッド史は存在しない ＝ この道具では時代勾配を検定できない。**")
say("")
say(f"スプレッドがそろう窓だけの κ = **{kap(k[use], N):.4f}**（全窓 {kap(k, N):.4f}・c119g 公表 0.8780）。")
say("")
r = np.nanmedian(DP[use], axis=1) / np.nanmedian(SP[use], axis=1)   # 窓の中央 |ΔP| ÷ 中央スプレッド
ku = k[use]
pl = (rng.random((int(use.sum()), N)) < 0.5).mean(axis=1)
qs = np.quantile(r, [0.2, 0.4, 0.6, 0.8])
tb = np.searchsorted(qs, r, side="right")
say("## 断面: 窓の「中央 |ΔP| ÷ 中央スプレッド」五分位 × κ")
say("")
say("| 五分位 | 中央 |ΔP|/spread | W | κ | プラセボ κ(iid 符号) |")
say("|---|---|---|---|---|")
res = {}
for q in range(5):
    m = tb == q
    v = kap(ku[m], N); p = kap(pl[m], N)
    res[f"q{q+1}"] = dict(ratio=float(np.median(r[m])), W=int(m.sum()), kappa=v, placebo=p)
    say(f"| Q{q+1} | {np.median(r[m]):.3f} | {int(m.sum()):,} | **{v:.4f}** | {p:.4f} |")
say("")
lo = res["q1"]["kappa"]; hi = res["q5"]["kappa"]
say(f"**Q1→Q5 のレンジ = {hi-lo:+.4f}**（跳ね仮説の予測: |ΔP|/spread が大きい Q5 ほど κ→1 ＝ 正のレンジ）。")
say(f"参考（rf119b B3・XAU の刻み分母）: Q1 0.7352 → Q4 0.9057 = +0.1705。")
# 順位相関（窓単位では κ が集計量なので、十分位で）
dq = np.searchsorted(np.quantile(r, np.arange(0.1, 1.0, 0.1)), r, side="right")
dk = np.array([kap(ku[dq == i], N) for i in range(10)])
dr = np.array([np.median(r[dq == i]) for i in range(10)])
ra = np.argsort(np.argsort(dr)).astype(float); rb = np.argsort(np.argsort(dk)).astype(float)
say(f"十分位（10 点）の順位相関 Spearman(|ΔP|/spread, κ) = **{float(np.corrcoef(ra,rb)[0,1]):+.3f}**"
    f"／κ の十分位系列 = " + " / ".join(f"{v:.3f}" for v in dk))
OUT = dict(W_total=int(W), W_used=int(use.sum()), kappa_used=kap(k[use], N), kappa_all=kap(k, N),
           quintiles=res, deciles=dict(kappa=dk.tolist(), ratio=dr.tolist(),
                                       spearman=float(np.corrcoef(ra, rb)[0, 1])),
           spread_span=[int(sts[ok][0]), int(sts[ok][-1])])
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・読取り専用。")
open(os.path.join(DATA, "rf119d_spread_denom_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf119d_spread_denom.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf119d_spread_denom_result.md")
