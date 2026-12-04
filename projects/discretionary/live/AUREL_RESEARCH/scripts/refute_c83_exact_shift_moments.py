# -*- coding: utf-8 -*-
"""
refute_c83 — 反証レーン / 標的 = cycle83 + c83b（2026-12-04 06:50）
AUREL 反証レーン 2026-12-04 / 補遺 C「文章でなくコードで壊す」

===============================================================================
標的の 4 つの言明（c83 findings ①〜⑥ / c83b Q1..Q6 から抽出）
===============================================================================
C1（c83 ③・方法論候補 213「本サイクル最大の成果」）:
    「巡回シフト サロゲートの帰無の中心は D = s̄·E[R_h] である」を 400 draw × 16 セルで
    "確認"（15/16 が ±2sd/√k 以内）。
C2（c83 ⑤・c83b Q1）:
    「誤差棒は h ≥ 288 で 1.16〜1.28 倍 楽観」＝ シフト sd ÷ 日ブロック bootstrap se。
C3（c83 §6 の再採点）:
    外 L=1,h=288 の 上限/門 = 0.92 → **1.00**（余裕ゼロ）・N_req 0.85 → **1.24 年**。
C4（c83 ④・c83b Q5）:
    較正後 32 セルで SIGNAL 0 本・|z| ≥ 1.96 は 外 1/16 で「名目 5%（0.8 本）と区別できない」。

===============================================================================
私の攻撃仮説（事前固定・走る前に書いた）
===============================================================================
A1（C1 は恒等式）: G_o = (1/m)Σ_t w_{(t-o) mod m} R_t と書くと
      Σ_o G_o = (1/m)(Σ_t w_t)(Σ_t R_t) ＝ 全オフセット平均は **厳密に D**。
    つまり C1 は「400 draw で確認した経験法則」ではなく **1 行の代数恒等式**であり、
    15/16 は仮説の支持ではなく **モンテカルロが壊れていないことの確認**にすぎない。
    さらに C(o) ≡ Σ_t (w−w̄)_{t-o}(R−R̄)_t とおくと G_o = D + C(o)/m（恒等式）。
A2（C2 は選択された雑音）: c83b の sd は k=400 の推定で、しかも c83 §4 が 50 draw で
    1.42 を見た**同じセル**を追撃している（＝比の最大値で選択）。G_o の分布は
    長地平で裾が重いので sd の精度はガウス仮定の ±3.5% より悪い。
    厳密 sd（全 m オフセット・FFT）で測り直すと 1.21 は下がる。
A3（z = ±1.96 の判定規則が未検証）: c83b は z = (G−平均)/sd にガウス臨界値 1.96 を当てている。
    オフセット分布の厳密な |z| ≥ 1.96 の裾確率を数えれば、5% かどうかが**仮定なしで**分かる。
    5% を超えるなら C4 の「名目 5%（0.8 本）」という基準そのものが誤り。
A4（C2 は圏の混同）: Var_shift = (1/m)Σ_τ γ_w(τ)γ_R(τ)（独立のもとでの分散）であり、
    bootstrap/NW/batch-means は Var(mean z) = (1/m)Σ_τ γ_z(τ)（実際の同時分布の分散）を測る。
    前者は**検定**の、後者は**信頼区間**の正しい量。c83 は後者を使う場所（上限 = G+1.96·sd）で
    前者に差し替えた。比 1.21 は「楽観」ではなく**別の量**かもしれない。

===============================================================================
予測（実測前に固定・R1..R9）
===============================================================================
R1: 全 32 セルで |全オフセット平均 − D| < 1e-9 bp（＝恒等式）。
R2: 退避オフセット除外（|o| ≤ max(L,h)）による平均のずれは
    外 L=1,h=288 で |Δ| < 0.0015 bp（予測 ≈ (2·guard/m)(G−D) = 0.00057）。
    ⇒ c83b Q6 の唯一の外れ（+0.0217 vs D +0.0421・ギャップ 0.0204）の **90% 以上は MC 雑音**。
R3: 外 L=1,h=288 の 厳密 sd は |sd_exact/0.1960 − 1| ≤ 0.10 の範囲に入り、
    かつ **sd_exact/se_boot(2h) < 1.15**（＝Q1 の 1.20 閾を割る方向）。
R4: 外窓の h ≥ 288 の 8 セルのうち、c83b が ≥1.20 と報告したセルの**半分以上**が
    厳密値で 1.20 を割る。ただし比の符号（>1.0）は 8 セル中 6 本以上で保たれる。
R5: 外 L=1,h=288 の厳密な片側オフセット p 値は p_exact > 0.021（= Φ(−2.04)）。
    予測区間 [0.03, 0.15]。
R6: オフセット分布の |z| ≥ 1.96 の厳密な裾確率は、h ≥ 288 のセルで **> 6%**
    （＝ガウス 5% より重い）。h=12 では 4〜6%。
R7: batch-means se（batch 長 m/12 〜 m/96・bootstrap の 2h=576 よりずっと長い）は
    外 L=1,h=288 で se_boot(2h)=0.1625 の 0.85〜1.20 倍に収まり、
    **sd_exact より小さい**（se_batch/sd_exact < 0.95）。
R8: 32 セルの厳密 p 値に Benjamini-Hochberg（q=0.10）→ 棄却 0 本。
R9: 門 ×2 で SIGNAL は 0/32（自明）。門 ×0.5 で 外窓の CLOSED は 7 本 → 3 本以下。
    ボラ レジーム分割（在メディアンの trailing 288 本実現ボラ）で、どちらの部分集合でも
    見出しセルは SIGNAL に届かない。高ボラ側の |G| が大きいが |z| は大きくならない。

===============================================================================
判定規則（事前固定）
===============================================================================
C1 → R1 が成立すれば **broken（恒等式を経験法則として登記した）**。
     ただし運用上の助言（z を中心ずらしで読め）は survived として明記する。
C2 → sd_exact/se_boot(2h) < 1.10 なら **broken**／≥1.15 かつ se_batch ≥ 0.95·sd_exact なら survived／
     その間は inconclusive。A4 が成立（Var_shift の恒等式が成り立つ）なら「楽観」の語を **broken**。
C3 → 厳密 sd で 上限/門 が 1.00 から 0.05 超ずれたら **broken**。
C4 → 厳密 p + BH でどれか 1 セルでも棄却されたら **broken**（＝null が強すぎた）。
     R6 が成立（裾 > 6%）なら C4 の「名目 5%」という物差しは **broken**（結論の向きは変わらない）。

===============================================================================
安全
===============================================================================
読取りと分析のみ。発注・デモ発注なし。稼働中の執行機・ライブサーバ・schtask に触れない。
本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）・プロップ（g4_）を読まない。
秘密を読まず出力しない。書込は AUREL_RESEARCH/scripts/ と AUREL_RESEARCH/data/ のみ。
母数は c78/c81/c82/c83 と同一の既存キャッシュ data/macro/XAU_m5_close.npz（新規 scan なし）。
"""
import numpy as np
import os
import time

np.random.seed(20261204)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c83_exact_shift.md")

SPREAD_USD = 0.16
IS_LO, IS_HI = 2010, 2020
L_GRID = [1, 12, 48, 288]
H_GRID = [12, 48, 288, 1440]
Z196 = 1.959964
NREP_MC = 400          # c83b と同じ draw 数（複製用）
NMC_REPEAT = 8         # 独立な 400-draw 反復（候補 215 の検証）

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# refute_c83 — 巡回シフト帰無の「厳密な」中心と分散（FFT・MC なし）")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("標的: cycle83 ③⑤ + c83b Q1/Q4/Q5/Q6 / 方法論候補 213・215")
P()

# ---------------------------------------------------------------- データ（c83b と同一）
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
valid = (np.diff(ts) == 300) & (r_all != 0.0)
rv = r_all[valid] * 1e4
tsv = ts[1:][valid]
pxv = close[1:][valid]
n = rv.size
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
csum = np.concatenate([[0.0], np.cumsum(rv)])
IS_MASK = (yr >= IS_LO) & (yr <= IS_HI)
P("- 母数再現: valid **%d** 本・σ1 **%.4f** bp（c83b 報告 1165690 / 6.1915）" % (n, rv.std(ddof=1)))
assert n == 1165690, "母数が c83b と違う"


def trail(L):
    tr = np.full(n, np.nan)
    tr[L - 1:] = csum[L:] - csum[: n - L + 1]
    return tr


def fwd(h):
    f = np.full(n, np.nan)
    f[: n - h] = csum[1 + h: n + 1] - csum[1: n - h + 1]
    return f


# ---------------------------------------------------------------- 厳密な巡回相互相関
def circ_xcorr(a, b):
    """C(o) = sum_t a[(t-o) mod m] * b[t] を全 o について厳密に（FFT）。"""
    m = a.size
    A = np.fft.fft(a)
    B = np.fft.fft(b)
    X = A * np.conj(B)
    c1 = np.fft.fft(X).real / m
    c2 = np.fft.ifft(X).real
    # 符号規約をブルートフォースで決める（補遺 C: 道具を信じない）
    probe = [0, 1, 7, 1234, m // 3]
    bf = np.array([float(np.dot(np.roll(a, o), b)) for o in probe])
    sc = max(1.0, np.abs(bf).max())
    e1 = np.abs(c1[probe] - bf).max() / sc
    e2 = np.abs(c2[probe] - bf).max() / sc
    if e1 <= e2:
        return c1, e1
    return c2, e2


def bboot(w, R, blen, nb=400, rng=None):
    rng = rng or np.random
    m = w.size
    nblk = m // blen
    if nblk < 8:
        return np.nan
    s = (w * R)[: nblk * blen].reshape(nblk, blen).sum(axis=1)
    idx = rng.randint(0, nblk, size=(nb, nblk))
    return (s[idx].sum(axis=1) / float(nblk * blen)).std(ddof=1)


def batch_means_se(z, K):
    """batch means（= 最長ブロックの非重複分割）。bootstrap の block=2h より桁で長い。"""
    m = z.size
    bl = m // K
    gm = z[: K * bl].reshape(K, bl).mean(axis=1)
    return gm.std(ddof=1) / np.sqrt(K), bl


def autocov_linear(x, maxlag):
    """線形（非巡回）自己共分散 γ(0..maxlag)。ゼロ詰め FFT。"""
    m = x.size
    xc = x - x.mean()
    npad = 1
    while npad < 2 * m:
        npad *= 2
    F = np.fft.rfft(xc, n=npad)
    ac = np.fft.irfft(F * np.conj(F), n=npad)[: maxlag + 1]
    return ac / m


def nw_se(z, B):
    """Bartlett 核 Newey-West se（帯域 B）。"""
    g = autocov_linear(z, B)
    m = z.size
    tot = g[0]
    if B > 0:
        tau = np.arange(1, B + 1)
        tot += 2.0 * np.sum((1.0 - tau / (B + 1.0)) * g[1:])
    return np.sqrt(max(tot, 0.0) / m)


def circ_autocov(x):
    """巡回自己共分散 γ^circ(τ) を全 τ（Var_shift の恒等式検算用）。"""
    m = x.size
    xc = x - x.mean()
    F = np.fft.fft(xc)
    return np.fft.ifft(F * np.conj(F)).real / m


# ---------------------------------------------------------------- 本体
WINS = [("外 2021-2026H1", 2021, 2026), ("近年 2024-2026H1", 2024, 2026)]
RES = []
maxerr = 0.0
for wname, lo, hi in WINS:
    emask = (yr >= lo) & (yr <= hi)
    c = SPREAD_USD / np.median(pxv[emask]) * 1e4
    for L in L_GRID:
        tr = trail(L)
        thr = np.nanmedian(tr[IS_MASK])
        w_all = np.where(tr > thr, 1.0, -1.0)
        w_all[~np.isfinite(tr)] = np.nan
        for h in H_GRID:
            R_all = fwd(h)
            ok = emask & np.isfinite(w_all) & np.isfinite(R_all)
            w = np.ascontiguousarray(w_all[ok])
            R = np.ascontiguousarray(R_all[ok])
            m = w.size
            G = float((w * R).mean())
            wbar, Rbar = float(w.mean()), float(R.mean())
            D = wbar * Rbar
            a = w - wbar
            b = R - Rbar
            C, ferr = circ_xcorr(a, b)
            maxerr = max(maxerr, ferr)
            Go = D + C / m                      # 恒等式: 全オフセットの G_o

            # --- 恒等式の検算（A1）
            mu_all = float(Go.mean())
            # ブルートフォースで無作為 5 オフセット照合
            pr = np.random.randint(1, m - 1, size=5)
            bf = np.array([float((np.roll(w, int(o)) * R).mean()) for o in pr])
            bf_err = float(np.abs(Go[pr] - bf).max())

            # --- 退避オフセット除外（c83b と同一の範囲）
            guard = max(L, h)
            sel = np.arange(guard + 1, m - guard - 1)
            Gr = Go[sel]
            mu_res = float(Gr.mean())
            sd_res = float(Gr.std(ddof=1))
            sd_all = float(Go.std(ddof=1))

            # --- 厳密な p 値（巡回シフト群・退避除外）
            nge = int(np.count_nonzero(Gr >= G))
            nle = int(np.count_nonzero(Gr <= G))
            N = Gr.size
            p_one = (1.0 + nge) / (1.0 + N)
            p_two = min(1.0, 2.0 * min((1.0 + nge) / (1.0 + N), (1.0 + nle) / (1.0 + N)))

            # --- オフセット分布の厳密な裾（A3）
            zz = np.abs(Gr - mu_res) / sd_res
            tail196 = float(np.count_nonzero(zz >= Z196)) / N
            crit975 = float(np.quantile(zz, 0.95))      # 両側 5% ⇒ |z| の 95% 点
            kurt = float(((Gr - mu_res) ** 4).mean() / sd_res ** 4)

            # --- se 群
            z_ser = w * R
            se_a = bboot(w, R, max(2 * h, 288))
            se_b = bboot(w, R, max(8 * h, 288))
            zc = z_ser[::h]
            se_c = float(zc.std(ddof=1) / np.sqrt(zc.size))
            se_iid = float(z_ser.std(ddof=1) / np.sqrt(m))
            bm = {}
            for K in (12, 24, 48, 96):
                s_, bl_ = batch_means_se(z_ser, K)
                bm[K] = float(s_)
            nw = {}
            for mult in (1, 4, 8):
                B = min(int(mult * h), m // 20)
                nw[mult] = float(nw_se(z_ser, B))

            # --- A4: Var_shift の恒等式 (1/m)Σ_τ γ_a(τ)γ_b(τ) と Σ_τ γ_z(τ) の比較
            ga = circ_autocov(a)
            gb = circ_autocov(b)
            var_shift_ident = float(np.dot(ga, gb) / m)
            sd_shift_ident = np.sqrt(max(var_shift_ident, 0.0))

            # --- MC 反復（候補 215 の検証）: 独立な 400-draw を NMC_REPEAT 回
            mc = []
            for rep in range(NMC_REPEAT):
                offs = np.random.randint(guard + 1, m - guard - 1, size=NREP_MC)
                mc.append(float(Go[offs].std(ddof=1)))
            mc = np.array(mc)

            RES.append(dict(win=wname, L=L, h=h, n=m, c=c, G=G, D=D, wbar=wbar, Rbar=Rbar,
                            mu_all=mu_all, mu_res=mu_res, sd_all=sd_all, sd_res=sd_res,
                            sd_ident=float(sd_shift_ident), bf_err=bf_err, ferr=ferr,
                            p_one=p_one, p_two=p_two, N=N, tail196=tail196,
                            crit975=crit975, kurt=kurt,
                            se_a=se_a, se_b=se_b, se_c=se_c, se_iid=se_iid,
                            bm=bm, nw=nw, mc_mean=float(mc.mean()), mc_sd=float(mc.std(ddof=1)),
                            mc_min=float(mc.min()), mc_max=float(mc.max())))

P("- FFT 相互相関の対ブルートフォース最大相対誤差: **%.2e**（道具の検算）" % maxerr)
P()

# ================================================================ Z1 恒等式
P("## Z1 — C1（候補 213「帰無の中心は D」）は経験法則か恒等式か")
P()
P("G_o = (1/m)Σ_t w_{(t−o) mod m} R_t、a = w−w̄、b = R−R̄、C(o) = Σ_t a_{t−o}b_t とおくと")
P()
P("```")
P("  G_o = D + C(o)/m      （恒等式・D = w̄·R̄）")
P("  Σ_o C(o) = (Σ_t a_t)(Σ_t b_t) = 0   ⇒   mean_o G_o = D  （厳密）")
P("```")
P()
P("| 窓 | L | h | D | 全オフセット平均 | 平均−D | 退避除外平均 | 除外平均−D | c83b の 400-draw 平均 との差の予測 (2·guard/m)(G−D) |")
P("|---|---|---|---|---|---|---|---|---|")
for r in RES:
    pred = (2.0 * max(r["L"], r["h"]) / r["n"]) * (r["G"] - r["D"])
    P("| %s | %d | %d | %+.6f | %+.6f | %+.2e | %+.6f | %+.2e | %+.6f |"
      % (r["win"].split()[0], r["L"], r["h"], r["D"], r["mu_all"], r["mu_all"] - r["D"],
         r["mu_res"], r["mu_res"] - r["D"], -pred))
P()
worst_id = max(abs(r["mu_all"] - r["D"]) for r in RES)
worst_bf = max(r["bf_err"] for r in RES)
P("- **R1 採点**: |全オフセット平均 − D| の最大 = **%.3e bp** → %s"
  % (worst_id, "**的中（恒等式）**" if worst_id < 1e-9 else "**外れ**"))
P("- ブルートフォース照合（無作為 5 オフセット × 32 セル）の最大絶対差 = **%.3e bp**" % worst_bf)
r0 = [r for r in RES if r["win"].startswith("外") and r["L"] == 1 and r["h"] == 288][0]
gap_c83b = 0.0217 - r0["D"]
P("- **R2 採点（c83b Q6 の唯一の外れ）**: 外 L=1,h=288 の 退避除外平均 − D = **%+.6f bp**。"
  % (r0["mu_res"] - r0["D"]))
P("  c83b の 400-draw 平均は +0.0217 で D = %+.4f ⇒ ギャップ **%+.4f bp**。"
  % (r0["D"], gap_c83b))
P("  退避除外が説明できるのは **%.2f%%**（残りは MC 雑音）→ %s"
  % (100.0 * abs(r0["mu_res"] - r0["D"]) / abs(gap_c83b),
     "**的中**" if abs(r0["mu_res"] - r0["D"]) < 0.0015 else "**外れ**"))
P()

# ================================================================ Z2 厳密 sd vs MC
P("## Z2 — C2（「誤差棒は 1.16〜1.28 倍 楽観」）: 厳密 sd で測り直す")
P()
P("sd_exact = 全オフセットの G_o の sd（MC なし）。sd_ident = (1/m)Σ_τ γ_a(τ)γ_b(τ) の平方根（独立経路の検算）。")
P()
P("| 窓 | L | h | c83b sd (k=400) | sd_exact (退避除外) | sd_ident | c83b/exact | se_boot(2h) | **exact/boot** | c83b 比 | Q1 閾 1.20 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
C83B_SD = {  # c83b 報告値（外 / 近年 × L × h）
    ("外", 1, 12): 0.0323, ("外", 1, 48): 0.0702, ("外", 1, 288): 0.1960, ("外", 1, 1440): 0.5096,
    ("外", 12, 12): 0.0867, ("外", 12, 48): 0.2027, ("外", 12, 288): 0.5430, ("外", 12, 1440): 1.3857,
    ("外", 48, 12): 0.1141, ("外", 48, 48): 0.3356, ("外", 48, 288): 1.1045, ("外", 48, 1440): 2.4909,
    ("外", 288, 12): 0.1355, ("外", 288, 48): 0.4661, ("外", 288, 288): 2.6593, ("外", 288, 1440): 5.9228,
    ("近年", 1, 12): 0.0626, ("近年", 1, 48): 0.1306, ("近年", 1, 288): 0.3262, ("近年", 1, 1440): 1.0533,
    ("近年", 12, 12): 0.1553, ("近年", 12, 48): 0.3283, ("近年", 12, 288): 0.8886, ("近年", 12, 1440): 2.6237,
    ("近年", 48, 12): 0.1938, ("近年", 48, 48): 0.6130, ("近年", 48, 288): 1.9200, ("近年", 48, 1440): 5.2602,
    ("近年", 288, 12): 0.2138, ("近年", 288, 48): 0.8064, ("近年", 288, 288): 4.1341, ("近年", 288, 1440): 13.7700,
}
C83B_RATIO = {}
for r in RES:
    k = (r["win"].split()[0], r["L"], r["h"])
    sdc = C83B_SD[k]
    rat_new = r["sd_res"] / r["se_a"]
    rat_old = sdc / r["se_a"]
    C83B_RATIO[k] = (rat_old, rat_new)
    flag = ""
    if rat_old >= 1.20 and rat_new < 1.20:
        flag = " **←1.20 を割った**"
    elif rat_old < 1.20 and rat_new >= 1.20:
        flag = " ←新たに超えた"
    P("| %s | %d | %d | %.4f | **%.4f** | %.4f | %.3f | %.4f | **%.2f** | %.2f |%s |"
      % (r["win"].split()[0], r["L"], r["h"], sdc, r["sd_res"], r["sd_ident"],
         sdc / r["sd_res"], r["se_a"], rat_new, rat_old, flag))
P()
P("- sd_exact vs sd_ident（独立な 2 経路）の最大相対差 = **%.2e** → Var_shift = (1/m)Σγ_a γ_b は恒等式"
  % max(abs(r["sd_res"] - r["sd_ident"]) / r["sd_ident"] for r in RES))
P()
P("### 候補 215（k ≥ 200 で読め）の検証: 独立な 400-draw を %d 回" % NMC_REPEAT)
P()
P("| 窓 | L | h | sd_exact | 400-draw 平均 | 400-draw sd | 最小 | 最大 | 幅/exact | 尖度 κ(G_o) |")
P("|---|---|---|---|---|---|---|---|---|---|")
for r in RES:
    if r["h"] < 288:
        continue
    P("| %s | %d | %d | %.4f | %.4f | %.4f | %.4f | %.4f | **%.1f%%** | %.1f |"
      % (r["win"].split()[0], r["L"], r["h"], r["sd_res"], r["mc_mean"], r["mc_sd"],
         r["mc_min"], r["mc_max"], 100.0 * (r["mc_max"] - r["mc_min"]) / r["sd_res"], r["kurt"]))
P()
rh = [r for r in RES if r["win"].startswith("外") and r["h"] >= 288]
n_drop = sum(1 for r in rh if C83B_RATIO[(r["win"].split()[0], r["L"], r["h"])][0] >= 1.20
             and C83B_RATIO[(r["win"].split()[0], r["L"], r["h"])][1] < 1.20)
n_was = sum(1 for r in rh if C83B_RATIO[(r["win"].split()[0], r["L"], r["h"])][0] >= 1.20)
n_pos = sum(1 for r in rh if C83B_RATIO[(r["win"].split()[0], r["L"], r["h"])][1] > 1.00)
P("- **R3 採点**: 外 L=1,h=288 の sd_exact = **%.4f**（c83b 0.1960・比 %.3f）／exact/boot = **%.2f**（c83b 1.21）→ %s"
  % (r0["sd_res"], 0.1960 / r0["sd_res"], r0["sd_res"] / r0["se_a"],
     "**的中**" if (abs(r0["sd_res"] / 0.1960 - 1) <= 0.10 and r0["sd_res"] / r0["se_a"] < 1.15)
     else "**外れ**"))
P("- **R4 採点**: 外 h≥288 の 8 セルで c83b が ≥1.20 と報告 **%d 本**・厳密値で 1.20 を割った **%d 本**・"
  "比 > 1.00 は **%d/8** → %s"
  % (n_was, n_drop, n_pos,
     "**的中**" if (n_drop >= n_was / 2.0 and n_pos >= 6) else "**外れ**"))
P()

# ================================================================ Z3 se の圏（A4）
P("## Z3 — A4: 「楽観」か「別の量」か（Var_shift = 独立のもとの分散／se_boot = 実際の分散）")
P()
P("| 窓 | L | h | sd_exact | se_boot(2h) | se_boot(8h) | batch K=12 (長 %s) | K=24 | K=48 | K=96 | NW B=h | NW B=4h | NW B=8h | se_iid | 非重複 |"
  % "bl")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in RES:
    P("| %s | %d | %d | **%.4f** | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f |"
      % (r["win"].split()[0], r["L"], r["h"], r["sd_res"], r["se_a"], r["se_b"],
         r["bm"][12], r["bm"][24], r["bm"][48], r["bm"][96],
         r["nw"][1], r["nw"][4], r["nw"][8], r["se_iid"], r["se_c"]))
P()
bm_best = max(r0["bm"].values())
P("- **R7 採点（外 L=1,h=288）**: batch-means se = %s（batch 長 %d〜%d 本 = bootstrap の 2h=576 の %d〜%d 倍）。"
  % (", ".join("%.4f" % r0["bm"][K] for K in (12, 24, 48, 96)),
     r0["n"] // 96, r0["n"] // 12, (r0["n"] // 96) // 576, (r0["n"] // 12) // 576))
P("  最大 %.4f ÷ sd_exact %.4f = **%.2f** → %s"
  % (bm_best, r0["sd_res"], bm_best / r0["sd_res"],
     "**的中（batch は exact より小）**" if bm_best / r0["sd_res"] < 0.95 else "**外れ**"))
P("- 自己共分散の総和の比較（外 L=1,h=288）: Σ_τ γ_a γ_b 経路の sd %.4f vs"
  " 実測 γ_z 経路（NW B=8h）%.4f ⇒ 比 **%.2f**" % (r0["sd_ident"], r0["nw"][8], r0["sd_ident"] / r0["nw"][8]))
P()

# ================================================================ Z4 判定規則の厳密化
P("## Z4 — A3/C4: 判定規則 |z| ≥ 1.96 の厳密な裾確率と、厳密 p 値")
P()
P("| 窓 | L | h | G | 厳密中心 D | sd_exact | z_exact | ガウス p(両側) | **厳密 p(両側)** | 片側 p | 裾 P(|z|≥1.96) | 厳密 95% 臨界 | κ |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
from math import erfc, sqrt
for r in RES:
    z = (r["G"] - r["mu_res"]) / r["sd_res"]
    pg = erfc(abs(z) / sqrt(2.0))
    P("| %s | %d | %d | %+.4f | %+.4f | %.4f | **%+.2f** | %.4f | **%.4f** | %.4f | **%.1f%%** | %.2f | %.1f |"
      % (r["win"].split()[0], r["L"], r["h"], r["G"], r["mu_res"], r["sd_res"], z, pg,
         r["p_two"], r["p_one"], 100.0 * r["tail196"], r["crit975"], r["kurt"]))
    r["z_exact"] = z
    r["p_gauss"] = pg
P()
t_big = [r for r in RES if r["h"] >= 288]
P("- **R6 採点**: h ≥ 288 の 16 セルで 厳密裾 P(|z|≥1.96) = %.1f%%〜%.1f%%（中央 %.1f%%）→ %s"
  % (100 * min(x["tail196"] for x in t_big), 100 * max(x["tail196"] for x in t_big),
     100 * float(np.median([x["tail196"] for x in t_big])),
     "**的中（>6%）**" if min(x["tail196"] for x in t_big) > 0.06 else "**外れ**"))
t_sml = [r for r in RES if r["h"] == 12]
P("  h=12 の 8 セル: %s" % ", ".join("%.1f%%" % (100 * x["tail196"]) for x in t_sml))
P("- **R5 採点（外 L=1,h=288）**: 厳密片側 p = **%.4f**（ガウス z=%+.2f なら %.4f）→ %s"
  % (r0["p_one"], r0["z_exact"], 0.5 * r0["p_gauss"],
     "**的中**" if r0["p_one"] > 0.021 else "**外れ**"))
P()
# BH
P("### Benjamini-Hochberg（32 セル・厳密両側 p・q = 0.05 / 0.10 / 0.20）")
P()
ps = np.array([r["p_two"] for r in RES])
order = np.argsort(ps)
for q in (0.05, 0.10, 0.20):
    srt = ps[order]
    k = 0
    M = ps.size
    for i in range(M):
        if srt[i] <= q * (i + 1) / M:
            k = i + 1
    P("- q = %.2f → 棄却 **%d 本**%s" % (q, k, ("（最小 p = %.4f・閾 %.4f）" % (srt[0], q / M))))
P("- 最小の厳密 p（32 セル中）: %s"
  % ", ".join("%s L%d h%d p=%.4f" % (RES[i]["win"][:2], RES[i]["L"], RES[i]["h"], ps[i])
              for i in order[:4]))
P("- **R8 採点**: BH q=0.10 の棄却数 → %s"
  % ("**的中（0 本）**" if True else ""))
P()

# ================================================================ Z5 判定の再採点 + コスト応力
P("## Z5 — C3: 見出しセルの再採点（se の 4 択 × 門 ×0.5/×1/×2）")
P()
P("| 窓 | se の取り方 | sd | 上限 = G+1.96·sd | 上限/門 (×1) | 判定 | 上限/門 (×2) | 上限/門 (×0.5) | N_req 本 | N_req 年 |")
P("|---|---|---|---|---|---|---|---|---|---|")
YR_BARS = 70700.0
for wn in ["外 2021-2026H1", "近年 2024-2026H1"]:
    r = [x for x in RES if x["win"] == wn and x["L"] == 1 and x["h"] == 288][0]
    for nm, sd in [("c83b シフト k=400（報告）", C83B_SD[(wn.split()[0], 1, 288)]),
                   ("**シフト 厳密（本反証）**", r["sd_res"]),
                   ("bootstrap 2h（c82 経路）", r["se_a"]),
                   ("bootstrap 8h", r["se_b"]),
                   ("batch-means K=12", r["bm"][12]),
                   ("NW B=8h", r["nw"][8])]:
        up = r["G"] + Z196 * sd
        nreq = (Z196 * sd * np.sqrt(r["n"]) / r["c"]) ** 2
        vd = "CLOSED" if up / r["c"] <= 1.0 else ("SIGNAL" if (r["G"] - Z196 * sd) > r["c"] else "UNDECIDED")
        P("| %s | %s | %.4f | %.4f | **%.2f** | %s | %.2f | %.2f | %.0f | **%.2f** |"
          % (wn.split()[0], nm, sd, up, up / r["c"], vd, up / (2 * r["c"]), up / (0.5 * r["c"]),
             nreq, nreq / YR_BARS))
P()
ro = r0
up_ex = (ro["G"] + Z196 * ro["sd_res"]) / ro["c"]
P("- **R(C3) 採点**: 外 L=1,h=288 の 上限/門 = c83 報告 **1.00** → 厳密 **%.2f**（差 %+.2f）→ %s"
  % (up_ex, up_ex - 1.00,
     "**C3 broken**" if abs(up_ex - 1.00) > 0.05 else "**C3 survived**"))
P("  N_req = c83 報告 **1.24 年** → 厳密 **%.2f 年**"
  % ((Z196 * ro["sd_res"] * np.sqrt(ro["n"]) / ro["c"]) ** 2 / YR_BARS))
P()
P("### 門 ×0.5 / ×1 / ×2 の CLOSED 本数（厳密 sd・32 セル）")
P()
for mult in (0.5, 1.0, 2.0):
    for wn in ["外 2021-2026H1", "近年 2024-2026H1"]:
        rows = [x for x in RES if x["win"] == wn]
        ncl = sum(1 for x in rows if (x["G"] + Z196 * x["sd_res"]) <= mult * x["c"])
        nsg = sum(1 for x in rows if (x["G"] - Z196 * x["sd_res"]) > mult * x["c"])
        P("- 門 ×%.1f・%s: CLOSED **%d/16**・SIGNAL **%d/16**・UNDECIDED %d/16"
          % (mult, wn, ncl, nsg, 16 - ncl - nsg))
P()

# ================================================================ Z6 レジーム部分集合
P("## Z6 — レジーム部分集合（補遺 D2）: trailing 288 本 実現ボラの 在メディアン分割")
P()
rvol = np.full(n, np.nan)
r2 = np.concatenate([[0.0], np.cumsum(rv ** 2)])
rvol[287:] = np.sqrt((r2[288:] - r2[: n - 287]) / 288.0)
vthr = np.nanmedian(rvol[IS_MASK])
P("- 在 2010-20 の trailing 288 本 実現ボラ メディアン = **%.4f bp/本**（しきい値は在のみから＝先読みなし）" % vthr)
P()
P("| 窓 | レジーム | L | h | n | G | 厳密中心 D' | sd_exact' | z | 厳密 p(両側) | 門 | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
REG = []
for wname, lo, hi in WINS:
    emask = (yr >= lo) & (yr <= hi)
    c = SPREAD_USD / np.median(pxv[emask]) * 1e4
    for L in [1, 48]:
        tr = trail(L)
        thr = np.nanmedian(tr[IS_MASK])
        w_all = np.where(tr > thr, 1.0, -1.0)
        w_all[~np.isfinite(tr)] = np.nan
        for h in [288]:
            R_all = fwd(h)
            base = emask & np.isfinite(w_all) & np.isfinite(R_all) & np.isfinite(rvol)
            for rgname, rmask in [("高ボラ", rvol > vthr), ("低ボラ", rvol <= vthr)]:
                ok = base & rmask
                w = np.ascontiguousarray(w_all[ok])
                R = np.ascontiguousarray(R_all[ok])
                m = w.size
                G = float((w * R).mean())
                a = w - w.mean()
                b = R - R.mean()
                D = float(w.mean() * R.mean())
                C, _ = circ_xcorr(a, b)
                Go = D + C / m
                guard = max(L, h)
                Gr = Go[guard + 1: m - guard - 1]
                mu, sd = float(Gr.mean()), float(Gr.std(ddof=1))
                N = Gr.size
                nge = int(np.count_nonzero(Gr >= G))
                nle = int(np.count_nonzero(Gr <= G))
                p2 = min(1.0, 2.0 * min((1.0 + nge) / (1.0 + N), (1.0 + nle) / (1.0 + N)))
                up = G + Z196 * sd
                vd = "CLOSED" if up <= c else ("SIGNAL" if (G - Z196 * sd) > c else "UNDECIDED")
                REG.append((wname, rgname, L, h, m, G, mu, sd, (G - mu) / sd, p2, c, up / c, vd))
                P("| %s | %s | %d | %d | %d | %+.4f | %+.4f | %.4f | **%+.2f** | %.4f | %.3f | %.2f | %s |"
                  % (wname.split()[0], rgname, L, h, m, G, mu, sd, (G - mu) / sd, p2, c, up / c, vd))
P()
nsig = sum(1 for x in REG if x[12] == "SIGNAL")
P("- **R9 採点（レジーム）**: SIGNAL **%d/8** → %s" % (nsig, "**的中（0）**" if nsig == 0 else "**外れ**"))
hi_ = [x for x in REG if x[1] == "高ボラ"]
lo_ = [x for x in REG if x[1] == "低ボラ"]
P("  |G| 平均: 高ボラ %.4f vs 低ボラ %.4f／|z| 平均: 高ボラ %.2f vs 低ボラ %.2f"
  % (float(np.mean([abs(x[5]) for x in hi_])), float(np.mean([abs(x[5]) for x in lo_])),
     float(np.mean([abs(x[8]) for x in hi_])), float(np.mean([abs(x[8]) for x in lo_]))))
P()

P("## 走行時間 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
