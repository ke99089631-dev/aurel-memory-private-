# -*- coding: utf-8 -*-
"""
[研究レーン cycle77 2026-12-02] 深化 — 水準効果の「位置プロファイル」を R 単位・選択ゼロで測る

選定理由（backlog 2026-12-02 の配分行）: 探索:深化 = 23:17 → **深化**。筆頭 =
「m 設計に c73 道具 (b)（TIME を終値で畳む選択ゼロ推定）を載せる」（Manski 境界を点識別に変える）。
さらに反証レーン 12-02 が**自分の最重大反証として「走っていない」と明記した唯一の検定**を走らせる:
  「私のプラセボ族は谷より粗い刻みで振っていた。在の谷は φ 0.8〜1.4（幅 ≈ 0.5·b·risk ≈ 1.7 USD）に
   広がっているのに、B1 の腕は |Δ| ≥ 0.75·risk で**構造的に谷の外**を標本していた。
   正しい族は |Δ| ∈ [0.1, 0.6]·risk を刻むべきで、**それは走っていない**。」
加えて反証レーン ④ の訂正を設計に入れる: 生きている信号はキリ番族ではなく**極値族**（在 t −3.32 vs
キリ番単独 −1.10）。よって処置族を極値族に固定する。

---- 事前固定（走る前・憲章 5 条・本 docstring が正本・seed 20261201/20261202） ----

現象: 双子（無作為足 × 実本から継承した幾何）の目標壁 T_tw に**既知の外生水準**（直近 6h/24h 極値）が
  重なると、出口の成否が変わるか。c76/反証 c76 は pp（到達率）で測り Manski 境界が 0 を跨いだ。
  本走は (i) R 単位に換算し (ii) TIME を終値で畳んで選択をゼロにし (iii) 位置を細かく振る。

主セル（1 つに固定）:
  窓 = 在 2010-2020／外 2021-26H1。母数 = **全双子**（ok ∧ h24/l24 有効）＝決着で条件づけない。
  処置 g = m_ext ≥ 1 ＝ {直近 6h 極値, 直近 24h 極値} のどちらかが T_tw の δ=0.25·risk 以内。
  対照 = m = 0 ＝ **3 族（6h 極値・24h 極値・50 USD グリッド）のどれも δ 以内に無い**（c76 道具 (c)）。
  y = R*（TP → +(b+ft)／SL → −(1−ft)／TIME → s·(cl_288 − ent)/risk）＝ c73c と同一規約。
  推定子 = b×u 100 セル層化差（c76b R3 と同一・層サイズ重み）。SE = 建玉 UTC 日クラスタ。
  併記 = 親クラスタ SE（反証 c75 R1 が day ≈ parent ≈ 二元を確認済みだが毎回印字）。

★候補 170 の初適用（走る前にコスト門を印字する）:
  μ(R) = p(1+b) − 1 なので dμ/dp = (1+b)。risk 中央値 ≈ 3.38 USD に対し
    片道 0.20 USD = 0.059R／往復 0.40 USD = 0.118R／FEED_TOL/risk 中央値 = 0.0295R。
  → **事前宣言: |Δμ| < 0.0295R（＝モデル内の許容 1 単位）の効果は、t がいくつでも経済的に死んでいる。**
  これを合否条件に入れる（c76 では走った後に反証レーンが指摘した）。

合否（事前固定・5 条件とも必要）:
  (1) 在 |Δμ| ≥ **0.0295R**（上のコスト床）∧ |t| ≥ 2
  (2) 外 同符号 ∧ |t| ≥ 1.5
  (3) **位置の局在**: |Δ| ∈ {0.3,0.4,0.6}·risk の腕の平均 |Δμ| < |Δμ(0)| / 2
  (4) 在の MDE(80%) = 2.80·se が (1) の閾値 0.0295R を**下回る**（＝閾値が到達可能・候補 158/167）
  (5) 無ドリフト衛生 |μ(R*) 全双子| ≤ 0.01R ∧ 陽性対照（+0.05R 注入）で |t| ≥ 3

★候補 167 の初適用（「到達不能」「冗長」「閾値での検出力不足」を区別して印字する）:
  MDE < 閾値 → 到達可能 ／ 閾値 < 1.96·se → 冗長（拘束しない） ／ MDE > 閾値 → 検出力不足。
  数字を見る前に 3 分類を印字する。

走る前の予測（私の仮説・外れたら外れたと書く）:
  P1（本命）: **位置プロファイルは Δ=0 のデルタではなく、半幅 ≈ 0.3·risk の谷になる。**
    理由: 反証 c76 ⑤ の φ プロファイルは φ 0.8〜1.4（≈ 0.5·b·risk）に谷を示した。δ=0.25·risk の帯を
    ±0.05〜0.2·risk ずらしても帯は実物と大きく重なるので、|Δ| ≤ 0.2 の腕は Δ=0 の 60% 以上を保つ。
    → もしそうなら、反証レーンの「プラセボ 0/10 ＝ 標的位置に局在」は **|Δ| ≥ 0.75 という粗い刻みの
      帰結**で、「水準の同一性」の証拠としては弱い（谷の幅 ≈ 帯幅の 2 倍 ＝ 分解能の限界）。
  P2: 選択ゼロの点推定（R 単位）は **|Δμ| < 0.0295R**（＝コスト床未満）になる。c73c の 6h 極値版が
    在 −0.0257R（MDE 0.0179）だったので、m=0 対照にしても桁は変わらないはず。→ 合否 (1) で FAIL。
  P3: 外は符号が定まらない（㊶ 型）。ただし反証 c76 ③ に従い「在−外 の差」の t を必ず印字し、
    差が有意でないなら「外は 0」と**書かない**。
  P4: 決着のみ版（c76 の母数）と選択ゼロ版の差は、R 換算で 0.01R 未満。

副（事前固定・主セルではない）:
  S1 位置プロファイル Δ ∈ {0, ±0.05, ±0.1, ±0.15, ±0.2, ±0.3, ±0.4, ±0.6, ±0.8, ±1.0, ±1.5, ±2.0}·risk
     ＝ **反証レーンが走っていないと書いた [0.1,0.6] を含む 23 腕**。各腕で **Jaccard 重なり（候補 166）**
     と該当率を必ず印字する。
  S2 挟み込みの検査: 選択ゼロ Δμ(R*) ／ 決着のみ Δμ(R*) ／ x_tw pp（c76 の主統計）を同じ母数で並べる。
  S3 族分解（R 単位）: 6h のみ・24h のみ・グリッドのみ・極値族（6h∪24h）。反証 ④ の pp 版の R 版。
  S4 在−外 の差の t と逆分散プール（反証 c76 ③ の手続き）。
  S5 陽性対照（+0.05R 注入）・無ドリフト衛生・層被覆率・親クラスタ SE。

データ = data/refute_c4_scan_paths_2010_2026.json ＋ data/macro/XAU_m5_ohlc.npz ＋
  data/refute_c75_twins.npz（Jf のビット一致 assert 用のみ）。
  **M5 scan 無し・MT5 無し・外部通信無し・発注無し・本番ファイル非編集。** 書込は data/c77_*.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd
from scipy import stats as st

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c77_level_offset_profile_R.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

# ================= データ（c73c / refute_c75 と同一コード・同一 seed） =================
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]; NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)

FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
sh = pd.Series(HI); sl_ = pd.Series(LO)
Hx72 = sh.rolling(72).max().shift(1).to_numpy(); Lx72 = sl_.rolling(72).min().shift(1).to_numpy()
H288 = sh.rolling(288).max().shift(1).to_numpy(); L288 = sl_.rolling(288).min().shift(1).to_numpy()

K = 16; SPAN_S = 28 * 288; NMAX = 288
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid)
JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN_S, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN_S)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]

AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8); rt = np.zeros(M)
    for st0 in range(0, M, chunk):
        sc = slice(st0, min(M, st0 + chunk)); jj = j[sc]; sg = sgn[sc]; rr = rk[sc]; bo = bb[sc]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        shh = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        thh = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(shh.any(1), shh.argmax(1), 10**6); kt = np.where(thh.any(1), thh.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sc] = res; rt[sc] = sg * (CL[jj + MAXH] - ent) / rr
    return out, rt

rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); ft_f = rp(ft); q_f = rp(q)
PAR = np.repeat(np.arange(N_), K)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)

ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
x_tw = (RS == 1).astype(float) - q_f
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = Hx72[Jf]; lx = Lx72[Jf]; R6 = hx - lx
h24 = H288[Jf]; l24 = L288[Jf]
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
dd = 0.25 * rk_f

say(f"# [cycle77] 水準効果の位置プロファイル（R 単位・選択ゼロ・細かい刻み） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c77_level_offset_profile_R.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ・M5 scan 無し・読取専用)")
say("")

# ---- 衛生: 双子の Jf が c75/c76 のキャッシュとビット一致するか ----
zc = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
same_Jf = bool((zc["Jf"] == Jf).all()); same_RS = bool((zc["RS"] == RS).all())
same_u = bool(np.allclose(np.nan_to_num(zc["u"], nan=-9), np.nan_to_num(u, nan=-9)))
say("## 0 — 衛生と事前印字（数字を見る前）")
say("")
say(f"- 双子 {len(Jf)} 本・親 {N_}・K {K}。**c75/c76 キャッシュとの一致: Jf {same_Jf}／RS {same_RS}／u {same_u}**")
say(f"- 母数 OKM（ok ∧ 24h 極値有効）= {int(OKM.sum())}（{100*OKM.mean():.2f}%）・TIME 率 {100*(~dec_tw).mean():.2f}%")
say(f"- **無ドリフト衛生**: 全双子 μ(R\\*) = **{Rst.mean():+.4f}R**（RW の基準 0）・決着のみ {Rst[dec_tw].mean():+.4f}R"
    f"・TIME 本の終値 R p10/50/90 = {np.quantile(RT[~dec_tw],[0.1,0.5,0.9]).round(3).tolist()}")
rk_med = float(np.median(rk_f)); ft_med = float(np.median(ft_f))
say("")
say("### 候補 170（初適用）— コスト門を走る前に R で印字する")
say("")
say(f"risk 中央値 {rk_med:.3f} USD・FEED_TOL {FT:.3f} USD → **FEED_TOL/risk 中央値 = {ft_med:.4f}R**")
say(f"・片道 0.20 USD = **{0.20/rk_med:.4f}R**・往復 0.40 USD = **{0.40/rk_med:.4f}R**")
say("")
say(f"→ **事前宣言: |Δμ| < {ft_med:.4f}R の効果は t がいくつでも経済的に死んでいる。** 合否条件 (1) の閾値に採用。")
say("")
TH = round(ft_med, 4)

# ================= 推定子 =================
def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q

def strat_diff(y, g, msk, strat, cl, min_cell=10):
    """層サイズ重みの群差 + クラスタ se（c76b/refute_c76_b から移植）"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0.0
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return float(delta), float(se), float(delta / se) if se > 0 else np.nan, tot / max(int(mm.sum()), 1)

QB = dec10(b_f, OKM); QU = dec10(u, OKM)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
ZERO = np.zeros(len(Jf), np.int64)

def fam_ind(Tc):
    """3 族の指示変数（T=Tc を中心に δ=0.25·risk）"""
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr

F6, F24, FGR = fam_ind(T_tw)
M0 = F6.astype(int) + F24.astype(int) + FGR.astype(int)
EXT = F6 | F24                      # 処置（反証 ④: 生きている信号は極値族）
CTRL0 = (M0 == 0)                   # 対照（3 族のどれも無い）

IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM
WN = (("在 2010-2020", IN), ("外 2021-26H1", OUTW))

# ================= 1 主セル =================
say("## 1 — 主セル: 極値族 vs m=0 対照、R 単位・選択ゼロ（全双子）・b×u 100 セル層化")
say("")
say(f"| 窓 | n(処置/対照) | **Δμ(R\\*) 層化** | se | **t** | **MDE(80%)=2.80se** | 閾値 {TH:.4f}R に対する分類 | 層被覆 | se(親) | t(親) |")
say("|---|---|---|---|---|---|---|---|---|---|")
MAIN = {}
for wn, wm in WN:
    sub = wm & (EXT | CTRL0)
    dmu, se_, t_, cov = strat_diff(Rst, EXT, sub, CELL, day_tw)
    _, sep, tp_, _ = strat_diff(Rst, EXT, sub, CELL, PAR)
    mde = 2.80 * se_
    if mde < TH: cls = "**到達可能**（MDE < 閾値）"
    elif TH < 1.96 * se_: cls = "**冗長**（閾値 < 1.96se ＝ 拘束しない）"
    else: cls = "**検出力不足**（MDE > 閾値 > 1.96se）"
    MAIN[wn] = dict(d=dmu, se=se_, t=t_, mde=mde, n1=int((sub & EXT).sum()), n0=int((sub & CTRL0).sum()))
    say(f"| {wn} | {MAIN[wn]['n1']}/{MAIN[wn]['n0']} | **{dmu:+.4f}R** | {se_:.4f} | **{t_:+.2f}** | "
        f"{mde:.4f} | {cls} | {100*cov:.1f}% | {sep:.4f} | {tp_:+.2f} |")
say("")
say("- 候補 167 の 3 分類を**数字を見る前の規則**で適用（MDE < 閾値 = 到達可能／閾値 < 1.96se = 冗長／それ以外 = 検出力不足）。")
say("")

# ================= 2 位置プロファイル（反証レーンが走っていないと書いた族） =================
say("## 2 — [S1・本サイクルの核心] 位置プロファイル Δ·risk（**[0.1,0.6] を含む 23 腕**）")
say("")
say("T_sh = T_tw + s·Δ·risk を中心に同じ 3 族・同じ δ=0.25·risk で処置/対照を作り、**実物の R\\*** に当てる。")
say("反証レーン 12-02 の自己申告: 「私の 10 腕は |Δ| ≥ 0.75 で**構造的に谷の外**を標本していた・正しい族は")
say("|Δ| ∈ [0.1,0.6]·risk の細かい刻み・**それは走っていない**」→ ここで走らせる。")
say("")
OFFS = [0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.20, -0.20, 0.30, -0.30,
        0.40, -0.40, 0.60, -0.60, 0.80, -0.80, 1.00, -1.00, 1.50, -1.50, 2.00, -2.00]
say("| Δ (risk) | 在 処置率 % | **Jaccard vs Δ=0**(候補 166) | **在 Δμ(R\\*)** | 在 t | 外 Δμ | 外 t |")
say("|---|---|---|---|---|---|---|")
PROF = {}
for D in OFFS:
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_ind(Tc)
    m = f6.astype(int) + f24.astype(int) + fgr.astype(int)
    g = f6 | f24; c0 = (m == 0)
    jac = float((g & EXT & OKM).sum()) / max(int((g | EXT)[OKM].sum()), 1)
    row = [f"| {D:+.2f} "]
    for wn, wm in WN:
        sub = wm & (g | c0)
        dmu, se_, t_, _ = strat_diff(Rst, g, sub, CELL, day_tw)
        PROF[(D, wn)] = (dmu, se_, t_)
        if wn.startswith("在"):
            row.append(f"| {100*float(g[wm].mean()):.2f} | {jac:.3f} | **{dmu:+.4f}** | **{t_:+.2f}** ")
        else:
            row.append(f"| {dmu:+.4f} | {t_:+.2f} ")
    say("".join(row) + "|")
say("")
def grp(sel, wn):
    v = np.array([PROF[(D, wn)][0] for D in OFFS if abs(D) in sel and D != 0.0])
    t = np.array([PROF[(D, wn)][2] for D in OFFS if abs(D) in sel and D != 0.0])
    return v, t
G_NEAR = {0.05, 0.10, 0.15, 0.20}; G_VAL = {0.30, 0.40, 0.60}; G_FAR = {1.00, 1.50, 2.00}
say("| 窓 | Δ=0 | 近傍 \\|Δ\\|≤0.2（8 腕）平均 | 比 | 谷 \\|Δ\\|∈{0.3,0.4,0.6}（6 腕）平均 | 比 | 遠 \\|Δ\\|≥1.0（6 腕）平均 | 比 |")
say("|---|---|---|---|---|---|---|---|")
RAT = {}
for wn, _ in WN:
    d0 = PROF[(0.0, wn)][0]
    vn, _ = grp(G_NEAR, wn); vv, _ = grp(G_VAL, wn); vf, _ = grp(G_FAR, wn)
    RAT[wn] = (d0, vn.mean(), vv.mean(), vf.mean())
    say(f"| {wn} | **{d0:+.4f}** | {vn.mean():+.4f} | {vn.mean()/d0:.2f} | {vv.mean():+.4f} | {vv.mean()/d0:.2f} | "
        f"{vf.mean():+.4f} | {vf.mean()/d0:.2f} |")
say("")
tt_far = np.array([PROF[(D, "在 2010-2020")][2] for D in OFFS if abs(D) >= 0.75])
say(f"- 在 遠腕（|Δ| ≥ 0.75・反証レーン B1 と同じ範囲）の t: 平均 {tt_far.mean():+.2f}・sd {tt_far.std(ddof=1):.2f}"
    f"・max|t| {np.abs(tt_far).max():.2f}・|t|≥2 の腕 {int((np.abs(tt_far)>=2).sum())}/{len(tt_far)}")
tt_val = np.array([PROF[(D, "在 2010-2020")][2] for D in OFFS if 0.1 <= abs(D) <= 0.6])
say(f"- 在 **谷腕（0.1 ≤ |Δ| ≤ 0.6・反証レーンが走っていないと書いた範囲）の t**: 平均 **{tt_val.mean():+.2f}**"
    f"・sd {tt_val.std(ddof=1):.2f}・max|t| **{np.abs(tt_val).max():.2f}**・|t|≥2 の腕 **{int((np.abs(tt_val)>=2).sum())}/{len(tt_val)}**")
say("")

# ================= 3 挟み込み（S2） =================
say("## 3 — [S2] 選択ゼロ ／ 決着のみ ／ x_tw pp の挟み込み（同じ母数・同じ層化）")
say("")
say("| 窓 | **選択ゼロ Δμ(R\\*) 全双子** | t | 決着のみ Δμ(R\\*) | t | x_tw pp（c76 の主統計） | t | pp→R 換算 (1+b̄)·Δp | TIME 群だけ Δμ | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in WN:
    sub = wm & (EXT | CTRL0)
    d0, s0, t0_, _ = strat_diff(Rst, EXT, sub, CELL, day_tw)
    d1, s1, t1_, _ = strat_diff(Rst, EXT, sub & dec_tw, CELL, day_tw)
    d2, s2, t2_, _ = strat_diff(x_tw, EXT, sub & dec_tw, CELL, day_tw)
    d3, s3, t3_, _ = strat_diff(Rst, EXT, sub & (~dec_tw), CELL, day_tw)
    bbar = float(b_f[sub & EXT].mean())
    say(f"| {wn} | **{d0:+.4f}R** | {t0_:+.2f} | {d1:+.4f} | {t1_:+.2f} | {100*d2:+.3f} | {t2_:+.2f} | "
        f"{(1+bbar)*d2:+.4f}R | {d3:+.4f} | {t3_:+.2f} |")
say("")
say("| 窓 | 処置群 決着率 % | 対照群 決着率 % | 差 pp | **選択ゼロなら Manski 不要** |")
say("|---|---|---|---|---|")
for wn, wm in WN:
    sub = wm & (EXT | CTRL0)
    p1 = 100*float(dec_tw[sub & EXT].mean()); p0 = 100*float(dec_tw[sub & CTRL0].mean())
    say(f"| {wn} | {p1:.2f} | {p0:.2f} | {p1-p0:+.2f} | R\\* は全双子で定義されるので脱落なし |")
say("")

# ================= 4 族分解（S3・R 単位） =================
say("## 4 — [S3] 族分解（R 単位・反証 ④ の pp 版の R 版）")
say("")
say(f"| 窓 | 族 | 該当率 % | **Δμ(R\\*) 層化** | se | t | MDE(80%) | コスト床 {TH:.4f}R との比 |")
say("|---|---|---|---|---|---|---|---|")
FAMS = (("6h 極値のみ", F6 & ~F24 & ~FGR), ("24h 極値のみ", F24 & ~F6 & ~FGR),
        ("50 グリッドのみ", FGR & ~F6 & ~F24), ("極値族 6h∪24h", EXT), ("m≥2（2 族以上）", M0 >= 2))
for wn, wm in WN:
    for fn, g in FAMS:
        sub = wm & (g | CTRL0)
        dmu, se_, t_, _ = strat_diff(Rst, g, sub, CELL, day_tw)
        say(f"| {wn} | {fn} | {100*float(g[wm].mean()):.2f} | **{dmu:+.4f}** | {se_:.4f} | {t_:+.2f} | "
            f"{2.80*se_:.4f} | {abs(dmu)/TH:.2f}× |")
say("")

# ================= 5 在−外 の差（S4） =================
say("## 5 — [S4] 在−外 の差（反証 c76 ③ の手続き・「外は 0」と書く資格があるか）")
say("")
say("| 対比 | 在 Δμ (se) | 外 Δμ (se) | 在−外 | se | **t** | p | 逆分散プール | se | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
for fn, g in (("極値族（主セル）", EXT), ("m≥1（3 族のどれか）", M0 >= 1), ("m≥2", M0 >= 2)):
    si = IN & (g | CTRL0); so = OUTW & (g | CTRL0)
    di, sei, _, _ = strat_diff(Rst, g, si, CELL, day_tw)
    do, seo, _, _ = strat_diff(Rst, g, so, CELL, day_tw)
    dif = di - do; sed = np.sqrt(sei**2 + seo**2)
    wi = 1/sei**2; wo = 1/seo**2; dp = (di*wi + do*wo)/(wi+wo); sp = 1/np.sqrt(wi+wo)
    say(f"| {fn} | {di:+.4f} ({sei:.4f}) | {do:+.4f} ({seo:.4f}) | **{dif:+.4f}** | {sed:.4f} | "
        f"**{dif/sed:+.2f}** | {2*st.norm.sf(abs(dif/sed)):.3f} | **{dp:+.4f}** | {sp:.4f} | {dp/sp:+.2f} |")
say("")

# ================= 6 陽性対照・衛生（S5） =================
say("## 6 — [S5] 陽性対照と衛生")
say("")
say("| 窓 | 陽性 +0.05R 注入 Δμ | t | 無作為群（処置率一致・10 回）\\|t\\| 平均 | max\\|t\\| | 層なし Δμ | t | b 10 分位 Δμ | t |")
say("|---|---|---|---|---|---|---|---|---|")
for wn, wm in WN:
    sub = wm & (EXT | CTRL0)
    inj = Rst.copy(); inj[sub & EXT] += 0.05
    di_, si_, ti_, _ = strat_diff(inj, EXT, sub, CELL, day_tw)
    pr = float(EXT[sub].mean()); ts_r = []
    for _ in range(10):
        gr = rng.random(len(Jf)) < pr
        dr, sr, trr, _ = strat_diff(Rst, gr, sub, CELL, day_tw)
        if np.isfinite(trr): ts_r.append(abs(trr))
    d_n, s_n, t_n, _ = strat_diff(Rst, EXT, sub, ZERO, day_tw)
    d_b, s_b, t_b, _ = strat_diff(Rst, EXT, sub, QB, day_tw)
    say(f"| {wn} | {di_:+.4f} | **{ti_:+.2f}** | {np.mean(ts_r):.2f} | {np.max(ts_r):.2f} | "
        f"{d_n:+.4f} | {t_n:+.2f} | {d_b:+.4f} | {t_b:+.2f} |")
say("")

# ================= 7 判定 =================
say("## 7 — 判定（事前固定 5 条件・docstring が正本）")
say("")
i_ = MAIN["在 2010-2020"]; o_ = MAIN["外 2021-26H1"]
d0_in = PROF[(0.0, "在 2010-2020")][0]
vv, _ = grp(G_VAL, "在 2010-2020")
c1 = (abs(i_["d"]) >= TH) and (abs(i_["t"]) >= 2)
c2 = (np.sign(o_["d"]) == np.sign(i_["d"])) and (abs(o_["t"]) >= 1.5)
c3 = np.mean(np.abs(vv)) < abs(d0_in) / 2
c4 = i_["mde"] < TH
c5 = (abs(Rst.mean()) <= 0.01)
say(f"| 条件 | 内容 | 実測 | 判定 |")
say(f"|---|---|---|---|")
say(f"| (1) | 在 \\|Δμ\\| ≥ {TH:.4f}R ∧ \\|t\\| ≥ 2 | {abs(i_['d']):.4f}R・t {i_['t']:+.2f} | {'PASS' if c1 else '**FAIL**'} |")
say(f"| (2) | 外 同符号 ∧ \\|t\\| ≥ 1.5 | 外 {o_['d']:+.4f}R・t {o_['t']:+.2f} | {'PASS' if c2 else '**FAIL**'} |")
say(f"| (3) | 谷腕 平均\\|Δμ\\| < \\|Δμ(0)\\|/2 | {np.mean(np.abs(vv)):.4f} vs {abs(d0_in)/2:.4f} | {'PASS' if c3 else '**FAIL**'} |")
say(f"| (4) | 在 MDE(80%) < 閾値（到達可能） | {i_['mde']:.4f} vs {TH:.4f} | {'PASS' if c4 else '**FAIL**'} |")
say(f"| (5) | 無ドリフト \\|μ(R\\*)\\| ≤ 0.01R | {abs(Rst.mean()):.4f} | {'PASS' if c5 else '**FAIL**'} |")
say("")
say(f"- **H77: {'PASS' if (c1 and c2 and c3 and c4 and c5) else 'null（事前固定 FAIL）'}**")
say(f"- **本サイクルの結論の数**: 既知の外生水準（直近 6h/24h 極値）が目標バリアに重なることの出口への効果は、"
    f"**選択ゼロ・R 単位・幾何層化**で 在 **{i_['d']:+.4f}R**（MDE {i_['mde']:.4f}R）／外 **{o_['d']:+.4f}R**（MDE {o_['mde']:.4f}R）。"
    f"コスト床 {TH:.4f}R（FEED_TOL 1 単位）との比は 在 {abs(i_['d'])/TH:.2f}×・往復スプレッド {0.40/rk_med:.4f}R との比は 在 {abs(i_['d'])/(0.40/rk_med):.2f}×。")
say("")
say("### 予測の的中（事前固定 P1〜P4）")
d_near = RAT["在 2010-2020"][1]
say(f"- P1（位置は Δ=0 のデルタでなく半幅 ≈0.3·risk の谷・近傍腕は Δ=0 の 60% 以上を保つ）: "
    f"近傍比 **{d_near/d0_in:.2f}** → **{'的中' if abs(d_near/d0_in) >= 0.6 else '外れ'}**")
say(f"- P2（選択ゼロの R は コスト床 {TH:.4f}R 未満 → (1) FAIL）: 在 {abs(i_['d']):.4f}R → **{'的中' if abs(i_['d']) < TH else '外れ'}**")
say(f"- P3（外は符号不定・ただし在−外 の差が有意でなければ「外は 0」と書かない）: 下 §5 の t を参照")
say(f"- P4（決着のみ版と選択ゼロ版の差は R 換算 0.01R 未満）: §3 を参照")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
