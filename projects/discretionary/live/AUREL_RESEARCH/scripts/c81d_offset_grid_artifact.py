# -*- coding: utf-8 -*-
"""
c81d — 25 倍の過分散は「オフセットの等間隔格子」の人工物か（ブルートフォースで決着）
AUREL 研究レーン cycle81 第4波 / 2026-12-03

c81c は 全シフト FFT sd = 0.0120（解析 se の 1.12 倍）・200 本 等間隔オフセット sd = 0.2742
（25.6 倍）と出し、しかも **FFT の検算が失敗**（|FFT − 直接| 最大 3.9）。
よって「どちらが正しいか」は未決着。本波は FFT を使わず**全部ブルートフォース**で決める。

事前固定（S1..S5）:
 S1: np.roll の向きの対応を確定する（roll(a,o)[j] = a[j−o] なので T_roll(o) = C[(n−o) mod n]）。
     正しい対応で |FFT − 直接| が 1e−9 以下になるか。
 S2: **無作為オフセット 2000 本**の sd。これが 0.010〜0.015 なら過分散は格子の人工物。
 S3: **等間隔オフセット（linspace 200）**の sd をブルートフォースで再現（0.274 が出るか）。
 S4: 等間隔の間隔 Δ を変えた族（Δ = n/50, n/100, n/200, n/500, n/1000, 288, 287, 1000）の sd。
     人工物なら Δ に強く依存し、無作為は依存しない。
 S5: 原因の同定 — 等間隔格子の o は 1 本の**巨大な |b| の外れ値**を同じ a に当て続けるのか、
     それとも別の機構か。|b| 上位 10 本を除いた版で両方を再計算する。
"""
import numpy as np, os, time
np.random.seed(814)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c81d_offset_grid_artifact.md")
lines = []
def P(s=""):
    print(s); lines.append(str(s))

P("# c81d — 過分散は「等間隔オフセット格子」の人工物か（ブルートフォース決着）")
P(); P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S")); P()
P("## 0. 事前固定（S1..S5）"); P()
P("- **S1**: roll の向きを合わせれば |FFT − 直接| ≤ 1e−9")
P("- **S2**: 無作為オフセット 2000 本の sd が 0.010〜0.015 → 過分散は格子の人工物")
P("- **S3**: 等間隔 linspace 200 本で 0.274 を再現")
P("- **S4**: sd は間隔 Δ に強く依存（人工物の署名）・無作為は依存しない")
P("- **S5**: 原因を同定（外れ値 or 位相）")
P()

d = np.load(NPZ)
ts = d["ts"].astype(np.int64); close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close)); dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]; tsv = ts[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
R = rv * 1e4
prev = np.full(R.size, np.nan); prev[1:] = R[:-1]
ok = ~np.isnan(prev)
im = ok & (yr <= 2020); om = ok & (yr >= 2021)
q = np.quantile(prev[im], [1/3., 2/3.])
x = np.full(R.size, -1, np.int64); x[ok] = np.searchsorted(q, prev[ok], side="right")
sgn = np.array([np.sign(R[im & (x == s)].mean()) for s in range(3)])
a = sgn[x[om]].astype(np.float64); b = R[om].astype(np.float64); n = a.size
se_an = float((a * b).std(ddof=1) / np.sqrt(n))
P("- 外 n = %d・解析 se = **%.5f bp**・T_obs = %+.4f bp" % (n, se_an, (a * b).mean()))
P()

def T_roll(o):
    return float((np.roll(a, o) * b).mean())

# ---- S1: FFT の向きの検算
A = np.fft.rfft(a); B = np.fft.rfft(b)
C = np.fft.irfft(A * np.conj(B), n=n) / n
errs_fwd, errs_rev = [], []
for o in (1, 12345, n - 7, 777):
    t = T_roll(o)
    errs_fwd.append(abs(t - C[o % n]))
    errs_rev.append(abs(t - C[(n - o) % n]))
P("## 1. S1 — FFT の向き")
P()
P("| 対応 | \\|FFT − 直接\\| 最大 |")
P("|---|---|")
P("| C[o]（c81c が使った） | %.3e |" % max(errs_fwd))
P("| **C[(n−o) mod n]（正しい向き）** | **%.3e** |" % max(errs_rev))
P()
s1ok = max(errs_rev) <= 1e-9
P("- **S1**: %s（c81c の検算失敗は向きの取り違えで、C の値そのものは正しい）"
  % ("**的中**" if s1ok else "**外れ**: %.3e" % max(errs_rev)))
P("- 参考: 全 n シフト（FFT）の sd = **%.5f bp** = 解析 se の %.2f 倍" % (C.std(ddof=1), C.std(ddof=1) / se_an))
P()

# ---- S2 / S3: ブルートフォース
rand_offs = np.random.randint(1, n, size=2000)
t_rand = np.array([T_roll(int(o)) for o in rand_offs])
lin_offs = np.unique(np.linspace(1, n - 1, 200).astype(int))
t_lin = np.array([T_roll(int(o)) for o in lin_offs])
P("## 2. S2 / S3 — 無作為 vs 等間隔（どちらもブルートフォース）")
P()
P("| オフセットの取り方 | 本数 | sd(T) [bp] | sd / 解析 se | 平均 |")
P("|---|---|---|---|---|")
P("| **無作為 randint(1,n)** | %d | **%.5f** | **%.2f** | %+.5f |"
  % (t_rand.size, t_rand.std(ddof=1), t_rand.std(ddof=1) / se_an, t_rand.mean()))
P("| **等間隔 linspace(1,n−1,200)** | %d | **%.5f** | **%.2f** | %+.5f |"
  % (t_lin.size, t_lin.std(ddof=1), t_lin.std(ddof=1) / se_an, t_lin.mean()))
P("| 全 n シフト（FFT・S1 で検算済） | %d | %.5f | %.2f | %+.5f |"
  % (n, C.std(ddof=1), C.std(ddof=1) / se_an, C.mean()))
P()
s2ok = 0.010 <= t_rand.std(ddof=1) <= 0.015
s3ok = abs(t_lin.std(ddof=1) - 0.2742) < 0.02
P("- **S2**: 無作為 sd = %.5f → %s" % (t_rand.std(ddof=1), "**的中**" if s2ok else "**外れ**"))
P("- **S3**: 等間隔 sd = %.5f（c81b/c81c の 0.2742 を再現か） → %s"
  % (t_lin.std(ddof=1), "**的中**" if s3ok else "**外れ**"))
P()

# ---- S4: 間隔依存
P("## 3. S4 — 間隔 Δ への依存（人工物の署名）")
P()
P("| オフセット族 | 本数 | sd(T) [bp] | sd / 解析 se |")
P("|---|---|---|---|")
for lab, offs in [
    ("linspace 50", np.unique(np.linspace(1, n - 1, 50).astype(int))),
    ("linspace 100", np.unique(np.linspace(1, n - 1, 100).astype(int))),
    ("linspace 200", lin_offs),
    ("linspace 500", np.unique(np.linspace(1, n - 1, 500).astype(int))),
    ("linspace 1000", np.unique(np.linspace(1, n - 1, 1000).astype(int))),
    ("等差 Δ=288 (×200)", (1 + 288 * np.arange(200)) % n),
    ("等差 Δ=287 (×200)", (1 + 287 * np.arange(200)) % n),
    ("等差 Δ=1000 (×200)", (1 + 1000 * np.arange(200)) % n),
    ("無作為 200", np.random.randint(1, n, size=200)),
]:
    tt = np.array([T_roll(int(o)) for o in offs])
    P("| %s | %d | %.5f | **%.2f** |" % (lab, offs.size, tt.std(ddof=1), tt.std(ddof=1) / se_an))
P()

# ---- S5: 原因の同定
P("## 4. S5 — 原因の同定")
P()
P("linspace の端 o≈1 と o≈n−1 は **ほぼ無シフト**（元の対応をほぼ保つ）。")
P("等間隔格子の T(o) を o の順に並べて端と中央を比べる:")
P()
P("| 位置 | o | T(o) [bp] |")
P("|---|---|---|")
order = np.argsort(np.abs(t_lin))[::-1][:5]
for i in order:
    P("| \\|T\\| 上位 | %d | %+.5f |" % (lin_offs[i], t_lin[i]))
for i in (0, 1, len(lin_offs) // 2, len(lin_offs) - 2, len(lin_offs) - 1):
    P("| 位置 %d | %d | %+.5f |" % (i, lin_offs[i], t_lin[i]))
P()
# 等間隔格子が小さい o を含むか
P("- linspace 200 の最小オフセット = **%d**・最大 = %d（n−最大 = %d）"
  % (lin_offs.min(), lin_offs.max(), n - lin_offs.max()))
P("- |T| が最大の o = **%d**（T = %+.5f）" % (lin_offs[np.argmax(np.abs(t_lin))], t_lin[np.argmax(np.abs(t_lin))]))
# 無作為でも小さい o なら大きいか
small = np.array([T_roll(o) for o in (1, 2, 3, 5, 10, 50, 288, 1000, 10000)])
P()
P("| 小さい o | 1 | 2 | 3 | 5 | 10 | 50 | 288 | 1000 | 10000 |")
P("|---|---|---|---|---|---|---|---|---|---|")
P("| T(o) [bp] | " + " | ".join("%+.4f" % v for v in small) + " |")
P()
# 外れ値除去版
cut = np.quantile(np.abs(b), 1 - 10.0 / n)
keep = np.abs(b) <= cut
a2, b2 = a[keep], b[keep]
def T_roll2(o):
    return float((np.roll(a2, o) * b2).mean())
t_lin2 = np.array([T_roll2(int(o % a2.size)) for o in lin_offs])
t_rand2 = np.array([T_roll2(int(o % a2.size)) for o in rand_offs[:500]])
P("- |b| 上位 10 本を除いた版: 等間隔 sd = **%.5f**／無作為 sd = **%.5f**（除去前 %.5f／%.5f）"
  % (t_lin2.std(ddof=1), t_rand2.std(ddof=1), t_lin.std(ddof=1), t_rand.std(ddof=1)))
P()
P("## 5. 判定")
P()
if s2ok and t_lin.std(ddof=1) / t_rand.std(ddof=1) > 3:
    P("**巡回シフト帰無の 25 倍 過分散は、オフセットを `np.linspace` の等間隔格子で取ったことによる人工物。**")
    P("無作為オフセットでは sd = %.5f = 解析 se の %.2f 倍で**正しく較正される**。"
      % (t_rand.std(ddof=1), t_rand.std(ddof=1) / se_an))
    P("→ c81 の解析 se に基づくフロンティア（h_max = 24 本）は有効。")
    P("→ **c78/c79 の閉鎖は無傷**（誤差棒の訂正は不要）。")
    P("→ c81b の Q1/Q2 の『外れ』は私の帰無の実装バグが原因であり、状態の持続のせいではない。")
else:
    P("**人工物とは言えない。** 過分散は実在する構造として扱う必要がある。")
P()
P("- 経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
