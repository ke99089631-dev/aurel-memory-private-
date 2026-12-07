"""
refute_c87a — cycle87（「0.04 bp の床」H87-A ＋ B 部の必要 t1 閉形式）を壊しにいく
AUREL 反証レーン / 2026-12-07  （読取り・分析のみ。書込は AUREL_RESEARCH 配下のみ）

========================= 事前固定（走る前に宣言・結果を見て書き換えない）=========================
標的（c87 findings 2026-12-07 より逐語）:
  T-1 再現: 4 次元 m=1 の 真 OOS G / se / t / n を独立実装で再現できるか。
            c87 公表値 XAU +0.0383(se .0105, n 373559) / US500 +0.0380(.0103, 350450)
                       US100 +0.0258(.0138, 368341) / PAIR +0.0475(.0060, 348293)
            合否: G の差 ≤ 0.002 bp かつ n 完全一致 なら再現。

  T-2 ★A 部の「生存」は f=1 に固定した結果にすぎない（最有力の攻撃）:
      c87 §1 は「反証条件 0.08 bp を超えたセル 0/4 → H87-A は破壊されない」と書いた。
      だが同日 03:58 の refute_c86（同じ findings ファイル内）は **同じ H-A の同じ 0.08 閾を
      f=0.1（|dy|≥Q90）で G +0.0802・step-down 調整 p 0.042 で既に超えて「破壊」と記録**している。
      c87 はこれを引用も反駁もせず f=1 だけで走った。
      予測（反証側）: f を動かす自由度は PAIR 固有ではなく、**レシピの自由度**である。
      検定: 6 次元 × f∈{1.0, 0.5, 0.2, 0.1, 0.05}（|zr_t| の 在固定 分位で選択・因果・先読み無し）
            → max 真 OOS G を **日単位 符号反転 step-down max-T（k=4000）** で閉じる。
      合否（事前）: 調整 p < 0.05 で 0.08 bp を超えるセルが 1 つ以上 → **H87-A は破壊**（c87 の判定を覆す）。
                    超えなければ T-2 は私の負け。

  T-3 ★「床は 5 分格子の性質」は同一格子の断面を広げると持つか:
      c87 §6 は自分で「独立な観測は実質 2」と書いた。ならば **同じ 5 分格子・同じ 3 銘柄から
      作れる 6 次元**（自己 3 本 ＋ ペア 3 本）で測り直せる。格子の性質なら 6 点は 1 点に集まる。
      主統計: 6 点の Cochran Q・I²・**次元間 sd τ の 95% 上限**（Q-profile）。
      合否（事前）: τ の 95% 上限 ≥ 0.02 bp（= c87 が主張する帯 0.03〜0.05 の幅）なら
                    「4/4 が帯内」は**定数性の証拠にならない**（検出力ゼロ）＝ T-3 破壊成立。
                    τ 上限 < 0.02 bp なら床は定数として支持され私の負け。

  T-4 ★c87 §8 実験①（次サイクル第一候補・high）は走る前に死んでいる（最重要）:
      c87 §8① 逐語: 「同じ 5 分足のまま、k 本の重複しない連続賭けを 1 本に合成すると
      E|r| は √k 倍・se は √k 倍（m 軸と違い n は落ちない）→ 必要 t1 が 11.5 から大幅に下がる可能性」
      反証側の主張 A（算術）: 重複しない k 本を 1 本に合成すれば観測数は **n/k**（n は落ちる）。
      反証側の主張 B（恒等式）: 束の平均 = k·G1（√k ではない）・束の sd = √k·s1
            → se = √k·s1/√(n/k) = k·se1 → **t は k に不変**。
      反証側の主張 C（決定的）: H87-A も H87-B も「束ねる」という会計操作に対して
            **同じ値 k·G1 を予測する**（束ね方はデータ生成過程を変えない）→ 予測差 Δ = 0
            → 必要 t1 = 2.8·se_k/Δ = **∞** ＝ この軸は検出力が低いのではなく**存在しない**。
      検定: 実データの 外 per-bet pnl を k=1..12 の連続ブロックに束ね、
            G_k/G_1、se_k/se_1、t_k/t_1 を印字。
      合否（事前）: |t_k/t_1 − 1| < 0.05 が k=2..12 で成立 → **§8① は零情報と確定（T-4 破壊成立）**。
                    どこかで t_k/t_1 > 1.5 に伸びれば §8① には意味があり私の負け。

  T-5 B 部の閉形式の監査（破壊を狙うが、強化で終わる可能性を事前に認める）:
      c87 §3: 必要 t1 = 2.8·m/((√m−1)) → 11.47(m=3)/11.59(m=6)/13.64(m=12)/50.5(m=288)
              「必要 t1 は m にほぼ依存しない（11.5〜13.6）＝ 逃げ道が無い」
      検定: (a) 閉形式を再計算し **m 上の最小値とその argmin** を出す（c87 は格子点しか見ていない）。
            (b) se_m/se_1 の **実測**（c87 §3 の表）を使った必要 t1 を出す。
      合否: argmin の必要 t1 < 我々の最良 t1（PAIR 7.95）なら c87 の「逃げ道無し」は破壊。
            そうでなければ c87 の結論は**強化**（＝私の負け・正直に書く）。

主統計は c87 と完全同一（因果標準化 3 分位 × k=3 記号表・在で符号固定・外で真 OOS per-bet G [bp]・
日クラスタ se）。helper は c87 のコードを逐語で複製し、独立実装ではなく「同一レシピ」を保証する。
新規 M5 scan は一切しない（既存 npz キャッシュのみ）。
"""
import os, time
import numpy as np

t_start = time.time()
np.random.seed(8701)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
NFLIP = 4000

LINES = []
def P(s=""):
    print(s); LINES.append(s)

# chi2 critical values (df -> {q: value}) ハードコード（scipy 依存を避ける）
CHI2 = {3: {0.025: 0.2158, 0.975: 9.3484, 0.95: 7.8147},
        5: {0.025: 0.8312, 0.975: 12.8325, 0.95: 11.0705}}


# ------------------------------------------------------------------ helpers（c87 と逐語同一）
def load_npz(name):
    z = np.load(os.path.join(OUT, "macro", name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def causal_scale_fast(r, valid, halflife):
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
    n = len(ts5)
    ii = np.arange(m - 1, n, m, dtype=np.int64)
    co = np.concatenate([[0], np.cumsum(open5.astype(np.int64))])
    full = (co[ii + 1] - co[ii - m + 1]) == m
    return ts5[ii], lc5[ii], full


def build(ts, lc, open5, m, hl_bars):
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


def cell_full(tsm, r, valid, zr, ISm, OSm, k=3, h=1, label=""):
    """c87 の cell() と同一。加えて 外 per-bet pnl / 日 / |zr_t| を返す（T-2/T-4 用）。"""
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
    sgn = np.sign(ssum)

    pnl_i = yr_i * sgn[xi_i] * 1e4
    g_is = float(pnl_i.mean())
    assert g_is > 0, f"[{label}] 在 G = {g_is} <= 0 ＝ 整列バグ"

    pnl_o = yr_o * sgn[xi_o] * 1e4
    g_o = float(pnl_o.mean())
    day_o = tsm[t_o] // 86400
    se_o, nd_o = cluster_se(pnl_o, day_o)

    return dict(label=label, n_i=len(yr_i), n_o=len(yr_o), nd_o=nd_o,
                g_is=g_is, g=g_o, se=se_o,
                eabs_o=float(np.mean(np.abs(yr_o)) * 1e4),
                pnl_o=pnl_o, day_o=day_o,
                azr_o=np.abs(zr[t_o]), azr_i=np.abs(zr[t_i]))


P("# refute_c87a — cycle87「0.04 bp の床」と B 部閉形式への 5 本の攻撃")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 8701  符号反転 {NFLIP} 本")
P("")

# ------------------------------------------------------------------ load
SER = {}
for nm, fn in [("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")]:
    ts, cl = load_npz(fn)
    lc = np.log(cl)
    r5 = np.zeros(len(lc)); r5[1:] = np.diff(lc)
    open5 = np.zeros(len(ts), bool)
    open5[1:] = (np.diff(ts) == 300) & (r5[1:] != 0.0)
    SER[nm] = dict(ts=ts, lc=lc, open5=open5)

def mk_pair(a, b, nm):
    tc, ia, ib = np.intersect1d(SER[a]["ts"], SER[b]["ts"], return_indices=True)
    dy = SER[a]["lc"][ia] - SER[b]["lc"][ib]
    both = SER[a]["open5"][ia] & SER[b]["open5"][ib]
    op = np.zeros(len(tc), bool)
    op[1:] = (np.diff(tc) == 300) & both[1:]
    SER[nm] = dict(ts=tc, lc=dy, open5=op)

mk_pair("US100", "US500", "PAIR")             # c87 の 4 点目（再現対象）
mk_pair("XAU", "US500", "P_XAU_500")          # ★新しい同一格子の次元
mk_pair("XAU", "US100", "P_XAU_100")          # ★新しい同一格子の次元

WIN = {"XAU": (2010, 2020), "US500": (2014, 2020), "US100": (2014, 2020),
       "PAIR": (2014, 2020), "P_XAU_500": (2014, 2020), "P_XAU_100": (2014, 2020)}
DIMS6 = ["XAU", "US500", "US100", "PAIR", "P_XAU_500", "P_XAU_100"]
DIMS4 = ["XAU", "US500", "US100", "PAIR"]

def masks(tsm, nm):
    y = (tsm.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    lo, hi = WIN[nm]
    return (y >= lo) & (y <= hi), (y >= 2021)

C = {}
for nm in DIMS6:
    s = SER[nm]
    tsm, r, valid, zr = build(s["ts"], s["lc"], s["open5"], 1, 288.0)
    ISm, OSm = masks(tsm, nm)
    C[nm] = cell_full(tsm, r, valid, zr, ISm, OSm, label=nm)

# ================================================================== T-1
P("## T-1 再現（c87 の 4 次元 m=1）")
P("")
P("| 次元 | c87 G | 本稿 G | 差 | c87 se | 本稿 se | c87 n 外 | 本稿 n 外 | n 一致 |")
P("|---|---|---|---|---|---|---|---|---|")
C87 = {"XAU": (0.0383, 0.0105, 373559), "US500": (0.0380, 0.0103, 350450),
       "US100": (0.0258, 0.0138, 368341), "PAIR": (0.0475, 0.0060, 348293)}
rep_ok = True
for nm in DIMS4:
    g0, s0, n0 = C87[nm]; c = C[nm]
    d = c["g"] - g0
    ok = (abs(d) <= 0.002) and (c["n_o"] == n0)
    rep_ok &= ok
    P(f"| {nm} | {g0:+.4f} | {c['g']:+.4f} | {d:+.4f} | {s0:.4f} | {c['se']:.4f} | "
      f"{n0} | {c['n_o']} | {'YES' if c['n_o']==n0 else 'NO'} |")
P("")
P(f"- **T-1 判定: {'再現成功（4/4）' if rep_ok else '再現に差あり（下表参照）'}**")
P("")

# ================================================================== T-3
P("## T-3 「床は格子の性質」を同一 5 分格子の 6 次元で検定（Cochran Q / τ 上限）")
P("")
P("| 次元 | 構成 | n 外 | 真 OOS G [bp] | se | t | E\\|r_1\\| [bp] | 在 G |")
P("|---|---|---|---|---|---|---|---|")
MK = {"XAU": "自己", "US500": "自己", "US100": "自己", "PAIR": "ln100−ln500（c87）",
      "P_XAU_500": "lnXAU−ln500（新）", "P_XAU_100": "lnXAU−ln100（新）"}
for nm in DIMS6:
    c = C[nm]
    P(f"| {nm} | {MK[nm]} | {c['n_o']} | **{c['g']:+.4f}** | {c['se']:.4f} | {c['g']/c['se']:+.2f} | "
      f"{c['eabs_o']:.3f} | {c['g_is']:+.4f} |")
P("")

def hetero(names):
    g = np.array([C[n]["g"] for n in names])
    s = np.array([C[n]["se"] for n in names])
    w = 1.0 / s ** 2
    gbar = (w * g).sum() / w.sum()
    Q = float((w * (g - gbar) ** 2).sum())
    df = len(g) - 1
    I2 = max(0.0, (Q - df) / Q) * 100 if Q > 0 else 0.0
    # Q-profile: tau^2 の 95% 上限 = 一般化 Q が chi2_{0.025,df} に落ちる tau^2
    grid = np.concatenate([[0.0], np.exp(np.linspace(np.log(1e-8), np.log(1.0), 20000))])
    lo_c = CHI2[df][0.025]
    tau_u = 0.0
    for t2 in grid:
        ww = 1.0 / (s ** 2 + t2)
        gb = (ww * g).sum() / ww.sum()
        Qg = (ww * (g - gb) ** 2).sum()
        if Qg >= lo_c:
            tau_u = t2
        else:
            break
    return g, s, gbar, Q, df, I2, np.sqrt(tau_u)

P("| 族 | k | 加重平均 G | min..max | 広がり | Cochran Q | df | p 判定 | I² | **τ 95% 上限 [bp]** |")
P("|---|---|---|---|---|---|---|---|---|---|")
HET = {}
for tag, names in [("c87 の 4 次元", DIMS4), ("同一格子 6 次元", DIMS6)]:
    g, s, gbar, Q, df, I2, tau_u = hetero(names)
    HET[tag] = (g, s, gbar, Q, df, I2, tau_u)
    pj = "Q > chi2_.95 ＝ 不均一" if Q > CHI2[df][0.95] else "Q <= chi2_.95 ＝ 不均一は検出されず"
    P(f"| {tag} | {len(g)} | {gbar:+.4f} | {g.min():+.4f}..{g.max():+.4f} | {g.max()/g.min():.2f} 倍 | "
      f"{Q:.2f} | {df} | {pj} | {I2:.0f}% | **{tau_u:.4f}** |")
P("")
tau4 = HET["c87 の 4 次元"][6]; tau6 = HET["同一格子 6 次元"][6]
P(f"- 事前の合否: τ 95% 上限 ≥ 0.02 bp なら「4/4 が帯内」は定数性の証拠にならない。")
P(f"  → 4 次元 τ 上限 **{tau4:.4f} bp**（帯幅 0.02 の **{tau4/0.02:.2f} 倍**）/ "
  f"6 次元 τ 上限 **{tau6:.4f} bp**（**{tau6/0.02:.2f} 倍**）")
P(f"- **T-3 判定: {'破壊成立' if max(tau4,tau6) >= 0.02 else '私の負け（床は定数として支持）'}**")
P("")

# ================================================================== T-2
P("## T-2 ★A 部の「0/4 が閾超え」は f=1 に固定した結果か（f 軸 × 6 次元 × step-down max-T）")
P("")
FS = [1.00, 0.50, 0.20, 0.10, 0.05]
P("選択は **|zr_t| ≥ 在固定分位**（zr は 1 本シフト EWMA で標準化＝厳密に過去・先読み無し）。")
P("符号表は c87 と同じ **全 在** で固定（f の効果を符号表の雑音から分離するため）。")
P("")
# 全次元の日の和集合インデックス（符号反転をセル間で共有＝依存を保存）
alldays = np.unique(np.concatenate([C[nm]["day_o"] for nm in DIMS6]))
D2I = {d: i for i, d in enumerate(alldays)}
flips = np.random.choice(np.array([-1.0, 1.0]), size=(NFLIP, len(alldays)))

cells = []
P("| 次元 | f | 閾 \\|zr\\| | n 外 | 真 OOS G [bp] | se | t | 95% 上限 | >0.08? |")
P("|---|---|---|---|---|---|---|---|---|")
for nm in DIMS6:
    c = C[nm]
    for f in FS:
        thr = np.quantile(c["azr_i"], 1.0 - f) if f < 1.0 else -np.inf
        sel = c["azr_o"] >= thr
        if sel.sum() < 2000:
            continue
        pnl = c["pnl_o"][sel]; day = c["day_o"][sel]
        g = float(pnl.mean()); se, nd = cluster_se(pnl, day)
        if se <= 0:
            continue
        di = np.array([D2I[d] for d in np.unique(day)])
        _, dc = np.unique(day, return_inverse=True)
        dsum = np.bincount(dc, weights=pnl, minlength=len(di))
        cells.append(dict(nm=nm, f=f, thr=thr, n=len(pnl), g=g, se=se, t=g/se,
                          di=di, dsum=dsum, nobs=len(pnl)))
        P(f"| {nm} | {f:.2f} | {thr if f<1 else 0:.3f} | {len(pnl)} | **{g:+.4f}** | {se:.4f} | "
          f"{g/se:+.2f} | {g+1.96*se:+.4f} | {'**YES**' if g > 0.08 else 'no'} |")
P("")

# step-down max-T（日単位 符号反転・G そのものを統計量にする＝閾 0.08 bp は水準の主張）
P("### T-2b 多重検定: 日単位 符号反転 step-down max-T（統計量 = t、族 = 上表の全セル）")
P("")
obs_t = np.array([x["t"] for x in cells])
nullT = np.empty((NFLIP, len(cells)))
for j, x in enumerate(cells):
    fl = flips[:, x["di"]]                                  # (NFLIP, n_days_cell)
    gb = (fl * x["dsum"][None, :]).sum(1) / x["nobs"]
    # se は符号反転で不変（日の和の二乗和は符号に依らない・中心化のみ微差）
    nullT[:, j] = gb / x["se"]
order = np.argsort(-obs_t)
adj = np.empty(len(cells))
remaining = list(order)
prev = 0.0
for rank, j in enumerate(order):
    sub = remaining[rank:]
    mx = nullT[:, sub].max(1)
    p = float((mx >= obs_t[j]).mean())
    prev = max(prev, p)
    adj[j] = prev
P("| 次元 | f | G [bp] | t | 単独 p（反転） | **step-down 調整 p** | G>0.08 かつ p<0.05 |")
P("|---|---|---|---|---|---|---|")
broke = []
for j in order:
    x = cells[j]
    p_raw = float((nullT[:, j] >= obs_t[j]).mean())
    hit = (x["g"] > 0.08) and (adj[j] < 0.05)
    if hit:
        broke.append(x)
    if x["f"] < 1.0 and x["g"] > 0.05 or x["f"] == 1.0:
        P(f"| {x['nm']} | {x['f']:.2f} | {x['g']:+.4f} | {x['t']:+.2f} | {p_raw:.4f} | "
          f"**{adj[j]:.4f}** | {'**YES ← 反証条件を満たす**' if hit else 'no'} |")
P("")
P(f"- 族のセル数 {len(cells)}・0.08 bp を超えたセル **{sum(1 for x in cells if x['g']>0.08)}**・"
  f"うち調整 p<0.05 **{len(broke)}**")
P(f"- **T-2 判定: {'破壊成立（c87 の 0/4 は f=1 固定の産物）' if broke else '私の負け（f を動かしても閾に届かない）'}**")
if broke:
    for x in broke:
        P(f"  - {x['nm']} f={x['f']:.2f}: G {x['g']:+.4f} bp (t {x['t']:+.2f})")
P("")

# ================================================================== T-4
P("## T-4 ★c87 §8 実験①（賭けの束ね方軸）は零情報か — 実データで束ねる")
P("")
P("c87 §8① の前提「se は √k 倍・**n は落ちない**」を実データで検算する。")
P("")
P("| 次元 | k | n（束の数） | G_k [bp] | G_k/G_1 | se_k | se_k/se_1 | t_k | **t_k/t_1** |")
P("|---|---|---|---|---|---|---|---|---|")
KS = [1, 2, 3, 6, 12]
tratio = []
for nm in ["XAU", "PAIR"]:
    c = C[nm]
    pnl = c["pnl_o"]; day = c["day_o"]
    g1 = float(pnl.mean()); se1, _ = cluster_se(pnl, day); t1 = g1 / se1
    for k in KS:
        nb = len(pnl) // k
        B = pnl[:nb * k].reshape(nb, k).sum(1)                   # 重複しない連続 k 本の合成
        Bd = day[:nb * k].reshape(nb, k)[:, 0]                   # 束の日 = 先頭の日
        g = float(B.mean()); se, _ = cluster_se(B, Bd); t = g / se
        if k > 1:
            tratio.append(abs(t / t1 - 1.0))
        P(f"| {nm} | {k} | {nb} | {g:+.4f} | {g/g1:.3f} | {se:.4f} | {se/se1:.3f} | {t:+.3f} | "
          f"**{t/t1:.4f}** |")
P("")
mx_dev = max(tratio) if tratio else np.nan
P(f"- 事前の合否: k=2..12 で |t_k/t_1 − 1| < 0.05 なら §8① は零情報。実測の最大乖離 **{mx_dev:.4f}**")
P(f"- 観測: **G_k/G_1 = k**（√k ではない）・**se_k/se_1 = k**・**n は 1/k に落ちる**")
P(f"  → c87 §8① の 3 つの前提（√k 倍の se・n 不変・必要 t1 が下がる）は **3/3 とも誤り**")
P(f"- **T-4 判定: {'破壊成立（§8① は走る価値ゼロ）' if mx_dev < 0.05 else '私の負け（束ねで t が動く）'}**")
P("")
P("### T-4b なぜ恒等式になるか（日クラスタ se の下では厳密）")
P("- 日でクラスタした se の分子は **日ごとの pnl 和の二乗和**。束ねても日内の和は変わらない")
P("  （束が日を跨がない限り）→ 分子不変・分母 n→n/k ⇒ se_k = k·se_1。平均も k 倍。")
P("- よって **t は束ね方に厳密に不変**。H87-A も H87-B も同じ k·G_1 を予測するので")
P("  **予測差 Δ = 0 → 必要 t1 = 2.8·se_k/Δ = ∞**。検出力不足ではなく **軸が存在しない**。")
P("")

# ================================================================== T-5
P("## T-5 B 部の閉形式の監査（必要 t1 = 2.8·m/(√m−1)）")
P("")
def need_t1(m, se_ratio=None):
    sr = m if se_ratio is None else se_ratio
    return 2.8 * sr / (np.sqrt(m) - 1.0)

P("| m | 足 | c87 の必要 t1 | 本稿の再計算 | 一致 |")
P("|---|---|---|---|---|")
for m, c87v in [(3, 11.47), (6, 11.59), (12, 13.64), (288, 50.5)]:
    v = need_t1(m)
    P(f"| {m} | {5*m} 分 | {c87v} | {v:.2f} | {'YES' if abs(v-c87v) < 0.05 else 'NO'} |")
P("")
mm = np.arange(2, 400)
nt = need_t1(mm)
jm = int(np.argmin(nt))
P(f"- ★c87 は格子点（m=3,6,12,288）しか見ていない。連続最小化すると **argmin m = {mm[jm]}"
  f"（{5*mm[jm]} 分足）で必要 t1 = {nt[jm]:.2f}**（解析解: d/dm で u=√m=2 ⇒ m=4・2.8·4/1 = 11.2）")
P(f"- 我々の最良の基礎 t1 = PAIR の {C['PAIR']['g']/C['PAIR']['se']:+.2f}。最小の必要 t1 "
  f"{nt[jm]:.2f} にも **{nt[jm]/(C['PAIR']['g']/C['PAIR']['se']):.2f} 倍 足りない**。")
P("")
P("### T-5b 実測 se 比を使うと必要 t1 はもっと厳しい（c87 §3 の実測列）")
P("")
P("| 次元 | m | 則 se 比 (=m) | 実測 se 比 | 則の必要 t1 | **実測の必要 t1** |")
P("|---|---|---|---|---|---|")
OBS_SR = {("XAU", 3): 3.42, ("XAU", 6): 7.86, ("US500", 3): 3.41, ("US500", 6): 3.89,
          ("PAIR", 3): 1.76, ("PAIR", 6): 1.86}
for (nm, m), sr in OBS_SR.items():
    P(f"| {nm} | {m} | {m}.00 | {sr:.2f} | {need_t1(m):.2f} | **{need_t1(m, sr):.2f}** |")
P("")
P("- XAU/US500 は実測 se 比が則より**悪い**（3.42>3.00・7.86>6.00）→ 必要 t1 は 11.5 より**上**。")
P("- PAIR だけ実測 se 比が則より良く（1.76<3.00）必要 t1 = "
  f"{need_t1(3,1.76):.2f} まで下がるが、PAIR の基礎 t1 "
  f"{C['PAIR']['g']/C['PAIR']['se']:.2f} でも**まだ届かない**。")
P(f"- **T-5 判定: 私の負け（c87 の『足の粗さ軸に逃げ道なし』は正しい・最小 11.2 でも 1.4 倍不足）**")
P("")

P(f"所要 {time.time()-t_start:.1f} s")
with open(os.path.join(OUT, "refute_c87a_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c87a_result.md")
