# -*- coding: utf-8 -*-
"""
refute_c81 (E) — 決着波: 「日足・週足尺度は本当に閉鎖できるのか」を 1 セルに絞って保守的に詰める
AUREL 反証レーン / 2026-12-03 / 補遺 C

===============================================================================
4 波の経過（本波の出発点）
===============================================================================
第1波 ドリフト = 外れ。第2波 持続長 = 外れ（符号表 `+++` 退化で操作が無効）。
第3波 L×h グリッド = 本命外れ。だが法則を同定し 23/24 セルで検算:
    Var(Ĝ_ov) = (σ1²/n)·Σ_{|τ|<h}C_w(τ)(h−|τ|) ≈ **s̄²h² + λh**
第4波 s̄=0（2 状態メディアン）= **h=288 が CLOSED**（se 0.1656 vs c81 の非重複 2.8683・
    利得 17.3× ≈ √288・N_req 0.89 年 vs c81 の 266 年）。

解析的には定理である（w が速くて正味 0 なら交差項が消える）:
    E[w_t w_u] ≈ 0 (t≠u) → Var(Ĝ_ov) = σ1²h/n → se = σ1·√(h/n)
    h=288: 6.1915·√(288/386189) = **0.1690 bp**（実測 0.1656）
    非重複（c81）: σ1·h/√N = **2.8683 bp** → 利得は厳密に **√h**。

===============================================================================
だが第4波には**私の結果を殺しうる 3 つの穴**がある。本波はそれを潰すか、潰せないと認める
===============================================================================
穴1: h=288 の se は経路依存。chunk 0.1355 / NW 0.1656 / **巡回シフト帰無 0.2038**。
     帰無 sd を採ると 上限 = 0.4072 + 1.96·0.2038 = **0.8065** ＝ 門 0.806 の**ちょうど上**。
     → 最も保守的な経路で判定し直さないと「CLOSED」と言ってはいけない。
穴2: 在で当てた符号表が h ≥ 576 で `--`（両半分とも負）に退化し s̄ = −1 に戻る＝
     正味エクスポージャが復活して h² 則に戻る。これは**設計の人工物**で、データの限界ではない。
     → 符号を在で当てるのをやめ、**事前固定の反対称重み**（モメンタム腕 / 反転腕の 2 本だけ）に
       すれば s̄ ≡ 0 が構造的に保証され、退化は起こり得ない。多重性は 2 本だけ。
穴3: 第4波の腕 B の h=1440 行は w = s − s̄ ≡ 0（符号表 `---`）で E|w| = 0・門 0・上限 0 となり、
     私のコードが **CLOSED と誤記**した。空の腕は CLOSED ではない。自己申告して本波で除く。

===============================================================================
事前固定（走る前に書いた。Z1..Z8 を実測前に印字する）
===============================================================================
腕 F: **事前固定の反対称重み**。w_t = +1 if trail(t,1) > 在メディアン else −1（モメンタム腕）／
      反転腕 = その符号反転。s̄ ≡ 0 が構造的・E|w| = 1 厳密 → 門は **c のまま**（1 賭け 1 スプレッド）。
      在で当てるのは**メディアンの位置だけ**（符号は当てない）＝選択の自由度ほぼゼロ。
      これは §9 が永久棄却した「naked な日次以上の地平の族」のど真ん中（ヘッジなし・損切りなし）。

Z1（解析の対照）: 腕 F の 実測 se ÷ σ1√(h/n) が全 h で **[0.85, 1.25]**（定理の確認）。
Z2（★本命・穴1 を潰す）: h=288 で **4 経路（chunk×3 長・NW×2 ラグ・巡回帰無・日ブロック bootstrap）**の
   **最大値**を se に採っても 上限/門 ≤ **1.0 → CLOSED**。h=1440（週足尺度）でも ≤ **1.0**。
Z3（★ M2 の破壊）: 最保守 se で N_req(h=288) ≤ **2 年**（c81 の **266 年**）・
   N_req(h=1440) ≤ **8 年**（c81 の **6651 年**）。
Z4（法則）: 腕 F の se の log-log 傾き（全 h・退化なし）が **[0.40, 0.60]** ＝ √h 則。
Z5（★ §9 の言葉どおりに naked で）: 脱平均**なし**（h·μ_is を引かない純 naked）でも
   h=288 の判定が変わらない（|Δ上限| ≤ **0.10 bp**）。
Z6（部分集合・レジーム）: 外を 2021-2023 / 2024-2026H1 に割っても **両方で h=288 が CLOSED**。
Z7（較正・プラセボ）: 日ブロック bootstrap se ÷ NW se ∈ **[0.75, 1.33]**・
   プラセボ被覆（巡回帰無が ±1.96·se_max に入る割合）∈ **[0.90, 0.99]**。
Z8（★私の失敗条件・事前宣言）: 最保守 se で h=288 の 上限/門 > **1.0**、または Z7 の較正が落ちる なら
   **日足尺度の閉鎖は確立できず**、c81 ③/§9 への判定は「broken」ではなく **inconclusive** と書く。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。執行機/ライブサーバ 8793/schtask 非接触。
MT5 非接続。プロップ非接触。秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。
書込は AUREL_RESEARCH/{scripts,data,findings} 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8185)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c81_e_decisive_cell.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
Z196 = 1.959964
H_LIST = [1, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
N_NULL = 400
N_BOOT = 2000

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [REFUTE-E] 決着: 事前固定の反対称重み（s̄ ≡ 0）で日足・週足尺度は閉鎖できるか")
P()
P("走行: %s / seed 8185" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字・Z1..Z8）")
P()
for k, v in [
    ("Z1", "腕 F の 実測 se ÷ σ1√(h/n) が全 h で [0.85,1.25]（定理の確認）"),
    ("Z2", "★h=288 で 4 経路の**最大** se を採っても 上限/門 ≤ 1.0 → CLOSED。h=1440 でも ≤ 1.0"),
    ("Z3", "★最保守 se で N_req(288) ≤ 2 年（c81 266 年）・N_req(1440) ≤ 8 年（c81 6651 年）"),
    ("Z4", "腕 F の se の log-log 傾き ∈ [0.40,0.60]（√h 則・退化セルなし）"),
    ("Z5", "★脱平均なしの純 naked でも h=288 の判定不変（|Δ上限| ≤ 0.10 bp）"),
    ("Z6", "外を 2021-2023 / 2024-2026H1 に割っても両方で h=288 が CLOSED"),
    ("Z7", "日ブロック bootstrap ÷ NW ∈ [0.75,1.33]・プラセボ被覆 ∈ [0.90,0.99]"),
    ("Z8", "★失敗条件: 最保守 se で 上限/門 > 1.0 または Z7 較正落ち → 判定は broken でなく inconclusive"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ---------------------------------------------------------------- データ（c81 と同一）
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid]
tsv = ts[1:][valid]
pxv = close[1:][valid]
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)
day = (tsv // 86400).astype(np.int64)
N = rv.size
sig1 = rv.std(ddof=1) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
cs = np.concatenate([[0.0], np.cumsum(rv)])
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))
mu_is = float(rv[yr <= IS_END].mean()) * 1e4
n_oos_bars = float((yr >= OOS_START).sum())

P("## 1. 母数（c81 / 第1-4 波と同一であることの確認）")
P()
P("- valid **%d 本**（c81 1165690 と %s）・σ1 = **%.4f bp**・門 c = **%.3f bp**・%.0f 本/年"
  % (N, "一致" if N == 1165690 else "不一致", sig1, c_oos, bars_per_year))
P()


def arm_F(h, sign=+1.0, demean=True, y_lo=OOS_START, y_hi=9999):
    """事前固定の反対称重み: w = sign·(+1 if trail(t,1) > 在メディアン else −1)。s̄ ≡ 0 構造的。"""
    t = np.arange(1, N - h, dtype=np.int64)
    xs = (cs[t] - cs[t - 1]) * 1e4                 # trail 1 本 = 直前の 1 本リターン
    Rf = (cs[t + h] - cs[t]) * 1e4
    if demean:
        Rf = Rf - h * mu_is
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= y_lo) & (y_t <= y_hi)
    med = np.median(xs[mi])                        # 在で当てるのはメディアンの位置だけ
    w = sign * np.where(xs > med, 1.0, -1.0)
    return w[mo], Rf[mo], day[t][mo]


def se_paths(z, dday, h, nnull=0, w=None, R=None):
    n = z.size
    out = {}
    out["iid"] = float(z.std(ddof=1) / np.sqrt(n))
    # chunk ×3
    for mult in (20, 50, 100):
        Lch = int(max(mult * h, 20000))
        K = n // Lch
        if K >= 6:
            cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
            out["chunk%d" % mult] = float(cm.std(ddof=1) / np.sqrt(K))
    # NW ×2
    zc = z - z.mean()
    for mult in (2, 4):
        Lnw = min(mult * h, 6000)
        acc = float(np.dot(zc, zc) / n)
        for k in range(1, Lnw + 1):
            acc += 2.0 * (1.0 - k / (Lnw + 1.0)) * float(np.dot(zc[:-k], zc[k:]) / n)
        out["NW%dh" % mult] = float(np.sqrt(max(acc, 0.0) / n))
    # 日（または多日）ブロック bootstrap
    blk = max(1, int(np.ceil(h / 288.0)) * 2)      # h=288→2 日・h=1440→10 日ブロック
    dd = (dday - dday.min()) // blk
    uq, inv = np.unique(dd, return_inverse=True)
    sums = np.bincount(inv, weights=z, minlength=uq.size)
    cnts = np.bincount(inv, minlength=uq.size).astype(np.float64)
    nb = uq.size
    idx = np.random.randint(0, nb, size=(N_BOOT, nb))
    bm = sums[idx].sum(axis=1) / cnts[idx].sum(axis=1)
    out["boot_blk%dd" % blk] = float(bm.std(ddof=1))
    # 巡回シフト帰無（候補 201: margin = 1 + h + 1 を除外）
    if nnull > 0 and w is not None:
        marg = h + 2
        lo, hi = marg, n - marg
        offs = np.random.randint(lo, hi, size=nnull)
        dr = np.empty(nnull)
        for i, o in enumerate(offs):
            dr[i] = (np.roll(w, int(o)) * R).mean()
        out["null"] = float(dr.std(ddof=1))
        out["_null_draws"] = dr
    return out


# ---------------------------------------------------------------- Z1/Z4 ラダー
P("## 2. Z1/Z4 — 腕 F（モメンタム）の地平ラダー（事前固定重み・s̄ ≡ 0・門 c）")
P()
P("| h | 実時間 | 外 n | s̄ | E\\|w\\| | G [bp] | se(NW 2h) | 理論 σ1√(h/n) | 比 | 非重複 se(c81) | 利得 | 上限/c | 判定 |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
lad = []
for h in H_LIST:
    w, R, dd = arm_F(h)
    z = w * R
    n = z.size
    sp = se_paths(z, dd, h)
    se = sp["NW2h"]
    theo = sig1 * np.sqrt(h / n)
    se_nonov = sig1 * h / np.sqrt(n_oos_bars)
    G = float(z.mean())
    up = G + Z196 * se
    lad.append((h, G, se, theo, up, n))
    P("| %d | %.1f h | %d | **%+.4f** | %.3f | %+.4f | **%.4f** | %.4f | **%.2f** | %.4f | **%.1f×** | **%.2f×** | %s |"
      % (h, h * 5 / 60.0, n, float(w.mean()), float(np.abs(w).mean()), G, se, theo, se / theo,
         se_nonov, se_nonov / se, up / c_oos, "CLOSED" if up <= c_oos else "UNDECIDED"))
P()
ratios = [r[2] / r[3] for r in lad]
z1 = all(0.85 <= x <= 1.25 for x in ratios)
hh = np.array([r[0] for r in lad], dtype=float)
ss = np.array([r[2] for r in lad])
slope = float(np.polyfit(np.log(hh[hh > 1]), np.log(ss[hh > 1]), 1)[0])
z4 = 0.40 <= slope <= 0.60
P("- **Z1 → %s**（実測/理論 の範囲 **%.2f〜%.2f** ⊂[0.85,1.25]: %s）＝ se = σ1√(h/n) は定理として確認"
  % ("**的中**" if z1 else "**外れ**", min(ratios), max(ratios), z1))
P("- **Z4 → %s**（log-log 傾き **%+.3f** ∈[0.40,0.60]: %s）＝ **√h 則**。c81 の h² 則は s̄≠0 の場合の特殊形"
  % ("**的中**" if z4 else "**外れ**", slope, z4))
P()

# ---------------------------------------------------------------- Z2/Z3 決定セル
P("## 3. Z2/Z3 — ★決定セル（h=288 日足尺度・h=1440 週足尺度）を全経路の最保守 se で判定")
P()
dec = {}
for h in (144, 288, 576, 1440):
    w, R, dd = arm_F(h)
    z = w * R
    sp = se_paths(z, dd, h, nnull=N_NULL, w=w, R=R)
    keys = [k for k in sp if not k.startswith("_") and k != "iid"]
    se_max = max(sp[k] for k in keys)
    se_name = max(keys, key=lambda k: sp[k])
    G = float(z.mean())
    up = G + Z196 * se_max
    nreq = (Z196 * se_max / c_oos) ** 2 * z.size / bars_per_year
    dec[h] = dict(G=G, sp=sp, se_max=se_max, se_name=se_name, up=up, nreq=nreq, n=z.size)
    P("### h = %d 本（%.1f h）" % (h, h * 5 / 60.0))
    P()
    P("| 経路 | se [bp] |")
    P("|---|---|")
    for k in ["iid", "chunk20", "chunk50", "chunk100", "NW2h", "NW4h"] + \
             [k for k in keys if k.startswith("boot")] + (["null"] if "null" in sp else []):
        if k in sp:
            P("| %s | %.4f |" % (k, sp[k]))
    P()
    P("- G = **%+.4f bp**／**最保守 se = %.4f（%s）**／上限 = **%+.4f**／門 c = %.3f → **上限/門 = %.3f× → %s**"
      % (G, se_max, se_name, up, c_oos, up / c_oos, "CLOSED" if up <= c_oos else "UNDECIDED"))
    P("- N_req（最保守 se）= **%.2f 年**／c81 ③ の同地平 = **%s 年**"
      % (nreq, {144: "73.8", 288: "266", 576: "1064", 1440: "6651"}.get(h, "—")))
    P()
z2 = (dec[288]["up"] / c_oos <= 1.0) and (dec[1440]["up"] / c_oos <= 1.0)
z3 = (dec[288]["nreq"] <= 2.0) and (dec[1440]["nreq"] <= 8.0)
P("- **Z2 → %s**（h=288 上限/門 **%.3f** ≤1: %s ／ h=1440 **%.3f** ≤1: %s）"
  % ("**的中**" if z2 else "**部分/外れ**", dec[288]["up"] / c_oos, dec[288]["up"] / c_oos <= 1.0,
     dec[1440]["up"] / c_oos, dec[1440]["up"] / c_oos <= 1.0))
P("- **Z3 → %s**（N_req 288 = **%.2f 年** ≤2: %s ／ 1440 = **%.2f 年** ≤8: %s）"
  % ("**的中**" if z3 else "**部分/外れ**", dec[288]["nreq"], dec[288]["nreq"] <= 2.0,
     dec[1440]["nreq"], dec[1440]["nreq"] <= 8.0))
P()

# ---------------------------------------------------------------- Z5 純 naked
P("## 4. Z5 — §9 の言葉どおり純 naked（脱平均なし・ヘッジなし）でも同じ判定か")
P()
P("| h | 脱平均あり 上限 | 判定 | 純 naked 上限 | 判定 | |Δ上限| |")
P("|---|---|---|---|---|---|")
z5_ok = []
for h in (144, 288, 1440):
    w, R, dd = arm_F(h, demean=False)
    z = w * R
    sp = se_paths(z, dd, h, nnull=0)
    keys = [k for k in sp if not k.startswith("_") and k != "iid"]
    se_max = max(sp[k] for k in keys)
    up_n = float(z.mean()) + Z196 * se_max
    up_d = dec[h]["up"]
    z5_ok.append(abs(up_n - up_d) <= 0.10)
    P("| %d | %+.4f | %s | %+.4f | %s | **%.4f** |"
      % (h, up_d, "CLOSED" if up_d <= c_oos else "UNDECIDED",
         up_n, "CLOSED" if up_n <= c_oos else "UNDECIDED", abs(up_n - up_d)))
P()
z5 = all(z5_ok)
P("- **Z5 → %s**（全 h で |Δ上限| ≤ 0.10 bp: %s）＝ 本波の閉鎖は**ヘッジに依存していない**"
  % ("**的中**" if z5 else "**部分/外れ**", z5))
P()

# ---------------------------------------------------------------- Z6 部分集合
P("## 5. Z6 — 外の部分集合（レジーム分割・D2 の近年窓を含む）")
P()
P("| 窓 | h | n | G | 最保守 se | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|")
z6_ok = []
for lbl, lo, hi in [("2021-2023", 2021, 2023), ("2024-2026H1", 2024, 9999)]:
    for h in (288, 1440):
        w, R, dd = arm_F(h, y_lo=lo, y_hi=hi)
        z = w * R
        sp = se_paths(z, dd, h, nnull=0)
        keys = [k for k in sp if not k.startswith("_") and k != "iid"]
        se_max = max(sp[k] for k in keys)
        up = float(z.mean()) + Z196 * se_max
        if h == 288:
            z6_ok.append(up <= c_oos)
        P("| %s | %d | %d | %+.4f | %.4f | **%.2f×** | %s |"
          % (lbl, h, z.size, float(z.mean()), se_max, up / c_oos,
             "CLOSED" if up <= c_oos else "UNDECIDED"))
P()
z6 = all(z6_ok)
P("- **Z6 → %s**（両窓で h=288 が CLOSED: %s）" % ("**的中**" if z6 else "**外れ**", z6))
P()

# ---------------------------------------------------------------- Z7 較正
P("## 6. Z7 — 較正とプラセボ（★自分の CLOSED 主張への最後の攻撃）")
P()
P("| h | NW2h | 日ブロック boot | boot/NW | 範囲内 | 巡回帰無 | プラセボ被覆（±1.96·se_max） |")
P("|---|---|---|---|---|---|---|")
z7_cal, z7_cov = [], []
for h in (144, 288, 576, 1440):
    sp = dec[h]["sp"]
    bk = [k for k in sp if k.startswith("boot")][0]
    ratio = sp[bk] / sp["NW2h"]
    ok = 0.75 <= ratio <= 1.33
    z7_cal.append(ok)
    cov = float((np.abs(sp["_null_draws"]) <= Z196 * dec[h]["se_max"]).mean())
    z7_cov.append(cov)
    P("| %d | %.4f | %.4f | **%.2f** | %s | %.4f | **%.1f%%** |"
      % (h, sp["NW2h"], sp[bk], ratio, "✓" if ok else "✗", sp.get("null", float("nan")), 100 * cov))
P()
cov_med = float(np.median(z7_cov))
z7 = all(z7_cal) and (0.90 <= cov_med <= 0.99)
P("- 較正 **%d/%d**／プラセボ被覆 中央値 **%.1f%%**（∈[90,99]: %s）"
  % (sum(z7_cal), len(z7_cal), 100 * cov_med, 0.90 <= cov_med <= 0.99))
P("- **Z7 → %s**" % ("**的中**" if z7 else "**部分/外れ**"))
P()

# ---------------------------------------------------------------- 反転腕（多重性 2 本）
P("## 7. 多重性（事前固定した腕は 2 本だけ: モメンタム / 反転）")
P()
P("| 腕 | h | G | 最保守 se | t | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|")
for sname, sg in [("モメンタム", +1.0), ("反転", -1.0)]:
    for h in (288, 1440):
        w, R, dd = arm_F(h, sign=sg)
        z = w * R
        sp = se_paths(z, dd, h, nnull=0)
        keys = [k for k in sp if not k.startswith("_") and k != "iid"]
        se_max = max(sp[k] for k in keys)
        G = float(z.mean())
        up = G + Z196 * se_max
        P("| %s | %d | %+.4f | %.4f | %+.2f | **%.2f×** | %s |"
          % (sname, h, G, se_max, G / se_max, up / c_oos, "CLOSED" if up <= c_oos else "UNDECIDED"))
P()
P("- 2 本は符号反転なので G は厳密に対称（独立な検定ではない）。Bonferroni m=2 の臨界 |t| = 2.241。")
P("- **本波は優位を主張しない**。主張は『この族のこの地平は門に対して決着した（CLOSED）』だけ。")
P()

# ---------------------------------------------------------------- 総括
P("## 8. 事前固定の採点と判定")
P()
score = [("Z1", z1), ("Z2", z2), ("Z3", z3), ("Z4", z4), ("Z5", z5), ("Z6", z6), ("Z7", z7)]
for k, v in score:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P()
P("- 的中 **%d / %d**" % (sum(1 for _, v in score if v), len(score)))
fail = (dec[288]["up"] / c_oos > 1.0) or (not z7)
P("- **Z8（私の失敗条件）: %s**"
  % ("**発火 → 日足尺度の閉鎖は確立できず・判定は inconclusive**" if fail
     else "**不発 → c81 ③（266 年）と §9（永久棄却）の一般形は broken**"))
P()
P("### 置き換えるべき数値（c81 ③ の訂正案）")
P()
P("| 地平 | c81 ③ の必要データ | 本波（最保守 se・事前固定の naked 腕） | 比 |")
P("|---|---|---|---|")
for h, c81v in [(144, 73.8), (288, 266.0), (576, 1064.0), (1440, 6651.0)]:
    P("| %d 本（%.1f h） | %.1f 年 | **%.2f 年** | **%.0f×** |"
      % (h, h * 5 / 60.0, c81v, dec[h]["nreq"], c81v / max(dec[h]["nreq"], 1e-9)))
P()
P("## 9. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8185")
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8185" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
