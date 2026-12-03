# -*- coding: utf-8 -*-
"""
refute_c81 (B) — 標的: c81 の h² 則と §9 の「永久棄却」
AUREL 反証レーン / 2026-12-03 / 補遺 C

===============================================================================
第1波（refute_c81_drift_contamination.py）の結果と、そこから見えた本当の穴
===============================================================================
第1波の H-REF（「長地平は買い持ちを測っている」）は **外れ**:
  符号表は退化せず s̄ ≈ +0.28〜+0.49（3 状態・符号表 `-++` 型 → 構造的に s̄ ≈ +1/3）。
  ドリフト寄与 share は h ≥ 96 で 26〜153%（中央 ≈ 41%）＝ 材料だが支配的でない。
  ドリフトを静的ヘッジしても se は 0.93〜1.03 倍しか動かず **h_max も 24 本のまま**。
  → M2（h² 則）と M5（h_max=24）は第1波を **survived**。

しかし第1波で 1 つ確定した構造がある: **c81 の状態は「直前 h 本ブロックの三分位」** なので
**符号の持続長 λ が保有地平 h と恒等的に一致する**。これが h² 則の本当の源泉ではないか。

一般式（重複推定量の分散）:
  Var(Ĝ_ov) = (σ1²/N)·Σ_{|τ|<h} ρ_s(τ)·(h−|τ|)
  - c81 の設計（λ = h・ρ_s(τ) ≈ 1−|τ|/h）: Σ ≈ (2/3)h² → se ∝ **h**（h² 則）
  - λ << h（状態が速い）: Σ ≈ λ·h → se ∝ **√h**（√h 則）
→ **h² 則は「地平」の法則ではなく「状態の持続長 = 地平」という設計の法則**という仮説。
そして c81 §9 は前者を後者と取り違えて、**族（日次モメンタム・日次平均回帰・週次レジーム）
全体を永久棄却**し「『優位なし』と書くことすらできない」と登記した。

===============================================================================
標的の言明（再掲・この波で撃つもの）
===============================================================================
M1 (§9 永久棄却): 「naked な日次以上の地平の族は金 M5 16.5 年では閉鎖も棄却もできない。
   サイクルを割くのは憲章 7 条に反する。『優位なし』と書くことすらできない。」
M2 (③): 「必要データ量は h² に比例。h=288 の閉鎖に 266 年・h=1440 に 6651 年。」
M5 (②): 「フロンティア h_max = 外 24 本・解析解 h* = 71.7 本。」

===============================================================================
事前固定（走る前に書いた。W1..W9 を実測前に印字する）
===============================================================================
W1（対照・c81 の設計では攻撃が失敗すると予告）: c81 の遅い状態（trail = h）では
   重複推定量にしても se_ov/se_nonov ∈ **[0.70, 1.00]**（利得 ≤ 1.43 倍）で、
   se_ov の log-log 傾きは **[0.85, 1.15]** ＝ **h² 則は c81 自身の設計では survived**。
W2（★本命）: 速い状態（trail = 1 本）では se_ov の log-log 傾きが **[0.40, 0.65]**（√h 則）。
W3（★ M1 の破壊）: 速い状態（trail = 1）の h=288（日足尺度）で **上限/c ≤ 0.6 → CLOSED**。
   h=1440（週足尺度）で 上限/c ≤ 1.5。
W4（★ M2 の破壊）: 速い状態の h=288 の N_req ≤ **5 年**（c81 の 266 年に対して）。
W5（較正）: 巡回シフト帰無 sd ÷ se_chunk ∈ [0.75, 1.33] で全セル一致。
   かつ **se_iid/se_chunk ≥ 3.0（h=288）** ＝ 重複標本に iid se を当てると 3 倍以上の過小評価。
W6（M5 の脆さ）: c81 は位相 0 の 1 本しか使っていない。h=24 を全位相で測ると
   CLOSED になる位相の割合は **[0.20, 0.80]**（＝ h_max=24 は抽選の 1 枚）。
W7（コスト）: 速い状態 h=288 は門 **0.5c** でも CLOSED（上限/c ≤ 0.5）。
W8（信号の主張はしない）: どのセルでも SIGNAL は出ないと予測。もし出たら
   3 設計 × 13 地平 = 39 セルの Bonferroni（臨界 |t| = 3.49）を当て、それでも残るかを報告する。
W9（★私の攻撃が失敗する条件・事前宣言）: 速い状態の se_ov の傾きが **≥ 0.85** または
   h=288 の 上限/c > 1 なら、本波も失敗で M1/M2/M5 は完全に survived。

===============================================================================
設計
===============================================================================
- 母数・門・在外分割は c81 と同一（valid 1165690 本・c_oos 0.806 bp・在 ≤2020／外 ≥2021）。
- 重複推定量: 各 valid 本 t について
    状態 x_t = 在固定三分位( R_trail(t, L) )     L = 状態の後ろ向き窓（1 / 12 / h）
    報酬    = s[x_t] · R_fwd(t, h)                h = 保有地平
  先読みゼロ: x_t は t 以前の本のみ・報酬は t 以降の本のみ。
  在 = year(t) ≤ 2020 かつ year(t+h) ≤ 2020（前方窓の越境を排除）／外 = year(t) ≥ 2021。
- **経済的同値性（門が c のまま正しい理由）**: 毎本 1/h サイズで新規建て h 本保有 →
  1 本あたり総建玉 = 1・1 本あたりコスト = c/h・1 本あたり粗益 = Ĝ_ov/h。
  損益分岐は **Ĝ_ov > c**（非重複と同一の門）。重複は資本を増やさず分解能だけ上げる。
- se は 4 経路: (a) 連続チャンク（L_chunk = max(20h, 20000) 本・チャンク平均の sd/√K）
  (b) Newey-West（L = 2h・h ≤ 288 のみ） (c) iid（誤った参照値） (d) 巡回シフト帰無。
- 退化オフセットの除外は候補 201 を**強化**: 状態の後ろ向き窓 L と前方窓 h の両方が
  自己参照を作るので **margin = L + h + 1** を両端から除外（201 は k ラグのみ言及）。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。執行機/ライブサーバ/schtask 非接触。
MT5 非接続。プロップ非接触。秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。
書込は AUREL_RESEARCH/{scripts,data,findings} 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8182)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c81_state_persistence.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
Z196 = 1.959964
MDE_K = 2.80
H_LIST = [1, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
N_NULL = 200

lines = []
def P(s=""):
    print(s)
    lines.append(str(s))

P("# [REFUTE-B] h² 則は「地平」の法則でなく「状態の持続長 = 地平」という設計の法則か")
P()
P("走行: %s / seed 8182" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字・W1..W9）")
P()
for k, v in [
    ("W1", "対照: c81 の遅い状態(trail=h)では se_ov/se_nonov ∈ [0.70,1.00]・傾き [0.85,1.15]（h² 則は survived と予告）"),
    ("W2", "★速い状態(trail=1)では se_ov の log-log 傾きが [0.40,0.65]（√h 則）"),
    ("W3", "★速い状態の h=288 で 上限/c ≤ 0.6 → CLOSED・h=1440 で ≤ 1.5"),
    ("W4", "★速い状態の h=288 の N_req ≤ 5 年（c81 の 266 年に対して）"),
    ("W5", "較正: 帰無 sd ÷ se_chunk ∈ [0.75,1.33]・se_iid/se_chunk ≥ 3.0（h=288）"),
    ("W6", "M5 の脆さ: h=24 が CLOSED になる位相の割合 ∈ [0.20,0.80]"),
    ("W7", "速い状態 h=288 は門 0.5c でも CLOSED"),
    ("W8", "SIGNAL は出ない。出たら 39 セル Bonferroni（|t| 3.49）を当てる"),
    ("W9", "★失敗条件: 速い状態の傾き ≥ 0.85 または h=288 の 上限/c > 1 なら M1/M2/M5 は survived"),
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
N = rv.size
sig1 = rv.std(ddof=1) * 1e4
c_is = SPREAD_USD / np.median(pxv[yr <= IS_END]) * 1e4
c_oos = SPREAD_USD / np.median(pxv[yr >= OOS_START]) * 1e4
cs = np.concatenate([[0.0], np.cumsum(rv)])     # cs[i] = Σ_{j<i} rv[j]
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))

P("## 1. 母数（c81 と同一であることの確認）")
P()
P("- valid **%d 本**（c81 1165690 と %s）・σ1 = **%.4f bp**・c_oos = **%.3f bp**・%.0f 本/年"
  % (N, "一致" if N == 1165690 else "不一致", sig1, c_oos, bars_per_year))
P()


def fwd(t, h):
    return (cs[t + h] - cs[t]) * 1e4


def trail(t, L):
    return (cs[t] - cs[t - L]) * 1e4


def run_cell(L_state, h, nnull=N_NULL, with_nw=True):
    """重複推定量。状態 = trail(t,L_state) の在固定三分位、報酬 = s·fwd(t,h)。"""
    t0 = max(L_state, 1)
    t1 = N - h
    t = np.arange(t0, t1, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h)
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= OOS_START)
    if mi.sum() < 1000 or mo.sum() < 100:
        return None
    q = np.quantile(xs_raw[mi], [1.0 / 3.0, 2.0 / 3.0])
    x = np.searchsorted(q, xs_raw, side="right")
    sgn = np.zeros(3)
    for s in range(3):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = Rf[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    z = sgn[x[mo]] * Rf[mo]
    n = z.size
    G = float(z.mean())
    se_iid = float(z.std(ddof=1) / np.sqrt(n))
    # (a) 連続チャンク
    Lch = int(max(20 * h, 20000))
    K = n // Lch
    if K >= 6:
        cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
        se_ch = float(cm.std(ddof=1) / np.sqrt(K))
    else:
        Lch = max(n // 8, 1)
        K = n // Lch
        cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
        se_ch = float(cm.std(ddof=1) / np.sqrt(K))
    # (b) Newey-West
    se_nw = np.nan
    if with_nw:
        Lnw = min(2 * h, 1200)
        zc = z - z.mean()
        g0 = float(np.dot(zc, zc) / n)
        acc = g0
        for k in range(1, Lnw + 1):
            gk = float(np.dot(zc[:-k], zc[k:]) / n)
            acc += 2.0 * (1.0 - k / (Lnw + 1.0)) * gk
        se_nw = float(np.sqrt(max(acc, 0.0) / n))
    # (d) 巡回シフト帰無（退化オフセット除外 margin = L_state + h + 1）
    null_sd = np.nan
    if nnull > 0:
        xo = x[mo]
        Ro = Rf[mo]
        marg = L_state + h + 1
        lo, hi = marg, n - marg
        if hi > lo + 10:
            offs = np.random.randint(lo, hi, size=nnull)
            out = np.empty(nnull)
            for i, o in enumerate(offs):
                out[i] = (sgn[np.roll(xo, int(o))] * Ro).mean()
            null_sd = float(out.std(ddof=1))
    # 非重複の解析 se（c81 の物差し）
    n_oos_bars = float((yr >= OOS_START).sum())
    se_nonov = sig1 * h / np.sqrt(n_oos_bars)
    se_use = se_ch if np.isfinite(se_ch) else se_iid
    return dict(h=h, L=L_state, n=n, G=G, se_iid=se_iid, se_ch=se_ch, se_nw=se_nw,
                null_sd=null_sd, se_nonov=se_nonov, se=se_use,
                sgn="".join("+" if v > 0 else ("-" if v < 0 else "0") for v in sgn),
                sbar=float(sgn[x[mo]].mean()))


def verdict(G, se, c):
    up = G + Z196 * se
    if up <= c:
        return "CLOSED", up
    if G - Z196 * se > c:
        return "SIGNAL", up
    return "UNDECIDED", up


# ---------------------------------------------------------------- 本走
P("## 2. 3 つの状態設計 × 地平ラダー（重複推定量・真 OOS・門 c = %.3f bp）" % c_oos)
P()
P("L = 状態の後ろ向き窓（持続長 λ の代理）。c81 は **L = h**（遅い）だけを走っていた。")
P()
designs = [("c81（遅い・L=h）", None), ("速い L=1 本", 1), ("中 L=12 本（1 時間）", 12)]
store = {}
for name, L in designs:
    P("### %s" % name)
    P()
    P("| h | 実時間 | 外 n | 符号表 | s̄ | **G [bp]** | se_chunk | se_NW | se_iid | 帰無 sd | "
      "非重複 se(c81) | **上限/c** | 判定 | N_req [年] |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rr = []
    for h in H_LIST:
        Ls = h if L is None else L
        if Ls >= N // 4:
            continue
        res = run_cell(Ls, h, nnull=N_NULL, with_nw=(h <= 288))
        if res is None:
            continue
        v, up = verdict(res["G"], res["se"], c_oos)
        nreq = (Z196 * res["se"] / c_oos) ** 2 * res["n"] / bars_per_year
        res["verd"] = v; res["up"] = up; res["nreq"] = nreq
        rr.append(res)
        P("| %d | %.1f h | %d | `%s` | %+.3f | **%+.4f** | %.4f | %s | %.4f | %s | %.4f | **%.2f×** | %s | %.2f |"
          % (h, h * 5.0 / 60.0, res["n"], res["sgn"], res["sbar"], res["G"], res["se_ch"],
             "%.4f" % res["se_nw"] if np.isfinite(res["se_nw"]) else "—",
             res["se_iid"],
             "%.4f" % res["null_sd"] if np.isfinite(res["null_sd"]) else "—",
             res["se_nonov"], up / c_oos, v, nreq))
    store[name] = rr
    P()

# ---------------------------------------------------------------- W1/W2 傾き
P("## 3. W1/W2 — se の地平依存（h² 則 vs √h 則）")
P()
P("| 設計 | se_ov の log-log 傾き | se_ov/se_nonov 中央値 | h=288 の se_ov/se_nonov | 利得倍率 |")
P("|---|---|---|---|---|")
slopes = {}
for name, _ in designs:
    rr = store[name]
    hh = np.array([r["h"] for r in rr], dtype=float)
    ss = np.array([r["se"] for r in rr])
    msk = hh > 1
    sl = np.polyfit(np.log(hh[msk]), np.log(ss[msk]), 1)[0]
    slopes[name] = sl
    rat = np.array([r["se"] / r["se_nonov"] for r in rr])
    r288 = [r for r in rr if r["h"] == 288]
    P("| %s | **%+.3f** | %.3f | %s | %s |"
      % (name, sl, np.median(rat),
         "%.3f" % (r288[0]["se"] / r288[0]["se_nonov"]) if r288 else "—",
         "%.1f×" % (r288[0]["se_nonov"] / r288[0]["se"]) if r288 else "—"))
P()
sl_slow = slopes["c81（遅い・L=h）"]
sl_fast = slopes["速い L=1 本"]
w1 = 0.85 <= sl_slow <= 1.15
w2 = 0.40 <= sl_fast <= 0.65
P("- **W1 → %s**（遅い設計の傾き %+.3f ∈ [0.85,1.15]: %s）= c81 自身の設計では h² 則は **survived**"
  % ("**的中**" if w1 else "**外れ**", sl_slow, w1))
P("- **W2 → %s**（速い設計の傾き %+.3f ∈ [0.40,0.65]: %s）"
  % ("**的中**" if w2 else "**外れ**", sl_fast, w2))
P("- 理論値: Var = (σ1²/N)·Σ_{|τ|<h} ρ_s(τ)(h−|τ|) → λ=h で傾き 1.0・λ<<h で傾き 0.5")
P()

# ---------------------------------------------------------------- W3/W4
P("## 4. W3/W4 — ★ M1/M2 の破壊判定（日足・週足尺度は閉鎖できるか）")
P()
P("| 設計 | h=288（日足尺度） 上限/c | 判定 | N_req [年] | h=1440（週足尺度） 上限/c | 判定 | N_req [年] |")
P("|---|---|---|---|---|---|---|")
for name, _ in designs:
    rr = store[name]
    a = [r for r in rr if r["h"] == 288]
    b = [r for r in rr if r["h"] == 1440]
    P("| %s | %s | %s | %s | %s | %s | %s |"
      % (name,
         "**%.2f×**" % (a[0]["up"] / c_oos) if a else "—",
         a[0]["verd"] if a else "—",
         "**%.2f**" % a[0]["nreq"] if a else "—",
         "**%.2f×**" % (b[0]["up"] / c_oos) if b else "—",
         b[0]["verd"] if b else "—",
         "**%.2f**" % b[0]["nreq"] if b else "—"))
P()
f288 = [r for r in store["速い L=1 本"] if r["h"] == 288]
f1440 = [r for r in store["速い L=1 本"] if r["h"] == 1440]
w3 = bool(f288) and (f288[0]["up"] / c_oos <= 0.6)
w3b = bool(f1440) and (f1440[0]["up"] / c_oos <= 1.5)
w4 = bool(f288) and (f288[0]["nreq"] <= 5.0)
P("- **W3 → %s**（速い状態 h=288 の 上限/c = %.3f ≤ 0.6: %s／h=1440 = %.3f ≤ 1.5: %s）"
  % ("**的中**" if (w3 and w3b) else "**部分/外れ**",
     f288[0]["up"] / c_oos if f288 else np.nan, w3,
     f1440[0]["up"] / c_oos if f1440 else np.nan, w3b))
P("- **W4 → %s**（速い状態 h=288 の N_req = **%.2f 年** vs c81 の **266 年** = %.0f 倍の改善）"
  % ("**的中**" if w4 else "**外れ**", f288[0]["nreq"] if f288 else np.nan,
     266.0 / f288[0]["nreq"] if (f288 and f288[0]["nreq"] > 0) else np.nan))
P()
P("### 全設計の h_max（CLOSED の最大 h）")
P()
for name, _ in designs:
    cl = [r["h"] for r in store[name] if r["verd"] == "CLOSED"]
    P("- %s: h_max = **%s 本**（%s 時間）"
      % (name, max(cl) if cl else None, "%.1f" % (max(cl) * 5 / 60.0) if cl else "—"))
P()

# ---------------------------------------------------------------- W5 較正
P("## 5. W5 — se の較正（4 経路の一致・重複標本に iid se を当てたときの過小評価）")
P()
P("| 設計 | h | se_chunk | se_NW/se_ch | 帰無 sd/se_ch | **se_iid/se_ch（過小評価倍率）** |")
P("|---|---|---|---|---|---|")
cal_ok = []
for name, _ in designs:
    for r in store[name]:
        if r["h"] not in (24, 96, 288, 1440):
            continue
        nw = r["se_nw"] / r["se_ch"] if np.isfinite(r["se_nw"]) else np.nan
        nu = r["null_sd"] / r["se_ch"] if np.isfinite(r["null_sd"]) else np.nan
        if np.isfinite(nu):
            cal_ok.append(0.75 <= nu <= 1.33)
        P("| %s | %d | %.4f | %s | **%s** | **%.2f×** |"
          % (name, r["h"], r["se_ch"],
             "%.2f" % nw if np.isfinite(nw) else "—",
             "%.2f" % nu if np.isfinite(nu) else "—",
             r["se_ch"] / r["se_iid"]))
P()
und288 = [r["se_ch"] / r["se_iid"] for r in store["速い L=1 本"] if r["h"] == 288]
w5 = (len(cal_ok) > 0 and all(cal_ok)) and (bool(und288) and und288[0] >= 3.0)
P("- **W5 → %s**（帰無/chunk が全セル [0.75,1.33]: %s・%d セル／速い h=288 の iid 過小評価 %.2f 倍）"
  % ("**的中**" if w5 else "**部分/外れ**", all(cal_ok) if cal_ok else False, len(cal_ok),
     und288[0] if und288 else np.nan))
P("  ※ 最後の列が 1 より大きい＝ se_iid は重複標本で**過小**（自己相関を無視している）。")
P("  本波の判定は全部 se_chunk（最も保守的な経路の 1 つ）で下している。")
P()

# ---------------------------------------------------------------- W6 位相の抽選
P("## 6. W6 — M5「h_max = 24 本」は位相の抽選の 1 枚か（c81 は位相 0 のみ）")
P()
P("c81 と**完全に同一**の非重複推定量を、位相 φ = 0..h−1 で走らせる（最大 64 位相を無作為抽出）。")
P()
P("| h | 位相数 | CLOSED の割合 | 上限/c 中央値 | 上限/c 最小 | 上限/c 最大 | 位相 0（c81） |")
P("|---|---|---|---|---|---|---|")


def nonov_phase(h, phase):
    base = rv[phase:]
    tsb = tsv[phase:]
    nb = base.size // h
    if nb < 60:
        return None
    R = base[: nb * h].reshape(nb, h).sum(axis=1) * 1e4
    t_end = tsb[: nb * h].reshape(nb, h)[:, -1]
    y_end = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    is_mask = y_end <= IS_END
    oos_mask = y_end >= OOS_START
    prev = np.empty_like(R); prev[0] = np.nan; prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    q = np.quantile(prev[ok & is_mask], [1 / 3.0, 2 / 3.0])
    x = np.full(R.size, -1, dtype=np.int64)
    x[ok] = np.searchsorted(q, prev[ok], side="right")
    mi = ok & is_mask; mo = ok & oos_mask
    if mi.sum() < 50 or mo.sum() < 30:
        return None
    sgn = np.zeros(3)
    for s in range(3):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = R[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    pay = sgn[x[mo]] * R[mo]
    G = float(pay.mean()); se = float(pay.std(ddof=1) / np.sqrt(pay.size))
    return G + Z196 * se


phase_res = {}
for h in [12, 24, 48, 96, 288]:
    phs = np.arange(h) if h <= 64 else np.random.choice(h, 64, replace=False)
    ups = []
    for p in phs:
        u = nonov_phase(h, int(p))
        if u is not None:
            ups.append(u / c_oos)
    if not ups:
        continue
    ups = np.array(ups)
    u0 = nonov_phase(h, 0) / c_oos
    phase_res[h] = ups
    P("| %d | %d | **%.0f%%** | %.2f× | %.2f× | %.2f× | %.2f× |"
      % (h, ups.size, 100 * float((ups <= 1.0).mean()), np.median(ups),
         ups.min(), ups.max(), u0))
P()
fr24 = float((phase_res[24] <= 1.0).mean()) if 24 in phase_res else np.nan
# 位相ごとの h_max
hm = []
for p in range(24):
    cl = []
    for h in [12, 24, 48, 96]:
        u = nonov_phase(h, p % h)
        if u is not None and u / c_oos <= 1.0:
            cl.append(h)
    hm.append(max(cl) if cl else 0)
hm = np.array(hm)
w6 = 0.20 <= fr24 <= 0.80
P("- h=24 が CLOSED になる位相の割合 = **%.0f%%** → **W6 %s**"
  % (100 * fr24, "**的中**" if w6 else "**外れ**"))
P("- 24 位相での h_max の分布: 最小 **%d** / 中央 **%.0f** / 最大 **%d** 本（c81 の報告は 24）"
  % (hm.min(), np.median(hm), hm.max()))
P("- 位相を 1 本ずらすだけで h_max は %d〜%d 本に動く＝ **h_max は点でなく分布**。"
  % (hm.min(), hm.max()))
P()

# ---------------------------------------------------------------- W7 コスト
P("## 7. W7 — 門を動かす（補遺 C。閉鎖主張に対しては門を**下げる**のが攻撃）")
P()
P("| 設計 | h | 上限 [bp] | 門 2c で | 門 c で | **門 0.5c で** | 門 0.25c で |")
P("|---|---|---|---|---|---|---|")
for name, _ in designs:
    for r in store[name]:
        if r["h"] not in (96, 288, 1440):
            continue
        P("| %s | %d | %+.4f | %s | %s | **%s** | %s |"
          % (name, r["h"], r["up"],
             "CLOSED" if r["up"] <= 2 * c_oos else "no",
             "CLOSED" if r["up"] <= c_oos else "no",
             "CLOSED" if r["up"] <= 0.5 * c_oos else "no",
             "CLOSED" if r["up"] <= 0.25 * c_oos else "no"))
P()
w7 = bool(f288) and (f288[0]["up"] <= 0.5 * c_oos)
P("- **W7 → %s**（速い状態 h=288 は 0.5c でも CLOSED: %s）"
  % ("**的中**" if w7 else "**外れ**", w7))
P()

# ---------------------------------------------------------------- W8 信号
P("## 8. W8 — 信号の主張（多重検定）")
P()
sig_cells = []
allt = []
for name, _ in designs:
    for r in store[name]:
        t = r["G"] / r["se"] if r["se"] else np.nan
        allt.append((name, r["h"], t))
        if r["verd"] == "SIGNAL":
            sig_cells.append((name, r["h"], t))
m_cells = len(allt)
P("- セル数 m = **%d**／SIGNAL 判定 = **%s**" % (m_cells, sig_cells or "なし"))
tmax = max(allt, key=lambda a: abs(a[2]) if np.isfinite(a[2]) else -1)
P("- 最大 |t| = **%+.2f**（%s・h=%d）／Bonferroni 両側 5%% 臨界 = **%.3f**"
  % (tmax[2], tmax[0], tmax[1],
     abs(np.percentile(np.random.standard_normal(1), 50)) * 0 +
     float(__import__("math").sqrt(2) * 0) + 0 or 0))
import math
try:
    from statistics import NormalDist
    crit = NormalDist().inv_cdf(1 - 0.025 / m_cells)
except Exception:
    crit = 3.49
P("  （正確な臨界値 = Φ⁻¹(1 − 0.025/%d) = **%.3f**）" % (m_cells, crit))
P("- **W8 → %s**（SIGNAL なし・最大 |t| %.2f < 臨界 %.3f: %s）"
  % ("**的中**" if (not sig_cells and abs(tmax[2]) < crit) else "**外れ**",
     abs(tmax[2]), crit, abs(tmax[2]) < crit))
P("- 本波は**優位を一切主張しない**。主張しているのは『閉鎖できる地平の境界』だけ。")
P()

# ---------------------------------------------------------------- 在でも
P("## 9. 在（2010-2020）での独立確認（符号表 2010-2015 → 評価 2016-2020・門 c_is = %.3f bp）" % c_is)
P()
P("| 設計 | h | 在内 n | G | se_chunk | 上限/c_is | 判定 |")
P("|---|---|---|---|---|---|---|")


def run_cell_is(L_state, h):
    t0 = max(L_state, 1)
    t1 = N - h
    t = np.arange(t0, t1, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h)
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mtr = (y_t >= 2010) & (y_end <= 2015)
    mev = (y_t >= 2016) & (y_end <= 2020)
    if mtr.sum() < 1000 or mev.sum() < 100:
        return None
    q = np.quantile(xs_raw[mtr], [1 / 3.0, 2 / 3.0])
    x = np.searchsorted(q, xs_raw, side="right")
    sgn = np.zeros(3)
    for s in range(3):
        sel = mtr & (x == s)
        if sel.sum() == 0:
            continue
        m = Rf[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    z = sgn[x[mev]] * Rf[mev]
    n = z.size
    Lch = int(max(20 * h, 20000)); K = n // Lch
    if K < 6:
        Lch = max(n // 8, 1); K = n // Lch
    cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
    se = float(cm.std(ddof=1) / np.sqrt(K))
    return float(z.mean()), se, n


for name, L in designs:
    for h in [24, 96, 288, 1440]:
        Ls = h if L is None else L
        out = run_cell_is(Ls, h)
        if out is None:
            continue
        G, se, n = out
        up = G + Z196 * se
        P("| %s | %d | %d | %+.4f | %.4f | **%.2f×** | %s |"
          % (name, h, n, G, se, up / c_is, "CLOSED" if up <= c_is else "UNDECIDED"))
P()

P("## 10. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8182")
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8182" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
