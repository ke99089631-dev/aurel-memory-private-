# -*- coding: utf-8 -*-
"""
[反証レーン 2026-12-02 09:30] c77 を壊しに行く — 標的は「c77 自身の 3 つの新しい positive 主張」

c77 は主セルを自分で null と判定済み（事前固定 FAIL 条件 2）。よって壊す対象は null 判定ではなく、
c77 が**新しく主張した 3 点**と、c77 が**昇格候補になりかけた 1 本の腕**である:

  (T1) 事実 5「処置 ⟺ |fav6 − b| ≤ 0.25 の Jaccard 0.830 ＝ 水準効果と順方向レンジ幾何は
       本設計では分離識別されない」＝ c77 が「本サイクル最大の成果」と書いた主張。
  (T2) 事実 3/4「位置プロファイルは非対称・効果は標的の先 0.6·risk まで広がる片側領域・
       よって反証レーン 12-02 の『標的位置に局在』は broken」。根拠は「0.1≤|Δ|≤0.6 の 12 腕で
       |t|≥2 が 7/12」と 非対称統計 A = Δμ(+0.6) − Δμ(−0.6) = −0.0273R (t −2.25)。
  (T3) §9「継続（high・唯一の生きた仮説）H77-1: 条件づけているのは無次元の到達余裕 ψ = fav6/b」。
  (T4) ★c77 の表に埋まっている**事前固定 5 条件を在外とも満たす唯一の腕**: Δ=+0.60
       （在 −0.0190 t −2.05／外 −0.0254 t −2.00・Jaccard vs Δ=0 は 0.061 ＝ ほぼ別標本・
        c77c では b×fav6 層化で 在 −0.0284 t −2.16／外 −0.0499 t −2.61 に**強まる**）。
       c77 本文はこれを「非対称の証拠」としてしか扱わず、**在外同符号かつ両方 |t|≥2 という
       事前固定 (1)(2) 相当の性質を一度も指摘していない**。昇格候補の実体はここにある。

---- 事前固定（走る前・補遺 C・seed 20261201 で c77 とビット一致を assert する） ----

攻撃 R1（代数）: F6 は fav6/adv6 の**恒等式**か。
  予測 P-R1: F6 ⟺ (|fav6−b|≤0.25) ∨ (|adv6+b|≤0.25) が**不一致 0 本で厳密に成立**し、
  Jaccard(EXT, 4 条件の和) ≥ 0.99。→ 成立すれば T1 の 0.830 は「経験的な同定診断」ではなく
  **定義の言い換え**であり、「2 つの機構が分離できない」ではなく「1 つの量に 2 つの名前が付いていた」。
  さらに fav6 + adv6 = b/u を assert（＝ b×u セル内では fav6 と adv6 は**決定論的に 1 対 1**）。
  これが成立すると c77 の b×fav6 層化は「交絡の統制」ではなく **処置の決定関数での条件づけ**＝
  positivity 違反であり、**減衰を効果の不在の証拠として使えない**（c77 §5/§9 はそう使っている）。

攻撃 R2（profile は 1 本の単変量曲線か）: 23 腕を「fav 側だけ・F24 もグリッドも使わない」処置
  g(Δ) = |fav6 − (b+Δ)| ≤ 0.25 で再計算し、c77 の 23 腕と相関を取る。
  予測 P-R2: r ≥ 0.90。かつ (fav6−b) の 0.1 刻みビン曲線が同じ形を描く。
  → 成立すれば「水準」は profile のどこにも寄与しておらず、T2 の「非対称」は
  **単変量回帰 E[R*|fav6−b] の形**にすぎない（非対称なのは当たり前・水準の同一性の反証でも証拠でもない）。

攻撃 R3（profile は処置側か対照側か）: 各 Δ で 3 変種 — (a) g(Δ) vs c0(Δ)（c77 の版）／
  (b) g(Δ) vs CTRL0 固定／(c) EXT 固定 vs c0(Δ)。
  予測 P-R3: (c) は全腕 |t| < 2（profile は処置側で生じている）。**(c) が立つなら profile は
  対照定義のドリフトの産物＝ T2 は artifact**。

攻撃 R4（多重検定・相関を無視しない）: 23 腕の層化推定子の**影響関数を日集約**して相関行列を作り、
  MVN から max|t| の族内 5% 臨界値を出す（Bonferroni は相関で保守的すぎ、素の |t|≥2 は甘すぎ）。
  予測 P-R4: 臨界値 ≈ 2.4〜2.9。Δ=0 近傍（Jaccard 0.47〜0.83 ＝ ほぼ同一標本）は通る。
  **Δ=+0.60（T4）は通らない**。かつ A(Δ) を 11 ペア全部で計算し ±0.6 の順位を出す
  → **±0.6 が最大 |t| なら A は選択後統計**であり t −2.25 は族内で有意でない。

攻撃 R5（別の在外分割・時間分割）: Δ=0 と Δ=+0.6 について 年別／5 等分連続ブロック／
  別分割（2010-17 vs 2018-26）／leave-one-year-out。
  予測 P-R5: Δ=+0.6 の在の符号は 2 年以下の寄与に依存し、LOO のレンジがコスト床 0.0281R を跨ぐ。

攻撃 R6（プラセボ系列・c77 が一度も走らせていない種類）: 水準系列を **同時刻・7 日前（2016 足前）**の
  rolling 極値に差し替えて 23 腕を再走（b×u 層化は実物の u を使い設計を保存）。
  予測 P-R6: プラセボ profile の max|t| < R4 の臨界値（＝族として平坦）。
  **平坦でなければ、profile は水準でも幾何でもなく双子設計そのものの産物。**

攻撃 R7（経済・フィルタとしての実額）: |Δμ| × 該当率 を 1 本あたりの改善として印字し、
  往復スプレッドと**その 2 倍**（コスト倍・補遺 C）と比べる。

データ = data/refute_c4_scan_paths_2010_2026.json ＋ data/macro/XAU_m5_ohlc.npz ＋
  data/refute_c75_twins.npz（Jf/RS 一致 assert 用）。**M5 scan 無し・MT5 無し・外部通信無し・
  発注無し・本番ファイル非編集。** 書込は data/refute_c77_level_is_fav6.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd
from scipy import stats as st

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c77_level_is_fav6.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

# ================= 基礎（c77 と同一コード・同一 seed） =================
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
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = Hx72[Jf]; lx = Lx72[Jf]; R6 = hx - lx; h24 = H288[Jf]; l24 = L288[Jf]
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
dd = 0.25 * rk_f

zc = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
assert (zc["Jf"] == Jf).all() and (zc["RS"] == RS).all()

say(f"# [REFUTE c77] 「水準効果」は fav6 の別名か — c77 の 3 主張 + 埋もれた 1 腕を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c77_level_is_fav6.py・事前固定は docstring が正本・seed 20261201・既存キャッシュのみ・M5 scan 無し・読取専用・発注なし)")
say("")
say(f"- 双子 {len(Jf)}・親 {N_}・K {K}・**c75/c76/c77 キャッシュと Jf/RS ビット一致 assert 通過**")
say(f"- 母数 OKM {int(OKM.sum())}（{100*OKM.mean():.2f}%）・無ドリフト μ(R\\*) {Rst.mean():+.4f}R")
rk_med = float(np.median(rk_f)); TH = round(float(np.median(ft_f)), 4)
say(f"- コスト床（c77 と同一の定義）= FEED_TOL/risk 中央値 **{TH:.4f}R**・片道 {0.20/rk_med:.4f}R・往復 **{0.40/rk_med:.4f}R**・**2 倍コスト（往復×2）{0.80/rk_med:.4f}R**")
say("")

# ================= 推定子（c77 と同一 + 影響関数を返す） =================
def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q

UD, DIDX = np.unique(day_tw, return_inverse=True); NDAY = len(UD)

def strat(y, g, msk, stt, cl=None, min_cell=10, want_h=False):
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(stt); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for Lb in labs:
        sel = idx[stt[idx] == Lb]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[Lb] = len(sel); dq[Lb] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0:
        return (np.nan, np.nan, np.nan, 0.0, np.zeros(NDAY)) if want_h else (np.nan, np.nan, np.nan, 0.0)
    delta = 0.0
    for Lb, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[Lb]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    Hd = np.bincount(DIDX, weights=h, minlength=NDAY)
    se = float(np.sqrt((Hd ** 2).sum()))
    t_ = float(delta / se) if se > 0 else np.nan
    cov = tot / max(int(mm.sum()), 1)
    return (float(delta), se, t_, cov, Hd) if want_h else (float(delta), se, t_, cov)

QB = dec10(b_f, OKM); QU = dec10(u, OKM)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1

# 正負方向の正規化距離（trailing＝建玉足を含まない）
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f
adv6 = np.where(sg_f > 0, ent_tw - lx, hx - ent_tw) / rk_f
fav24 = np.where(sg_f > 0, h24 - ent_tw, ent_tw - l24) / rk_f
adv24 = np.where(sg_f > 0, ent_tw - l24, h24 - ent_tw) / rk_f

def fam_ind(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr
F6, F24, FGR = fam_ind(T_tw); M0 = F6.astype(int) + F24.astype(int) + FGR.astype(int)
EXT = F6 | F24; CTRL0 = (M0 == 0)
IN = (yr_tw <= 2020) & OKM; OUTW = (yr_tw >= 2021) & OKM
WN = (("在", IN), ("外", OUTW))

# ================= R1 代数 =================
say("## R1 — 攻撃 1（代数）: 処置 F6 は fav6/adv6 の**恒等式**である")
say("")
A6 = (np.abs(fav6 - b_f) <= 0.25); B6 = (np.abs(adv6 + b_f) <= 0.25)
F6_alg = (A6 | B6) & ok
A24 = (np.abs(fav24 - b_f) <= 0.25); B24 = (np.abs(adv24 + b_f) <= 0.25)
F24_alg = (A24 | B24) & np.isfinite(h24) & np.isfinite(l24)
mm6 = int((F6 != F6_alg).sum()); mm24 = int((F24 != F24_alg).sum())
sumid = np.nanmax(np.abs((fav6 + adv6)[ok] - (b_f / u)[ok]))
say(f"- **F6 ⟺ (\\|fav6 − b\\| ≤ 0.25) ∨ (\\|adv6 + b\\| ≤ 0.25) の不一致 = {mm6} 本 / {len(Jf)}**（厳密な恒等式）")
say(f"- **F24 も同様に不一致 = {mm24} 本**")
say(f"- **fav6 + adv6 = b/u の最大誤差 = {sumid:.2e}**（＝ b×u セル内では fav6 と adv6 は決定論的に 1 対 1）")
say("")
def jac(x, y, m):
    x = x & m; y = y & m
    return float((x & y).sum()) / max(float((x | y).sum()), 1)
say("| 比較 | 在 Jaccard | 外 Jaccard |")
say("|---|---|---|")
for lab, X, Y in (("**F6 と \\|fav6−b\\|≤0.25**（c77 の 0.830 の中身）", F6, A6),
                  ("EXT=F6∪F24 と \\|fav6−b\\|≤0.25（＝ c77 が報告した量）", EXT, A6),
                  ("**EXT と 4 条件の和 (A6∨B6∨A24∨B24)**", EXT, (A6 | B6 | A24 | B24)),
                  ("F6 と B6（ブレイクアウト側の枝のみ）", F6, B6)):
    say(f"| {lab} | {jac(X, Y, IN):.3f} | {jac(X, Y, OUTW):.3f} |")
say("")
say(f"- B6（entry が直近 6h 安値/高値を b·risk 抜けた枝）の該当率: 在 {100*float((B6&ok)[IN].mean()):.2f}%／外 {100*float((B6&ok)[OUTW].mean()):.2f}%")
say(f"- F24 単独（F6 に無い分）の該当率: 在 {100*float((F24&~F6)[IN].mean()):.2f}%／外 {100*float((F24&~F6)[OUTW].mean()):.2f}%")
say("")

# ================= R2 単変量曲線 =================
say("## R2 — 攻撃 2: 23 腕は「水準」ではなく **E[R\\*|fav6−b] という 1 本の単変量曲線**")
say("")
OFFS = [0.0, 0.05, -0.05, 0.10, -0.10, 0.15, -0.15, 0.20, -0.20, 0.30, -0.30,
        0.40, -0.40, 0.60, -0.60, 0.80, -0.80, 1.00, -1.00, 1.50, -1.50, 2.00, -2.00]
C77_IN = {0.0: -0.0283, 0.05: -0.0292, -0.05: -0.0248, 0.10: -0.0281, -0.10: -0.0186,
          0.15: -0.0265, -0.15: -0.0134, 0.20: -0.0295, -0.20: -0.0110, 0.30: -0.0262,
          -0.30: -0.0012, 0.40: -0.0202, -0.40: 0.0027, 0.60: -0.0190, -0.60: 0.0083,
          0.80: -0.0134, -0.80: 0.0033, 1.00: -0.0062, -1.00: 0.0025, 1.50: -0.0100,
          -1.50: 0.0078, 2.00: 0.0004, -2.00: 0.0103}
say("処置を **fav 側 1 条件だけ**（\\|fav6 − (b+Δ)\\| ≤ 0.25・F24 もグリッドも B6 枝も使わない）に置換し、")
say("対照は CTRL0 固定。c77 の 23 腕（3 族 × 両枝 × 対照も動く版）と比べる。")
say("")
say("| Δ | 在 該当率 % | **fav 側のみ Δμ** | t | c77 の Δμ（同 Δ） | 差 |")
say("|---|---|---|---|---|---|")
FAVONLY = {}
for D in OFFS:
    g = (np.abs(fav6 - (b_f + D)) <= 0.25) & ok
    sub = IN & (g | CTRL0)
    dmu, se_, t_, _ = strat(Rst, g, sub, CELL)
    FAVONLY[D] = (dmu, se_, t_)
    say(f"| {D:+.2f} | {100*float(g[IN].mean()):.2f} | **{dmu:+.4f}** | {t_:+.2f} | {C77_IN[D]:+.4f} | {dmu-C77_IN[D]:+.4f} |")
vA = np.array([FAVONLY[D][0] for D in OFFS]); vC = np.array([C77_IN[D] for D in OFFS])
rr = float(np.corrcoef(vA, vC)[0, 1])
say("")
say(f"- **相関 r(fav 側のみ profile, c77 の 23 腕 profile) = {rr:.3f}**（予測 P-R2: r ≥ 0.90）")
say(f"- 回帰 傾き {np.polyfit(vC, vA, 1)[0]:.3f}・平均絶対差 {np.abs(vA-vC).mean():.4f}R")
say("")
say("### 同じものをノンパラ曲線で（0.25 幅ビン・対照 CTRL0 固定・b×u 層化）")
say("")
say("| fav6 − b のビン中心 | 在 該当率 % | 在 Δμ | t | 外 Δμ | t |")
say("|---|---|---|---|---|---|")
for c in np.arange(-1.0, 2.51, 0.25):
    g = (np.abs(fav6 - b_f - c) <= 0.125) & ok
    row = [f"| {c:+.2f} "]
    for wn, wm in WN:
        sub = wm & (g | CTRL0)
        dmu, se_, t_, _ = strat(Rst, g, sub, CELL)
        if wn == "在": row.append(f"| {100*float(g[wm].mean()):.2f} | **{dmu:+.4f}** | {t_:+.2f} ")
        else: row.append(f"| {dmu:+.4f} | {t_:+.2f} ")
    say("".join(row) + "|")
say("")

# ================= R3 処置側 vs 対照側 =================
say("## R3 — 攻撃 3: profile は**処置側か対照側か**（c77 は対照も Δ とともに動かしている）")
say("")
say("| Δ | (a) g(Δ) vs c0(Δ)〔c77〕 | t | (b) g(Δ) vs **CTRL0 固定** | t | (c) **EXT 固定** vs c0(Δ) | t |")
say("|---|---|---|---|---|---|---|")
R3 = {}
for D in OFFS:
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_ind(Tc); g = f6 | f24; c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
    da, _, ta, _ = strat(Rst, g, IN & (g | c0), CELL)
    db, _, tb, _ = strat(Rst, g, IN & (g | CTRL0), CELL)
    dc, _, tc, _ = strat(Rst, EXT, IN & (EXT | c0), CELL)
    R3[D] = (da, ta, db, tb, dc, tc)
    say(f"| {D:+.2f} | {da:+.4f} | {ta:+.2f} | {db:+.4f} | {tb:+.2f} | **{dc:+.4f}** | **{tc:+.2f}** |")
tc_all = np.array([R3[D][5] for D in OFFS if D != 0.0])
say("")
say(f"- (c)〔処置を Δ=0 に固定し対照だけ動かす〕の t: 平均 {tc_all.mean():+.2f}・sd {tc_all.std(ddof=1):.2f}"
    f"・max|t| **{np.abs(tc_all).max():.2f}**・|t|≥2 の腕 **{int((np.abs(tc_all)>=2).sum())}/{len(tc_all)}**")
say(f"- 予測 P-R3（(c) は全腕 |t| < 2）: **{'的中' if np.abs(tc_all).max() < 2 else '外れ'}**")
say("")

# ================= R4 多重検定（相関を使った max|t|） =================
say("## R4 — 攻撃 4: 23 腕の族内 max\\|t\\| 臨界値（影響関数の相関行列から・Bonferroni ではなく）")
say("")
HD = np.zeros((NDAY, len(OFFS))); TS_IN = np.zeros(len(OFFS)); DM_IN = np.zeros(len(OFFS)); SE_IN = np.zeros(len(OFFS))
for k, D in enumerate(OFFS):
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_ind(Tc); g = f6 | f24; c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
    dmu, se_, t_, _, Hd = strat(Rst, g, IN & (g | c0), CELL, want_h=True)
    HD[:, k] = Hd; TS_IN[k] = t_; DM_IN[k] = dmu; SE_IN[k] = se_
C = HD.T @ HD
sd = np.sqrt(np.diag(C)); CORR = C / np.outer(sd, sd)
ev = np.linalg.eigvalsh(CORR); ev = np.clip(ev, 1e-12, None)
Lc = np.linalg.cholesky(CORR + 1e-10 * np.eye(len(OFFS)))
Zs = (Lc @ rng.standard_normal((len(OFFS), 200000)))
mx = np.abs(Zs).max(0)
crit95 = float(np.quantile(mx, 0.95)); crit99 = float(np.quantile(mx, 0.99))
i0 = OFFS.index(0.0); i06 = OFFS.index(0.60)
say(f"- 族サイズ 23・**有効独立検定数 = (Σλ)²/Σλ² = {float(ev.sum()**2/ (ev**2).sum()):.2f}**（Bonferroni の 23 ではなく）")
say(f"- **族内 max\\|t\\| 臨界値（MVN 20 万回・相関行列は影響関数から）: 5% = {crit95:.2f}／1% = {crit99:.2f}**（素朴な Bonferroni 2.99）")
say(f"- 腕間相関の例: ρ(Δ=0, +0.05) = {CORR[i0, OFFS.index(0.05)]:.3f}・ρ(0,+0.2) = {CORR[i0, OFFS.index(0.20)]:.3f}"
    f"・ρ(0,+0.6) = {CORR[i0, i06]:.3f}・ρ(+0.3,+0.6) = {CORR[OFFS.index(0.30), i06]:.3f}"
    f"・**ρ(0,−0.6) = {CORR[i0, OFFS.index(-0.60)]:.3f}**")
say("")
say("| Δ | 在 Δμ | t | 族内 5% を超えるか | 床 0.0281R 比 |")
say("|---|---|---|---|---|")
for k, D in enumerate(OFFS):
    say(f"| {D:+.2f} | {DM_IN[k]:+.4f} | {TS_IN[k]:+.2f} | {'**YES**' if abs(TS_IN[k])>crit95 else 'no'} | {abs(DM_IN[k])/TH:.2f}× |")
say("")
n_ge2 = int((np.abs(TS_IN) >= 2).sum())
valley = [k for k, D in enumerate(OFFS) if 0.1 <= abs(D) <= 0.6]
exp_ge2 = float((np.abs(Zs[valley, :]) >= 2).sum(0).mean())
p_ge7 = float(((np.abs(Zs[valley, :]) >= 2).sum(0) >= 7).mean())
say(f"- **c77 の「0.1≤|Δ|≤0.6 の 12 腕で |t|≥2 が 7/12」の帰無評価**: 同じ相関構造の帰無で")
say(f"  |t|≥2 の腕数の期待値 **{exp_ge2:.2f}/12**・**P(7 腕以上 ≥ 7) = {p_ge7:.4f}**（相関を無視した二項なら期待 0.6）")
say(f"- 族全体で |t|≥2 の腕 {n_ge2}/23・族内 5% 超 {int((np.abs(TS_IN)>crit95).sum())}/23")
say("")
say("### 非対称統計 A(Δ) = Δμ(+Δ) − Δμ(−Δ) を**11 ペア全部**で（c77 は ±0.6 の 1 ペアだけ報告）")
say("")
say("| Δ | A | se（影響関数の共分散） | t | ρ(h₊,h₋) |")
say("|---|---|---|---|---|")
PAIRS = [0.05, 0.10, 0.15, 0.20, 0.30, 0.40, 0.60, 0.80, 1.00, 1.50, 2.00]
At = []
for D in PAIRS:
    kp = OFFS.index(D); km = OFFS.index(-D)
    hdiff = HD[:, kp] - HD[:, km]
    se_a = float(np.sqrt((hdiff ** 2).sum())); A = DM_IN[kp] - DM_IN[km]
    rho = float(C[kp, km] / (sd[kp] * sd[km]))
    At.append(A / se_a)
    say(f"| ±{D:.2f} | {A:+.4f} | {se_a:.4f} | **{A/se_a:+.2f}** | {rho:+.3f} |")
At = np.array(At)
HA = np.column_stack([HD[:, OFFS.index(D)] - HD[:, OFFS.index(-D)] for D in PAIRS])
CA = HA.T @ HA; sda = np.sqrt(np.diag(CA)); CORRA = CA / np.outer(sda, sda)
LA = np.linalg.cholesky(CORRA + 1e-10 * np.eye(len(PAIRS)))
mxa = np.abs(LA @ rng.standard_normal((len(PAIRS), 200000))).max(0)
critA = float(np.quantile(mxa, 0.95))
kbest = int(np.argmax(np.abs(At)))
say("")
say(f"- **max|t| を取るペアは ±{PAIRS[kbest]:.2f}（t {At[kbest]:+.2f}）**・c77 が報告した ±0.60 は t {At[PAIRS.index(0.60)]:+.2f}"
    f"（|t| 順位 {int((np.abs(At) > abs(At[PAIRS.index(0.60)])).sum())+1}/11）")
say(f"- **11 ペア族の max\\|t\\| 5% 臨界値 = {critA:.2f}** → ±0.6 の A は族内で **{'有意' if abs(At[PAIRS.index(0.60)])>critA else '有意でない'}**"
    f"・最大ペアでも **{'有意' if abs(At[kbest])>critA else '有意でない'}**")
say(f"- 選択調整 p（max|t| 分布で評価）= {float((mxa >= abs(At[kbest])).mean()):.3f}")
say("")

# ================= R5 時間分割 =================
say("## R5 — 攻撃 5: 別の在外分割・年別・LOO（Δ=0 と Δ=+0.6）")
say("")
def arm(D):
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_ind(Tc); g = f6 | f24
    c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
    return g, c0
say("| 腕 | 分割 | n | Δμ | se | t | 床比 |")
say("|---|---|---|---|---|---|---|")
SPL = [("在 2010-2020", (yr_tw <= 2020)), ("外 2021-2026", (yr_tw >= 2021)),
       ("別分割A 2010-2017", (yr_tw <= 2017)), ("別分割A 2018-2026", (yr_tw >= 2018)),
       ("別分割B 2010-2014", (yr_tw <= 2014)), ("別分割B 2015-2019", (yr_tw >= 2015) & (yr_tw <= 2019)),
       ("別分割B 2020-2026", (yr_tw >= 2020)),
       ("暦月 偶", (pd.to_datetime(TS[Jf], unit="s").month.to_numpy() % 2 == 0)),
       ("暦月 奇", (pd.to_datetime(TS[Jf], unit="s").month.to_numpy() % 2 == 1))]
for D in (0.0, 0.60):
    g, c0 = arm(D)
    for lab, msk in SPL:
        sub = msk & OKM & (g | c0)
        dmu, se_, t_, _ = strat(Rst, g, sub, CELL)
        say(f"| Δ={D:+.2f} | {lab} | {int(sub.sum())} | **{dmu:+.4f}** | {se_:.4f} | **{t_:+.2f}** | {abs(dmu)/TH:.2f}× |")
say("")
say("### 年別と leave-one-year-out（在 2010-2020）")
say("")
say("| 腕 | 年 | 年別 Δμ | t | LOO（その年を除いた在）Δμ | t |")
say("|---|---|---|---|---|---|")
LOO = {}
for D in (0.0, 0.60):
    g, c0 = arm(D); vals = []
    for Y in range(2010, 2021):
        sy = (yr_tw == Y) & OKM & (g | c0)
        dy, _, ty, _ = strat(Rst, g, sy, CELL)
        sl = (yr_tw <= 2020) & (yr_tw != Y) & OKM & (g | c0)
        dl, _, tl, _ = strat(Rst, g, sl, CELL)
        vals.append(dl)
        say(f"| Δ={D:+.2f} | {Y} | {dy:+.4f} | {ty:+.2f} | {dl:+.4f} | {tl:+.2f} |")
    LOO[D] = np.array(vals)
say("")
for D in (0.0, 0.60):
    v = LOO[D]
    say(f"- Δ={D:+.2f} の LOO レンジ **[{v.min():+.4f}, {v.max():+.4f}]**・床 {TH:.4f}R を跨ぐか: "
        f"**{'跨ぐ' if (np.abs(v).min() < TH <= np.abs(v).max()) else ('常に床未満' if np.abs(v).max() < TH else '常に床以上')}**")
say("")

# ================= R6 プラセボ系列（7 日前の水準） =================
say("## R6 — 攻撃 6: **プラセボ水準系列**（同時刻・7 日前の rolling 極値に差し替え・設計保存）")
say("")
SHIFT = 7 * 288
Jp = np.maximum(Jf - SHIFT, 2 * NMAX + 2)
hxp = Hx72[Jp]; lxp = Lx72[Jp]; h24p = H288[Jp]; l24p = L288[Jp]
okp = np.isfinite(hxp) & np.isfinite(lxp) & (hxp - lxp > 0)
def fam_p(Tc):
    f6 = (np.minimum(np.abs(Tc - hxp), np.abs(Tc - lxp)) <= dd) & okp
    f24 = (np.minimum(np.abs(Tc - h24p), np.abs(Tc - l24p)) <= dd) & np.isfinite(h24p) & np.isfinite(l24p)
    g50 = np.mod(Tc, 50.0); fgr = np.minimum(g50, 50.0 - g50) <= dd
    return f6, f24, fgr
say("水準族だけを 7 日前の系列に差し替え、**b×u 層化・δ・対照の作り方・R\\* は実物のまま**（設計保存）。")
say("")
say("| Δ | 在 該当率 % | 在 Δμ | t | 外 Δμ | t |")
say("|---|---|---|---|---|---|")
TP_ = []
for D in OFFS:
    Tc = T_tw + sg_f * D * rk_f
    f6, f24, fgr = fam_p(Tc); g = f6 | f24
    c0 = (f6.astype(int) + f24.astype(int) + fgr.astype(int)) == 0
    row = [f"| {D:+.2f} "]
    for wn, wm in WN:
        sub = wm & (g | c0)
        dmu, se_, t_, _ = strat(Rst, g, sub, CELL)
        if wn == "在":
            TP_.append(t_); row.append(f"| {100*float(g[wm].mean()):.2f} | **{dmu:+.4f}** | **{t_:+.2f}** ")
        else: row.append(f"| {dmu:+.4f} | {t_:+.2f} ")
    say("".join(row) + "|")
TP_ = np.array(TP_)
say("")
say(f"- プラセボ族（在 23 腕）の t: 平均 {TP_.mean():+.2f}・sd {TP_.std(ddof=1):.2f}・**max|t| {np.abs(TP_).max():.2f}**"
    f"・|t|≥2 の腕 {int((np.abs(TP_)>=2).sum())}/23・族内 5% 臨界 {crit95:.2f} を超える腕 {int((np.abs(TP_)>crit95).sum())}/23")
say(f"- 予測 P-R6（max|t| < {crit95:.2f}）: **{'的中（プラセボは平坦）' if np.abs(TP_).max() < crit95 else '外れ（プラセボでも立つ＝設計の産物）'}**")
say("")

# ================= R7 経済（コスト倍） =================
say("## R7 — 攻撃 7: フィルタとしての実額と**コスト 2 倍**")
say("")
say("| 腕/対比 | 在 \\|Δμ\\| | 該当率 | **フィルタ 1 本あたり改善 = \\|Δμ\\|×該当率** | 往復 0.40 USD 比 | **2 倍コスト 0.80 USD 比** |")
say("|---|---|---|---|---|---|")
rt1 = 0.40 / rk_med; rt2 = 0.80 / rk_med
for lab, g in (("Δ=0 極値族", EXT), ("Δ=+0.6 腕", arm(0.60)[0]), ("m≥2", M0 >= 2),
               ("50 グリッドのみ", FGR & ~F6 & ~F24)):
    sub = IN & (g | CTRL0)
    dmu, se_, t_, _ = strat(Rst, g, sub, CELL)
    rate = float(g[IN].mean()); gain = abs(dmu) * rate
    say(f"| {lab} | {abs(dmu):.4f}R (t {t_:+.2f}) | {100*rate:.2f}% | **{gain:.4f}R** | {gain/rt1:.3f}× | **{gain/rt2:.3f}×** |")
say("")
say(f"- 双子母集団の素の μ(R\\*) = {Rst[OKM].mean():+.4f}R。往復コスト {rt1:.4f}R を引くと {Rst[OKM].mean()-rt1:+.4f}R、")
say(f"  2 倍コストでは {Rst[OKM].mean()-rt2:+.4f}R。**どの腕のフィルタ改善も往復コストの {abs(dmu)*0.2495/rt1:.1%} 未満。**")
say("")
say(f"総時間 {time.time()-T0:.1f} s")
