# -*- coding: utf-8 -*-
"""
c83b — se の較正: 長地平 × 重複推定量の誤差棒は本当に正しいか
AUREL 研究レーン cycle83 / 2026-12-04 / c83 §4 が偶然見つけた割れ目の追撃

===============================================================================
事前固定（c83 本走の結果を見た後に書いた＝事後の派生仮説。新しい予測として採点する）
===============================================================================

■ 経緯（なぜこれを追うか）
c83 の主仮説（長地平 G はロングバイアス × ドリフト）は **外れた**: 外 L=1,h=288 の
ドリフト share は 0.100 しかなく、Cov 側が +0.3744 (t +2.33) で残る。
ところが c83 §4 の副産物で、**巡回シフト帰無の sd（0.2318）が 日ブロック bootstrap の
se（0.163）の 1.42 倍**だった。もしシフト帰無の方が正しければ、
  c82 の見出し「日足尺度 h=288 は L=1 で **CLOSED**（上限/門 0.94×・N_req 0.97 年）」は
  上限 = 0.4208 + 1.96×0.232 = 0.876 > 門 0.806 ＝ **UNDECIDED に戻る**。
c82 自身の弱点 (iii)「r 無相関を仮定（在では 5% 楽観の可能性）」の実測版になる。

■ 仮説
H83b-A（主）: 重複推定量の誤差棒は、L ≪ h のセルで**系統的に楽観**である。
  原因 = c82 の解析式 Var = (σ1²/n)Σ A_w(τ)(h−|τ|) が r の無相関を仮定している一方、
  実データの r は長いラグで弱い正の自己相関（トレンド）を持つため、
  w·R_h の分散が式より大きい。シフト帰無は R の自己相関を完全保存するので正しい。
H83b-B: 較正後、(L,h) 格子の「0 基準の有意」（|z| ≥ 1.96）は消える＝c82 の
  「t は 0.29〜2.36」の上端は誤差棒の過小評価。

■ 予測（実測前に固定・Q1..Q6）
Q1: シフト帰無 sd ÷ 日ブロック bootstrap se は **L=1 の h ≥ 288 で 1.20 以上**。
Q2: その比は h が小さいセル（h=12）では 1.00 付近（0.85〜1.15）＝短地平では問題なし。
Q3: 非重複チャンク se（stride h・同一データ）とシフト帰無 sd の比は 1/√f の予測に
    従う（L=1,h=288 で f=0.0034 → 17.2× → 比 0.058 ± 50%）。
Q4: z = (G − シフト平均)/シフト sd は、外 L=1,h=288 で **|z| < 1.96**（＝c82 の t +2.36 は消える）。
Q5: 16 セル（腕 A・外）で |z| ≥ 1.96 のセルは **2 本以下**（名目 5% なら 0.8 本）。
Q6: シフト帰無の平均は D_h（= s̄·E[R_h]）に一致（|平均 − D| ≤ 2 × sd/√k）。
    ＝c83 §4 の 4 セルで見えた性質を 400 draw で確認（候補 178 の帰無中心の規則）。

■ 設計
- 母数・腕・格子・窓は c83 と同一（XAU_m5_close.npz・ts 差 300 ∧ r≠0・腕 A・L∈{1,12,48,288}・
  h∈{12,48,288,1440}・外 2021-2026H1・近年 2024-2026H1）。
- シフト帰無: w を巡回シフト。退化オフセット（|o| ≤ max(L,h) と n−|o| ≤ max(L,h)）を除外＝候補 201。
  **等間隔格子を使わず無作為オフセット**（候補 201）。k = 400 draw。
- 比較する se 4 本: (a) 日ブロック bootstrap（block = max(2h,288)）
  (b) 長ブロック bootstrap（block = max(8h,288)）(c) 非重複チャンク（stride h の iid se）
  (d) シフト帰無 sd。
- 判定の再計算: upper = G + 1.96·sd_shift を門 c と比べ、CLOSED/UNDECIDED/SIGNAL を付け直す。
- 候補 202 の遵守: シフトはブルートフォース（FFT を使わない）。

■ 反証条件
- Q1 が外れ（比 < 1.10）→ c83 §4 の 1.42 は 50 draw の雑音で、c82 の誤差棒は正しい。
- Q4 が外れ（|z| ≥ 1.96）→ 長地平の正は較正後も残る＝本レーン初の生きた長地平候補。

■ 安全
読取りと分析のみ。発注なし。本番非編集。書込は AUREL_RESEARCH 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8302)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c83b_se_calibration_result.md")

SPREAD_USD = 0.16
IS_LO, IS_HI = 2010, 2020
L_GRID = [1, 12, 48, 288]
H_GRID = [12, 48, 288, 1440]
NSHIFT = 400
Z196 = 1.959964

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# c83b — 重複推定量の誤差棒の較正（シフト帰無 vs bootstrap vs 非重複）")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（Q1..Q6）")
for k, v in [
    ("Q1", "シフト sd ÷ blockboot se が L=1 の h≥288 で ≥1.20"),
    ("Q2", "同比は h=12 で 0.85〜1.15"),
    ("Q3", "非重複チャンク se に対するシフト sd の比は 1/√f の予測（L=1,h=288 で 0.058±50%）"),
    ("Q4", "外 L=1,h=288 の z = (G−シフト平均)/シフト sd は |z| < 1.96"),
    ("Q5", "外 腕A 16 セルで |z| ≥ 1.96 は 2 本以下"),
    ("Q6", "シフト帰無の平均 ≈ D_h（|平均−D| ≤ 2·sd/√k）"),
]:
    P("- **%s**: %s" % (k, v))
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
P("- valid %d 本・σ1 %.4f bp" % (n, rv.std(ddof=1)))


def trail(L):
    tr = np.full(n, np.nan)
    tr[L - 1:] = csum[L:] - csum[: n - L + 1]
    return tr


def fwd(h):
    f = np.full(n, np.nan)
    f[: n - h] = csum[1 + h: n + 1] - csum[1: n - h + 1]
    return f


def bboot(w, R, blen, nb=400):
    m = w.size
    nblk = m // blen
    if nblk < 8:
        return np.nan
    s = (w * R)[: nblk * blen].reshape(nblk, blen).sum(axis=1)
    idx = np.random.randint(0, nblk, size=(nb, nblk))
    return (s[idx].sum(axis=1) / float(nblk * blen)).std(ddof=1)


def chunk_se(w, R, h):
    """非重複（stride h）の iid se。"""
    z = (w * R)[::h]
    return z.std(ddof=1) / np.sqrt(z.size), z.size


WINS = [("外 2021-2026H1", 2021, 2026), ("近年 2024-2026H1", 2024, 2026)]
RES = []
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
            w = w_all[ok].copy()
            R = R_all[ok].copy()
            m = w.size
            G = (w * R).mean()
            D = w.mean() * R.mean()
            se_a = bboot(w, R, max(2 * h, 288))
            se_b = bboot(w, R, max(8 * h, 288))
            se_c, nchunk = chunk_se(w, R, h)
            guard = max(L, h)
            offs = np.random.randint(guard + 1, m - guard - 1, size=NSHIFT)
            gs = np.empty(NSHIFT)
            for i, o in enumerate(offs):
                gs[i] = (np.roll(w, o) * R).mean()
            sd_s = gs.std(ddof=1)
            RES.append(dict(win=wname, L=L, h=h, n=m, c=c, G=G, D=D,
                            se_a=se_a, se_b=se_b, se_c=se_c, nchunk=nchunk,
                            sd_s=sd_s, mu_s=gs.mean(),
                            z=(G - gs.mean()) / sd_s))

P()
for wname, _, _ in WINS:
    rows = [r for r in RES if r["win"] == wname]
    P("## %s（門 c = %.3f bp・シフト k=%d）" % (wname, rows[0]["c"], NSHIFT))
    P()
    P("| L | h | n | G | シフト平均 | シフト sd | bboot(2h) | bboot(8h) | 非重複 se (n) | sd_s/bboot2h | sd_s/非重複 | z (0基準・較正後) | t (bboot2h) | 上限/門 較正後 | 判定 較正後 |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        up = (r["G"] + Z196 * r["sd_s"]) / r["c"]
        lo_ = (r["G"] - Z196 * r["sd_s"])
        vd = "CLOSED" if up <= 1.0 else ("SIGNAL" if lo_ > r["c"] else "UNDECIDED")
        P("| %d | %d | %d | %+.4f | %+.4f | %.4f | %.4f | %.4f | %.4f (%d) | **%.2f** | %.3f | **%+.2f** | %+.2f | %.2f | %s |"
          % (r["L"], r["h"], r["n"], r["G"], r["mu_s"], r["sd_s"], r["se_a"], r["se_b"],
             r["se_c"], r["nchunk"], r["sd_s"] / r["se_a"], r["sd_s"] / r["se_c"],
             r["z"], r["G"] / r["se_a"], up, vd))
    P()


def get(win, L, h):
    for r in RES:
        if r["win"] == win and r["L"] == L and r["h"] == h:
            return r


OW = "外 2021-2026H1"
P("## 採点")
P()
q1 = [get(OW, 1, h)["sd_s"] / get(OW, 1, h)["se_a"] for h in [288, 1440]]
P("- **Q1**: L=1 の h=288/1440 で sd_s/bboot = %.2f / %.2f → %s"
  % (q1[0], q1[1], "**的中**" if all(x >= 1.20 for x in q1) else "**外れ**"))
q2 = [get(OW, L, 12)["sd_s"] / get(OW, L, 12)["se_a"] for L in L_GRID]
P("- **Q2**: h=12 の比 = %s → %s"
  % (", ".join("%.2f" % x for x in q2),
     "**的中**" if all(0.85 <= x <= 1.15 for x in q2) else "**外れ**"))
r3 = get(OW, 1, 288)
P("- **Q3**: L=1,h=288 の sd_s/非重複 = **%.3f**（1/√f 予測 1/17.2 = 0.058・許容 0.029〜0.087）→ %s"
  % (r3["sd_s"] / r3["se_c"],
     "**的中**" if 0.029 <= r3["sd_s"] / r3["se_c"] <= 0.087 else "**外れ**"))
P("- **Q4**: 外 L=1,h=288 の z = **%+.2f** → %s"
  % (r3["z"], "**的中**" if abs(r3["z"]) < 1.96 else "**外れ**"))
ow = [r for r in RES if r["win"] == OW]
nz = sum(1 for r in ow if abs(r["z"]) >= Z196)
P("- **Q5**: 外 16 セルで |z| ≥ 1.96 は **%d 本** → %s"
  % (nz, "**的中**" if nz <= 2 else "**外れ**"))
bad = []
for r in ow:
    tol = 2.0 * r["sd_s"] / np.sqrt(NSHIFT)
    if abs(r["mu_s"] - r["D"]) > tol:
        bad.append((r["L"], r["h"], r["mu_s"], r["D"], tol))
P("- **Q6**: シフト平均 ≈ D を外れたセル **%d/16**%s → %s"
  % (len(bad),
     ("（" + ", ".join("L%d h%d: %+.3f vs D %+.3f (許容 ±%.3f)" % b for b in bad) + "）") if bad else "",
     "**的中**" if len(bad) <= 2 else "**外れ**"))
P()
P("## c82 の見出しセルの再採点")
P()
for wn in [OW, "近年 2024-2026H1"]:
    r = get(wn, 1, 288)
    up_old = (r["G"] + Z196 * r["se_a"]) / r["c"]
    up_new = (r["G"] + Z196 * r["sd_s"]) / r["c"]
    P("- **%s L=1,h=288**: G %+.4f bp・門 %.3f。上限/門 = **%.2f（bootstrap se）→ %.2f（シフト較正）**"
      % (wn, r["G"], r["c"], up_old, up_new))
    P("  判定 **%s → %s**（c82 の報告は 外 0.94× CLOSED／近年 1.73× UNDECIDED）"
      % ("CLOSED" if up_old <= 1 else "UNDECIDED", "CLOSED" if up_new <= 1 else "UNDECIDED"))
    nreq_old = (Z196 * r["se_a"] * np.sqrt(r["n"]) / r["c"]) ** 2
    nreq_new = (Z196 * r["sd_s"] * np.sqrt(r["n"]) / r["c"]) ** 2
    P("  N_req（G=0 前提・現有 n %d 本）: **%.0f → %.0f 本**（%.2f → %.2f 年・1 年 ≈ 70700 valid 本）"
      % (r["n"], nreq_old, nreq_new, nreq_old / 70700.0, nreq_new / 70700.0))
P()
P("## 走行時間 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
