# -*- coding: utf-8 -*-
"""
[研究レーン cycle75 2026-12-01] 【深化】「レンジ端の壁」効果の時代減衰は regime か **組成**か
            — 無次元の客観状態 u = 壁距離 ÷ 直近 6h レンジ で層化して c73 の near 効果を解剖する

== 選定理由（backlog 617・c73 の筆頭 = 探索:深化 22:16 → 深化） ==
c73 は双子（無作為足 × 継承幾何・31 万本）で「目標壁が偶然 直近 6h 極値に乗った群」の
Δx = x(near) − x(far) を 在 2010-20 **−0.99 pp (t −2.89)** ／ 外 2021-26H1 **+0.19 (t +0.42)** と測り、
事前固定 FAIL（内部点プラセボと同大）と報告した。backlog 617 がこの「在にあって外で消えた」側を
**本レーンで 7 度目の ㊶ 型**として立てた問い: これは時代（regime）なのか、それとも
**測っている群の組成が変わっただけ**なのか。

== 本サイクルの新しい点（AI らしい問い・方法論に跳ね返る） ==
near の定義 |T_tw − Hx| ≤ 0.25·risk は「壁が直近レンジの端に落ちる」こと。
ところが壁距離 b·risk と直近 6h レンジ幅 R6 = Hx − Lx の比
    **u = b·risk / R6（無次元・建玉足で既知・暦と無関係な客観状態）**
が大きい本は、壁がレンジの外に出るので **構造上 near になれない**。
つまり near−far の対比は最初から u と機械的に絡んでいる。
c72 は「近年の T 距離が 0.96 → 1.66 risk に拡大」と記録している ＝ **u の分布が時代とともに動いた**疑い。
→ もし Δx の時代減衰が u の組成で説明されるなら、
  (1) c72/c73 の水準系の near−far 対比は **u の交絡**を含む（遡及訂正）
  (2) 本レーンが 7 回繰り返した「在であって外で消える」の少なくとも 1 例は
      市場の変化でなく **我々の測る群の幾何組成の変化**＝研究方法の穴。
補遺 D2 厳守: 判定は 16 年一括の平均 R ではなく **幾何・構造の帰無**（組成 vs 層内）と
**客観レジーム（u 中位分割・R6 bp 三分位）で切った窓**で行う。16 年一括の θ を edge の結論に流用しない。

== 事前固定（この docstring を書いてから数字を見る・憲章 5 条） ==
データ（既存キャッシュのみ・**M5 scan 禁止**・MT5 無し・外部通信無し）:
  data/refute_c4_scan_paths_2010_2026.json（19404 本・frozen FEED_TOL 0.1／MAX_HOLD 288）
  data/macro/XAU_m5_ohlc.npz（bid・完全格子・前値埋め・読取のみ）
復元・双子・simulate・クラスタ SE は **c73/c33/refute_c27 と同一コード**（seed 20261201・K=16・SPAN 28 日・同 JST 時）。
  c73 との差: drift 注入セットは走らせない（時間予算）。陽性対照は無作為反転（simulate 不要）。
量:
  x = 1{TP} − q_RW（q_RW = (1−ft)/(1+b)・決着のみ）／ Δμ = R* の平均差（R* = +(b+ft) / −(1−ft)）
  near(T_tw) = min(|T_tw − Hx72|, |T_tw − Lx72|) ≤ 0.25·risk（c72/c73 と同一）
  **u = b·risk / (Hx72 − Lx72)**（R6 > 0 のみ）。層 = **u の 10 分位（全 16 年の双子決着本でプールして固定・窓では切り直さない）**
推定子:
  naive  Δx = x̄(near) − x̄(far)（c73 の再現）
  strat  Δx = Σ_q w_q (x̄_near,q − x̄_far,q)、w_q = 窓内の層比率（near/far 合算）
         クラスタ SE = 影響関数の閉形式（c71 道具 (b) の層化版・クラスタ = 双子の建玉 UTC 日）
  組成成分 = naive − strat
分解（在 − 外）: gap_naive・gap_strat・組成 = Σ_q (w_q^在 − w_q^外)·d̄_q（d̄_q = 両窓プールの層内対比）
主セル（1 つに固定）= **双子・N=72・strat Δx・在 2010-20 ／ 外 2021-26H1**
合否（事前固定）:
  H75-1（組成説・本命）= (i) 在 |Δx_strat| ≤ |Δx_naive| / 2 ∧ (ii) 在 strat |t| < 2
        ∧ (iii) |gap_strat| ≤ |gap_naive| / 2  → **PASS = c73 の near 効果と時代減衰は u の組成**
  H75-2（u の構造効果）= 層内 Δx が u 10 分位で単調（Spearman |ρ| ≥ 0.6）∧ 最端分位 |Δx| ≥ 1.0 pp
        ∧ |t| ≥ 2 ∧ 境界ずらしプラセボ（候補 138）< 1/2 → PASS
  H75-3（客観レジーム・D2）= u 中位分割の 2 群で strat Δx の符号一致 ∧ 16 年一括で |t| ≥ 2 → 記述に昇格
  既定 (0) = null（補遺 D）
維持仮説の予測効果 ÷ MDE（候補 150・走る前に書く）:
  維持仮説 = c73 の 在 −0.99 pp。strat の se は naive（c73 在 0.34 pp）と同程度の見込み
  → MDE80 = 2.80·se ≈ 0.95 pp → **比 ≈ 1.0 ＝ 主セルは維持仮説ちょうどで検出力 80%**（走る価値あり）。
  層別（10 分位・se は √10 ≈ 3.2 倍）の MDE80 ≈ 3.0 pp → **比 0.33 ＝ 設計上 検出力不足**
  → **H75-2 の層別表は記述**として読む（判定は H75-1 のみ）。
MDE は 2se と 2.80se（候補 121）を併記。null には**プラセボ族の max|効果|**（候補 136）と
**族 sd を帰無 sd にした t**（候補 142）を併記。群表は n・Δx・Δμ・**q̄・b̄**・TIME 率（候補 137）。
クラスタ数 nd ≥ 30 を assert（候補 116）。読込後に ts の min/max と flat 比率を印字（⑩⑪）。
陽性対照: near 群の決着 2% を無作為に SL→TP 反転 → strat |t| ≥ 2 を確認（検出力の実測）。
負の対照: 無作為群分け（near と同数）で |t| < 2。
副（実本 19404 本・MDE 3 pp 級＝記述）: 同じ u 層化を実本の T に適用し c72 の near−far を解剖。
最重大反証（事前に書く）:
  (i) u は b・risk・R6 の合成で、**b は q_RW の定義そのもの**（q = (1−ft)/(1+b)）→ u で層化すると
      b でも層化してしまい、「水準効果」と「幾何」の分離はこの層化では完了しない。
      → b 10 分位で**追加に**層化した二重層化版（u×b）を併記して、落ちが u 由来か b 由来かを見る。
  (ii) R6 は near の照合先そのもの（同語反復の疑い）→ 境界ずらし窓の R6'（j−2N..j−N−1）で作った u' でも
      同じ層化を行い、落ち方が同じなら「u は near の言い換え」ではないと言える。
  (iii) bid のみ（水準も照合先も同じ bid 系列・XAU ask M1【要取得】13 問目）。
  (iv) 層の重みを固定した推定子は「near が存在しない層」を自動的に落とす（n1q < 10 で除外）→
      除外された層の比率を印字し、それ自体が組成の証拠か人為かを区別する。
多重検定: 判定は 1 セル（H75-1）。他は記述。look-ahead: 双子は建玉足より後の足だけで決着・極値は shift(1)。
コスト見積: npz 3 s ＋ 双子抽出 15 s ＋ simulate 310k×288 1 セット 25 s ＋ 集計 5 s ≈ 50〜70 s。
書き込みは data/c75_*.md のみ。発注・本番編集・プロセス操作なし。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c75_range_edge_decay_vs_u_result.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

# ---------------- データ ----------------
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]
NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64)
ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()

risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0)
ft = FT / risk
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].to_numpy() * risk, HI[ix] - tr["mae_bar0"].to_numpy() * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].to_numpy() * risk, LO[ix] + tr["mfe_bar0"].to_numpy() * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk
err = np.abs(P1 - P2)
dec = tr["exit"].isin(["SL", "TP"]).to_numpy(); tp = (tr["exit"].to_numpy() == "TP").astype(float)
q = (1 - ft) / (1 + b); x_real = tp - q
Rstar = np.where(tp == 1, b + ft, -(1 - ft))
jh = tr["jh"].to_numpy(int); yr = tr["year"].to_numpy(int)
N_ = len(tr)

FLATB = (HI == LO)
say(f"# [cycle75 研究レーン] レンジ端の壁効果の時代減衰は regime か **組成**か — 無次元 u = 壁距離÷直近 6h レンジ での層化 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c75_range_edge_decay_vs_u.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ・M5 scan 無し)")
say("")
say(f"本 {N_}・決着 {int(dec.sum())}・FEED_TOL {FT}・MAX_HOLD {MAXH}")
say(f"M5 OHLC {NB} 本 {pd.Timestamp(TS[0],unit='s')} .. {pd.Timestamp(TS[-1],unit='s')}（⑩）・flat 足 {100*FLATB.mean():.2f}%（⑪）・entry 足一致 {int((TS[ix]==te).sum())}/{N_}")
say(f"建玉価格 復元誤差 |P1−P2| median {np.median(err):.3e} USD・p99 {np.quantile(err,0.99):.3f}（c71/c72/c73 の再現）")

# ---------------- ローリング極値（N=72 主・境界ずらし） ----------------
NMAX = 288
sh = pd.Series(HI); sl = pd.Series(LO)
Hx72 = sh.rolling(72).max().shift(1).to_numpy(); Lx72 = sl.rolling(72).min().shift(1).to_numpy()
Hs72 = sh.rolling(72).max().shift(1 + 72).to_numpy(); Ls72 = sl.rolling(72).min().shift(1 + 72).to_numpy()

# ---------------- 双子抽出（SET S・c33/c73 と同一規則） ----------------
K = 16; SPAN_S = 28 * 288
HOUR = ((TS // 3600) + 9) % 24
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid)
JS = np.empty((N_, K), np.int64); nS = np.empty(N_, np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]
    ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN_S, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN_S)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        nS[i] = len(cand); JS[i] = cand[rng.integers(0, len(cand), K)]
say(f"双子 SET S: K={K}・候補数 中央値 {np.median(nS):.0f}・jh 一致 {100*(HOUR[JS]==jh[:,None]).mean():.2f}%・双子足 flat {100*FLATB[JS].mean():.2f}%（c73 と同一規則）")

# ---------------- simulate（c33／refute_c27／c73 と同一コード） ----------------
AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        hh = HI[idx]; ll = LO[idx]
        ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr
        buy = sg > 0
        sl_hit = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        tp_hit = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sl_hit.any(1), sl_hit.argmax(1), 10**6); kt = np.where(tp_hit.any(1), tp_hit.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8)
        res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out

def rep(a): return np.repeat(a, K)
t1 = time.time()
Jf = JS.ravel()
sg_f = rep(s); rk_f = rep(risk); b_f = rep(b); ft_f = rep(ft); q_f = rep(q)
RS = simulate(Jf, sg_f, rk_f, b_f)
say(f"simulate: {len(Jf)} 本 1 セット（{time.time()-t1:.0f} s）")

ent_tw = CL[Jf]
T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; tp_tw = (RS == 1).astype(float)
x_tw = tp_tw - q_f
Rstar_tw = np.where(RS == 1, b_f + ft_f, -(1 - ft_f))
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()

# ---------------- u（無次元の客観状態）と near ----------------
hx_f = Hx72[Jf]; lx_f = Lx72[Jf]; R6_f = hx_f - lx_f
hs_f = Hs72[Jf]; ls_f = Ls72[Jf]; R6s_f = hs_f - ls_f
ok_f = np.isfinite(hx_f) & np.isfinite(lx_f) & (R6_f > 0)
oks_f = np.isfinite(hs_f) & np.isfinite(ls_f) & (R6s_f > 0)
u_f = np.where(ok_f, (b_f * rk_f) / np.where(R6_f > 0, R6_f, np.nan), np.nan)
us_f = np.where(oks_f, (b_f * rk_f) / np.where(R6s_f > 0, R6s_f, np.nan), np.nan)
near_f = (np.minimum(np.abs(T_tw - hx_f), np.abs(T_tw - lx_f)) <= 0.25 * rk_f) & ok_f
nears_f = (np.minimum(np.abs(T_tw - hs_f), np.abs(T_tw - ls_f)) <= 0.25 * rk_f) & oks_f
R6bp_f = 1e4 * R6_f / ent_tw

# 実本側
hx_r = Hx72[ix]; lx_r = Lx72[ix]; R6_r = hx_r - lx_r
ok_r = np.isfinite(hx_r) & np.isfinite(lx_r) & (R6_r > 0)
u_r = np.where(ok_r, (b * risk) / np.where(R6_r > 0, R6_r, np.nan), np.nan)
near_r = (np.minimum(np.abs(T - hx_r), np.abs(T - lx_r)) <= 0.25 * risk) & ok_r

BASE = dec_tw & ok_f
assert BASE.sum() > 100000
say("")
say(f"双子 決着率 {100*dec_tw.mean():.2f}%（実本 {100*dec.mean():.2f}%）・主母数（決着 ∧ u 有効）**{int(BASE.sum())}** 本")
say(f"u = b·risk/R6: 中央値 {np.nanmedian(u_f[BASE]):.3f}・p10 {np.nanquantile(u_f[BASE],0.1):.3f}・p90 {np.nanquantile(u_f[BASE],0.9):.3f}；near 率 {100*near_f[BASE].mean():.2f}%")

# ---------------- クラスタ SE（c71 道具 (b)・層化版） ----------------
def clus_diff(y, g, cl, msk):
    yy = np.asarray(y, float)[msk]; gg = np.asarray(g, bool)[msk]; cc = np.asarray(cl)[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10: return np.nan, np.nan, np.nan, n1, n0, 0
    _, inv = np.unique(cc, return_inverse=True); nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc); y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc); c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    se = float(np.sqrt((h ** 2).sum()))
    return m1 - m0, se, (m1 - m0) / se if se > 0 else np.nan, n1, n0, nc

def strat_diff(y, g, cl, msk, strat, min_cell=10):
    """層固定重みの 2 群平均差 + 影響関数クラスタ SE。重み = 層の（near+far）比率（有効層のみ再正規化）。"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    st = np.asarray(strat); idx = np.flatnonzero(mm)
    contrib = np.zeros(len(yy))
    labs = np.unique(st[mm]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[st[idx] == L]
        g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), len(g1), len(g0))
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0, {}, 0.0
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, n1, n0 = dq[L]
        delta += w * (m1 - m0)
        sel = idx[st[idx] == L]
        g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        contrib[g1] = w * (yy[g1] - m1) / n1
        contrib[g0] = -w * (yy[g0] - m0) / n0
    cc = np.asarray(cl)
    use = np.flatnonzero(contrib != 0)
    _, inv = np.unique(cc[use], return_inverse=True); nc = inv.max() + 1
    agg = np.bincount(inv, weights=contrib[use], minlength=nc)
    se = float(np.sqrt((agg ** 2).sum()))
    cov = tot / max(int(mm.sum()), 1)
    return delta, se, (delta / se if se > 0 else np.nan), nc, dq, cov

# 層 = u の 10 分位（全 16 年プールで固定・窓で切り直さない）
edges = np.nanquantile(u_f[BASE], np.linspace(0, 1, 11))
edges[0] = -np.inf; edges[-1] = np.inf
Q = np.full(len(u_f), -1, np.int64)
Q[np.isfinite(u_f)] = np.clip(np.searchsorted(edges, u_f[np.isfinite(u_f)], side="right") - 1, 0, 9)
edges_s = np.nanquantile(us_f[dec_tw & oks_f], np.linspace(0, 1, 11)); edges_s[0] = -np.inf; edges_s[-1] = np.inf
Qs = np.full(len(us_f), -1, np.int64)
Qs[np.isfinite(us_f)] = np.clip(np.searchsorted(edges_s, us_f[np.isfinite(us_f)], side="right") - 1, 0, 9)
# b の 10 分位（最重大反証 (i)）
be = np.nanquantile(b_f[BASE], np.linspace(0, 1, 11)); be[0] = -np.inf; be[-1] = np.inf
QB = np.clip(np.searchsorted(be, b_f, side="right") - 1, 0, 9)
QUB = Q * 10 + QB; QUB[Q < 0] = -1

W_tw = {"在 2010-2020": (yr_tw <= 2020), "外 2021-26H1": (yr_tw >= 2021), "近年 2024-26H1": (yr_tw >= 2024)}
W_re = {"在 2010-2020": (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}

# ---------------- 0. u の分布は時代で動いたか（組成説の前提） ----------------
say("")
say("## 0. 前提 — 無次元 u = 壁距離 ÷ 直近 6h レンジ の分布は時代で動いたか（組成説が成立する必要条件）")
say("")
say("| 窓 | n | u 中央値 | u 平均 | p25 | p75 | **near 率 %** | R6 bp 中央値 | risk USD 中央値 | b̄ |")
say("|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W_tw.items():
    m = wm & BASE
    say(f"| {wn} | {int(m.sum())} | {np.nanmedian(u_f[m]):.3f} | {np.nanmean(u_f[m]):.3f} | {np.nanquantile(u_f[m],0.25):.3f} | "
        f"{np.nanquantile(u_f[m],0.75):.3f} | **{100*near_f[m].mean():.2f}** | {np.nanmedian(R6bp_f[m]):.1f} | "
        f"{np.median(rk_f[m]):.2f} | {b_f[m].mean():.3f} |")
say("")
say("| u 10 分位 | u 範囲 | n | **near 率 %** | q̄ | b̄ | 在 比率 % | 外 比率 % |")
say("|---|---|---|---|---|---|---|---|")
for Lq in range(10):
    m = BASE & (Q == Lq)
    lo_ = np.nanquantile(u_f[BASE], Lq / 10); hi_ = np.nanquantile(u_f[BASE], (Lq + 1) / 10)
    nin = (BASE & (yr_tw <= 2020)).sum(); nout = (BASE & (yr_tw >= 2021)).sum()
    say(f"| {Lq} | {lo_:.3f}–{hi_:.3f} | {int(m.sum())} | **{100*near_f[m].mean():.2f}** | {q_f[m].mean():.3f} | {b_f[m].mean():.3f} | "
        f"{100*(m&(yr_tw<=2020)).sum()/max(nin,1):.1f} | {100*(m&(yr_tw>=2021)).sum()/max(nout,1):.1f} |")

# ---------------- 1. 主表: naive vs u 層化 ----------------
say("")
say("## 1. 主セル — Δx = x(near) − x(far)：**naive（c73 の再現）** vs **u 10 分位 層化**")
say("x = 1{TP} − q_RW（決着のみ）・クラスタ = 双子の建玉 UTC 日・δ = 0.25·risk")
say("")
say("| 窓 | 推定子 | **Δx pp** | se | **t** | MDE 2se | **MDE 2.80se** | nd | n_near | n_far | 層被覆 % | Δμ R (t) |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
RES = {}
for wn, wm in W_tw.items():
    m = wm & BASE
    dx, se, t, n1, n0, nd = clus_diff(x_tw, near_f, day_tw, m)
    dm, sm, tm, _, _, _ = clus_diff(Rstar_tw, near_f, day_tw, m)
    assert nd >= 30, f"nd={nd} < 30 (候補 116)"
    RES[(wn, "naive")] = dict(dx=dx, se=se, t=t)
    say(f"| {wn} | naive | **{100*dx:+.2f}** | {100*se:.2f} | **{t:+.2f}** | {200*se:.2f} | {280*se:.2f} | {nd} | {n1} | {n0} | 100.0 | {dm:+.4f} ({tm:+.2f}) |")
    ds, ses, ts, nds, dq, cov = strat_diff(x_tw, near_f, day_tw, m, Q)
    dms, _, tms, _, _, _ = strat_diff(Rstar_tw, near_f, day_tw, m, Q)
    RES[(wn, "strat")] = dict(dx=ds, se=ses, t=ts, dq=dq, cov=cov)
    n1s = sum(v[2] for v in dq.values()); n0s = sum(v[3] for v in dq.values())
    say(f"| {wn} | **u 層化** | **{100*ds:+.2f}** | {100*ses:.2f} | **{ts:+.2f}** | {200*ses:.2f} | {280*ses:.2f} | {nds} | {n1s} | {n0s} | {100*cov:.1f} | {dms:+.4f} ({tms:+.2f}) |")
    du, seu, tu, ndu, dqu, covu = strat_diff(x_tw, near_f, day_tw, m, QUB)
    say(f"| {wn} | u×b 二重層化（反証 (i)） | {100*du:+.2f} | {100*seu:.2f} | {tu:+.2f} | {200*seu:.2f} | {280*seu:.2f} | {ndu} | — | — | {100*covu:.1f} | — |")
    dsh, sesh, tsh, ndsh, dqsh, covsh = strat_diff(x_tw, near_f, day_tw, wm & dec_tw & oks_f & ok_f, Qs)
    say(f"| {wn} | u′ 層化（境界ずらし窓・反証 (ii)） | {100*dsh:+.2f} | {100*sesh:.2f} | {tsh:+.2f} | {200*sesh:.2f} | {280*sesh:.2f} | {ndsh} | — | — | {100*covsh:.1f} | — |")

# ---------------- 2. 在−外 の分解 ----------------
say("")
say("## 2. 在 − 外 の gap を 組成 と 層内 に分解")
gn = RES[("在 2010-2020", "naive")]["dx"] - RES[("外 2021-26H1", "naive")]["dx"]
gs = RES[("在 2010-2020", "strat")]["dx"] - RES[("外 2021-26H1", "strat")]["dx"]
# 組成成分 = Σ(w_在 − w_外)·d̄_q（d̄ は両窓プールの層内対比）
dbar = {}
_, _, _, _, dq_all, _ = strat_diff(x_tw, near_f, day_tw, BASE, Q)
for Lq, v in dq_all.items(): dbar[Lq] = v[0] - v[1]
wi = {}; wo = {}
tin = (BASE & (yr_tw <= 2020)).sum(); tout = (BASE & (yr_tw >= 2021)).sum()
for Lq in dbar:
    wi[Lq] = (BASE & (yr_tw <= 2020) & (Q == Lq)).sum() / tin
    wo[Lq] = (BASE & (yr_tw >= 2021) & (Q == Lq)).sum() / tout
comp = sum((wi[Lq] - wo[Lq]) * dbar[Lq] for Lq in dbar)
say(f"- gap_naive（在 − 外）= **{100*gn:+.2f} pp**／gap_strat = **{100*gs:+.2f} pp**（層化で {100*(1-abs(gs)/max(abs(gn),1e-12)):.0f}% 縮小）")
say(f"- 重みシフト項 Σ(w_在 − w_外)·d̄_q = **{100*comp:+.2f} pp**（= 組成だけで作れる gap）")
say(f"- 層内項（残り）= {100*(gn-comp):+.2f} pp")
say("")
say("| u 分位 | d̄_q pp（両窓プール） | w_在 % | w_外 % | w 差 pp | 寄与 pp |")
say("|---|---|---|---|---|---|")
for Lq in sorted(dbar):
    say(f"| {Lq} | {100*dbar[Lq]:+.2f} | {100*wi[Lq]:.2f} | {100*wo[Lq]:.2f} | {100*(wi[Lq]-wo[Lq]):+.2f} | {100*(wi[Lq]-wo[Lq])*dbar[Lq]:+.3f} |")

# ---------------- 3. 層別 Δx（記述・検出力不足を事前に宣言済み） ----------------
say("")
say("## 3. 層内 Δx の u 依存（**事前固定で記述**: MDE80 ≈ 3 pp で維持仮説 1 pp に対し検出力 0.33）")
say("")
say("| u 分位 | 在 Δx pp (t) | 外 Δx pp (t) | 全 16y Δx pp (t) | n_near 在/外 |")
say("|---|---|---|---|---|")
sp_u = []; sp_d = []
for Lq in range(10):
    row = []
    for wn, wm in (("在", yr_tw <= 2020), ("外", yr_tw >= 2021), ("全", np.ones(len(yr_tw), bool))):
        dxq, seq, tq, n1q, n0q, ndq = clus_diff(x_tw, near_f, day_tw, BASE & wm & (Q == Lq))
        row.append((dxq, tq, n1q))
    if np.isfinite(row[2][0]): sp_u.append(Lq); sp_d.append(row[2][0])
    say(f"| {Lq} | {100*row[0][0]:+.2f} ({row[0][1]:+.2f}) | {100*row[1][0]:+.2f} ({row[1][1]:+.2f}) | **{100*row[2][0]:+.2f} ({row[2][1]:+.2f})** | {row[0][2]}/{row[1][2]} |")
if len(sp_u) >= 4:
    rk1 = pd.Series(sp_u).rank(); rk2 = pd.Series(sp_d).rank()
    rho = float(np.corrcoef(rk1, rk2)[0, 1])
    say(f"- Spearman ρ(u 分位, Δx) = **{rho:+.2f}**（有効層 {len(sp_u)}/10・H75-2 の単調性閾値 |ρ| ≥ 0.6）")
else:
    rho = np.nan; say("- 有効層 < 4 で単調性は評価不能")

# ---------------- 4. プラセボ族・陽性対照・負の対照 ----------------
say("")
say("## 4. プラセボ族（候補 136／138）・族 sd を帰無 sd に（候補 142）・陽性/負の対照")
say("")
say("| 窓 | 実測 strat Δx (t) | ① 内部点 m 族 max (t) | ② 境界ずらし窓 near (t) | ③ 無作為群 (t) | 族 sd pp | **族 sd 基準 t** |")
say("|---|---|---|---|---|---|---|")
for wn, wm in W_tw.items():
    m = wm & BASE
    ds = RES[(wn, "strat")]["dx"]; ts = RES[(wn, "strat")]["t"]
    fam = []
    pm, pt = 0.0, 0.0
    for mm_ in (0.1, 0.25, 0.5, 0.75, 0.9):
        lvl = lx_f + mm_ * R6_f
        gp = (np.abs(T_tw - lvl) <= 0.25 * rk_f) & ok_f
        dp, sp, tpp, _, _, _ = strat_diff(x_tw, gp, day_tw, m, Q)
        if np.isfinite(dp):
            fam.append(dp)
            if abs(dp) > abs(pm): pm, pt = dp, tpp
    dsh, _, tsh, _, _, _ = strat_diff(x_tw, nears_f, day_tw, wm & dec_tw & oks_f & ok_f, Q)
    frac = near_f[m].mean(); gr = np.zeros(len(x_tw), bool); sel = np.flatnonzero(m)
    gr[rng.choice(sel, int(round(frac * len(sel))), replace=False)] = True
    dr, _, trr, _, _, _ = strat_diff(x_tw, gr, day_tw, m, Q)
    fsd = float(np.std(fam, ddof=1)) if len(fam) >= 3 else np.nan
    say(f"| {wn} | **{100*ds:+.2f} ({ts:+.2f})** | {100*pm:+.2f} ({pt:+.2f}) | {100*dsh:+.2f} ({tsh:+.2f}) | {100*dr:+.2f} ({trr:+.2f}) | {100*fsd:.2f} | **{ds/fsd:+.2f}** |")

# 陽性対照（2% 反転）
m = (yr_tw <= 2020) & BASE
xp = x_tw.copy(); cand = np.flatnonzero(m & near_f & (tp_tw == 0))
flip = rng.choice(cand, int(round(0.02 * (m & near_f).sum())), replace=False)
xp[flip] = 1.0 - q_f[flip]
dpc, sepc, tpc, _, _, _ = strat_diff(xp, near_f, day_tw, m, Q)
say("")
say(f"- 陽性対照（在 near 群の 2% を SL→TP 反転・{len(flip)} 本）: strat Δx {100*dpc:+.2f} pp (t {tpc:+.2f}) → 検出力の実測（|t| ≥ 2 を要求）")

# ---------------- 5. 客観レジームで切る（補遺 D2） ----------------
say("")
say("## 5. 補遺 D2 — 暦でなく**客観レジーム**で切った窓の strat Δx")
say("")
say("| レジーム | 定義 | n | **Δx pp** | se | **t** | MDE 2.80se |")
say("|---|---|---|---|---|---|---|")
umed = np.nanmedian(u_f[BASE])
rb = np.nanquantile(R6bp_f[BASE], [1/3, 2/3])
regs = [("u 低位（壁がレンジ内）", BASE & (u_f <= umed), f"u ≤ {umed:.3f}"),
        ("u 高位（壁がレンジ外）", BASE & (u_f > umed), f"u > {umed:.3f}"),
        ("R6 低ボラ 1/3", BASE & (R6bp_f <= rb[0]), f"R6 ≤ {rb[0]:.0f} bp"),
        ("R6 中ボラ 1/3", BASE & (R6bp_f > rb[0]) & (R6bp_f <= rb[1]), "中"),
        ("R6 高ボラ 1/3", BASE & (R6bp_f > rb[1]), f"R6 > {rb[1]:.0f} bp")]
for nm, mk, df in regs:
    dz, sez, tz, ndz, _, _ = strat_diff(x_tw, near_f, day_tw, mk, Q)
    say(f"| {nm} | {df} | {int(mk.sum())} | **{100*dz:+.2f}** | {100*sez:.2f} | **{tz:+.2f}** | {280*sez:.2f} |")

# ---------------- 6. 副: 実本（記述・MDE 3 pp 級） ----------------
say("")
say("## 6. 副 — 実本 19404 本に同じ層化（**記述**・c72 の near−far を解剖）")
say("")
say("| 窓 | 推定子 | Δx pp | se | t | MDE 2.80se | n_near | n_far | u 中央値 | near 率 % |")
say("|---|---|---|---|---|---|---|---|---|---|")
day_r = te // 86400
edges_r = np.nanquantile(u_r[dec & ok_r], np.linspace(0, 1, 6)); edges_r[0] = -np.inf; edges_r[-1] = np.inf
Qr = np.full(N_, -1, np.int64)
Qr[np.isfinite(u_r)] = np.clip(np.searchsorted(edges_r, u_r[np.isfinite(u_r)], side="right") - 1, 0, 4)
for wn, wm in W_re.items():
    mr = wm & dec & ok_r
    dx, se, t, n1, n0, nd = clus_diff(x_real, near_r, day_r, mr)
    say(f"| {wn} | naive | {100*dx:+.2f} | {100*se:.2f} | {t:+.2f} | {280*se:.2f} | {n1} | {n0} | {np.nanmedian(u_r[mr]):.3f} | {100*near_r[mr].mean():.1f} |")
    ds, ses, ts, nds, dqr, covr = strat_diff(x_real, near_r, day_r, mr, Qr)
    n1s = sum(v[2] for v in dqr.values()); n0s = sum(v[3] for v in dqr.values())
    say(f"| {wn} | **u 5 分位 層化** | {100*ds:+.2f} | {100*ses:.2f} | {ts:+.2f} | {280*ses:.2f} | {n1s} | {n0s} | — | — |")

# ---------------- 7. 判定 ----------------
say("")
say("## 7. 事前固定の判定")
din = RES[("在 2010-2020", "naive")]["dx"]; dis = RES[("在 2010-2020", "strat")]["dx"]; tis = RES[("在 2010-2020", "strat")]["t"]
c1 = abs(dis) <= abs(din) / 2
c2 = abs(tis) < 2
c3 = abs(gs) <= abs(gn) / 2
say(f"- H75-1 (i) 在 |Δx_strat| {100*abs(dis):.2f} ≤ |Δx_naive|/2 {100*abs(din)/2:.2f} → **{c1}**")
say(f"- H75-1 (ii) 在 strat |t| {abs(tis):.2f} < 2 → **{c2}**")
say(f"- H75-1 (iii) |gap_strat| {100*abs(gs):.2f} ≤ |gap_naive|/2 {100*abs(gn)/2:.2f} → **{c3}**")
say(f"- **H75-1 = {'PASS（組成説）' if (c1 and c2 and c3) else 'FAIL'}**")
say(f"- H75-2 単調性 Spearman ρ = {rho:+.2f}（閾値 0.6）")
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
