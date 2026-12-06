"""
c87 — H-A「0.04 bp の床」の直接検定 ＋ 床は bp 単位の人工物かという自己反証
AURELIAN 研究レーン cycle87 / 2026-12-07

========================= 事前固定（憲章 5 条・走る前に宣言）=========================
動機:
  backlog cycle86 の「次の実験 実験1（high・安い・次サイクル第一候補）」をそのまま実行する。
  c86 §8 が出した予想 H-A = 「真 OOS per-bet G ≈ 0.04 bp は賭ける次元の性質ではなく
  5 分格子の離散性/微細構造の性質」。現状の 4 点: US500 自己 +0.0388 / XAU 自己 +0.0371 /
  ペア dy +0.0446 / 片脚 US500 +0.0472（±20%）。

  ★本サイクルは pre-registered な検定（A 部）と、私自身の最強の反証（B 部）を同時に走らせる。

----- A 部: 事前登記どおりの検定（backlog の文言をそのまま使う）-----
  H87-A: 同一レシピ（因果標準化 3 分位 × k=3 の記号表・在で符号固定・真 OOS per-bet）を
         4 次元に当てると、どれも真 OOS G が 0.03〜0.05 bp に収まる。
  次元: (1) XAU 自己  (2) US500 自己  (3) US100 自己【新しい 4 点目・未測定】
        (4) ペア dy = ln P100 − ln P500（c86 の再現）
  反証条件（backlog に事前記載・変更しない）: **どれかが 0.08 bp を超えたら H87-A は破壊**。
  注: backlog の 4 次元目は「XAU×株 条件付き」だったが、これは c79 が同じ道具で測り済み
      （ΔG の上限 ≤ +0.027 bp）で情報が増えない。代わりに **未測定の US100 自己** を
      4 点目に置き、浮いた検出力を B 部に回す（スコープ変更とその理由をここに明記）。

----- B 部: ★最も重大な反証（私が立てる・これが本サイクルの主眼）-----
  H87-B（単位の人工物仮説）: G は **bp という尺度を担った量**である。c78 は
    「記号表 +0.0371 と 線形 1 ラグ +0.0374 が 0.0003 bp 差＝丸ごと c19 の ρ1 平均回帰」
  を見つけている。線形 1 ラグなら恒等式として
        G ≈ |ρ1| · E|r_1|
  が成り立つ。つまり「0.04 bp」は **ρ1（無次元）と E|r_1|（足の大きさ）の積**であり、
  我々の 3 銘柄で G が揃うのは **両者の積がたまたま近い 3 本の楽器を見ているだけ**かもしれない。
  これは「格子の法則」ではなく **我々の標本の偶然**である。

  ★決着のつけ方 = 銘柄を増やすのではなく **足の大きさ（サンプリング格子）を動かす**。
  同一銘柄・同一レシピで 5 分 → 15 分 → 30 分 足に粗くすると E|r_1| は ≈√m 倍になる。
    - H87-A（格子の性質・床は定数）の予測: G は 0.03〜0.05 bp に **留まる**。
    - H87-B（尺度の積）の予測: G は E|r_1| に比例 ≈ ×√m → 0.04 → 0.069 → 0.098 bp。
    - H87-C（微細構造のみ・第 3 の可能性）の予測: 平均回帰は最細格子の人工物なので
      G は粗くすると **減る**（→ 0 に向かう）。
  3 仮説は 30 分足で 0.04 / 0.098 / ≈0 と **量的に分離している**。これは銘柄横断（3 点しかない）
  より強い検定で、しかも **同一系列内**なのでベンダー/配信/格子を共有する交絡が無い。

  ★無次元の主統計（単位問題を回避する唯一の量）:
        eff = G / E|r_1|   （≈ 条件付き平均の rms ÷ 足の大きさ ≒ |ρ1| 級の無次元量）
  H87-A が本当の法則なら eff は √m で **下がる**。H87-B なら eff は **不変**。
  → 報告は G [bp] と eff を必ず並べる（候補 183: 増分と絶対水準を並べる の単位版）。

主統計（1 つに固定）:
  真 OOS per-bet G [bp] = mean( r_{t+1} · sign_IS[x_t] ) · 1e4、日クラスタ se。
  （c78/c79/c86 と完全に同じ推定量・同じ帰無・同じ se ＝ backlog の「同一単位」要求）

走る前に印字する到達可能域（候補 150/167/170/200/221）:
  - 各セルの se と MDE = 2.8·se、および **MDE ÷ 仮説間の予測差（0.058 bp）**。
  - 粗い足では n が 1/m・sd が √m 倍 → se は ≈ m 倍に悪化する（c81 の h 則の格子版）。
    MDE が予測差を超えるセルは **「判定不能」と明記して結論に使わない**（c81 の区分）。
  - コスト門 c（XAU = 0.16 USD / 中央値価格・足を粗くしても **変わらない**）も並べる。
    ＝ もし H87-B が正しいなら「床」は床でなく、門に向かって √Δt で伸びる坂である。

衛生（候補 231・185・c78 §衛生 を継承）:
  - `assert 在 G > 0`（在の符号表を在に当てれば定義上 Σp|μ|>0）＝整列バグの唯一の検出器。
  - 粗い足は「中に閉場 5 分足を 1 本も含まない足」のみ（r5==0 を 1 本でも含む足は捨てる）。
    ＝ 週末・引け・stale 前値埋めの混入を 5 分足のときより厳しく排除する。
  - ペアは **ts 突合**（候補 185: index でなく ts）。両脚とも非 flat の足のみ。
  - 窓: XAU 在 2010-2020 / 外 2021-2026H1。US500・US100・ペアは §6b より 在 2014-2020。
  - 三分位の切り口は **在で固定**し外で再推定しない。因果尺度は |r| EWMA（半減期 = 1 日相当
    = 288/m 本）を **1 本シフト**（厳密に過去）。
  - bid のみ（§1）。開場中はスプレッド固定なので符号は mid と同じ。
"""
import os, sys, time
import numpy as np

t_start = time.time()
np.random.seed(87)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
NSUR = 100
COST_USD = 0.16

LINES = []
def P(s=""):
    print(s); LINES.append(s)


# ------------------------------------------------------------------ helpers
def load_npz(name):
    z = np.load(os.path.join(OUT, "macro", name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def causal_scale_fast(r, valid, halflife):
    """|r| の EWMA（valid のみ・1 本シフト）＝厳密に過去。c78 のループと数値一致。"""
    a = 1.0 - np.exp(-LN2 / halflife)
    idx = np.flatnonzero(valid)
    s = np.full(len(r), np.nan)
    if len(idx) < 3:
        return s
    x = np.abs(r[idx])
    try:
        from scipy.signal import lfilter
        e = lfilter([a], [1.0, -(1.0 - a)], x, zi=np.array([x[0]]))[0]
    except Exception:
        e = np.empty(len(x)); cur = x[0]
        for j in range(len(x)):
            cur = x[0] if j == 0 else cur + a * (x[j] - cur)
            e[j] = cur
    s[idx[1:]] = e[:-1]
    return s


def coarsen(ts5, lc5, m, open5):
    """5 分格子 → m 倍の足。足の中に閉場(前値埋め)5 分足を 1 本も含まない足のみ返す。"""
    n = len(ts5)
    ii = np.arange(m - 1, n, m, dtype=np.int64)          # 足の最終 5 分足の index
    co = np.concatenate([[0], np.cumsum(open5.astype(np.int64))])
    full = (co[ii + 1] - co[ii - m + 1]) == m            # 足が全部 open
    return ts5[ii], lc5[ii], full


def build(ts, lc, open5, m, hl_bars):
    """m 倍足の (ts, r, valid, zr) を返す。valid = 隣接足も含め完全 open ∧ 格子隣接 ∧ r!=0。"""
    tsm, lcm, full = coarsen(ts, lc, m, open5)
    r = np.zeros(len(lcm))
    r[1:] = np.diff(lcm)
    adj = np.zeros(len(tsm), bool)
    adj[1:] = (np.diff(tsm) == 300 * m)
    valid = adj & full & np.concatenate([[False], full[:-1]]) & (r != 0.0)
    sc = causal_scale_fast(r, valid, hl_bars)
    zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
    valid = valid & np.isfinite(zr)
    return tsm, r, valid, zr


def chain_t(valid, k, h):
    v = valid.astype(np.int64)
    c = np.concatenate([[0], np.cumsum(v)])
    t = np.arange(k - 1, len(valid) - h, dtype=np.int64)
    a, b = t - k + 1, t + h
    return t[(c[b + 1] - c[a]) == (b - a + 1)]


def cluster_se(pnl, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(pnl)), len(ud)


def cell(tsm, r, valid, zr, ISm, OSm, k=3, h=1, nsur=0, label=""):
    """共通レシピ: 在で切り口と符号表を固定 → 外で真 OOS per-bet G。"""
    cut = np.quantile(zr[valid & ISm], [1 / 3, 2 / 3])
    b3 = np.full(len(r), -1, np.int64)
    b3[valid] = np.digitize(zr[valid], cut)
    csum = np.concatenate([[0.0], np.cumsum(r)])
    S = 3 ** k

    def samp(mask):
        t = chain_t(valid, k, h)
        t = t[mask[t]]
        xi = np.zeros(len(t), np.int64)
        for j in range(k):
            xi += b3[t - j] * (3 ** j)
        yr = csum[t + h + 1] - csum[t + 1]
        keep = yr != 0.0
        return t[keep], xi[keep], yr[keep]

    t_i, xi_i, yr_i = samp(ISm)
    t_o, xi_o, yr_o = samp(OSm)
    ssum = np.bincount(xi_i, weights=yr_i, minlength=S)
    cnt = np.bincount(xi_i, minlength=S)
    sgn = np.sign(ssum)

    # 在の恒等式（候補 231）＝整列バグの唯一の検出器
    pnl_i = yr_i * sgn[xi_i] * 1e4
    g_is = float(pnl_i.mean())
    assert g_is > 0, f"[{label}] 在 G = {g_is} <= 0 ＝ 整列バグ"
    se_i, _ = cluster_se(pnl_i, tsm[t_i] // 86400)

    pnl_o = yr_o * sgn[xi_o] * 1e4
    g_o = float(pnl_o.mean())
    se_o, nd_o = cluster_se(pnl_o, tsm[t_o] // 86400)

    eabs_i = float(np.mean(np.abs(yr_i)) * 1e4)
    eabs_o = float(np.mean(np.abs(yr_o)) * 1e4)

    # 線形 1 ラグ参照（符号は在で固定・選択バイアスほぼ無し）
    rho_i = float(np.corrcoef(yr_i[:-1], yr_i[1:])[0, 1]) if len(yr_i) > 10 else np.nan
    sl = np.sign(np.corrcoef(zr[valid & ISm][:-1], zr[valid & ISm][1:])[0, 1])
    pnl_lin = yr_o * sl * np.sign(csum[t_o + 1] - csum[t_o]) * 1e4
    g_lin = float(pnl_lin.mean()); se_lin, _ = cluster_se(pnl_lin, tsm[t_o] // 86400)

    zG = np.nan
    if nsur:
        gs = np.empty(nsur)
        shifts = np.random.randint(500, len(yr_i) - 500, size=nsur)
        for j, sh in enumerate(shifts):
            yrr = np.roll(yr_i, shifts[j])
            ss = np.bincount(xi_i, weights=yrr, minlength=S)
            gs[j] = np.abs(ss).sum() / len(yrr) * 1e4
        g_raw = float(np.abs(ssum).sum() / len(yr_i) * 1e4)
        zG = (g_raw - gs.mean()) / gs.std(ddof=1)

    return dict(label=label, n_i=len(yr_i), n_o=len(yr_o), nd_o=nd_o,
                g_is=g_is, se_is=se_i, g=g_o, se=se_o, nd=nd_o,
                eabs_i=eabs_i, eabs_o=eabs_o, eff=g_o / eabs_o, eff_se=se_o / eabs_o,
                rho_i=rho_i, g_lin=g_lin, se_lin=se_lin, zG=zG,
                cut=cut, minc=int(cnt.min()))


P("# c87 — H-A「0.04 bp の床」の直接検定 と 床の単位人工物仮説")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 87  サロゲート {NSUR} 本（巡回シフト）")
P("")

# ------------------------------------------------------------------ load
P("## 0. データ衛生")
SER = {}
for nm, fn in [("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")]:
    ts, cl = load_npz(fn)
    lc = np.log(cl)
    r5 = np.zeros(len(lc)); r5[1:] = np.diff(lc)
    open5 = np.zeros(len(ts), bool)
    open5[1:] = (np.diff(ts) == 300) & (r5[1:] != 0.0)
    SER[nm] = dict(ts=ts, lc=lc, cl=cl, open5=open5)
    P(f"- {nm}: {len(ts)} 本  {np.array(ts[0]).astype('datetime64[s]')} .. "
      f"{np.array(ts[-1]).astype('datetime64[s]')}  open5(連続∧非flat) {100*open5.mean():.2f}%")

# ペア: ts 突合（候補 185）
tc, i1, i5 = np.intersect1d(SER["US100"]["ts"], SER["US500"]["ts"], return_indices=True)
dy = SER["US100"]["lc"][i1] - SER["US500"]["lc"][i5]
open_p = SER["US100"]["open5"][i1] & SER["US500"]["open5"][i5]
openp = np.zeros(len(tc), bool)
openp[1:] = (np.diff(tc) == 300) & open_p[1:]
SER["PAIR"] = dict(ts=tc, lc=dy, cl=None, open5=openp)
P(f"- PAIR(US100/US500 対数比): ts 突合 {len(tc)} 本（US100 {len(i1)} ∩ US500 {len(i5)}）  "
  f"両脚 open5 {100*openp.mean():.2f}%")

med_px = {"in": float(np.median(SER['XAU']['cl'][(SER['XAU']['ts'].astype('datetime64[s]').astype('datetime64[Y]').astype(int)+1970)<=2020])),
          "out": float(np.median(SER['XAU']['cl'][(SER['XAU']['ts'].astype('datetime64[s]').astype('datetime64[Y]').astype(int)+1970)>=2021]))}
C_XAU = {k: COST_USD / v * 1e4 for k, v in med_px.items()}
P(f"- XAU コスト門 c = 0.16 USD → 在 {C_XAU['in']:.3f} bp / 外 {C_XAU['out']:.3f} bp"
  f"  （★足を粗くしても門は変わらない）")
P(f"- US100 片脚 往復スプレッド（c86 実測）c_lb = 1.634 bp / 2 脚 c_est = 3.267 bp")
P("")

WIN = {"XAU": (2010, 2020), "US500": (2014, 2020), "US100": (2014, 2020), "PAIR": (2014, 2020)}
MS = [1, 3, 6]


def masks(tsm, nm):
    y = (tsm.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    lo, hi = WIN[nm]
    return (y >= lo) & (y <= hi), (y >= 2021)


# ------------------------------------------------------------------ pre-print reachable domain
P("## 1. ★走る前の到達可能域（候補 150/167/200/221）— se / MDE / 仮説間の予測差")
P("")
P("仮説の予測（事前固定・この表を見て書き換えない）:")
P("| 足 | m | H87-A 格子の性質 G [bp] | H87-B 尺度の積 G ≈ 0.04·√m | H87-C 微細構造のみ |")
P("|---|---|---|---|---|")
for m in MS:
    P(f"| {5*m} 分 | {m} | 0.030〜0.050 | {0.04*np.sqrt(m):.3f} | < 0.030 で単調減 |")
P("")
P(f"- A と B の予測差: m=3 で {0.04*np.sqrt(3)-0.04:+.3f} bp・m=6 で {0.04*np.sqrt(6)-0.04:+.3f} bp。")
P("- 判定規則（事前）: MDE = 2.8·se が予測差を上回るセルは **判定不能**と書き、結論に使わない（c81 の区分）。")
P("")

CELLS = {}
P("| 次元 | 足 | n 在 | n 外 | 日数 外 | se 外 [bp] | MDE=2.8se | 予測差(B−A) | MDE/予測差 | 判定可 |")
P("|---|---|---|---|---|---|---|---|---|---|")
pre = []
for nm in ["XAU", "US500", "US100", "PAIR"]:
    for m in MS:
        s = SER[nm]
        tsm, r, valid, zr = build(s["ts"], s["lc"], s["open5"], m, 288.0 / m)
        ISm, OSm = masks(tsm, nm)
        if (valid & ISm).sum() < 5000 or (valid & OSm).sum() < 5000:
            continue
        res = cell(tsm, r, valid, zr, ISm, OSm, nsur=(NSUR if m == 1 else 40), label=f"{nm}/m{m}")
        CELLS[(nm, m)] = res
        diff = 0.04 * (np.sqrt(m) - 1.0)
        mde = 2.8 * res["se"]
        ok = "YES" if (m > 1 and mde < diff) else ("—" if m == 1 else "no")
        P(f"| {nm} | {5*m} 分 | {res['n_i']} | {res['n_o']} | {res['nd_o']} | {res['se']:.4f} | "
          f"{mde:.4f} | {diff:+.4f} | {('%.2f' % (mde/diff)) if diff>0 else '—'} | {ok} |")
P("")

# ------------------------------------------------------------------ A part
P("## 2. ★A 部: 事前登記どおりの検定（4 次元・5 分足・同一単位/帰無/se）")
P("")
P("反証条件（backlog 記載・変更なし）: **どれかの 真 OOS G が 0.08 bp を超えたら H87-A は破壊**")
P("")
P("| 次元 | n 外 | 真 OOS G [bp] | 日クラスタ se | t | 95% 上限 | 在 G [bp] | z(G 在・サロゲート) | E\\|r_1\\| 外 [bp] | eff = G/E\\|r\\| |")
P("|---|---|---|---|---|---|---|---|---|---|")
for nm in ["XAU", "US500", "US100", "PAIR"]:
    res = CELLS.get((nm, 1))
    if not res:
        continue
    P(f"| {nm} | {res['n_o']} | **{res['g']:+.4f}** | {res['se']:.4f} | {res['g']/res['se']:+.2f} | "
      f"{res['g']+1.96*res['se']:+.4f} | {res['g_is']:+.4f} | {res['zG']:+.2f} | {res['eabs_o']:.3f} | "
      f"{1e4*res['eff']:.1f}e−4 |")
P("")
gs1 = [CELLS[(nm, 1)]["g"] for nm in ["XAU", "US500", "US100", "PAIR"] if (nm, 1) in CELLS]
P(f"- 4 次元の真 OOS G: min {min(gs1):+.4f} / max {max(gs1):+.4f} bp（広がり {max(gs1)/min(gs1):.2f} 倍）")
P(f"- ★A 部の判定: 事前の反証閾 0.08 bp を超えたセル = "
  f"**{sum(1 for g in gs1 if g > 0.08)} / {len(gs1)}** → "
  f"{'H87-A は A 部では破壊されない（4 点すべて閾以下）' if max(gs1) <= 0.08 else 'H87-A 破壊'}")
P("")

# ------------------------------------------------------------------ B part
P("## 3. ★B 部: 最も重大な反証 — 足の大きさを動かす（同一系列内・交絡なし）")
P("")
P("| 次元 | 足 | n 外 | 真 OOS G [bp] | se | t | E\\|r_1\\| 外 [bp] | eff = G/E\\|r\\| [×1e−4] | G/G(5分) | E\\|r\\|/E\\|r\\|(5分) | eff/eff(5分) |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
summ = {}
for nm in ["XAU", "US500", "US100", "PAIR"]:
    base = CELLS.get((nm, 1))
    if not base:
        continue
    for m in MS:
        res = CELLS.get((nm, m))
        if not res:
            continue
        P(f"| {nm} | {5*m} 分 | {res['n_o']} | **{res['g']:+.4f}** | {res['se']:.4f} | {res['g']/res['se']:+.2f} | "
          f"{res['eabs_o']:.3f} | {1e4*res['eff']:.2f} | {res['g']/base['g']:.2f} | "
          f"{res['eabs_o']/base['eabs_o']:.2f} | {res['eff']/base['eff']:.2f} |")
        summ[(nm, m)] = (res['g'] / base['g'], res['eabs_o'] / base['eabs_o'], res['eff'] / base['eff'])
P("")
P("### 3b. ★3 仮説の採点（m=3 / m=6 の G を予測と突合）")
P("")
P("| 次元 | 足 | 実測 G | H87-A 予測(0.04 定数) | H87-B 予測(0.04√m) | H87-C | A との乖離/se | B との乖離/se | 最も近い |")
P("|---|---|---|---|---|---|---|---|---|")
score = {"A": 0, "B": 0, "C": 0, "none": 0}
for nm in ["XAU", "US500", "US100", "PAIR"]:
    base = CELLS.get((nm, 1))
    if not base:
        continue
    for m in [3, 6]:
        res = CELLS.get((nm, m))
        if not res:
            continue
        pa = base["g"]                      # 格子の性質 = 5 分の値がそのまま
        pb = base["g"] * np.sqrt(m)         # 尺度の積
        da = (res["g"] - pa) / res["se"]
        db = (res["g"] - pb) / res["se"]
        if res["g"] < pa - 2.8 * res["se"]:
            best = "C(減る)"; score["C"] += 1
        elif abs(da) <= abs(db):
            best = "A"; score["A" if abs(da) < 2.8 else "none"] += 1
        else:
            best = "B"; score["B" if abs(db) < 2.8 else "none"] += 1
        P(f"| {nm} | {5*m} 分 | {res['g']:+.4f} | {pa:+.4f} | {pb:+.4f} | <{pa:.4f} | "
          f"{da:+.2f} | {db:+.2f} | **{best}** |")
P("")
P(f"- 採点（最も近い仮説の票数）: A {score['A']} / B {score['B']} / C {score['C']} / どちらにも遠い {score['none']}")
P("")

# ------------------------------------------------------------------ linear identity check
P("## 4. 線形 1 ラグ恒等式（c78 の『丸ごと ρ1 平均回帰』の格子依存）")
P("")
P("| 次元 | 足 | ρ1 在 | 記号表 G 外 | 線形 1 ラグ G 外 | 差 | |ρ1|·E\\|r\\| 外（恒等式の予測） |")
P("|---|---|---|---|---|---|---|")
for nm in ["XAU", "US500", "US100", "PAIR"]:
    for m in MS:
        res = CELLS.get((nm, m))
        if not res:
            continue
        pred = abs(res["rho_i"]) * res["eabs_o"]
        P(f"| {nm} | {5*m} 分 | {res['rho_i']:+.5f} | {res['g']:+.4f} | {res['g_lin']:+.4f} | "
          f"{res['g']-res['g_lin']:+.4f} | {pred:.4f} |")
P("")

# ------------------------------------------------------------------ economics
P("## 5. 経済（門は足と無関係に固定）— 『床』か『坂』か")
P("")
P("| 次元 | 足 | G 外 [bp] | 95% 上限 | 門 c [bp] | 上限/門 | G が門に届く足（G∝√Δt 外挿） |")
P("|---|---|---|---|---|---|---|")
for nm in ["XAU", "US500", "US100", "PAIR"]:
    c = C_XAU["out"] if nm == "XAU" else (1.634 if nm in ("US500", "US100") else 1.634)
    base = CELLS.get((nm, 1))
    for m in MS:
        res = CELLS.get((nm, m))
        if not res:
            continue
        hi = res["g"] + 1.96 * res["se"]
        need_m = (c / res["g"]) ** 2 * m if res["g"] > 0 else np.nan
        P(f"| {nm} | {5*m} 分 | {res['g']:+.4f} | {hi:+.4f} | {c:.3f} | {hi/c:.4f} | "
          f"{5*need_m:,.0f} 分 ≈ {5*need_m/1440:,.1f} 日 |")
P("")
P("- 注: この外挿は c81（per-bet の se は地平に線形 → N_req ∝ h²）と突合して読む。")
P("  G が √Δt で伸びても se も ≈Δt で伸びるので、**門に届く足では標本が足りない**という")
P("  予測が立つ。その検算 = §1 の se 列（m で何倍になったか）。")
P("")
P("| 次元 | se(5分) | se(15分) | 倍率 | se(30分) | 倍率 | √m 則 | m 則 |")
P("|---|---|---|---|---|---|---|---|")
for nm in ["XAU", "US500", "US100", "PAIR"]:
    b = CELLS.get((nm, 1))
    if not b:
        continue
    a3 = CELLS.get((nm, 3)); a6 = CELLS.get((nm, 6))
    if not (a3 and a6):
        continue
    P(f"| {nm} | {b['se']:.4f} | {a3['se']:.4f} | {a3['se']/b['se']:.2f} | {a6['se']:.4f} | "
      f"{a6['se']/b['se']:.2f} | 1.73/2.45 | 3.00/6.00 |")
P("")
P(f"所要 {time.time()-t_start:.1f} s")

with open(os.path.join(OUT, "c87_floor_law_barscale.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c87_floor_law_barscale.md")
