# -*- coding: utf-8 -*-
"""
refute_c81 (D) — 標的: c81 ③「必要データ量 ∝ h²・日足 266 年」と §9「naked 日次以上は永久に閉鎖不能」
AUREL 反証レーン / 2026-12-03 / 補遺 C

===============================================================================
3 波の経過と、第3波が「法則の係数」を同定したこと（本波の出発点）
===============================================================================
第1波（ドリフト）= 外れ。第2波（持続長 L）= 外れ（符号表 `+++` 退化で L の操作が無効だった）。
第3波（脱平均 L×h グリッド）= 本命 X2/X3 は外れ。L=1 でも傾き +1.069 で √h 則は出ず、
利得は **3.0〜3.3 倍で飽和**した。

だが第3波は代わりに**法則の正体を同定し、検算に 96%（23/24 セル）通した**:
    Var(Ĝ_ov) = (σ1²/n)·Σ_{|τ|<h} C_s(τ)·(h−|τ|),   C_s(τ) = E[s_t s_{t+τ}]
符号 s は ±1 なので C_s(τ) は 0 に落ちず **s̄² の台**に落ちる。よって
    Σ ≈ s̄²·h²  +  (中心化成分 ≈ λ·h)
第1項が必ず h² で残る。等重み 3 状態 × ±1 では **|s̄| ∈ {1/3, 1}** が構造的に強制されるので
|s̄| ≥ 1/3 → 利得の上限は **1/|s̄| ≤ 3** 倍。実測の飽和 3.0〜3.3 倍＝ 1/0.291 = 3.44 と一致。

→ **h² 則の正体は「地平」でも「状態の持続長」でもなく、`正味エクスポージャ s̄ ≠ 0` である。**
→ ならば **s̄ = 0 の設計では第1項が消えて Σ = λh ＝ √h 則**になるはず。これが
  3 波とも触っていない唯一のセルである（第1波はヘッジしたが非重複・第3波は重複だが s̄≠0）。

本波はその 2×2 を埋める:
    | | s̄ ≠ 0 | s̄ = 0 |
    | 非重複（c81） | se 2.868（c81 の 266 年） | 第1波: 変わらず |
    | 重複 | 第3波: 0.951（利得 3.0×） | **本波（未測定）** |

===============================================================================
本波の腕（経済的に実装可能な naked 族だけを使う）
===============================================================================
A) **2 状態メディアン分割**（★本命・最も擁護可能）:
   在のメディアンで trail を 2 分割し s = ±1。s̄ ≈ 0 が**構造的**（半々）・E|w| = 1 **厳密**なので
   門は **c のまま**（1 賭け 1 スプレッド）。「trail がメディアン超なら買い・下なら売り」＝
   §9 が永久棄却した「naked な日次以上の地平の族」のど真ん中。
B) 3 状態・脱エクスポージャ overlay: w = s[x] − s̄_IS（静的ヘッジ。門は E|w|·c）。
C) 対照: 第3波の 3 状態 s̄≠0（利得 3× で飽和するはず）。
D) 対照: c81 と同一の非重複推定量（物差し）。

重複の経済的同値性: 毎本 w_t/h サイズで新規建て h 本保有 → 1 本あたり総建玉 = E|w|・
1 本あたりコスト = E|w|·c/h・粗益 = Ĝ_ov/h → 損益分岐は **Ĝ_ov > E|w|·c**（非重複と同じ門）。
重複は資本もコストも増やさず**分解能だけ**上げる。

===============================================================================
事前固定（走る前に書いた。Y1..Y9 を実測前に印字する）
===============================================================================
Y1（設計の健全性）: 腕 A の外の |s̄_OOS| ≤ **0.10**・E|w| = **1.00**（門は c のまま）。
Y2（★本命・法則の予測）: 腕 A（L=1）の se の log-log 傾きが **[0.45, 0.75]**（√h 則）。
   対照の腕 C（s̄≠0）は **[0.85, 1.15]** のまま＝ 差は s̄ だけから来る。
Y3（★ M2 の破壊）: 腕 A・L=1・h=288（日足尺度）で se ≤ **0.45 bp**（c81 の非重複 2.868）・
   上限/門 ≤ **1.0 → CLOSED**・N_req ≤ **8 年**（c81 の **266 年**）。
Y4（★ §9 の破壊）: 腕 A・L=1 の h_max ≥ **288 本**（c81 の 24 本）。
Y5（scope・私の攻撃の限界も事前に書く）: §9 が名指しした 3 族（L ≳ h）は
   **s̄ = 0 にしても UNDECIDED のまま**（L ≥ h では C_w(τ)≈1 が τ<h で続き Σ≈h² に戻る）。
   ＝ 壊れるのは「h の法則」という一般形で、名指しの 3 族の結論は生き残ると予測。
Y6（★第3波 X6 の失敗の説明）: 巡回シフト帰無は T(o) = s̄·R̄ + (1/n)Σs̃_{t+o}R_t の
   第1項が**オフセット不変**なので s̄²h² 成分を**構造的に取り落とす**。
   よって s̄≠0 の腕 C では 帰無/se_chunk < 0.75（第3波の 0.39〜0.65 を再現）、
   s̄≈0 の腕 A では **[0.75, 1.33]** に戻る。これが較正失敗の原因であることの証明。
Y7（コスト・補遺 C）: 腕 A・h=288 は門 **0.5c** でも CLOSED。
Y8（優位は主張しない）: SIGNAL は Bonferroni 後 0 件。
Y9（★私の失敗条件・事前宣言）: 腕 A の傾き ≥ **0.85**、または h=288 の 上限/門 > **1.0** なら
   **本波も失敗＝ M1/M2/M5 は 4 波 survived** とし、h² 則を（係数 s̄² 付きで）確定として登記する。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。執行機/ライブサーバ 8793/schtask 非接触。
MT5 非接続。プロップ非接触。秘密の読取/出力なし。M5 scan なし（既存 npz のみ）。
書込は AUREL_RESEARCH/{scripts,data,findings} 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(8184)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "refute_c81_d_net_exposure.md")

SPREAD_USD = 0.16
IS_END = 2020
OOS_START = 2021
Z196 = 1.959964
H_LIST = [1, 6, 12, 24, 48, 96, 144, 288, 576, 1440]
N_NULL = 200

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# [REFUTE-D] h² 則の正体は「正味エクスポージャ s̄」か — s̄ = 0 の naked 族は日足で閉鎖できるか")
P()
P("走行: %s / seed 8184" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（実測前に印字・Y1..Y9）")
P()
for k, v in [
    ("Y1", "腕 A（2 状態メディアン）の |s̄_OOS| ≤ 0.10・E|w| = 1.00（門は c のまま）"),
    ("Y2", "★腕 A(L=1) の se の log-log 傾き ∈ [0.45,0.75]（√h 則）／対照の腕 C(s̄≠0) は [0.85,1.15]"),
    ("Y3", "★腕 A・L=1・h=288 で se ≤ 0.45 bp・上限/門 ≤ 1.0 → CLOSED・N_req ≤ 8 年（c81 は 266 年）"),
    ("Y4", "★腕 A・L=1 の h_max ≥ 288 本（c81 の 24 本）"),
    ("Y5", "scope: §9 名指しの 3 族（L≳h）は s̄=0 にしても UNDECIDED のまま（私の攻撃の射程外）"),
    ("Y6", "★巡回シフト帰無は s̄²h² を構造的に取り落とす: 腕 C で 帰無/se_ch < 0.75・腕 A で [0.75,1.33] に戻る"),
    ("Y7", "腕 A・h=288 は門 0.5c でも CLOSED"),
    ("Y8", "SIGNAL は Bonferroni 後 0 件（優位は主張しない）"),
    ("Y9", "★失敗条件: 腕 A の傾き ≥0.85 または h=288 の 上限/門 >1.0 → M1/M2/M5 は 4 波 survived"),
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
cs = np.concatenate([[0.0], np.cumsum(rv)])
bars_per_year = N / ((tsv[-1] - tsv[0]) / (365.2425 * 86400.0))
mu_is = float(rv[yr <= IS_END].mean()) * 1e4
n_oos_bars = float((yr >= OOS_START).sum())

P("## 1. 母数（c81 / 第1-3 波と同一であることの確認）")
P()
P("- valid **%d 本**（c81 1165690 と %s）・σ1 = **%.4f bp**・c_oos = **%.3f bp**・%.0f 本/年・μ_is %+.5f bp/本"
  % (N, "一致" if N == 1165690 else "不一致", sig1, c_oos, bars_per_year, mu_is))
P()


def fwd(t, h):
    return (cs[t + h] - cs[t]) * 1e4


def trail(t, L):
    return (cs[t] - cs[t - L]) * 1e4


def acf_products(s, maxlag):
    n = s.size
    nf = 1
    while nf < 2 * n:
        nf *= 2
    F = np.fft.rfft(s, nf)
    ac = np.fft.irfft(F * np.conjugate(F), nf)[: maxlag + 1]
    return ac / (n - np.arange(maxlag + 1)).astype(np.float64)


def run_cell(L_state, h, arm, nnull=0, with_nw=False):
    """arm: 'A2'=2 状態メディアン(s̄≈0) / 'Bhedge'=3 状態 w=s−s̄_IS / 'C3'=3 状態 s̄≠0"""
    t0 = max(L_state, 1)
    t = np.arange(t0, N - h, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h) - h * mu_is                       # ドリフト中立（第1波の規約・在のみ）
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mi = (y_t <= IS_END) & (y_end <= IS_END)
    mo = (y_t >= OOS_START)
    if mi.sum() < 1000 or mo.sum() < 100:
        return None
    if arm == "A2":
        med = np.median(xs_raw[mi])
        x = (xs_raw > med).astype(np.int64)
        ns = 2
    else:
        q = np.quantile(xs_raw[mi], [1.0 / 3.0, 2.0 / 3.0])
        x = np.searchsorted(q, xs_raw, side="right")
        ns = 3
    sgn = np.zeros(ns)
    for s in range(ns):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        m = Rf[sel].mean()
        sgn[s] = 1.0 if m > 0 else (-1.0 if m < 0 else 0.0)
    if arm == "Bhedge":
        sbar_is = float(sgn[x[mi]].mean())
        wtab = sgn - sbar_is
    else:
        wtab = sgn.copy()
    wv = wtab[x[mo]]
    z = wv * Rf[mo]
    n = z.size
    G = float(z.mean())
    Eabs = float(np.abs(wv).mean())
    gate = Eabs * c_oos
    se_iid = float(z.std(ddof=1) / np.sqrt(n))
    Lch = int(max(20 * h, 20000))
    K = n // Lch
    if K < 6:
        Lch = max(n // 8, 1)
        K = n // Lch
    cm = z[: K * Lch].reshape(K, Lch).mean(axis=1)
    se_ch = float(cm.std(ddof=1) / np.sqrt(K))
    se_nw = np.nan
    if with_nw:
        Lnw = min(2 * h, 1200)
        zc = z - z.mean()
        acc = float(np.dot(zc, zc) / n)
        for k in range(1, Lnw + 1):
            acc += 2.0 * (1.0 - k / (Lnw + 1.0)) * float(np.dot(zc[:-k], zc[k:]) / n)
        se_nw = float(np.sqrt(max(acc, 0.0) / n))
    null_sd = np.nan
    null_draws = None
    if nnull > 0:
        marg = L_state + h + 1
        lo, hi = marg, n - marg
        if hi > lo + 10:
            offs = np.random.randint(lo, hi, size=nnull)
            out = np.empty(nnull)
            Ro = Rf[mo]
            xo = x[mo]
            for i, o in enumerate(offs):
                out[i] = (wtab[np.roll(xo, int(o))] * Ro).mean()
            null_sd = float(out.std(ddof=1))
            null_draws = out
    # 法則の予測（C_w の台 = s̄_w² が h² 項を支配する）
    if h > 1:
        maxlag = min(h - 1, 4000)
        cw = acf_products(wv, maxlag)
        tau = np.arange(maxlag + 1, dtype=np.float64)
        ssum = cw[0] * h + 2.0 * float(np.dot(cw[1:], np.maximum(h - tau, 0.0)[1:]))
        pred_se = float(np.sqrt(max(ssum, 0.0) * (sig1 ** 2) / n))
        plateau = float(np.mean(cw[max(1, maxlag // 2):])) if maxlag > 4 else np.nan
    else:
        pred_se = float(sig1 * np.abs(wv).std() / np.sqrt(n)) if False else float(sig1 / np.sqrt(n))
        plateau = np.nan
    se_use = max([v for v in [se_ch, se_nw] if np.isfinite(v)])
    se_nonov = sig1 * h / np.sqrt(n_oos_bars)
    up = G + Z196 * se_use
    verd = "CLOSED" if up <= gate else ("SIGNAL" if G - Z196 * se_use > gate else "UNDECIDED")
    return dict(h=h, L=L_state, arm=arm, n=n, G=G, se=se_use, se_ch=se_ch, se_nw=se_nw,
                se_iid=se_iid, null_sd=null_sd, null_draws=null_draws, pred_se=pred_se,
                plateau=plateau, se_nonov=se_nonov, gate=gate, Eabs=Eabs, up=up, verd=verd,
                sbar=float(wv.mean()), sgn="".join("+" if v > 0 else ("-" if v < 0 else "0") for v in sgn),
                nreq=(Z196 * se_use / gate) ** 2 * n / bars_per_year)


ARMS = [("A) 2 状態メディアン（s̄≈0・門 c）", "A2"),
        ("B) 3 状態 脱エクスポージャ overlay", "Bhedge"),
        ("C) 対照 3 状態 s̄≠0（第3波）", "C3")]

P("## 2. Y1/Y2/Y3 — 腕 × 地平（L = 1 本・重複推定量・真 OOS）")
P()
store = {}
for aname, arm in ARMS:
    P("### %s" % aname)
    P()
    P("| h | 実時間 | 外 n | 符号表 | **s̄_OOS** | E\\|w\\| | 門 [bp] | G [bp] | **se** | se_chunk | se_NW | "
      "帰無 sd | 予測 se | C_w 台 | 非重複 se(c81) | **利得** | **上限/門** | 判定 | N_req [年] |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    rr = []
    for h in H_LIST:
        res = run_cell(1, h, arm, nnull=N_NULL if h in (24, 96, 288, 1440) else 0,
                       with_nw=(h <= 288))
        if res is None:
            continue
        rr.append(res)
        P("| %d | %.1f h | %d | `%s` | **%+.4f** | %.3f | %.3f | %+.4f | **%.4f** | %.4f | %s | %s | %.4f | %s | "
          "%.4f | **%.1f×** | **%.2f×** | %s | %.2f |"
          % (h, h * 5.0 / 60.0, res["n"], res["sgn"], res["sbar"], res["Eabs"], res["gate"],
             res["G"], res["se"], res["se_ch"],
             "%.4f" % res["se_nw"] if np.isfinite(res["se_nw"]) else "—",
             "%.4f" % res["null_sd"] if np.isfinite(res["null_sd"]) else "—",
             res["pred_se"],
             "%.4f" % res["plateau"] if np.isfinite(res["plateau"]) else "—",
             res["se_nonov"], res["se_nonov"] / res["se"], res["up"] / res["gate"],
             res["verd"], res["nreq"]))
    store[arm] = rr
    P()

# ---------------------------------------------------------------- Y1
a2 = store["A2"]
sb_max = max(abs(r["sbar"]) for r in a2)
ea_ok = all(abs(r["Eabs"] - 1.0) < 1e-9 for r in a2)
y1 = (sb_max <= 0.10) and ea_ok
P("- **Y1 → %s**（腕 A の max|s̄_OOS| = **%.4f** ≤0.10: %s ／ E|w| = 1.00 厳密: %s → 門は c = %.3f bp のまま）"
  % ("**的中**" if y1 else "**外れ**", sb_max, sb_max <= 0.10, ea_ok, c_oos))
P()

# ---------------------------------------------------------------- Y2 傾き
P("## 3. Y2 — se の地平依存（s̄ だけを変えると法則が変わるか）")
P()
P("| 腕 | se の log-log 傾き | 予測 | 利得 中央値 | h=288 の利得 | C_w 台（h=288） | s̄² |")
P("|---|---|---|---|---|---|---|")
slopes = {}
for aname, arm in ARMS:
    rr = store[arm]
    hh = np.array([r["h"] for r in rr], dtype=float)
    ss = np.array([r["se"] for r in rr])
    msk = hh > 1
    sl = float(np.polyfit(np.log(hh[msk]), np.log(ss[msk]), 1)[0])
    slopes[arm] = sl
    g = np.array([r["se_nonov"] / r["se"] for r in rr])
    r288 = [r for r in rr if r["h"] == 288]
    P("| %s | **%+.3f** | %s | %.1f× | %s | %s | %s |"
      % (aname, sl, "0.5（√h）" if arm != "C3" else "1.0（h²）", float(np.median(g)),
         "**%.1f×**" % (r288[0]["se_nonov"] / r288[0]["se"]) if r288 else "—",
         "%.4f" % r288[0]["plateau"] if r288 and np.isfinite(r288[0]["plateau"]) else "—",
         "%.4f" % (r288[0]["sbar"] ** 2) if r288 else "—"))
P()
y2 = (0.45 <= slopes["A2"] <= 0.75) and (0.85 <= slopes["C3"] <= 1.15)
P("- **Y2 → %s**（腕 A の傾き **%+.3f** ∈[0.45,0.75]: %s ／ 腕 C の傾き **%+.3f** ∈[0.85,1.15]: %s）"
  % ("**的中**" if y2 else "**部分/外れ**", slopes["A2"], 0.45 <= slopes["A2"] <= 0.75,
     slopes["C3"], 0.85 <= slopes["C3"] <= 1.15))
P("- 法則: Σ_{|τ|<h}C_w(τ)(h−|τ|) ≈ **s̄²h²** + λh。s̄=0 で第1項が消える → 傾き 1.0 → 0.5。")
P()

# ---------------------------------------------------------------- Y3/Y4
P("## 4. Y3/Y4 — ★ M2（266 年）と §9（永久棄却）の破壊判定")
P()
P("| 腕 | h=288 se | 上限/門 | 判定 | **N_req [年]** | 現有 16.5 年で足りるか | h=576 判定 | h=1440 判定 |")
P("|---|---|---|---|---|---|---|---|")
for aname, arm in ARMS:
    rr = store[arm]
    a = [r for r in rr if r["h"] == 288]
    b = [r for r in rr if r["h"] == 576]
    cc = [r for r in rr if r["h"] == 1440]
    P("| %s | %s | %s | %s | %s | %s | %s | %s |"
      % (aname,
         "%.4f" % a[0]["se"] if a else "—",
         "**%.2f×**" % (a[0]["up"] / a[0]["gate"]) if a else "—",
         "**%s**" % a[0]["verd"] if a else "—",
         "**%.2f**" % a[0]["nreq"] if a else "—",
         ("**足りる**" if a[0]["nreq"] <= 16.5 else "足りない") if a else "—",
         b[0]["verd"] if b else "—", cc[0]["verd"] if cc else "—"))
P()
A288 = [r for r in a2 if r["h"] == 288][0]
y3 = (A288["se"] <= 0.45) and (A288["up"] / A288["gate"] <= 1.0) and (A288["nreq"] <= 8.0)
P("- **Y3 → %s**（se **%.4f** ≤0.45: %s ／ 上限/門 **%.3f** ≤1.0: %s ／ N_req **%.2f 年** ≤8: %s）"
  % ("**的中**" if y3 else "**部分/外れ**", A288["se"], A288["se"] <= 0.45,
     A288["up"] / A288["gate"], A288["up"] / A288["gate"] <= 1.0, A288["nreq"], A288["nreq"] <= 8.0))
P("- c81 の同一地平・同一外窓の非重複 se = **%.4f bp** → 腕 A は **%.1f 倍**小さい。"
  % (A288["se_nonov"], A288["se_nonov"] / A288["se"]))
P("- **必要データ量: c81 ③ の 266 年 → 本波 %.2f 年（%.0f 倍）**"
  % (A288["nreq"], 266.0 / A288["nreq"] if A288["nreq"] > 0 else float("nan")))
hm = {}
for aname, arm in ARMS:
    cl = [r["h"] for r in store[arm] if r["verd"] == "CLOSED"]
    hm[arm] = max(cl) if cl else None
    P("- %s: h_max = **%s 本**（%s）" % (aname, hm[arm], "%.1f h" % (hm[arm] * 5 / 60.0) if hm[arm] else "—"))
y4 = (hm["A2"] or 0) >= 288
P("- **Y4 → %s**（腕 A の h_max = %s ≥288: %s・c81 の報告は 24 本）"
  % ("**的中**" if y4 else "**外れ**", hm["A2"], y4))
P()

# ---------------------------------------------------------------- 2x2 帰属表
P("## 5. ★ 2×2 帰属表（利得は「重複」からか「s̄=0」からか）")
P()
P("c81 と同一の非重複推定量も同じ腕で走らせて 4 セルを埋める（h=288・L=1・真 OOS）。")
P()


def nonov_cell(h, arm):
    nb = N // h
    R = rv[: nb * h].reshape(nb, h).sum(axis=1) * 1e4 - h * mu_is
    t_end = tsv[: nb * h].reshape(nb, h)[:, -1]
    y_end = np.array([time.gmtime(t).tm_year for t in t_end], dtype=np.int32)
    prev = np.empty_like(R)
    prev[0] = np.nan
    prev[1:] = R[:-1]
    ok = ~np.isnan(prev)
    mi = ok & (y_end <= IS_END)
    mo = ok & (y_end >= OOS_START)
    if arm == "A2":
        med = np.median(prev[mi])
        x = (prev > med).astype(np.int64)
        ns = 2
    else:
        q = np.quantile(prev[mi], [1 / 3.0, 2 / 3.0])
        x = np.searchsorted(q, prev, side="right")
        ns = 3
    sgn = np.zeros(ns)
    for s in range(ns):
        sel = mi & (x == s)
        if sel.sum() == 0:
            continue
        sgn[s] = 1.0 if R[sel].mean() > 0 else -1.0
    if arm == "Bhedge":
        wtab = sgn - float(sgn[x[mi]].mean())
    else:
        wtab = sgn
    wv = wtab[x[mo]]
    z = wv * R[mo]
    n = z.size
    Eabs = float(np.abs(wv).mean())
    se = float(z.std(ddof=1) / np.sqrt(n))
    G = float(z.mean())
    gate = Eabs * c_oos
    return G, se, n, gate, G + Z196 * se, float(wv.mean())


P("| 推定量 | 腕 | s̄_OOS | se [bp] | 上限/門 | 判定 | N_req [年] | c81 比 |")
P("|---|---|---|---|---|---|---|---|")
base_se = None
for arm, lbl in [("C3", "s̄≠0（c81 と同型）"), ("A2", "s̄≈0（2 状態）")]:
    G, se, n, gate, up, sb = nonov_cell(288, arm)
    nreq = (Z196 * se / gate) ** 2 * n * 288 / bars_per_year
    if arm == "C3":
        base_se = se
    P("| 非重複（c81） | %s | %+.4f | %.4f | %.2f× | %s | %.1f | 1.00× |"
      % (lbl, sb, se, up / gate, "CLOSED" if up <= gate else "UNDECIDED", nreq))
for arm, lbl in [("C3", "s̄≠0（第3波）"), ("A2", "s̄≈0（本波）")]:
    r = [q for q in store[arm] if q["h"] == 288][0]
    P("| **重複** | %s | %+.4f | **%.4f** | %.2f× | **%s** | **%.2f** | **%.2f×** |"
      % (lbl, r["sbar"], r["se"], r["up"] / r["gate"], r["verd"], r["nreq"],
         r["se"] / base_se if base_se else float("nan")))
P()

# ---------------------------------------------------------------- Y5 scope
P("## 6. Y5 — §9 が名指しした 3 族は s̄=0 にしても閉鎖できないか（私の攻撃の射程）")
P()
P("| §9 の族 | L | h | 腕 | s̄ | se | 上限/門 | 判定 | N_req [年] |")
P("|---|---|---|---|---|---|---|---|---|")
FAMS = [("日次モメンタム（信号 20 日・保有 1 日）", 5760, 288),
        ("日次平均回帰（信号 1 日・保有 1 日）", 288, 288),
        ("週次レジーム（信号 20 日・保有 1 週）", 5760, 1440),
        ("【射程内】速い信号・日足保有", 1, 288),
        ("【射程内】速い信号・週足保有", 1, 1440)]
fam = []
for fname, L, h in FAMS:
    r = run_cell(L, h, "A2", nnull=0, with_nw=(h <= 288))
    if r is None:
        continue
    fam.append((fname, r))
    P("| %s | %d | %d | A2 | %+.4f | %.4f | **%.2f×** | **%s** | %.2f |"
      % (fname, L, h, r["sbar"], r["se"], r["up"] / r["gate"], r["verd"], r["nreq"]))
P()
named = [r for f, r in fam if "射程内" not in f]
y5 = all(r["verd"] != "CLOSED" for r in named) if named else False
P("- **Y5 → %s**（名指しの 3 族が s̄=0 でも CLOSED にならない: %s）"
  % ("**的中**" if y5 else "**外れ**", y5))
P()

# ---------------------------------------------------------------- Y6 帰無の構造的欠陥
P("## 7. Y6 — ★第3波 X6 の較正失敗の原因（巡回シフト帰無は s̄²h² を取り落とす）")
P()
P("T(o) = s̄·R̄ + (1/n)Σ s̃_{t+o}R_t。第1項は**オフセット不変**なので Var_o(T) に寄与しない。")
P()
P("| 腕 | h | s̄ | se_chunk | 帰無 sd | **帰無/se_ch** | 範囲内[0.75,1.33] | 取り落とし分の理論値 |")
P("|---|---|---|---|---|---|---|---|")
y6_c, y6_a = [], []
for aname, arm in ARMS:
    for r in store[arm]:
        if not np.isfinite(r["null_sd"]) or r["null_sd"] == 0:
            continue
        ratio = r["null_sd"] / r["se_ch"]
        ok = 0.75 <= ratio <= 1.33
        theo = np.sqrt(max(1.0 - (r["sbar"] ** 2) * (r["h"] ** 2) /
                           max((r["se_ch"] * np.sqrt(r["n"]) / sig1) ** 2, 1e-12), 0.0))
        (y6_a if arm == "A2" else y6_c).append(ok)
        P("| %s | %d | %+.4f | %.4f | %.4f | **%.2f** | %s | %.2f |"
          % (aname, r["h"], r["sbar"], r["se_ch"], r["null_sd"], ratio, "✓" if ok else "✗", theo))
P()
y6 = (len(y6_c) > 0 and sum(y6_c) / len(y6_c) < 0.5) and (len(y6_a) > 0 and sum(y6_a) / len(y6_a) >= 0.8)
P("- 腕 C（s̄≠0）の範囲内率 **%d/%d**／腕 A（s̄≈0）の範囲内率 **%d/%d**"
  % (sum(y6_c), len(y6_c), sum(y6_a), len(y6_a)))
P("- **Y6 → %s**" % ("**的中**" if y6 else "**部分/外れ**"))
P()

# ---------------------------------------------------------------- Y7 コスト
P("## 8. Y7 — 門を動かす（補遺 C。閉鎖主張への攻撃は門を**下げる**向き）")
P()
P("| 腕 | h | 上限 [bp] | 門 2c | 門 c | **門 0.5c** | 門 0.25c |")
P("|---|---|---|---|---|---|---|")
for aname, arm in ARMS:
    for r in store[arm]:
        if r["h"] not in (144, 288, 576):
            continue
        P("| %s | %d | %+.4f | %s | %s | **%s** | %s |"
          % (aname, r["h"], r["up"],
             "CLOSED" if r["up"] <= 2 * c_oos else "no",
             "CLOSED" if r["up"] <= c_oos else "no",
             "CLOSED" if r["up"] <= 0.5 * c_oos else "no",
             "CLOSED" if r["up"] <= 0.25 * c_oos else "no"))
P()
y7 = A288["up"] <= 0.5 * c_oos
P("- **Y7 → %s**（腕 A・h=288 が 0.5c でも CLOSED: %s）" % ("**的中**" if y7 else "**外れ**", y7))
P()

# ---------------------------------------------------------------- Y8 多重検定
P("## 9. Y8 — 優位は主張しない（多重検定）")
P()
allt = []
sig = []
for aname, arm in ARMS:
    for r in store[arm]:
        t = r["G"] / r["se"] if r["se"] else float("nan")
        allt.append((aname, r["h"], t))
        if r["verd"] == "SIGNAL":
            sig.append((aname, r["h"], t))
m = len(allt) + len(fam)
try:
    from statistics import NormalDist
    crit = NormalDist().inv_cdf(1 - 0.025 / m)
except Exception:
    crit = 3.5
tmax = max(allt, key=lambda a: abs(a[2]) if np.isfinite(a[2]) else -1)
y8 = (len(sig) == 0) and (abs(tmax[2]) < crit)
P("- セル数 m = **%d**／SIGNAL = **%s**／最大 |t| = **%+.2f**（%s・h=%d）／Bonferroni 臨界 **%.3f**"
  % (m, sig or "なし", tmax[2], tmax[0], tmax[1], crit))
P("- **Y8 → %s**" % ("**的中**" if y8 else "**外れ**"))
P()

# ---------------------------------------------------------------- 在での独立確認
P("## 10. 在（2010-2020）での独立確認（符号表 2010-2015 → 評価 2016-2020・門 c_is = %.3f bp）" % c_is)
P()
P("| 腕 | h | 在内 n | s̄ | G | se_chunk | 上限/門 | 判定 |")
P("|---|---|---|---|---|---|---|---|")


def run_is(L_state, h, arm):
    t = np.arange(max(L_state, 1), N - h, dtype=np.int64)
    xs_raw = trail(t, L_state)
    Rf = fwd(t, h)
    y_t = yr[t]
    y_end = yr[np.minimum(t + h, N - 1)]
    mtr = (y_t >= 2010) & (y_end <= 2015)
    mev = (y_t >= 2016) & (y_end <= 2020)
    if mtr.sum() < 1000 or mev.sum() < 100:
        return None
    Rf = Rf - h * (float(np.mean(Rf[mtr])) / h)
    if arm == "A2":
        x = (xs_raw > np.median(xs_raw[mtr])).astype(np.int64)
        ns = 2
    else:
        q = np.quantile(xs_raw[mtr], [1 / 3.0, 2 / 3.0])
        x = np.searchsorted(q, xs_raw, side="right")
        ns = 3
    sgn = np.zeros(ns)
    for s in range(ns):
        sel = mtr & (x == s)
        if sel.sum():
            sgn[s] = 1.0 if Rf[sel].mean() > 0 else -1.0
    wtab = sgn - float(sgn[x[mtr]].mean()) if arm == "Bhedge" else sgn
    wv = wtab[x[mev]]
    z = wv * Rf[mev]
    n = z.size
    Lch = int(max(20 * h, 20000))
    K = n // Lch
    if K < 6:
        Lch = max(n // 8, 1)
        K = n // Lch
    se = float(z[: K * Lch].reshape(K, Lch).mean(axis=1).std(ddof=1) / np.sqrt(K))
    gate = float(np.abs(wv).mean()) * c_is
    return float(z.mean()), se, n, gate, float(wv.mean())


for aname, arm in ARMS:
    for h in (144, 288, 1440):
        o = run_is(1, h, arm)
        if o is None:
            continue
        G, se, n, gate, sb = o
        up = G + Z196 * se
        P("| %s | %d | %d | %+.4f | %+.4f | %.4f | **%.2f×** | %s |"
          % (aname, h, n, sb, G, se, up / gate, "CLOSED" if up <= gate else "UNDECIDED"))
P()

# ---------------------------------------------------------------- 総括
P("## 11. 事前固定の採点と判定")
P()
score = [("Y1", y1), ("Y2", y2), ("Y3", y3), ("Y4", y4), ("Y5", y5), ("Y6", y6), ("Y7", y7), ("Y8", y8)]
for k, v in score:
    P("- **%s**: %s" % (k, "的中" if v else "外れ/部分"))
P()
P("- 的中 **%d / %d**" % (sum(1 for _, v in score if v), len(score)))
fail = (slopes["A2"] >= 0.85) or (A288["up"] / A288["gate"] > 1.0)
P("- **Y9（私の失敗条件）: %s**"
  % ("**発火＝本波も失敗・M1/M2/M5 は 4 波 survived**" if fail
     else "**不発＝ M2（266 年）と §9（永久棄却）の一般形は broken**"))
P()
P("## 12. 走行")
P()
P("- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8184")
lines[-1] = "- 経過 **%.1f s**・M5 scan なし（既存 npz のみ）・seed 8184" % (time.time() - T0)

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
