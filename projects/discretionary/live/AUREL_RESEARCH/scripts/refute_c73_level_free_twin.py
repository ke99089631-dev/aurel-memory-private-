# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-01] 標的 = c73/c73b/c73c（本日最新 00:40）の**昇格級 2 主張**

主セルは c73 自身が null/FAIL にしている。したがって壊しに行くのは、c73 が §9 で
「新しい確定記述」「決着」として**残した 2 つ**:

  主張 A（§1-3・§9）: 「c72 §5 最重大反証 = 決着（解消）。『水準効果が地平に依らず一様なら
      near/far 検定は構造上盲目』というシナリオは、**その一様効果そのものが ≤1 pp（事実 4）**
      であることで排除された。→ c26/c57/c71/c72 の水準系 null は格下げから回復する。」
  主張 B（§1-4・§9）: 「価格水準が目標バリアに一致することの効果は 外 −0.0012R
      （80% 検出力 MDE 0.0263R）＝**本レーン初の sub-0.03R 上限**・c72 の 0.063R の 2.4〜3.5 倍緊縮。」

★ 主張 A は c73 の内部で矛盾している疑いがある（これが本走の核心）:
   事実 4（選択ゼロ Δμ）は **near−far の群差**である（c73c: clus_diff(Rst, G, ...)）。
   「地平に依らず一様な水準効果」は、near 群（72本極値の δ 以内）と far 群（＝他地平の水準・
   キリ番の近傍を含む）の**両方**に同じだけ乗るので、**群差を取った時点で打ち消される**。
   c73 §5 はまさにこれを自分で書いている（「上限 0.026R は『直近 6h 極値であることの増分』の
   上限であって、『価格水準が出口に情報を持たない』の上限ではない」）。
   つまり §1-3 は、§5 が「見えない」と認定した量を使って「見えないシナリオ」を排除している。
   → **コードで確かめる**: 真に地平一様な水準効果を注入し、c73 の 3 統計量（主セル Δx・
     選択ゼロ Δμ・DiD）が何を報告するかを測る。減衰率が分かれば、c73 の null から言える
     **正しい**上限が計算できる。

解析的な予測（走る前に書く・これが外れたら私の負け）:
   near ⊂ L（L = 水準族）は定義上厳密。far のうち L に当たる割合を f とすると
     測定 Δx の変化 = E·(1 − f)
     測定 Δμ の変化 = E·[(1+b̄_near) − f·(1+b̄_far)]  （SL→TP の 1 本の R* 変化が 1+b）
   c73 の群別 b̄ は 在 0.818 / 1.188 なので、**f = 1.818/2.188 = 0.831 で Δμ の応答は厳密に 0**。
   f > 0.831 なら**符号が逆**になる。f を実測する。

--- 事前固定（走る前・憲章 5 条・この docstring が正本）--------------------------------
データ: c73 と同一（refute_c4_scan_paths_2010_2026.json ＋ data/macro/XAU_m5_ohlc.npz のみ）。
  M5 scan 禁止・外部通信なし・読取のみ。双子抽出は c73c を**逐語再現**（seed 20261201・同一
  ループ順）。注入用 rng は別 seed 773001。
水準族 L（地平を跨ぐ・事前固定・走ってから足さない）:
  極値 N ∈ {72, 288, 576}（各 high/low・shift(1)）＋ キリ番 G ∈ {50, 100} ＋ 前 JST 日の高安。
  → 合計 10 本。帯は主セルと同じ δ = 0.25·risk。
R1（核心・一様効果への検出力）: L に当たる双子へ「SL→TP を確率 p で反転」を注入し真の効果
  E ∈ {1, 2, 5} pp を作る。測るのは c73 の 3 統計量。
  **破断条件 B1**: E = 5 pp に対し 主セル Δx の回復が < 25%（|ΔΔx| < 1.25 pp）であり、かつ
  c73 の外 bound から逆算した**補正後の一様効果の上限が > 3 pp** なら、主張 A の「≤1 pp」は
  根拠を失う（= c26/c57/c71/c72 の「回復」は取り下げ）。
R2（陽性対照の取り違え）: c73 事実 2 の陽性対照 ② は「全双子 x̄ が −0.19 → +0.87 pp」＝**水準
  (level) の移動**で、事前固定の検定統計量は **Δx（群差）**。同じ +0.0005R/本 を注入して
  **Δx** を測る。**破断条件 B2**: x̄ が > 0.8 pp 動くのに Δx が < 0.25 pp しか動かないなら、
  この対照は事前固定統計量の検出力を保証しない。
R3（候補 142 の一般化）: 族 sd / クラスタ se を 3 窓すべてで取り、9 draw の sd に χ² CI を付ける。
  **破断条件 B3**: 比が 1.5 未満の窓が 3 窓中 2 つ以上なら「1.9〜2.0 倍」は在だけの読みで、
  §8-4 の遡及適用（c26/c57/c71/c72 の t を 2 で割る）は不当。
R4（別分割・プール）: (a) 在/外 の逆分散プール ＋ 異質性検定、同じプールを 9 プラセボにも適用。
  (b) 別分割 4 種（2010-17/2018-26・奇/偶年・年ブロック 3 分割の各外）。
  **破断条件 B4**: プール |Δμ| ≥ 0.015R かつ |t| ≥ 2.5 かつ プラセボのプール max < 実測、
  または 別分割の外側 4 本のうち 2 本以上が |Δμ| > 0.0263R（主張 B の自称上限）を超えるなら、
  「外 −0.0012R を上限として採る」は分割選択の産物。
R5（コスト ×2）: FEED_TOL 0.1 → 0.2 USD（バリア判定と R* の両方）で再 simulate。
  **破断条件 B5**: 外 Δμ が自称 MDE 0.0263R より大きく動くなら上限は費用仮定に依存。
R6（分割漏れ）: 双子は実本の ±28 暦日から引くので、在の双子が外の実本から幾何を継承し得る。
  件数を数え、donor 窓 == 双子窓 に限って主表を再計算。
R7（「独立な 2 帰無」の独立性）: 反証レーン 11-30 の b 置換帰無と c73 の双子帰無は、どちらも
  ヒット条件が |b − gap| ≤ 0.25 に代数還元され **b の周辺分布を共有**する。双子でも還元が
  厳密に成立するかを数える（不一致本数）。成立するなら「帰無の作り方が全く違う」は過大。

生存条件: B1〜B5 がすべて不発火なら verdict = survived。B1 発火 = 主張 A broken。
  B4 or B5 発火 = 主張 B broken。
安全: 発注なし・本番ファイル非編集・執行機/MT5/プロップ非接触・書込は AUREL_RESEARCH/ のみ。
"""
import json, os, time
import numpy as np, pandas as pd

T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c73_level_free_twin.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

# ---------------------------------------------------------------- data (read-only)
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]
NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te); assert (TS[ix] == te).all()
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)
yr_real = tr["year"].to_numpy(int)
exit_real = tr["exit"].to_numpy()

# ---- c73c の双子抽出を逐語再現（seed・ループ順ともに同一） --------------------------
rng = np.random.default_rng(20261201)
sh = pd.Series(HI); sl = pd.Series(LO)
RMAX = sh.rolling(72).max().shift(1).to_numpy(); RMIN = sl.rolling(72).min().shift(1).to_numpy()
K = 16; SPAN_S = 28 * 288; NMAX = 288
FLAT = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLAT) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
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
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        hh = HI[idx]; ll = LO[idx]
        ent = CL[jj]; slv = ent - sg * rr; tpv = ent + sg * bo * rr
        buy = sg > 0
        sl_hit = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        tp_hit = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sl_hit.any(1), sl_hit.argmax(1), 10**6); kt = np.where(tp_hit.any(1), tp_hit.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
        rt[sl_] = sg * (CL[jj + MAXH] - ent) / rr
    return out, rt

def rep(a): return np.repeat(a, K)
Jf = JS.ravel(); sg_f = rep(s); rk_f = rep(risk); b_f = rep(b); ft_f = rep(ft); q_f = rep(q)
yr_donor = rep(yr_real); id_donor = np.repeat(np.arange(N_), K)
RS, RT = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; tp_tw = (RS == 1).astype(float)
Rst = np.where(RS == 1, b_f + ft_f, np.where(RS == 0, -(1 - ft_f), RT))
x_tw = tp_tw - q_f
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = RMAX[Jf]; lx = RMIN[Jf]; okv = np.isfinite(hx) & np.isfinite(lx)
d_min = np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx))
DELTA = 0.25 * rk_f
G = (d_min <= DELTA) & okv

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

W = {"在 2010-2020": (yr_tw <= 2020), "外 2021-26H1": (yr_tw >= 2021), "近年 2024-26H1": (yr_tw >= 2024)}

say(f"# [REFUTE c73] 標的 = c73 の昇格級 2 主張（主張 A 一様効果 ≤1pp・主張 B sub-0.03R 上限） — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"scripts/refute_c73_level_free_twin.py ／ 双子 {len(Jf)} 本（c73c 逐語再現）")
# 再現性チェック
rep_chk = []
for wn, wm in W.items():
    da, sa, ta, n1, n0, nd = clus_diff(Rst, G, day_tw, wm & okv)
    rep_chk.append((wn, da, ta, 2.80 * sa, n1, n0))
say(f"再現確認: " + " ／ ".join(f"{w} Δμ {v:+.4f} (t {t:+.2f}・MDE {m:.4f}・n {a}/{b_})"
                               for w, v, t, m, a, b_ in rep_chk))
say(f"（c73c 原表: 在 -0.0257 (-4.03) 0.0179 39408/147792 ／ 外 -0.0012 (-0.13) 0.0263 18377/104887）")
say("")

# ================================================================ 水準族 L
LVL = {}
for N in (72, 288, 576):
    LVL[f"hi{N}"] = pd.Series(HI).rolling(N).max().shift(1).to_numpy()[Jf]
    LVL[f"lo{N}"] = pd.Series(LO).rolling(N).min().shift(1).to_numpy()[Jf]
for Gr in (50.0, 100.0):
    LVL[f"rd{int(Gr)}"] = Gr * np.round(T_tw / Gr)        # 最近接キリ番（距離 0 の基準点）
dayj = (TS + 9 * 3600) // 86400
gh = pd.Series(HI).groupby(dayj).max(); gl = pd.Series(LO).groupby(dayj).min()
LVL["pdh"] = gh.shift(1).reindex(dayj).to_numpy()[Jf]
LVL["pdl"] = gl.shift(1).reindex(dayj).to_numpy()[Jf]

dmin_fam = np.full(len(Jf), np.inf)
hit_each = {}
for k, v in LVL.items():
    dd = np.abs(T_tw - v)
    hit_each[k] = (dd <= DELTA) & np.isfinite(dd)
    dmin_fam = np.minimum(dmin_fam, np.where(np.isfinite(dd), dd, np.inf))
AFF = (dmin_fam <= DELTA)                                  # L に当たる = 一様効果が乗る双子

say("## R1 前段 — 水準族 L（10 本・地平跨ぎ）の被覆 f = far 群のうち L に当たる割合")
say("| 窓 | near 群が L に入る率 | **far 群が L に入る率 f** | 全体 | b̄ near / far | 一様効果 Δμ の減衰係数 (1+b̄n) − f(1+b̄f) |")
say("|---|---|---|---|---|---|")
FTAB = {}
for wn, wm in W.items():
    m = wm & okv
    fn = AFF[m & G].mean(); ff = AFF[m & ~G].mean(); fa = AFF[m].mean()
    bn = b_f[m & G].mean(); bf = b_f[m & ~G].mean()
    coef_mu = (1 + bn) - ff * (1 + bf)
    FTAB[wn] = dict(fn=fn, ff=ff, bn=bn, bf=bf, coef_mu=coef_mu)
    say(f"| {wn} | {100*fn:.2f}% | **{100*ff:.2f}%** | {100*fa:.2f}% | {bn:.3f} / {bf:.3f} | **{coef_mu:+.3f}** |")
say("")
say("内訳（全双子・各水準に当たる率）: " + " ／ ".join(f"{k} {100*v[okv].mean():.1f}%" for k, v in hit_each.items()))
say("")

# ================================================================ R1 注入
say("## R1（核心）— 真に「地平一様」な水準効果 E を注入して c73 の 3 統計量が何を言うか")
say("注入 = L に当たる双子（near 群は定義上すべて含む）の SL を確率 p で TP に反転し、真の効果を E pp にする。")
say("| 窓 | 真の E (pp) | **主セル Δx の変化 (pp)** | 回復率 | **選択ゼロ Δμ の変化 (R)** | Δx 注入後 (t) | Δμ 注入後 (t) |")
say("|---|---|---|---|---|---|---|")
irng = np.random.default_rng(773001)
R1 = {}
base_dx = {}; base_dmu = {}
for wn, wm in W.items():
    m = wm & okv
    dx0 = clus_diff(x_tw, G, day_tw, m & dec_tw)[0]
    dmu0 = clus_diff(Rst, G, day_tw, m)[0]
    base_dx[wn] = dx0; base_dmu[wn] = dmu0
    slrate = (RS[m & AFF] == 0).mean()
    R1[wn] = {}
    for E in (0.01, 0.02, 0.05):
        p = E / max(slrate, 1e-9)
        flip = m & AFF & (RS == 0) & (irng.random(len(Jf)) < p)
        RSi = RS.copy(); RSi[flip] = 1
        tpi = (RSi == 1).astype(float); xi = tpi - q_f
        Rsi = np.where(RSi == 1, b_f + ft_f, np.where(RSi == 0, -(1 - ft_f), RT))
        deci = RSi >= 0
        dx1, _, tx1 = clus_diff(xi, G, day_tw, m & deci)[:3]
        dm1, _, tm1 = clus_diff(Rsi, G, day_tw, m)[:3]
        R1[wn][E] = dict(ddx=dx1 - dx0, ddmu=dm1 - dmu0, dx1=dx1, tx1=tx1, dm1=dm1, tm1=tm1)
        say(f"| {wn} | {100*E:.0f} | **{100*(dx1-dx0):+.2f}** | {100*(dx1-dx0)/(100*E):.1%} | "
            f"**{dm1-dmu0:+.4f}** | {100*dx1:+.2f} ({tx1:+.2f}) | {dm1:+.4f} ({tm1:+.2f}) |")
say("")

# --- DiD も一様効果で潰れるか（実本側にも同じ効果を乗せる） ----------------------
T_re = CL[ix] + s * b * risk
hxr = RMAX[ix]; lxr = RMIN[ix]; okr = np.isfinite(hxr) & np.isfinite(lxr)
Gr_ = (np.minimum(np.abs(T_re - hxr), np.abs(T_re - lxr)) <= 0.25 * risk) & okr
dmin_re = np.full(N_, np.inf)
for N in (72, 288, 576):
    for arr, fn_ in ((pd.Series(HI).rolling(N).max().shift(1).to_numpy(), None),
                     (pd.Series(LO).rolling(N).min().shift(1).to_numpy(), None)):
        dd = np.abs(T_re - arr[ix]); dmin_re = np.minimum(dmin_re, np.where(np.isfinite(dd), dd, np.inf))
for Gr2 in (50.0, 100.0):
    dmin_re = np.minimum(dmin_re, np.abs(T_re - Gr2 * np.round(T_re / Gr2)))
for arr in (gh.shift(1).reindex(dayj).to_numpy(), gl.shift(1).reindex(dayj).to_numpy()):
    dd = np.abs(T_re - arr[ix]); dmin_re = np.minimum(dmin_re, np.where(np.isfinite(dd), dd, np.inf))
AFFr = dmin_re <= 0.25 * risk
x_re = (exit_real == "TP").astype(float) - q
dec_re = exit_real != "TIME"
day_re = TS[ix] // 86400
Wr = {"在 2010-2020": yr_real <= 2020, "外 2021-26H1": yr_real >= 2021, "近年 2024-26H1": yr_real >= 2024}

say("## R1b — DiD（c73 が「決着」に使った副検定）も一様効果で潰れるか（実本側にも同じ E を注入）")
say("| 窓 | far 被覆 f 実本 / 双子 | DiD 基準 (pp) | E=5pp 注入後 DiD (pp) | **DiD の変化** |")
say("|---|---|---|---|---|")
for wn in W:
    mw = W[wn] & okv; mr = Wr[wn] & okr
    dre0 = clus_diff(x_re, Gr_, day_re, mr & dec_re)[0]
    dtw0 = clus_diff(x_tw, G, day_tw, mw & dec_tw)[0]
    did0 = dre0 - dtw0
    E = 0.05
    slr_r = (exit_real[mr & AFFr] == "SL").mean()
    pr = E / max(slr_r, 1e-9)
    fr = irng.random(N_) < pr
    xr_i = x_re.copy(); bump = mr & AFFr & (exit_real == "SL") & fr
    xr_i[bump] = 1.0 - q[bump]
    slrate = (RS[mw & AFF] == 0).mean(); p = E / max(slrate, 1e-9)
    flip = mw & AFF & (RS == 0) & (irng.random(len(Jf)) < p)
    RSi = RS.copy(); RSi[flip] = 1
    xi = (RSi == 1).astype(float) - q_f; deci = RSi >= 0
    dre1 = clus_diff(xr_i, Gr_, day_re, mr & dec_re)[0]
    dtw1 = clus_diff(xi, G, day_tw, mw & deci)[0]
    did1 = dre1 - dtw1
    say(f"| {wn} | {100*AFFr[mr & ~Gr_].mean():.1f}% / {100*AFF[mw & ~G].mean():.1f}% | "
        f"{100*did0:+.2f} | {100*did1:+.2f} | **{100*(did1-did0):+.2f}** |")
say("")

# ================================================================ R2 陽性対照の取り違え
say("## R2 — c73 事実 2 の陽性対照 ②（+0.0005R/本 ドリフト）は x̄ で測られていた。Δx で測り直す")
say("| 窓 | x̄ 基準 (pp) | x̄ 注入後 (pp) | **x̄ の変化** | Δx 基準 (pp) | Δx 注入後 (pp) | **Δx の変化** |")
say("|---|---|---|---|---|---|---|")
# ドリフト注入: 1 本 +0.0005R/bar を建玉から決着までの価格に乗せる近似として、
# c73 と同じく「決着までの本数 × 0.0005R だけ TP 側に寄る」= TP 閾値を実効的に下げる。
# 実装: 双子の path に線形ドリフトを乗せて再 simulate（最も素直・近似なし）。
DRIFT = 0.0005
def simulate_drift(j, sgn, rk, bb, dr, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8); rt = np.zeros(M)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        add = (sg * dr * rr)[:, None] * AR[None, :]          # 建玉方向へ dr·risk/本
        hh = HI[idx] + add; ll = LO[idx] + add
        ent = CL[jj]; slv = ent - sg * rr; tpv = ent + sg * bo * rr
        buy = sg > 0
        sl_hit = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        tp_hit = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sl_hit.any(1), sl_hit.argmax(1), 10**6); kt = np.where(tp_hit.any(1), tp_hit.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
        rt[sl_] = sg * (CL[jj + MAXH] - ent) / rr + dr * MAXH
    return out, rt
RSd, RTd = simulate_drift(Jf, sg_f, rk_f, b_f, DRIFT)
xd = (RSd == 1).astype(float) - q_f; decd = RSd >= 0
R2 = {}
for wn, wm in W.items():
    m = wm & okv
    xb0 = x_tw[m & dec_tw].mean(); xb1 = xd[m & decd].mean()
    dx0 = clus_diff(x_tw, G, day_tw, m & dec_tw)[0]
    dx1 = clus_diff(xd, G, day_tw, m & decd)[0]
    R2[wn] = dict(dxbar=xb1 - xb0, ddx=dx1 - dx0)
    say(f"| {wn} | {100*xb0:+.2f} | {100*xb1:+.2f} | **{100*(xb1-xb0):+.2f}** | "
        f"{100*dx0:+.2f} | {100*dx1:+.2f} | **{100*(dx1-dx0):+.2f}** |")
say("")

# ================================================================ R3 候補 142
say("## R3 — 候補 142「族 sd はクラスタ se の 1.9〜2.0 倍」は在だけの読みか")
say("| 窓 | 実測 Δμ | クラスタ se | 族 sd (9 draw) | **比** | 族 sd の 95% χ² CI | 比の CI |")
say("|---|---|---|---|---|---|---|")
from scipy import stats as st_
R3 = {}
for wn, wm in W.items():
    m = wm & okv
    da, sa = clus_diff(Rst, G, day_tw, m)[:2]
    vals = []
    for mm in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        gp = (np.abs(T_tw - (lx + mm * (hx - lx))) <= DELTA) & okv
        dp = clus_diff(Rst, gp, day_tw, m)[0]
        if np.isfinite(dp): vals.append(dp)
    arr = np.array(vals); sdp = arr.std(ddof=1); nu = len(arr) - 1
    lo_ = sdp * np.sqrt(nu / st_.chi2.ppf(0.975, nu)); hi_ = sdp * np.sqrt(nu / st_.chi2.ppf(0.025, nu))
    R3[wn] = dict(se=sa, sd=sdp, ratio=sdp / sa, lo=lo_ / sa, hi=hi_ / sa)
    say(f"| {wn} | {da:+.4f} | {sa:.4f} | {sdp:.4f} | **{sdp/sa:.2f}×** | [{lo_:.4f}, {hi_:.4f}] | [{lo_/sa:.2f}, {hi_/sa:.2f}] |")
say("")

# ================================================================ R4 プール・別分割
say("## R4a — 在/外 の逆分散プールと異質性（c73 は外だけを上限に採った）")
mi = W["在 2010-2020"] & okv; mo = W["外 2021-26H1"] & okv
di, si = clus_diff(Rst, G, day_tw, mi)[:2]
do, so = clus_diff(Rst, G, day_tw, mo)[:2]
wi = 1 / si ** 2; wo = 1 / so ** 2
dp_ = (wi * di + wo * do) / (wi + wo); sp_ = 1 / np.sqrt(wi + wo)
het = (di - do) / np.sqrt(si ** 2 + so ** 2)
say(f"- 在 {di:+.4f} (se {si:.4f}) ／ 外 {do:+.4f} (se {so:.4f})")
say(f"- **逆分散プール Δμ = {dp_:+.4f}R (se {sp_:.4f}・t {dp_/sp_:+.2f}・MDE 2.80se {2.80*sp_:.4f})**")
say(f"- 異質性（在 − 外）= {di-do:+.4f} (t {het:+.2f}) → 在/外 が別物という証拠は {'弱い' if abs(het)<2 else '有意'}")
pool_pl = []
for mm in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
    gp = (np.abs(T_tw - (lx + mm * (hx - lx))) <= DELTA) & okv
    a1, s1 = clus_diff(Rst, gp, day_tw, mi)[:2]; a2, s2 = clus_diff(Rst, gp, day_tw, mo)[:2]
    if np.isfinite(a1) and np.isfinite(a2) and s1 > 0 and s2 > 0:
        w1 = 1 / s1 ** 2; w2 = 1 / s2 ** 2
        pool_pl.append((w1 * a1 + w2 * a2) / (w1 + w2))
pool_pl = np.array(pool_pl)
say(f"- 同じプールをプラセボ 9 本に適用: min..max = {pool_pl.min():+.4f} .. {pool_pl.max():+.4f}・"
    f"max|·| = {np.abs(pool_pl).max():.4f}・sd {pool_pl.std(ddof=1):.4f}")
say(f"- → プラセボ max|·| {np.abs(pool_pl).max():.4f} {'≥' if np.abs(pool_pl).max() >= abs(dp_) else '<'} |実測プール| {abs(dp_):.4f}")
say("")

say("## R4b — 別の在/外分割（主張 B の『外 −0.0012R』は分割の産物か）")
say("| 分割 | 在 Δμ (t) | **外 Δμ (t)** | 外 MDE | 外 \\|Δμ\\| > 0.0263R か |")
say("|---|---|---|---|---|")
SPL = {
    "c73 原型 2010-20 / 2021-26H1": (yr_tw <= 2020, yr_tw >= 2021),
    "中点 2010-17 / 2018-26H1": (yr_tw <= 2017, yr_tw >= 2018),
    "奇年 / 偶年": (yr_tw % 2 == 1, yr_tw % 2 == 0),
    "前半偶/後半奇 混合 (2010-13,2018-21 / 他)": (np.isin(yr_tw, [2010, 2011, 2012, 2013, 2018, 2019, 2020, 2021]),
                                                  ~np.isin(yr_tw, [2010, 2011, 2012, 2013, 2018, 2019, 2020, 2021])),
    "3 分割の最終 2010-15 / 2022-26H1": (yr_tw <= 2015, yr_tw >= 2022),
}
B4b = 0
for nm, (mi_, mo_) in SPL.items():
    a1, s1, t1 = clus_diff(Rst, G, day_tw, mi_ & okv)[:3]
    a2, s2, t2 = clus_diff(Rst, G, day_tw, mo_ & okv)[:3]
    over = abs(a2) > 0.0263
    if over and nm != "c73 原型 2010-20 / 2021-26H1": B4b += 1
    say(f"| {nm} | {a1:+.4f} ({t1:+.2f}) | **{a2:+.4f} ({t2:+.2f})** | {2.80*s2:.4f} | {'**はい**' if over else 'いいえ'} |")
say("")

# ================================================================ R5 コスト ×2
say("## R5 — コスト ×2（FEED_TOL 0.1 → 0.2 USD・バリア判定と R* の両方）")
FT2 = 2 * FT; ft2_f = FT2 / rk_f
RS2, RT2 = simulate(Jf, sg_f, rk_f, b_f, ftv=FT2)
q2_f = (1 - ft2_f) / (1 + b_f)
Rst2 = np.where(RS2 == 1, b_f + ft2_f, np.where(RS2 == 0, -(1 - ft2_f), RT2))
x2 = (RS2 == 1).astype(float) - q2_f; dec2 = RS2 >= 0
say("| 窓 | Δμ 原 (t) | **Δμ コスト×2 (t)** | 変化 | 自称 MDE 超か | Δx 原 (t) | Δx ×2 (t) |")
say("|---|---|---|---|---|---|---|")
B5 = False
for wn, wm in W.items():
    m = wm & okv
    a0, _, t0 = clus_diff(Rst, G, day_tw, m)[:3]
    a1, s1, t1 = clus_diff(Rst2, G, day_tw, m)[:3]
    x0_, _, tx0 = clus_diff(x_tw, G, day_tw, m & dec_tw)[:3]
    x1_, _, tx1 = clus_diff(x2, G, day_tw, m & dec2)[:3]
    if wn.startswith("外") and abs(a1 - a0) > 0.0263: B5 = True
    say(f"| {wn} | {a0:+.4f} ({t0:+.2f}) | **{a1:+.4f} ({t1:+.2f})** | {a1-a0:+.4f} | "
        f"{'**はい**' if (wn.startswith('外') and abs(a1-a0) > 0.0263) else 'いいえ'} | "
        f"{100*x0_:+.2f} ({tx0:+.2f}) | {100*x1_:+.2f} ({tx1:+.2f}) |")
say(f"- 全双子 μ(R*) 原 {Rst.mean():+.4f}R → ×2 {Rst2.mean():+.4f}R（無ドリフト基準 0）")
say("")

# ================================================================ R6 分割漏れ
say("## R6 — ±28 暦日の双子抽出で donor（実本）窓と双子窓が食い違う件数")
mis_i = int(((yr_tw <= 2020) & (yr_donor >= 2021)).sum()); mis_o = int(((yr_tw >= 2021) & (yr_donor <= 2020)).sum())
say(f"- 在の双子だが donor は外の実本: **{mis_i} 本**（在 {int((yr_tw<=2020).sum())} の {100*mis_i/max(int((yr_tw<=2020).sum()),1):.2f}%）")
say(f"- 外の双子だが donor は在の実本: **{mis_o} 本**（外 {int((yr_tw>=2021).sum())} の {100*mis_o/max(int((yr_tw>=2021).sum()),1):.2f}%）")
same = ((yr_tw <= 2020) == (yr_donor <= 2020))
say("| 窓 | Δμ 原 (t) | **Δμ donor 窓一致のみ (t)** | n |")
say("|---|---|---|---|")
for wn, wm in W.items():
    m = wm & okv
    a0, _, t0 = clus_diff(Rst, G, day_tw, m)[:3]
    a1, _, t1, n1, n0, _ = clus_diff(Rst, G, day_tw, m & same)
    say(f"| {wn} | {a0:+.4f} ({t0:+.2f}) | **{a1:+.4f} ({t1:+.2f})** | {n1}/{n0} |")
say("")

# ================================================================ R7 独立性
say("## R7 — 「全く違う 2 つの帰無」の独立性（どちらも |b − gap| ≤ 0.25 に還元され b を共有）")
gap_tw = np.where(np.abs(T_tw - hx) <= np.abs(T_tw - lx), sg_f * (hx - ent_tw) / rk_f, sg_f * (lx - ent_tw) / rk_f)
red = (np.abs(b_f - np.abs(gap_tw)) <= 0.25) | (np.abs(b_f - gap_tw) <= 0.25)
agree = int((red[okv] == G[okv]).sum()); tot = int(okv.sum())
say(f"- 双子でも代数還元は厳密: 一致 {agree}/{tot}（不一致 {tot-agree} 本・{100*(tot-agree)/tot:.4f}%）")
say(f"- b の周辺分布は実本と双子で**完全に同一**（継承なので定義上）。反証レーン 11-30 の b 置換帰無も b 周辺を保存。")
say(f"  → 2 帰無が共有するのは『b の分布』であり、異なるのは gap の出所（実エントリ足 vs 無作為足）だけ。")
say("")

# ================================================================ 判定
say("## 破断条件の判定（事前固定）")
E5 = R1["在 2010-2020"][0.05]; E5o = R1["外 2021-26H1"][0.05]
recov_i = abs(E5["ddx"]) / 0.05; recov_o = abs(E5o["ddx"]) / 0.05
att_o = max(abs(FTAB["外 2021-26H1"]["coef_mu"]), 1e-9)
corrected_bound_x = 0.0263 / max(1 - FTAB["外 2021-26H1"]["ff"], 1e-9)  # Δμ スケールでの補正上限
B1 = (recov_i < 0.25) and (corrected_bound_x > 0.03)
B2 = (abs(R2["在 2010-2020"]["dxbar"]) > 0.008) and (abs(R2["在 2010-2020"]["ddx"]) < 0.0025)
nb3 = sum(1 for v in R3.values() if v["ratio"] < 1.5)
B3 = nb3 >= 2
B4 = ((abs(dp_) >= 0.015) and (abs(dp_ / sp_) >= 2.5) and (np.abs(pool_pl).max() < abs(dp_))) or (B4b >= 2)
say(f"- **B1（主張 A）**: E=5pp の一様効果に対し 主セル Δx の回復率 在 {recov_i:.1%} ／ 外 {recov_o:.1%}；"
    f"補正後の一様効果上限 ≈ {corrected_bound_x:.4f}R → **{'発火＝主張 A broken' if B1 else '不発火'}**")
say(f"- **B2（陽性対照 ②）**: 在 x̄ の変化 {100*R2['在 2010-2020']['dxbar']:+.2f} pp vs Δx の変化 "
    f"{100*R2['在 2010-2020']['ddx']:+.2f} pp → **{'発火' if B2 else '不発火'}**")
say(f"- **B3（候補 142）**: 比 < 1.5 の窓 {nb3}/3 → **{'発火＝候補 142 は在だけの読み' if B3 else '不発火'}**")
say(f"- **B4（主張 B）**: プール {dp_:+.4f} (t {dp_/sp_:+.2f})・プラセボプール max {np.abs(pool_pl).max():.4f}・"
    f"別分割の外で 0.0263R 超 {B4b} 本 → **{'発火' if B4 else '不発火'}**")
say(f"- **B5（コスト）**: → **{'発火' if B5 else '不発火'}**")
say("")
say(f"総時間 {time.time()-T_START:.1f} s")
