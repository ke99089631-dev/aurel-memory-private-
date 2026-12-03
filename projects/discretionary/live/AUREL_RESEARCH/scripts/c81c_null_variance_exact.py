# -*- coding: utf-8 -*-
"""
c81c — 巡回シフト帰無の分散を**全シフトで厳密に**出し、25 倍の過分散の正体を決める
AUREL 研究レーン cycle81 第3波 / 2026-12-03

===============================================================================
事前固定（走る前）
===============================================================================
c81/c81b は 巡回シフト帰無の sd が 解析 se の 25 倍と出た（h=1・生/正規化どちらでも）。
これは二択で、どちらでも本レーンに大きな帰結がある:
  (α) 本物の長距離構造 → **c78/c79 の閉鎖の誤差棒が 25 倍過小**（旗艦成果の訂正）
  (β) 私の帰無（200 本の離散オフセット）の人工物 → c81 のフロンティアは解析 se で正しい

決着の道具: T(o) = (1/n)Σ_j a_{j+o}·b_j（a = 符号表 f(x)、b = R）は**巡回相互相関**なので、
FFT で**全 n 個のシフト**を厳密に計算できる（n=386477 で一瞬）。
さらに分解の恒等式 Var_o[T] = (1/n²)Σ_{lag} ĉ_a(lag)·ĉ_b(lag)·n ... は使わず、
全シフトの実測 sd を正本にし、以下の 4 つの帰無と比べて原因を特定する。

■ 腕（事前固定）
 A0: 実データ（a = f(x), b = R）・**全 n シフト**の sd  ← 正本
 A1: 200 本の離散オフセットだけの sd（c81b の再現）
 A2: a を無作為置換（a の自己相関を破壊・周辺分布は保存）→ 全シフト sd
 A3: b を無作為置換（R の構造を破壊）→ 全シフト sd
 A4: a を iid ±1（占有率は f と同じ）→ 全シフト sd
 A5: 解析 se = std(a·b)/√n
 A6: b の低周波成分を除いた版（b から 日次=288 本 移動平均を引く）→ 全シフト sd

■ 予測（Q と同じ形式・実測前に印字）
 R1: A0 ≈ A1（200 本の離散化は人工物ではない）。|A0/A1 − 1| ≤ 0.30
 R2: 過分散が**b（R）側の低周波**由来なら A3（b 置換）で消える → A3/A5 ≤ 1.5
 R3: 過分散が**a（状態）側**由来なら A2 で消える
 R4: A6（b の日次移動平均を除去）で過分散が 半分以下になる
 R5: 原因が特定できたら、c78 の閉鎖に効くかを 1 行で判定する

■ 安全: 読取りと分析のみ・既存 npz のみ・M5 scan なし。
"""
import numpy as np
import os
import time

np.random.seed(813)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c81c_null_variance_exact.md")

SPREAD_USD, IS_END, OOS_START, Z196 = 0.16, 2020, 2021, 1.959964
lines = []
def P(s=""):
    print(s); lines.append(str(s))

P("# c81c — 巡回シフト帰無の分散を全シフトで厳密に（25 倍 過分散の正体）")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（R1..R5）")
P()
P("- **R1**: 全 n シフト sd ≈ 200 本離散 sd（|比−1| ≤ 0.30）＝離散化は人工物でない")
P("- **R2**: b(R) 側 低周波が原因なら A3（b 置換）で過分散が消える（A3/A5 ≤ 1.5）")
P("- **R3**: a(状態) 側が原因なら A2（a 置換）で消える")
P("- **R4**: A6（b から 288 本 移動平均を除去）で過分散が半分以下")
P("- **R5**: 原因を特定し、c78 の閉鎖への影響を判定する")
P()

d = np.load(NPZ)
ts = d["ts"].astype(np.int64); close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close)); dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]; tsv = ts[1:][valid]; pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4

R = rv * 1e4
prev = np.full(R.size, np.nan); prev[1:] = R[:-1]
ok = ~np.isnan(prev)
im = ok & (yr <= IS_END); om = ok & (yr >= OOS_START)
q = np.quantile(prev[im], [1/3., 2/3.])
x = np.full(R.size, -1, np.int64); x[ok] = np.searchsorted(q, prev[ok], side="right")
sgn = np.zeros(3)
for s in range(3):
    sel = im & (x == s)
    sgn[s] = np.sign(R[sel].mean())
a = sgn[x[om]].astype(np.float64)
b = R[om].astype(np.float64)
n = a.size
P("- 外 n = **%d**・門 c = %.3f bp・符号表 %s" % (n, c_oos, sgn.tolist()))
P("- a（f(x)）の占有: %s / 平均 %+.4f ・ b（R）平均 %+.5f bp・sd %.4f bp"
  % ([int((a == v).sum()) for v in (-1.0, 1.0)], a.mean(), b.mean(), b.std(ddof=1)))
P()


def all_shift_sd(aa, bb):
    """T(o) = (1/n) Σ_j aa[(j+o) mod n] * bb[j] を全 o で FFT 計算し sd を返す。"""
    m = aa.size
    A = np.fft.rfft(aa)
    B = np.fft.rfft(bb)
    # 巡回相互相関: C[o] = Σ_j aa[j+o] bb[j] = irfft(A * conj(B))
    C = np.fft.irfft(A * np.conj(B), n=m) / m
    return C, float(C.std(ddof=1)), float(C.mean())


# 検算: FFT の定義が正しいか（3 個のオフセットでブルートフォースと比較）
C, sd_all, mean_all = all_shift_sd(a, b)
chk = []
for o in (1, 12345, n - 7):
    bf = float((np.roll(a, o) * b).mean())
    chk.append(abs(bf - C[o]))
P("## 1. FFT の検算（ブルートフォースとの差）")
P()
P("- 3 オフセットでの |FFT − 直接計算| の最大 = **%.3e**（0 なら定義一致）" % max(chk))
P()

T_obs = float((a * b).mean())
se_an = float((a * b).std(ddof=1) / np.sqrt(n))

# A1: 200 本離散
offs = np.unique(np.linspace(1, n - 1, 200).astype(int))
sd_200 = float(C[offs].std(ddof=1))

# A2: a 置換
a_p = np.random.permutation(a)
_, sd_aperm, _ = all_shift_sd(a_p, b)
# A3: b 置換
b_p = np.random.permutation(b)
_, sd_bperm, _ = all_shift_sd(a, b_p)
# A4: a を iid ±1（占有一致）
p_pos = (a > 0).mean()
a_iid = np.where(np.random.rand(n) < p_pos, 1.0, -1.0)
_, sd_aiid, _ = all_shift_sd(a_iid, b)
# A6: b から 288 本 中心移動平均を除去
k = 288
ker = np.ones(k) / k
b_lf = np.convolve(b, ker, mode="same")
b_hf = b - b_lf
_, sd_bhf, _ = all_shift_sd(a, b_hf)

P("## 2. 腕の比較（全シフト厳密 sd）")
P()
P("| 腕 | 内容 | sd(T) [bp] | sd / 解析 se |")
P("|---|---|---|---|")
P("| A5 | 解析 se = std(a·b)/√n | %.5f | 1.00 |" % se_an)
P("| **A0** | **実データ・全 %d シフト** | **%.5f** | **%.2f** |" % (n, sd_all, sd_all / se_an))
P("| A1 | 実データ・200 本 離散オフセット | %.5f | %.2f |" % (sd_200, sd_200 / se_an))
P("| A2 | a を無作為置換 | %.5f | %.2f |" % (sd_aperm, sd_aperm / se_an))
P("| A3 | b を無作為置換 | %.5f | %.2f |" % (sd_bperm, sd_bperm / se_an))
P("| A4 | a を iid ±1（占有一致） | %.5f | %.2f |" % (sd_aiid, sd_aiid / se_an))
P("| A6 | b から 288 本 移動平均を除去 | %.5f | %.2f |" % (sd_bhf, sd_bhf / se_an))
P()
P("- 実測統計量 T_obs = **%+.4f bp**・全シフト帰無の平均 = %+.5f" % (T_obs, mean_all))
P()
P("- **R1**: A0/A1 = %.3f → %s" % (sd_all / sd_200,
    "**的中**（離散化は人工物でない）" if abs(sd_all / sd_200 - 1) <= 0.30 else "**外れ**"))
P("- **R2**(b 側): A3/A5 = %.2f → %s" % (sd_bperm / se_an,
    "**的中**（b の構造が原因）" if sd_bperm / se_an <= 1.5 else "**外れ**"))
P("- **R3**(a 側): A2/A5 = %.2f → %s" % (sd_aperm / se_an,
    "a 側が原因" if sd_aperm / se_an <= 1.5 else "**a 側ではない**"))
P("- **R4**: A6/A0 = %.3f → %s" % (sd_bhf / sd_all,
    "**的中**（低周波が半分以上）" if sd_bhf / sd_all <= 0.5 else "**外れ**"))
P()

# ---- 低周波の正体: b の累積（価格経路）とスペクトル
P("## 3. 低周波の正体（b の自己共分散の和 = 長期分散）")
P()
# 長期分散比: Var(Σ_{i<L} b) / (L·Var(b)) を L で
for L in (12, 288, 1440, 5760):
    m2 = (n // L) * L
    agg = b[:m2].reshape(-1, L).sum(axis=1)
    vr = agg.var(ddof=1) / (L * b.var(ddof=1))
    P("- L = %5d 本: VR = Var(Σb)/(L·Var b) = **%.3f**" % (L, vr))
P()
# a の低周波
a_lf = np.convolve(a, ker, mode="same")
P("- a の 288 本 移動平均の sd = **%.5f**（a 自体の sd %.4f）→ a にも低周波成分がある"
  % (a_lf.std(ddof=1), a.std(ddof=1)))
P("- b の 288 本 移動平均の sd = **%.5f** bp（b 自体の sd %.4f bp）"
  % (b_lf.std(ddof=1), b.std(ddof=1)))
P("- 低周波どうしの積の寄与: (1/n)Σ a_lf·b_lf の全シフト sd を直接測る:")
_, sd_lflf, _ = all_shift_sd(a_lf, b_lf)
P("  **%.5f bp** = A0 の %.1f%%" % (sd_lflf, 100.0 * sd_lflf / sd_all))
P()

# ---- 決定的な検定: 「過分散は T_obs の誤差棒か？」
P("## 4. 決定: 過分散は統計量の誤差棒か（ブロック bootstrap との比較）")
P()
P("巡回シフト帰無の sd は「X–Y 対応を壊したときの T の散らばり」。")
P("統計量 T_obs の**標本誤差**は別途ブロック bootstrap で測る（a·b の系列を日ブロックで再標本）。")
pay = a * b
# 日ブロック（288 本相当）bootstrap
tod = tsv[om] // 86400
days, inv = np.unique(tod, return_inverse=True)
nd = days.size
sums = np.bincount(inv, weights=pay, minlength=nd)
cnts = np.bincount(inv, minlength=nd)
B = 2000
idx = np.random.randint(0, nd, size=(B, nd))
bs = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
sd_boot = float(bs.std(ddof=1))
P("- 日クラスタ数 = %d・日ブロック bootstrap（%d 回）の sd = **%.5f bp**（解析 se %.5f の %.2f 倍）"
  % (nd, B, sd_boot, se_an, sd_boot / se_an))
P("- 全シフト帰無 sd = %.5f（解析 se の %.2f 倍）" % (sd_all, sd_all / se_an))
P()
if sd_boot / se_an <= 1.5 and sd_all / se_an > 3:
    P("→ **標本誤差（bootstrap）は解析 se と一致し、巡回シフト帰無の sd だけが大きい。**")
    P("   つまり 25 倍は T_obs の誤差棒ではなく、**巡回シフト帰無そのものの分散**である。")
    P("   この帰無は『a と b の低周波が偶然そろうか』を測っており、**平均 0 の検定には過大**。")
    verdict = "beta"
else:
    P("→ **bootstrap でも過分散**＝本物の長距離構造。c78/c79 の誤差棒の訂正が必要。")
    verdict = "alpha"
P()
P("## 5. c78／c79 への帰結（R5）")
P()
up_boot = T_obs + Z196 * sd_boot
up_shift = T_obs + Z196 * sd_all
P("| 誤差棒 | 上限 [bp] | 門比 | 判定 |")
P("|---|---|---|---|")
P("| 解析 se（c78 が使った） | %+.4f | %.3f× | CLOSED |" % (T_obs + Z196 * se_an, (T_obs + Z196 * se_an) / c_oos))
P("| 日ブロック bootstrap | %+.4f | %.3f× | %s |"
  % (up_boot, up_boot / c_oos, "CLOSED" if up_boot <= c_oos else "UNDECIDED"))
P("| 巡回シフト帰無 sd | %+.4f | %.3f× | %s |"
  % (up_shift, up_shift / c_oos, "CLOSED" if up_shift <= c_oos else "UNDECIDED"))
P()
if verdict == "beta":
    P("**結論: c78/c79 の閉鎖は無傷**（標本誤差で測った上限は門の %.1f%%）。"
      % (100.0 * up_boot / c_oos))
    P("一方 **巡回シフト サロゲート（候補 178）を『誤差棒』として使うのは誤り**で、")
    P("使えるのは「平均 0 からのずれの検定」だけ。これが本サイクルの方法論の収穫。")
else:
    P("**結論: 訂正が必要。**")
P()
P("## 6. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし・seed 813" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
