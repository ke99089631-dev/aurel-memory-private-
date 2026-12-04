# -*- coding: utf-8 -*-
"""
refute_c83 第 2 波 — 標的 = cycle83 ② と、第 1 波で浮いた 3 つの検算
AUREL 反証レーン 2026-12-04

===============================================================================
第 1 波で起きたこと（第 2 波を回す理由）
===============================================================================
第 1 波（refute_c83_exact_shift_moments.py）で 腕 A の D/G を厳密に再計算したところ、
**findings 2026-12-04 cycle83 の表 ②（「腕 A・外 2021-26H1」と明記）の h=1440 列
（0.89 / 0.77 / 0.58 / 1.10）が、c83 自身のスクリプト出力
`data/c83_drift_vs_signal_result.md` の 外窓 h=1440 列（0.53 / 0.18 / 0.10 / 0.23）と
一致しない**。一方、同じ 0.89 / 0.77 / 0.58 / 1.10 は c83 出力の **近年窓** の h=1440 列と
完全一致する。つまり findings の narrative 層で窓が入れ替わった疑いがある。
これは単なる誤植ではない: 表 ② が支える解釈が
「**c82 が G/門 = 10.87× と書いた格子の右上端は、信号でも雑音でもなく、信号を見なくても
取れる成分**」だからで、外窓で share が 0.10〜0.53 なら、その解釈は外窓では成立しない。

===============================================================================
事前固定（S1..S7・走る前）
===============================================================================
S1: 腕 A・外窓の share D/G（h=1440 列）は **0.53 / 0.18 / 0.10 / 0.23** を再現する
    （c83 スクリプト出力と一致・findings 表 ② の 0.89/0.77/0.58/1.10 と不一致）。
S2: findings 表 ② の h=1440 列（0.89/0.77/0.58/1.10）は **腕 A・近年窓** と 4/4 一致する。
S3: c83 §4 の「share の h 単調性は 2 窓 × 4 L で例外なし」は **偽**。
    腕 A の 2 窓 × 4 L = 8 行のうち **3 行以上**が h で非単調（0.24→0.10 型の下降を含む）。
S4: Var_shift の恒等式: 全オフセットの分散 = (1/m)Σ_τ γ_a(τ)γ_b(τ) が
    32 セルで相対差 < 1e-6（第 1 波は退避除外後の sd と比べたので 0.199 に見えた）。
S5: c83b Q6 の唯一の「外れ」（外 L=1,h=288）は、**退避除外後の正しい期待値 μ_res で中心を取り直すと
    許容内に入る**（|0.0217 − μ_res| < 2·sd/√400 = 0.0196）→ Q6 は 16/16。
S6: 候補 213 の処方（中心を D にずらす）の実害は小さい:
    32 セルで |z(中心=D) − z(中心=μ_res)| の最大 < 0.10・判定の変更 0 件。
S7: 候補 215 の「k ≥ 200」は不十分。sd を ±5% で読むのに必要な k ≈ (κ−1)/(4·0.05²) は
    尖度 κ が 3 のセルで 200・κ > 50 のセルで **5000 超**。32 セル中 3 本以上で k=400 は足りない。

===============================================================================
安全
===============================================================================
読取りと分析のみ。発注なし。稼働中の執行機・ライブサーバ・schtask に触れない。
本番ファイル・プロップ（g4_）を読まない。秘密を読まず出力しない。
書込は AUREL_RESEARCH/scripts/ と AUREL_RESEARCH/data/ のみ。既存キャッシュのみ使用。
"""
import numpy as np
import os
import time

np.random.seed(20261204)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c83b_share_table_and_identity.md")

SPREAD_USD = 0.16
IS_LO, IS_HI = 2010, 2020
L_GRID = [1, 12, 48, 288]
H_GRID = [12, 48, 288, 1440]
Z196 = 1.959964

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# refute_c83 第 2 波 — 表 ② の窓・単調性・Var 恒等式・Q6 の再採点")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()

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
assert n == 1165690
P("- 母数: valid %d 本（c83/c83b と同一）" % n)
P()


def trail(L):
    tr = np.full(n, np.nan)
    tr[L - 1:] = csum[L:] - csum[: n - L + 1]
    return tr


def fwd(h):
    f = np.full(n, np.nan)
    f[: n - h] = csum[1 + h: n + 1] - csum[1: n - h + 1]
    return f


def circ_xcorr(a, b):
    m = a.size
    X = np.fft.fft(a) * np.conj(np.fft.fft(b))
    c1 = np.fft.fft(X).real / m
    probe = [0, 1, 7, 1234, m // 3]
    bf = np.array([float(np.dot(np.roll(a, o), b)) for o in probe])
    if np.abs(c1[probe] - bf).max() / max(1.0, np.abs(bf).max()) < 1e-8:
        return c1
    return np.fft.ifft(X).real


def circ_autocov(x):
    xc = x - x.mean()
    F = np.fft.fft(xc)
    return np.fft.ifft(F * np.conj(F)).real / x.size


WINS = [("在 2010-2020", IS_LO, IS_HI), ("外 2021-2026H1", 2021, 2026), ("近年 2024-2026H1", 2024, 2026)]

# ================================================================ S1/S2/S3 share 表
P("## S1/S2 — 表 ② はどの窓・どの腕か（share = D/G を全部印字）")
P()
SH = {}
for arm in ["A", "C"]:
    for wname, lo, hi in WINS:
        emask = (yr >= lo) & (yr <= hi)
        for L in L_GRID:
            tr = trail(L)
            thr = np.nanmedian(tr[IS_MASK])
            if arm == "A":
                w_all = np.where(tr > thr, 1.0, -1.0)
            else:
                w_all = np.sign(tr)
                w_all[w_all == 0] = 1.0
            w_all[~np.isfinite(tr)] = np.nan
            for h in H_GRID:
                R_all = fwd(h)
                ok = emask & np.isfinite(w_all) & np.isfinite(R_all)
                w = w_all[ok]
                R = R_all[ok]
                G = float((w * R).mean())
                sbar = float(w.mean())
                Rbar = float(R.mean())
                D = sbar * Rbar
                SH[(arm, wname, L, h)] = dict(G=G, D=D, sbar=sbar, Rbar=Rbar,
                                              share=(D / G if G != 0 else np.nan), n=w.size)

for arm in ["A", "C"]:
    for wname, _, _ in WINS:
        P("### 腕 %s・%s — share D/G" % (arm, wname))
        P()
        P("| L \\ h | 12 | 48 | 288 | 1440 | h 単調か |")
        P("|---|---|---|---|---|---|")
        for L in L_GRID:
            vals = [SH[(arm, wname, L, h)]["share"] for h in H_GRID]
            mono = all(vals[i + 1] >= vals[i] - 1e-12 for i in range(3))
            P("| **%d** | %s | %s |" % (L, " | ".join("%.2f" % v for v in vals),
                                        "✓" if mono else "**✗ 非単調**"))
        P()

FND2 = {1: [-0.16, 0.24, 0.10, 0.89], 12: [-0.12, 0.13, 0.12, 0.77],
        48: [0.05, 0.05, 0.09, 0.58], 288: [0.06, 0.08, 0.27, 1.10]}
P("### findings 表 ②（「腕 A・外 2021-26H1」と明記）との照合")
P()
P("| L | h | findings 表 ② | 腕A 外（実測） | 腕A 近年（実測） | 腕C 外（実測） | 腕C 近年（実測） | 表 ② に一致する列 |")
P("|---|---|---|---|---|---|---|---|")
match_count = {k: 0 for k in ["A外", "A近年", "C外", "C近年"]}
for L in L_GRID:
    for j, h in enumerate(H_GRID):
        f = FND2[L][j]
        cand = {"A外": SH[("A", "外 2021-2026H1", L, h)]["share"],
                "A近年": SH[("A", "近年 2024-2026H1", L, h)]["share"],
                "C外": SH[("C", "外 2021-2026H1", L, h)]["share"],
                "C近年": SH[("C", "近年 2024-2026H1", L, h)]["share"]}
        hits = [k for k, v in cand.items() if abs(v - f) <= 0.005]
        for k in hits:
            match_count[k] += 1
        P("| %d | %d | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f | %s |"
          % (L, h, f, cand["A外"], cand["A近年"], cand["C外"], cand["C近年"],
             ", ".join(hits) if hits else "**どれにも一致せず**"))
P()
P("- 一致セル数（±0.005・16 セル中）: %s"
  % ", ".join("%s **%d/16**" % (k, v) for k, v in match_count.items()))
h1440 = [(L, FND2[L][3], SH[("A", "外 2021-2026H1", L, 1440)]["share"],
          SH[("A", "近年 2024-2026H1", L, 1440)]["share"]) for L in L_GRID]
P("- **S1 採点（h=1440 列・腕 A 外）**: 実測 %s（findings 表 ② は %s）→ %s"
  % (" / ".join("%.2f" % x[2] for x in h1440), " / ".join("%.2f" % x[1] for x in h1440),
     "**的中（findings と不一致）**"
     if max(abs(x[1] - x[2]) for x in h1440) > 0.05 else "**外れ**"))
P("- **S2 採点（h=1440 列は 近年窓か）**: 腕A 近年 = %s → %s"
  % (" / ".join("%.2f" % x[3] for x in h1440),
     "**的中（4/4 一致・窓の入れ替わり）**"
     if max(abs(x[1] - x[3]) for x in h1440) <= 0.005 else "**外れ**"))
P("- 外窓 h=1440 の share の範囲: **%.2f〜%.2f**（findings ② の主張「外 4/4 セルで 0.58〜1.10」と矛盾。"
  "4 セル中 **%d 本が 0.25 未満**）"
  % (min(x[2] for x in h1440), max(x[2] for x in h1440),
     sum(1 for x in h1440 if x[2] < 0.25)))
P()
nm = []
for arm in ["A"]:
    for wname, _, _ in WINS[1:]:
        for L in L_GRID:
            vals = [SH[(arm, wname, L, h)]["share"] for h in H_GRID]
            if not all(vals[i + 1] >= vals[i] - 1e-12 for i in range(3)):
                nm.append("%s L=%d (%s)" % (wname.split()[0], L, "→".join("%.2f" % v for v in vals)))
P("- **S3 採点（c83 §4「share の h 単調性は 2 窓 × 4 L で例外なし」）**: 腕 A の 8 行のうち **非単調 %d 行** → %s"
  % (len(nm), "**的中（主張は偽）**" if len(nm) >= 3 else "**外れ**"))
for s in nm:
    P("  - %s" % s)
P()

# ================================================================ S4..S7
P("## S4〜S7 — 第 1 波の検算（Var 恒等式・Q6 再採点・候補 213/215 の実害）")
P()
P("| 窓 | L | h | sd_all（全オフセット） | sd_ident = √((1/m)Σγ_aγ_b) | 相対差 | sd_res（退避除外） | sd_all/sd_res | 退避帯の平均 G_o | (G−D) |")
P("|---|---|---|---|---|---|---|---|---|---|")
ROWS = []
for wname, lo, hi in WINS[1:]:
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
            D = float(w.mean() * R.mean())
            a = w - w.mean()
            b = R - R.mean()
            C = circ_xcorr(a, b)
            Go = D + C / m
            sd_all = float(Go.std(ddof=0))
            ga, gb = circ_autocov(a), circ_autocov(b)
            sd_id = float(np.sqrt(max(np.dot(ga, gb) / m, 0.0)))
            guard = max(L, h)
            sel = np.arange(guard + 1, m - guard - 1)
            Gr = Go[sel]
            sd_res = float(Gr.std(ddof=1))
            mu_res = float(Gr.mean())
            band = np.concatenate([Go[: guard + 1], Go[m - guard - 1:]])
            kurt = float(((Gr - mu_res) ** 4).mean() / sd_res ** 4)
            ROWS.append(dict(win=wname, L=L, h=h, m=m, c=c, G=G, D=D, sd_all=sd_all,
                             sd_id=sd_id, sd_res=sd_res, mu_res=mu_res,
                             band=float(band.mean()), kurt=kurt))
            P("| %s | %d | %d | %.4f | %.4f | **%.2e** | %.4f | %.3f | %+.4f | %+.4f |"
              % (wname.split()[0], L, h, sd_all, sd_id, abs(sd_all - sd_id) / sd_id,
                 sd_res, sd_all / sd_res, float(band.mean()), G - D))
P()
mx = max(abs(r["sd_all"] - r["sd_id"]) / r["sd_id"] for r in ROWS)
P("- **S4 採点**: 全オフセット分散 vs (1/m)Σγ_aγ_b の最大相対差 = **%.2e** → %s"
  % (mx, "**的中（恒等式）**" if mx < 1e-6 else "**外れ**"))
P("  ⇒ 第 1 波が「相対差 0.199」と書いたのは、退避除外後の sd と全オフセットの恒等式を比べた**私の誤り**。"
  "退避帯（|o| ≤ max(L,h)）には w が R_h の窓の中に入る**先読み整合**のオフセットが含まれ、"
  "そこの G_o が巨大なので sd_all > sd_res になる（下表の 退避帯の平均 G_o を見ると G−D の数倍）。")
P()
r0 = [r for r in ROWS if r["win"].startswith("外") and r["L"] == 1 and r["h"] == 288][0]
tol = 2.0 * r0["sd_res"] / np.sqrt(400.0)
P("- **S5 採点（c83b Q6 の唯一の外れ）**: 外 L=1,h=288。c83b の 400-draw 平均 **+0.0217**。")
P("  c83b は中心を D = **%+.4f** に置いて |Δ| = %.4f > 許容 %.4f で「外れ」と判定した。"
  % (r0["D"], abs(0.0217 - r0["D"]), tol))
P("  **退避除外後の正しい期待値は μ_res = %+.4f** で、|Δ| = **%.4f** < 許容 %.4f → **許容内**。"
  % (r0["mu_res"], abs(0.0217 - r0["mu_res"]), tol))
P("  → c83b Q6 は **16/16**（15/16 ではない）。%s"
  % ("**S5 的中**" if abs(0.0217 - r0["mu_res"]) < tol else "**S5 外れ**"))
P()
dz = []
for r in ROWS:
    z_D = (r["G"] - r["D"]) / r["sd_res"]
    z_mu = (r["G"] - r["mu_res"]) / r["sd_res"]
    z_0 = r["G"] / r["sd_res"]
    dz.append((r["win"].split()[0], r["L"], r["h"], z_0, z_D, z_mu, abs(z_D - z_mu)))
mxdz = max(x[6] for x in dz)
flip = sum(1 for x in dz if (abs(x[4]) >= Z196) != (abs(x[5]) >= Z196))
flip0 = sum(1 for x in dz if (abs(x[3]) >= Z196) != (abs(x[5]) >= Z196))
P("- **S6 採点（候補 213 の実害）**: 32 セルで |z(中心=D) − z(中心=μ_res)| の最大 = **%.3f**・"
  "1.96 判定が変わるセル **%d/32** → %s" % (mxdz, flip, "**的中**" if (mxdz < 0.10 and flip == 0) else "**外れ**"))
P("  参考: 中心を **0** に置く（c78〜c82 の t）と μ_res に置くのとで 1.96 判定が変わるセルは **%d/32**。"
  "＝候補 213 が実際に救う判定は %d 件。" % (flip0, flip0))
big = sorted(dz, key=lambda x: -abs(x[3] - x[5]))[:4]
P("  中心ずらしの影響が最大のセル: %s"
  % "; ".join("%s L%d h%d (z: 0基準 %+.2f → μ_res %+.2f)" % (x[0], x[1], x[2], x[3], x[5]) for x in big))
P()
P("- **S7 採点（候補 215 の「k ≥ 200」）**: sd を ±5% で読むのに必要な k ≈ (κ−1)/(4·0.05²)")
P()
P("| 窓 | L | h | 尖度 κ(G_o) | 必要 k（±5%） | 必要 k（±2%） | k=400 で足りるか |")
P("|---|---|---|---|---|---|---|")
short = 0
for r in sorted(ROWS, key=lambda x: -x["kurt"])[:8]:
    k5 = (r["kurt"] - 1) / (4 * 0.05 ** 2)
    k2 = (r["kurt"] - 1) / (4 * 0.02 ** 2)
    ok = k5 <= 400
    if not ok:
        short += 1
    P("| %s | %d | %d | %.1f | %.0f | %.0f | %s |"
      % (r["win"].split()[0], r["L"], r["h"], r["kurt"], k5, k2, "○" if ok else "**×**"))
nshort = sum(1 for r in ROWS if (r["kurt"] - 1) / (4 * 0.05 ** 2) > 400)
P()
P("- 32 セル中 k=400 で ±5%% に届かないセル **%d 本**（最大 κ = %.1f → 必要 k %.0f）→ %s"
  % (nshort, max(r["kurt"] for r in ROWS),
     (max(r["kurt"] for r in ROWS) - 1) / (4 * 0.05 ** 2),
     "**S7 的中（k≥200 は不十分）**" if nshort >= 3 else "**S7 外れ**"))
P()
P("## 走行時間 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
