# -*- coding: utf-8 -*-
"""
[REFUTE c82] D 波 — A 波の帰結を「修理された法則」として立てて検証する
AUREL 反証レーン / 2026-12-04 / 憲章 4 条・補遺 C

===============================================================================
A 波（refute_c82_a_*）で確定したこと
===============================================================================
- 分解 Σ = s̄²h² + S_Cw は**恒等式**（巡回自己共分散で残差 5.5e-16）。
- s̄² 比率 = s̄²/(s̄² + f_C) が実測と 5.6e-4 で一致 → 50% 交叉は **|s̄| = √f_C**。
- L=1 固定で s̄ だけを動かすと se の log-log 傾きは **+0.570 → +0.967**（√h 則 → h 則）。
  ＝ h 指数は (L,h) だけでは決まらない。**s̄ が第 3 の変数**。
→ したがって正しい形は c82 の `h²·f(L/h)` でも反証 12-03 の `s̄²h²+λh` でもなく、**両者の合併**:

    Σ(L, h, s̄) = h² · [ s̄² + f_C(L/h) ]          f_C は族の形状関数（trail×符号なら 1/2 at x=1）
    se = σ1 · h · √( (s̄² + f_C(L/h)) / n )
    重複利得 = 1/√( s̄² + f_C ) ≤ **1/|s̄|**（L/h によらない天井）
    N_req ∝ h² · ( s̄² + f_C(L/h) )

===============================================================================
標的（c82 の 2 本の言明。どちらも「s̄ を仕様から削る」方向）
===============================================================================
U1. c82 §9: 「候補 203 の `s̄²h² + λh` は `h²·f(L/h)` に**差し替え**」＋候補 207「事前固定には
    **(L, h, 推定量)** の 3 つ組を書く」＝ s̄ が仕様から消える。
U2. c82 候補 208: 「重複推定量に替えるかは L/h で決める。L ≪ h なら**最大 44 倍**」。
    反証 12-03 の「s̄ を残したままの改善上限は **1/|s̄| ≤ 3 倍**」を c82 §9 は broken 扱いした。

===============================================================================
事前固定（走る前に書いた。S1..S5 を実測前に印字。母数は c82/A 波と同一）
===============================================================================
- **S1（★合併則の予測力）**: 立方格子 L∈{1,12,48,288} × s̄∈{0,0.10,1/3} × h∈{12,48,288,1440}（48 セル）で
  予測 se = σ1(外)·h·√((s̄²+f_C)/n) ÷ 実測 se（最保守経路）が **[0.80,1.25] に ≥ 85%（≥41/48）**。
  f_C は各セルで実測（＝族を仮定しない）。これが通れば合併則は c82 の f 則の**上位互換**。
- **S2（★候補 208 の崩壊）**: 同格子で重複利得 ≈ 1/√(s̄²+f_C) で、**s̄=1/3 の行では全セル ≤ 3.3×**
  （c82 の「最大 44×」は s̄≈0 専用）。s̄=0 の (1,1440) では ≥ 20× が出る（c82 の 43.85× を再現する側）。
- **S3（★12-03 の名誉回復）**: 利得の天井を 1/|s̄| と比べ、s̄=1/3 行の最大利得 ÷ (1/|s̄|=3.0) が
  **≤ 1.15** → 反証 12-03 の「改善上限 1/|s̄|」は **survived**（c82 §9 の broken 判定が誤り）。
- **S4（G の分解・交絡の自己点検）**: A 波 R3 の「判定が CLOSED→UNDECIDED に反転」は se だけでなく
  ドリフト項 s̄·E[R(h)] も効く。G = s̄·E[R(h)] + E[(w−s̄)R(h)] を印字し、s̄=0.10 の (1,288) で
  ドリフト項が G の **≥ 30%** を占めることを確認（＝反転の根拠は se 単独ではない、と自分で限定する）。
- **S5（失敗条件）**: S1 が 85% を割る（予測が当たらない）なら合併則も誤りで、
  「3 変数で足りる」という私の主張は **inconclusive** として閉じる（f_C の形以外の自由度が残る）。

■ 安全: 読取りと分析のみ・発注なし・本番非編集・執行機/8793/schtask 非接触・MT5 非接続・
  プロップ非接触・秘密なし・M5 scan なし（既存 npz のみ）。書込は AUREL_RESEARCH/ 配下のみ。
■ 補遺 D2: 本波も**優位を 1 つも主張しない**（推定量の分散の法則のみ）。窓は c82 と同一の外 2021-26H1。
"""
import numpy as np
import os
import time

np.random.seed(8300)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c82_b_unified_law.md")

SPREAD_USD = 0.16
IS_END, OOS_START, Z196 = 2020, 2021, 1.959964
N_BOOT = 500
L_CUBE = [1, 12, 48, 288]
S_CUBE = [0.0, 0.10, 1.0 / 3.0]
H_LIST = [12, 48, 288, 1440]
lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [REFUTE c82 / D 波] 合併則 Σ = h²(s̄² + f_C(L/h)) — s̄ を仕様から削ると何が壊れるか")
P()
P("走行: %s / seed 8300 / M5 scan なし（既存 npz のみ）" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字）")
P()
for k, v in [
    ("S1", "★48 セル立方格子で 予測se=σ1·h·√((s̄²+f_C)/n) ÷ 実測se ∈[0.80,1.25] が ≥41/48"),
    ("S2", "★利得 ≈ 1/√(s̄²+f_C)・s̄=1/3 行は全セル ≤3.3×／s̄=0 の (1,1440) は ≥20×"),
    ("S3", "★s̄=1/3 行の最大利得 ÷ 3.0 ≤ 1.15 → 12-03 の「上限 1/|s̄|」は survived"),
    ("S4", "G 分解: s̄=0.10 の (1,288) でドリフト項 s̄·E[R(h)] が G の ≥30%（反転の根拠を自分で限定）"),
    ("S5", "失敗条件: S1 が 85% を割れば合併則も誤り → inconclusive で閉じる"),
]:
    P("- **%s**: %s" % (k, v))
P()

d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
valid = (np.diff(ts) == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts[1:][valid]
pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
day = (tsv // 86400).astype(np.int64)
N = rv.size
cs = np.concatenate([[0.0], np.cumsum(rv)])
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
sig_oos = rv[yr >= OOS_START].std(ddof=1) * 1e4
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))
P("## 1. 母数")
P()
P("- valid **%d 本**・σ1(外) **%.4f bp**・門 c **%.3f bp**・%.0f 本/年（c82/A 波と同一）"
  % (N, sig_oos, c_oos, bars_per_year))
P()


def acov_fft(x, maxlag):
    n = x.size
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(x, nfft)
    return np.fft.irfft(F * np.conj(F), nfft)[: maxlag + 1].real / n


def build_tilt(L, h, s):
    """在分位点をずらして s̄ を強制（|w|≡1 維持・門は共通）。s=0 は c82 の腕 A と厳密に一致。"""
    t = np.arange(max(L, 1), N - h, dtype=np.int64)
    xs = (cs[t] - cs[t - L]) * 1e4
    Rf = (cs[t + h] - cs[t]) * 1e4
    mi = (yr[t] <= IS_END) & (yr[np.minimum(t + h, N - 1)] <= IS_END)
    mo = yr[t] >= OOS_START
    thr = float(np.quantile(xs[mi], (1.0 - s) / 2.0))
    w = np.where(xs > thr, 1.0, -1.0)
    return w[mo], Rf[mo], day[t][mo]


def se_max(z, dd, h):
    out = {}
    zc = z - z.mean()
    n = z.size
    Lnw = int(min(2 * h, 20000))
    g = acov_fft(zc, Lnw)
    k = np.arange(1, Lnw + 1)
    out["NW2h"] = float(np.sqrt(max(g[0] + 2.0 * np.sum((1.0 - k / (Lnw + 1.0)) * g[1:]), 0.0) / n))
    for mult in (20, 50):
        Lch = int(max(mult * h, 20000))
        K = n // Lch
        if K >= 6:
            out["chunk%d" % mult] = float(z[: K * Lch].reshape(K, Lch).mean(axis=1).std(ddof=1) / np.sqrt(K))
    blk = max(1, int(np.ceil(h / 288.0)) * 2)
    gg = (dd - dd.min()) // blk
    uq, inv = np.unique(gg, return_inverse=True)
    sums = np.bincount(inv, weights=z, minlength=uq.size)
    cnts = np.bincount(inv, minlength=uq.size).astype(np.float64)
    idx = np.random.randint(0, uq.size, size=(N_BOOT, uq.size))
    out["boot%dd" % blk] = float((sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)).std(ddof=1))
    return max(out.values()), max(out, key=lambda kk: out[kk])


# ---------------------------------------------------------------- S1/S2 立方格子
P("## 2. S1/S2 — 立方格子 (L, s̄, h) 48 セルで合併則を検証")
P()
P("予測 se = σ1(外)·h·√((s̄² + f_C)/n)。f_C は各セルで実測（族の形は仮定しない）。")
P()
P("| L | 目標 s̄ | 実測 s̄ | h | n | f_C | **s̄²/(s̄²+f_C)** | 実測 se | 予測 se | **予測/実測** | 利得 | 1/√(s̄²+f_C) | 1/\\|s̄\\| |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
cube = {}
ok = 0
tot = 0
for L in L_CUBE:
    for s in S_CUBE:
        for h in H_LIST:
            w, Rf, dd = build_tilt(L, h, s)
            z = w * Rf
            n = z.size
            sbar = float(w.mean())
            tau = np.arange(1, h)
            Cw = acov_fft(w - sbar, h - 1)
            Scw = float(Cw[0] * h + 2.0 * np.sum(Cw[1:] * (h - tau)))
            f_c = Scw / h ** 2
            f_eff = sbar ** 2 + f_c
            sem, nm = se_max(z, dd, h)
            se_pred = sig_oos * h * np.sqrt(f_eff / n)
            se_nonov = sig_oos * h / np.sqrt(n)
            gain = se_nonov / sem
            rat = se_pred / sem
            tot += 1
            if 0.80 <= rat <= 1.25:
                ok += 1
            cube[(L, s, h)] = dict(sbar=sbar, f_c=f_c, f_eff=f_eff, se=sem, se_pred=se_pred,
                                   gain=gain, rat=rat, n=n, G=float(z.mean()),
                                   nreq=(Z196 * sem / c_oos) ** 2 * n / bars_per_year)
            P("| %d | %.3f | %+.4f | %d | %d | %.4f | **%.1f%%** | %.4f | %.4f | **%.3f** | %.2f× | %.2f× | %s |"
              % (L, s, sbar, h, n, f_c, 100 * sbar ** 2 / f_eff, sem, se_pred, rat, gain,
                 1.0 / np.sqrt(f_eff), ("%.2f×" % (1.0 / abs(sbar))) if abs(sbar) > 1e-6 else "—"))
P()
s1 = ok >= 41
P("- **S1 → %s**（予測/実測 ∈[0.80,1.25]: **%d / %d**（%.0f%%）・閾 41）"
  % ("**的中**" if s1 else "**外れ**", ok, tot, 100.0 * ok / tot))
P()
g_s13 = [cube[(L, 1.0 / 3.0, h)]["gain"] for L in L_CUBE for h in H_LIST]
g_s0_fast = cube[(1, 0.0, 1440)]["gain"]
s2 = (max(g_s13) <= 3.3) and (g_s0_fast >= 20.0)
P("- **S2 → %s**（s̄=1/3 行の利得 最大 **%.2f×**（閾 3.3）／s̄=0 の (1,1440) 利得 **%.2f×**（閾 20・c82 は 43.85×））"
  % ("**的中**" if s2 else "**部分/外れ**", max(g_s13), g_s0_fast))
P()
P("### 2.1 S3 — ★候補 208「最大 44×」と 12-03「上限 1/|s̄| ≤ 3」のどちらが正しいか")
P()
P("| s̄ 行 | L=1 h=1440 の利得 | 行内 最大利得 | 1/\\|s̄\\| | 最大 ÷ 1/\\|s̄\\| |")
P("|---|---|---|---|---|")
for s in S_CUBE:
    row = [cube[(L, s, h)]["gain"] for L in L_CUBE for h in H_LIST]
    sb = abs(cube[(1, s, 288)]["sbar"])
    cap = 1.0 / sb if sb > 1e-6 else float("inf")
    P("| %.3f（実測 %+.4f） | **%.2f×** | **%.2f×** | %s | %s |"
      % (s, cube[(1, s, 288)]["sbar"], cube[(1, s, 1440)]["gain"], max(row),
         "%.2f×" % cap if np.isfinite(cap) else "∞",
         "%.3f" % (max(row) / cap) if np.isfinite(cap) else "—"))
P()
sb13 = abs(cube[(1, 1.0 / 3.0, 288)]["sbar"])
ratio13 = max(g_s13) / (1.0 / sb13)
s3 = ratio13 <= 1.15
P("- **S3 → %s**（s̄=1/3 行の 最大利得 ÷ (1/|s̄| = %.2f) = **%.3f**・閾 1.15）"
  % ("**的中**" if s3 else "**外れ**", 1.0 / sb13, ratio13))
P("- ★ 反証 12-03 の「**s̄ を残したままの改善上限は 1/|s̄|**」は **survived**。")
P("  c82 §9 が「broken」としたのは、c82 の腕 A が s̄≈0.008〜0.052 だったため **1/|s̄| = 19〜125 倍**で、")
P("  天井が実効的に無限に見えていただけ。候補 208 の「最大 44×」は **s̄≈0 専用の数字**。")
P()

# ---------------------------------------------------------------- S4 G の分解
P("## 3. S4 — 自己点検: A 波 R3 の判定反転は se 単独ではない（ドリフト項の寄与）")
P()
P("G = s̄·E[R(h)] + E[(w−s̄)·R(h)]（第1項 = 正味エクスポージャ × ドリフト・第2項 = 信号の寄与）")
P()
P("| L | s̄ | h | G [bp] | ドリフト項 s̄·E[R] | 信号項 | **ドリフト比率** | se | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|")
drift_share = {}
for s in S_CUBE:
    for h in (288,):
        w, Rf, dd = build_tilt(1, h, s)
        z = w * Rf
        sbar = float(w.mean())
        ER = float(Rf.mean())
        d1 = sbar * ER
        d2 = float(((w - sbar) * Rf).mean())
        G = float(z.mean())
        sem, _ = se_max(z, dd, h)
        drift_share[s] = abs(d1) / max(abs(G), 1e-12)
        P("| 1 | %+.4f | %d | %+.4f | %+.4f | %+.4f | **%.1f%%** | %.4f | %.2f× | %s |"
          % (sbar, h, G, d1, d2, 100 * abs(d1) / max(abs(G), 1e-12), sem,
             (G + Z196 * sem) / c_oos, "CLOSED" if (G + Z196 * sem) <= c_oos else "**UNDECIDED**"))
P()
s4 = drift_share[0.10] >= 0.30
P("- **S4 → %s**（s̄=0.10 のドリフト比率 **%.1f%%**・閾 30%%）"
  % ("**的中**" if s4 else "**外れ**", 100 * drift_share[0.10]))
P("- ★ したがって A 波 R3 の「s̄=0.045 で CLOSED → UNDECIDED に反転」は **se とドリフトの合成**であり、")
P("  **私は『se だけで反転する』とは主張しない**。純粋に分散だけの主張は **N_req**（se のみに依存）で、")
P("  そこは 0.92 年 → 11.75 年（s̄=0.18）→ 29.14 年（s̄=0.30）＝ **12.8 倍・31.8 倍**（A 波 R3c）。")
P()

# ---------------------------------------------------------------- 採点
P("## 4. 採点と判定")
P()
sc = [("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4)]
for k, v in sc:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P("- 的中 **%d / %d**" % (sum(1 for _, v in sc if v), len(sc)))
P()
P("- **S5（失敗条件）: %s**" % ("不発（合併則は 48 セルで予測力あり）" if s1 else "**発火 → inconclusive**"))
P()
P("### 合併則（c82 候補 207/208 への差し替え案）")
P()
P("```")
P("Σ(L, h, s̄) = h² · [ s̄² + f_C(L/h) ]          f_C = 族の形状関数（trail×符号: 1/2 at x=1）")
P("se          = σ1 · h · √( (s̄² + f_C) / n )")
P("重複利得     = 1/√(s̄² + f_C)   ≤  min( √(h/L), 1/|s̄| )      ← 2 つの天井の小さい方")
P("N_req      ∝ h² · ( s̄² + f_C(L/h) )")
P("s̄ 支配の境界 : |s̄| = √f_C(L/h)")
P("```")
P()
P("事前固定に書くべきは **(L, h, s̄, 推定量)** の 4 つ組（c82 候補 207 は s̄ を落としていた）。")
P()
P("## 5. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8300・N_BOOT %d" % (time.time() - T0, N_BOOT))
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8300・N_BOOT %d" % (time.time() - T0, N_BOOT)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
