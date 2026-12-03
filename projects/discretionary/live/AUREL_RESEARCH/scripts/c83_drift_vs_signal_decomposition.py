# -*- coding: utf-8 -*-
"""
c83 — 長地平の G は「優位」か「ロングバイアス × ドリフト」か
AUREL 研究レーン cycle83 / 2026-12-04 / 深化（c82 の最重大の反証への直接の応答）

===============================================================================
事前固定（走る前に書いた。実測前にこの予測を印字する）
===============================================================================

■ 選定理由（なぜこの問いか・backlog との関係）
backlog は「次サイクルは探索（25:21）」だが、情報価値の筆頭は c82 が自分で未解決と書いた
**最重大の反証**:「`上限/門` という物差しが長地平で壊れている。G/門 は h とともに機械的に
上がる（0.04× → 10.87×）のに t は 20 セルで 0.29〜2.36 で h と無相関」。
c82 はこれを「h で変わるのは単位」と読んだ。私はこの読みを疑う。

対立仮説（本サイクルの主仮説）: **G/門 が h で上がるのは単位のせいではなく、G が
「信号の予測力」ではなく「エクスポージャの平均 s̄ × 資産のドリフト」を測っているから。**
  G = E[w·R_h] = s̄·E[R_h] + Cov(w, R_h)
第 1 項（ドリフト項 D_h）は **h に比例して伸びる**（E[R_h] = h·E[r]）が、門 c は h に依らない。
金は外窓 2021-2026H1 で大きく上昇（1800 → 3300 USD 級）しているので、s̄ が 0.1 程度でも
D_288 ≈ 0.1 × 288 × E[r] が c82 の報告値（L=1,h=288 で G=+0.4203 bp・t +2.36）と同桁になる。
**これは c65（TSMOM）で既に起きた失敗と同型**: c65 は「外の戦略 SR +0.55 は分解で Cov +0.009／
ロングバイアス E[x]E[y] +0.169（95%）」と書いた。c81/c82 の地平フロンティアは**同じ分解を
適用していない**（＝本レーンの道具の未再利用。c64 メタ 4「方法論層の write-only 化」の実例）。

■ 機構（経済・なぜ分けなければならないか）
ドリフト項は**信号を一切見なくても取れる**（定数エクスポージャ s̄ でロングするだけ）。
よって信号の価値は「定数エクスポージャ対照に対する増分」= Cov(w,R_h) であって G ではない。
さらに重大: **巡回シフト サロゲート（候補 178）も s̄ と E[R_h] を保存する**ので、その帰無の
中心は 0 ではなく D_h である。t = G/se で 0 を帰無に置く検定は、ドリフト項の分だけ
系統的に有意側に寄る（候補 183「増分と絶対水準を並べる」の兄弟＝帰無中心の問題）。

■ 仮説
H83-A（主）: c81/c82 の長地平セルの G は大部分がドリフト項である。
  予測: L=1 の外窓で h=288・1440 の **ドリフト share D/G ≥ 0.60**。
H83-B: 脱平均した増分 Cov(w,R_h) は全セルで 0 と区別できない（= 信号は長地平でも無価値）。
H83-C: `G/門` の h 依存は Cov 側では消える（= c82 §5 の「単位の問題」という読みの差し替え）。

■ 予測（実測前に固定・P1..P8）
P1: valid 連鎖 = 1165690 本（c78/c81/c82 の再現）。
P2: 外窓の L=1 腕 A の |s̄| は 0.01〜0.25 の範囲（0 でも 1 でもない）。
P3: 外窓 L=1 の h=288 と h=1440 で ドリフト share D/G ≥ 0.60。
P4: 脱平均後、外窓 16 セルで |t_cov| ≥ 2.80（本レーン MDE 規約）のセルは **0 本**、
    |t_cov| ≥ 1.96 は **1 本以下**。
P5: log-log 傾き: 生 G の (|G|+1.96se)/c は h に対し +0.5〜+1.2。
    Cov 側の |Cov|/c は h に対し +0.5 未満（＝門比の増大は生 G 固有）。
P6: c82 の L=1,h=288 外 G = +0.4203 bp を ±25% で再現し、そのセルの D/G ≥ 0.60
    （＝c82 の t +2.36 はドリフト × バイアス）。
P7: w の巡回シフト帰無（50 本・退化オフセット除外＝候補 201）の G の平均は
    **0 でなく D_h** に一致する（|平均 − D| ≤ 1.5 × シフト分布の sd）。
P8: 在窓（2010-2020・中央値を在で取るので構造的に s̄≈0）では |s̄_IS| ≤ 0.02 で
    ドリフト share は 外窓より小さい。

■ 反証条件（これが起きたら H83 は壊れる・c82 の読みが正しい）
- 外窓 L=1,h=288 の D/G < 0.30 かつ |t_cov| ≥ 2.80 → G は本物の予測力でドリフトではない。
- 脱平均後も (|Cov|+1.96se)/c が h で +0.8 以上の傾きで増える → 「単位の問題」が正しい。

■ データ（今あるもののみ・M5 scan なし・新規キャッシュ構築なし）
`data/macro/XAU_m5_close.npz`（bid・完全格子 1728576 本・2010-01..2026-06）のみ。
母数は c78/c81/c82 と同一（ts 差 300 ∧ r≠0 の連鎖）。地平は valid 本数（event time）。

■ 設計
- 腕 A（c82 と同一・本命）: w_t = +1 if trail(t,L) > 在メディアン else −1。
  trail(t,L) = 直近 L 本（t を含む）の r の和 ＝ t で既知。予測対象は t+1..t+h。
- 腕 C（対照・s̄ が大きい側）: w_t = sign(trail(t,L))（脱平均なし素の TSMOM）。
- 格子: L ∈ {1,12,48,288} × h ∈ {12,48,288,1440}（c82 と同一の 16 セル）。
- 窓: しきい値（在メディアン）は**常に 2010-2020 で固定**。
  評価窓 = 在 2010-2020（参照）／外 2021-2026H1（主）／近年 2024-2026H1（補遺 D2）。
- 推定量は**重複**（全 valid 本が 1 賭け。c82 の利得 1/√f を使う）。
  se は**日ブロック bootstrap**（ブロック長 = max(2h, 288) 本・B=400・ブロック和は cumsum で O(1)）。
  Cov 側は同じブロック再標本で mean(wR) − mean(w)·mean(R) を再計算（同一標本なので直接比較可）。
- コスト門 c = 0.16 USD ÷ 評価窓内の価格中央値 [bp]（c78/c79/c81/c82 と同一規約）。
- 判定: upper = 推定 + 1.96·se。 upper ≤ c → CLOSED／推定 − 1.96·se > c → SIGNAL／他 UNDECIDED。
  候補 210 に従い **門/|G| も印字**し、門が |G| の 20% を切るセルでは門基準の判定を書かない。
- 陽性対照は置かない（候補 211: |w|≡1 では δ 注入の回収は代数的に同語反復）。
  代わりに **P7 の帰無中心の実測**（巡回シフト）を較正に使う。

■ 安全
読取りと分析のみ。発注なし。本番ファイル非編集。書込は AUREL_RESEARCH 配下のみ。
"""
import numpy as np
import os
import time

np.random.seed(83)
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NPZ = os.path.join(ROOT, "data", "macro", "XAU_m5_close.npz")
OUT = os.path.join(ROOT, "data", "c83_drift_vs_signal_result.md")

SPREAD_USD = 0.16
IS_LO, IS_HI = 2010, 2020
OOS_LO, OOS_HI = 2021, 2026
REC_LO, REC_HI = 2024, 2026
L_GRID = [1, 12, 48, 288]
H_GRID = [12, 48, 288, 1440]
NBOOT = 400
NSHIFT = 50
Z196 = 1.959964
MDE_K = 2.80

lines = []


def P(s=""):
    print(s)
    lines.append(str(s))


P("# c83 — 長地平の G は優位かロングバイアス×ドリフトか（分解）")
P()
P("走行: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
P()
P("## 0. 事前固定（走る前の予測）")
P()
for k, v in [
    ("P1", "valid 連鎖 = 1165690 本"),
    ("P2", "外 L=1 腕A の |s̄| ∈ [0.01, 0.25]"),
    ("P3", "外 L=1 の h=288/1440 で ドリフト share D/G ≥ 0.60"),
    ("P4", "脱平均後 外 16 セルで |t_cov| ≥ 2.80 が 0 本・≥1.96 が 1 本以下"),
    ("P5", "生 (|G|+1.96se)/c の log-log 傾き +0.5〜+1.2・Cov 側 |Cov|/c は +0.5 未満"),
    ("P6", "c82 の L=1,h=288 外 G=+0.4203 bp を ±25% 再現し D/G ≥ 0.60"),
    ("P7", "w の巡回シフト帰無の G 平均は 0 でなく D_h（|差| ≤ 1.5 sd）"),
    ("P8", "在窓 |s̄_IS| ≤ 0.02 で ドリフト share は外より小"),
]:
    P("- **%s**: %s" % (k, v))
P()

# ------------------------------------------------------------------ 母数
d = np.load(NPZ)
ts = d["ts"].astype(np.int64)
close = d["close"].astype(np.float64)
r_all = np.diff(np.log(close))
dt_all = np.diff(ts)
valid = (dt_all == 300) & (r_all != 0.0)
rv = r_all[valid] * 1e4           # bp
tsv = ts[1:][valid]
pxv = close[1:][valid]
n = rv.size
yr = np.array([time.gmtime(t).tm_year for t in tsv], dtype=np.int32)

P("## 1. 母数（c78/c81/c82 と同一）")
P()
P("- npz 本数 %d / valid 連鎖 **%d 本 = %.2f%%** → P1 %s"
  % (ts.size, n, 100.0 * n / r_all.size,
     "**的中**" if n == 1165690 else "**外れ**"))
P("- 期間 %s .. %s (UTC)" % (time.strftime("%Y-%m-%d", time.gmtime(tsv[0])),
                             time.strftime("%Y-%m-%d", time.gmtime(tsv[-1]))))
sig1 = rv.std(ddof=1)
P("- σ(1 本) = **%.4f bp**・E[r] 全体 %+.5f bp" % (sig1, rv.mean()))

csum = np.concatenate([[0.0], np.cumsum(rv)])   # csum[i] = Σ_{j<i} rv[j]


def window_mask(lo, hi):
    return (yr >= lo) & (yr <= hi)


WINDOWS = [("在 2010-2020", IS_LO, IS_HI),
           ("外 2021-2026H1", OOS_LO, OOS_HI),
           ("近年 2024-2026H1", REC_LO, REC_HI)]

gates = {}
for nm, lo, hi in WINDOWS:
    m = window_mask(lo, hi)
    gates[nm] = SPREAD_USD / np.median(pxv[m]) * 1e4
    P("- 門 c（%s）= **%.3f bp**（価格中央値 %.1f USD・n %d）"
      % (nm, gates[nm], np.median(pxv[m]), int(m.sum())))
P("- E[r] 窓別: " + " / ".join(
    "%s %+.5f bp" % (nm, rv[window_mask(lo, hi)].mean()) for nm, lo, hi in WINDOWS))
P()

# trailing sums: trail(t,L) = Σ_{j=t-L+1..t} rv[j]  (t を含む・t で既知)
IS_MASK = window_mask(IS_LO, IS_HI)


def trail(L):
    tr = np.full(n, np.nan)
    tr[L - 1:] = csum[L:] - csum[: n - L + 1]
    return tr


def fwd(h):
    """R_h(t) = Σ_{j=t+1..t+h} rv[j]。t+h > n-1 は nan。"""
    f = np.full(n, np.nan)
    f[: n - h] = csum[1 + h: n + 1] - csum[1: n - h + 1]
    return f


def blockboot(w, R, blen, nb=NBOOT):
    """ブロック bootstrap。生 G と Cov の se を同一再標本から返す。"""
    m = w.size
    nblk = m // blen
    if nblk < 8:
        return np.nan, np.nan
    wr = (w * R)[: nblk * blen].reshape(nblk, blen)
    ww = w[: nblk * blen].reshape(nblk, blen)
    rr = R[: nblk * blen].reshape(nblk, blen)
    s_wr = wr.sum(axis=1)
    s_w = ww.sum(axis=1)
    s_r = rr.sum(axis=1)
    idx = np.random.randint(0, nblk, size=(nb, nblk))
    N = float(nblk * blen)
    g = s_wr[idx].sum(axis=1) / N
    mw = s_w[idx].sum(axis=1) / N
    mr = s_r[idx].sum(axis=1) / N
    cov = g - mw * mr
    return g.std(ddof=1), cov.std(ddof=1)


def verdict(est, se, c):
    if not np.isfinite(se):
        return "n/a"
    up = est + Z196 * se
    lo = est - Z196 * se
    if up <= c:
        return "CLOSED"
    if lo > c:
        return "SIGNAL"
    return "UNDECIDED"


ROWS = []
for arm in ["A", "C"]:
    for wname, wlo, whi in WINDOWS:
        c = gates[wname]
        emask = window_mask(wlo, whi)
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
                nn = w.size
                if nn < 5000:
                    continue
                sbar = w.mean()
                Rbar = R.mean()
                G = (w * R).mean()
                D = sbar * Rbar
                CV = G - D
                blen = max(2 * h, 288)
                se_g, se_c = blockboot(w, R, blen)
                ROWS.append(dict(arm=arm, win=wname, L=L, h=h, n=nn, sbar=sbar,
                                 Rbar=Rbar, G=G, D=D, CV=CV, se_g=se_g, se_c=se_c,
                                 c=c, share=(D / G if G != 0 else np.nan),
                                 t_g=(G / se_g if se_g else np.nan),
                                 t_c=(CV / se_c if se_c else np.nan)))

# ------------------------------------------------------------------ 表
for arm, title in [("A", "腕 A（c82 本命・w = ±1 by 在メディアン分割）"),
                   ("C", "腕 C（素の TSMOM・w = sign(trail)）")]:
    P("## 2%s. %s" % ("" if arm == "A" else "b", title))
    P()
    for wname, _, _ in WINDOWS:
        rows = [r for r in ROWS if r["arm"] == arm and r["win"] == wname]
        if not rows:
            continue
        P("### %s（門 c = %.3f bp）" % (wname, gates[wname]))
        P()
        P("| L | h | n | s̄ | E[R_h] | G 生 | D=s̄E[R] | Cov | share D/G | t_G | t_Cov | (G+1.96se)/c | (Cov+1.96se)/c | 判定 生 | 判定 Cov | 門/\\|G\\| |")
        P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            P("| %d | %d | %d | %+.4f | %+.3f | %+.4f | %+.4f | %+.4f | %s | %+.2f | %+.2f | %.2f | %.2f | %s | %s | %.2f |"
              % (r["L"], r["h"], r["n"], r["sbar"], r["Rbar"], r["G"], r["D"], r["CV"],
                 ("%.2f" % r["share"]) if np.isfinite(r["share"]) else "n/a",
                 r["t_g"], r["t_c"],
                 (r["G"] + Z196 * r["se_g"]) / r["c"],
                 (r["CV"] + Z196 * r["se_c"]) / r["c"],
                 verdict(r["G"], r["se_g"], r["c"]),
                 verdict(r["CV"], r["se_c"], r["c"]),
                 r["c"] / abs(r["G"]) if r["G"] != 0 else np.nan))
        P()

# ------------------------------------------------------------------ 予測の採点
P("## 3. 事前固定の採点")
P()


def get(arm, win, L, h):
    for r in ROWS:
        if r["arm"] == arm and r["win"] == win and r["L"] == L and r["h"] == h:
            return r
    return None


OW = "外 2021-2026H1"
IW = "在 2010-2020"
RW = "近年 2024-2026H1"

sb = [abs(get("A", OW, 1, h)["sbar"]) for h in H_GRID if get("A", OW, 1, h)]
P("- **P2**: 外 L=1 腕A |s̄| = %s → %s"
  % (", ".join("%.4f" % x for x in sb),
     "**的中**" if all(0.01 <= x <= 0.25 for x in sb) else "**外れ**"))

sh = {h: get("A", OW, 1, h)["share"] for h in [288, 1440] if get("A", OW, 1, h)}
P("- **P3**: 外 L=1 ドリフト share h=288 %.3f／h=1440 %.3f → %s"
  % (sh.get(288, np.nan), sh.get(1440, np.nan),
     "**的中**" if all(v >= 0.60 for v in sh.values()) else "**外れ**"))

oos_rows = [r for r in ROWS if r["arm"] == "A" and r["win"] == OW]
n280 = sum(1 for r in oos_rows if abs(r["t_c"]) >= MDE_K)
n196 = sum(1 for r in oos_rows if abs(r["t_c"]) >= Z196)
P("- **P4**: 外 腕A %d セル中 |t_cov|≥2.80 は **%d 本**・≥1.96 は **%d 本** → %s"
  % (len(oos_rows), n280, n196,
     "**的中**" if (n280 == 0 and n196 <= 1) else "**外れ**"))


def slope(xs, ys):
    xs = np.log(np.asarray(xs, float))
    ys = np.log(np.asarray(ys, float))
    ok = np.isfinite(xs) & np.isfinite(ys)
    if ok.sum() < 3:
        return np.nan
    return np.polyfit(xs[ok], ys[ok], 1)[0]


P()
P("### P5 — 門比の h 依存（腕 A・外窓・L 別の log-log 傾き）")
P()
P("| L | 傾き (G+1.96se)/c | 傾き \\|Cov\\|/c | 傾き \\|G\\|/c |")
P("|---|---|---|---|")
sl_raw, sl_cov = [], []
for L in L_GRID:
    hs, up, cv, gg = [], [], [], []
    for h in H_GRID:
        r = get("A", OW, L, h)
        if r is None or not np.isfinite(r["se_g"]):
            continue
        hs.append(h)
        up.append(max((r["G"] + Z196 * r["se_g"]) / r["c"], 1e-9))
        cv.append(max(abs(r["CV"]) / r["c"], 1e-9))
        gg.append(max(abs(r["G"]) / r["c"], 1e-9))
    s1, s2, s3 = slope(hs, up), slope(hs, cv), slope(hs, gg)
    sl_raw.append(s1)
    sl_cov.append(s2)
    P("| %d | %+.3f | %+.3f | %+.3f |" % (L, s1, s2, s3))
P()
P("- **P5**: 生 傾き %s（予測 +0.5〜+1.2）・Cov 傾き %s（予測 <+0.5）→ %s"
  % (", ".join("%+.2f" % x for x in sl_raw), ", ".join("%+.2f" % x for x in sl_cov),
     "**的中**" if (all(0.5 <= x <= 1.2 for x in sl_raw if np.isfinite(x))
                    and all(x < 0.5 for x in sl_cov if np.isfinite(x))) else "**外れ（部分）**"))

r6 = get("A", OW, 1, 288)
P("- **P6**: 外 L=1,h=288 G = **%+.4f bp**（c82 報告 +0.4203・比 %.3f）・t_G %+.2f・D/G **%.3f** → %s"
  % (r6["G"], r6["G"] / 0.4203, r6["t_g"], r6["share"],
     "**的中**" if (0.75 <= r6["G"] / 0.4203 <= 1.25 and r6["share"] >= 0.60) else "**外れ**"))

si = [abs(get("A", IW, 1, h)["sbar"]) for h in H_GRID if get("A", IW, 1, h)]
P("- **P8**: 在 L=1 |s̄| = %s（≤0.02 予測）・在 share h=288 %.3f vs 外 %.3f → %s"
  % (", ".join("%.4f" % x for x in si), get("A", IW, 1, 288)["share"],
     get("A", OW, 1, 288)["share"],
     "**的中**" if all(x <= 0.02 for x in si) else "**外れ**"))
P()

# ------------------------------------------------------------------ P7 帰無中心
P("## 4. P7 — 巡回シフト帰無の中心は 0 か D か（候補 178/201 の較正）")
P()
P("w を巡回シフト（退化オフセット |o| ≤ max(L,h) と n−|o| ≤ max(L,h) を除外＝候補 201）。")
P("シフトは s̄ と E[R_h] を保存するので、**帰無の中心は 0 ではなく D_h になる**はず。")
P()
P("| L | h | 実測 G | D | シフト帰無 平均 | 同 sd | (平均−D)/sd | (平均−0)/sd |")
P("|---|---|---|---|---|---|---|---|")
for (L, h) in [(1, 288), (1, 1440), (48, 288), (288, 1440)]:
    r = get("A", OW, L, h)
    if r is None:
        continue
    tr = trail(L)
    thr = np.nanmedian(tr[IS_MASK])
    w_all = np.where(tr > thr, 1.0, -1.0)
    w_all[~np.isfinite(tr)] = np.nan
    R_all = fwd(h)
    ok = window_mask(OOS_LO, OOS_HI) & np.isfinite(w_all) & np.isfinite(R_all)
    w = w_all[ok]
    R = R_all[ok]
    m = w.size
    guard = max(L, h)
    gs = []
    for _ in range(NSHIFT):
        o = np.random.randint(guard + 1, m - guard - 1)
        gs.append((np.roll(w, o) * R).mean())
    gs = np.array(gs)
    sd = gs.std(ddof=1)
    P("| %d | %d | %+.4f | %+.4f | %+.4f | %.4f | %+.2f | %+.2f |"
      % (L, h, r["G"], r["D"], gs.mean(), sd,
         (gs.mean() - r["D"]) / sd, gs.mean() / sd))
P()

# ------------------------------------------------------------------ 近年
P("## 5. 近年窓（補遺 D2）— 2024-2026H1")
P()
rr = get("A", RW, 1, 288)
if rr:
    P("- L=1,h=288: G **%+.4f bp**（c82 報告 +0.7625）・D %+.4f・Cov %+.4f・share **%.3f**・t_G %+.2f・t_Cov %+.2f"
      % (rr["G"], rr["D"], rr["CV"], rr["share"], rr["t_g"], rr["t_c"]))
    P("- E[r] 近年 %+.5f bp/本 → h=288 の無条件ドリフト E[R_288] = %+.3f bp（門 %.3f bp の %.2f 倍）"
      % (rv[window_mask(REC_LO, REC_HI)].mean(), rr["Rbar"], gates[RW],
         rr["Rbar"] / gates[RW]))
P()
P("## 6. 走行時間 %.1f s" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n[written] %s" % OUT)
