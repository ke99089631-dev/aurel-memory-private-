# -*- coding: utf-8 -*-
"""
[研究レーン cycle73 2026-12-01] 【深化】「水準なし対照」— 直近極値にある壁は本当に違うのか
                                （c72 §5 最重大反証の決着 ＋ 市場側の水準効果の初測定）

== 選定理由 ==
c72 backlog の筆頭 (a)。c72 は「目標壁 T は直近 6h 極値と 在 27.4%／外 20.6% 一致」を同定し、
その群で x = 1{TP} − q_RW を測って null（在 +0.84 pp・MDE 2.80se 2.88）と報告した。
だが c72 §5 で自分で書いた最重大反証 = **far 群は「水準なし」ではない**。エンジンは常に何らかの壁に
貼り付いて建玉するので near/far は「水準あり vs なし」ではなく「短い地平の水準 vs 古い水準」の比較で、
水準効果が地平に依らず一様ならこの検定は構造上それを見られない。
→ 決着路（c72 §8-1 で宣言）= c33 SET S の双子シミュレータで「同じ時刻・同じ幾何だが水準が構造と
無関係な擬似本」を作る。本サイクルはそれを実装する。

== 本サイクルが新しく出来ること（c72 との違い） ==
双子（無作為足 × 継承した幾何）の目標壁 T_tw = close + s·b·risk は **構造的意味を一切持たない**。
その T_tw が偶然 直近 6h 極値に乗ったとき、到達しやすい／しにくいかは
**我々のエンジンから完全に切り離された「市場の水準効果」そのもの**（＝憲章 2 条の心理的/内生的水準の問い）。
母数は 19404×16 ≈ 31 万本 → 本レーンの水準系で初めて MDE が 1 pp 級に入る（c26 4.2／c57 3.4-5.1／
c71 2.7／c72 2.9 pp は全部「効果が 3 pp 以下」までしか言えていない）。

== 事前固定（この docstring を書いてから数字を見る・憲章 5 条） ==
データ: data/refute_c4_scan_paths_2010_2026.json（19404 本・frozen FEED_TOL 0.1／MAX_HOLD 288）
      data/macro/XAU_m5_ohlc.npz（bid・完全格子・前値埋め・読取のみ）。**M5 scan 禁止・MT5 無し・外部通信無し**。
復元: c71 の恒等式 P = (BUY) low0 + mae_bar0·risk ／ (SELL) high0 − mae_bar0·risk（2 通りの平均・誤差 assert）。
      T = P + s·b·risk／S = P − s·risk。

双子（SET S・c33 と同一規則）: 本 i ごと K=16・同 JST 時（jh 一致）・建玉 index ±28 暦日・非 flat（H≠L）・
      末尾 MAX_HOLD+2 本の余裕・先頭 2·N_MAX 本の余裕・実本の建玉足そのもの（d=0）だけ除外。
      双子の建玉 = その足の終値・SL = ent − s·risk（FEED_TOL 手前）・TP = ent + s·b·risk（FEED_TOL 先）・
      同足 SL 優先・次足から 288 本（c33/refute_c27 の simulate と同一コード）。
      幾何（risk・b・ft・side）は実本 i から継承 → q_RW = (1−ft)/(1+b) は実本と双子で同一。
水準の同定（c72 と同一）: 足 j の直近 N 本極値 Hx[j] = max H[j−N..j−1]／Lx[j] = min L[j−N..j−1]。
      near(level) = min(|level − Hx|, |level − Lx|) ≤ δ、δ = 0.25·risk。N = 72（主・6h）／288（副・1d）。
指標: x = 1{TP} − q_RW（決着本のみ・TIME 除外）。副 Δμ = R* の平均差（R* = +(b+ft) if TP / −(1−ft) if SL）。
SE: 暦日クラスタの閉形式（c71 道具 (b)・2 群平均差 V11）。クラスタ = **双子自身の建玉 UTC 日**。
      副 = 実本 id クラスタ版も印字（双子 16 本の相関を上限側で見る）。
MDE は 2se と 2.80se（検出力 80%・候補 121）を両方。null には**プラセボ族の max|効果|**を併記（候補 136）。
群表には n・Δμ・Δx・**q̄・b̄**（候補 137）＋ TIME 率。

主セル（1 つに固定）= **双子 SET S・N=72・T_tw・x・在 2010-20／外 2021-26H1**。
合否（事前固定）: 在 |Δx(near−far)| ≥ 1.0 pp ∧ |t| ≥ 2 ∧ 外 同符号 ∧ |t| ≥ 1.5
      ∧ 内部点プラセボ max|Δx| < |Δx|/2 ∧ 境界ずらしプラセボ（候補 138）< |Δx|/2 → PASS。他 null。
機構の対立: (A) 磁石型（c26 の金の結論）→ Δx > 0。(B) 守られた水準（Osler 型注文集積）→ Δx < 0。
      (0) 帰無（憲章 補遺 D 既定・最有力）。
プラセボ族: ① 内部点 m ∈ {0.25,0.5,0.75}（c57/c72 設計）② **境界ずらし**（窓を N 本 後ろへ: Hx2[j] = max H[j−2N..j−N−1]・候補 138）
      ③ 無作為群（near と同数を無作為に選ぶ・較正）。
副（c72 §5 の決着・2×2 DiD）: 実本 near/far × 双子 near/far の x 表と
      **DiD = [x(実 near) − x(実 far)] − [x(双 near) − x(双 far)]**。
      DiD ≈ 0 なら「c72 の near−far null は地平差でなく水準効果そのものの null」と読める（反証が解消）。
      DiD ≠ 0 なら「我々の壁の水準は無作為に置いた同じ水準と違う」＝エンジン固有の情報。
統制（候補 137・c72d の再演）: b 10 分位 FE・q 連続統制の後の Δx。
陽性対照: ① 双子 near 群の SL→TP を 2% 無作為反転 → t ≥ 2 を確認（検出力の実測）
      ② 双子に接近方向ドリフト +0.0005R/本 を注入 → x が負に動く（機構の確認・c33 陽性 B と同じ）。
負の対照: 無作為群分け（③）で |t| < 2。
最重大反証（事前に書く）: (i) 双子の near 判定は b·risk と窓レンジの比に依存 → near 群は b 小（実本と同じ交絡）
      → b 分位 FE で確認。(ii) 双子の path は実本・他の双子と重なる（暦日クラスタで吸収・実本 id クラスタも印字）。
      (iii) TIME 除外は near 群（b 小）に有利 → TIME 率を併記。(iv) bid のみ（水準も照合先も同じ bid 系列＝
      測定の同語反復・XAU ask M1【要取得】12 問目）。(v) 「無作為足の終値 + b·risk」は構造と無関係だが
      **足の選び方（非 flat・同 JST 時）に日内ボラの形が入る**（c33 の時刻帯の背景）。
多重検定: 判定は 1 セル。他は記述。look-ahead: 双子は建玉足より後の足だけで決着。seed 20261201。
コスト: npz 3 s ＋ 双子抽出 ≈15 s ＋ simulate 310k×288 を chunk 1200 で 3 セット ≈40 s → 合計 60〜90 s（時間予算内）。
書き込みは data/c73_*.md のみ。発注・本番編集・プロセス操作なし。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c73_level_free_twin_result.md")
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
err = np.abs(P1 - P2)
P = 0.5 * (P1 + P2); T = P + s * b * risk
dec = tr["exit"].isin(["SL", "TP"]).to_numpy(); tp = (tr["exit"].to_numpy() == "TP").astype(float)
q = (1 - ft) / (1 + b); x_real = tp - q
Rstar = np.where(tp == 1, b + ft, -(1 - ft))
jh = tr["jh"].to_numpy(int); yr = tr["year"].to_numpy(int); day_r = te // 86400
N_ = len(tr)

say(f"# [cycle73 研究レーン] 「水準なし対照」— 無作為足に置いた同じ壁は直近極値で違うふるまいをするか — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"(scripts/c73_level_free_twin_control.py・事前固定は docstring が正本・seed 20261201)")
say("")
say(f"本 {N_}・決着 {int(dec.sum())}・FEED_TOL {FT}・MAX_HOLD {MAXH}；M5 OHLC {NB} 本 "
    f"{pd.Timestamp(TS[0],unit='s')}..{pd.Timestamp(TS[-1],unit='s')}；entry_time 足一致 {int((TS[ix]==te).sum())}/{N_}")
say(f"建玉価格 復元誤差 |P1−P2| median {np.median(err):.3e} USD・p99 {np.quantile(err,0.99):.3f}（c71/c72 の再現）")

# ---------------- ローリング極値（主 N=72・副 288・境界ずらし） ----------------
NMAX = 288
sh = pd.Series(HI); sl = pd.Series(LO)
ROLL = {}
for N in (72, 288):
    ROLL[N] = (sh.rolling(N).max().shift(1).to_numpy(), sl.rolling(N).min().shift(1).to_numpy())
# 境界ずらし（候補 138）: 窓を N 本 後ろへ
SHIFT = {N: (sh.rolling(N).max().shift(1 + N).to_numpy(), sl.rolling(N).min().shift(1 + N).to_numpy()) for N in (72, 288)}

# ---------------- 双子抽出（SET S・c33 と同一規則） ----------------
K = 16; SPAN_S = 28 * 288
FLAT = (HI == LO)
HOUR = ((TS // 3600) + 9) % 24           # JST 時
valid = (~FLAT) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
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
say(f"双子 SET S: K={K}・候補数 中央値 {np.median(nS):.0f}（p10 {np.quantile(nS,0.1):.0f}）・"
    f"jh 一致 {100*(HOUR[JS]==jh[:,None]).mean():.2f}%・双子足 flat {100*FLAT[JS].mean():.2f}%")

# ---------------- simulate（c33／refute_c27 と同一コード） ----------------
AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, drift=0.0, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]
        hh = HI[idx]; ll = LO[idx]
        if drift:
            dr = (sg * rr * drift)[:, None] * AR[None, :]; hh = hh + dr; ll = ll + dr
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
RSd = simulate(Jf, sg_f, rk_f, b_f, drift=0.0005)
say(f"simulate: {len(Jf)} 本 ×2 セット（{time.time()-t1:.0f} s）")

# 双子の派生量
ent_tw = CL[Jf]
T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; tp_tw = (RS == 1).astype(float)
x_tw = tp_tw - q_f
Rstar_tw = np.where(RS == 1, b_f + ft_f, -(1 - ft_f))
day_tw = TS[Jf] // 86400
yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
id_tw = np.repeat(np.arange(N_), K)
dlt_f = 0.25 * rk_f
dlt = 0.25 * risk

say(f"双子 決着率 {100*dec_tw.mean():.2f}%（実本 {100*dec.mean():.2f}%）・双子 TP 率 {100*tp_tw[dec_tw].mean():.2f}%"
    f"・q̄ {q_f[dec_tw].mean():.4f}・x̄ {100*x_tw[dec_tw].mean():+.2f} pp（全双子・記述）")
say("")

# ---------------- 2 群平均差のクラスタ robust SE（c71 道具 (b) の閉形式） ----------------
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

def near_of(level, j, N, shifted=False, m=None):
    Hx, Lx = (SHIFT if shifted else ROLL)[N]
    hx = Hx[j]; lx = Lx[j]; ok = np.isfinite(hx) & np.isfinite(lx)
    if m is None:
        dd = np.minimum(np.abs(level - hx), np.abs(level - lx))
    else:
        dd = np.abs(level - (lx + m * (hx - lx)))
    return (dd <= (0.25 * (risk if len(level) == N_ else rk_f))) & ok, ok

W_tw = {"在 2010-2020": (yr_tw <= 2020), "外 2021-26H1": (yr_tw >= 2021), "近年 2024-26H1": (yr_tw >= 2024)}
W_re = {"在 2010-2020": (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}

# ---------------- 1. 主表: 双子（水準なし対照）の near−far ----------------
say("## 1. 主セル — **双子（無作為足 × 継承した幾何）** の目標壁が偶然 直近極値に乗った時の Δx = x(near) − x(far)")
say("x = 1{TP} − q_RW（決着のみ）・クラスタ = 双子の建玉 UTC 日・δ = 0.25·risk・両側 min")
say("")
say("| 窓 | N | **Δx pp** | se | **t** | MDE 2se | MDE 2.80se | n_near | n_far | nd | q̄_near | q̄_far | b̄_near | b̄_far | TIME_near | TIME_far | Δμ R (t) |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
MAIN = {}
for wn, wm in W_tw.items():
    for N in (72, 288):
        g, ok = near_of(T_tw, Jf, N)
        msk = wm & dec_tw & ok
        dx, se, t, n1, n0, nd = clus_diff(x_tw, g, day_tw, msk)
        dm, sm, tm, _, _, _ = clus_diff(Rstar_tw, g, day_tw, msk)
        mall = wm & ok
        tn = 100 * (~dec_tw[mall & g]).mean(); tf = 100 * (~dec_tw[mall & ~g]).mean()
        MAIN[(wn, N)] = dict(dx=dx, se=se, t=t, n1=n1, n0=n0, nd=nd, dm=dm, tm=tm)
        say(f"| {wn} | {N} | **{100*dx:+.2f}** | {100*se:.2f} | **{t:+.2f}** | {200*se:.2f} | {280*se:.2f} | "
            f"{n1} | {n0} | {nd} | {q_f[msk&g].mean():.3f} | {q_f[msk&~g].mean():.3f} | "
            f"{b_f[msk&g].mean():.3f} | {b_f[msk&~g].mean():.3f} | {tn:.1f}% | {tf:.1f}% | {dm:+.4f} ({tm:+.2f}) |")
say("")

# ---------------- 2. プラセボ族（候補 136・138） ----------------
say("## 2. プラセボ族（null には max|効果| を併記・候補 136／境界ずらし 候補 138）")
say("| 窓 | N | 実測 Δx (t) | ① 内部点 m max (t) | ② **境界ずらし（窓を N 本 後ろ）** (t) | ③ 無作為群 (t) |")
say("|---|---|---|---|---|---|")
PLC = {}
for wn, wm in W_tw.items():
    for N in (72, 288):
        g, ok = near_of(T_tw, Jf, N); msk = wm & dec_tw & ok
        dx = MAIN[(wn, N)]["dx"]; t = MAIN[(wn, N)]["t"]
        pm, pt = 0.0, 0.0
        for m in (0.25, 0.5, 0.75):
            gp, okp = near_of(T_tw, Jf, N, m=m)
            dp, sp, tpp, _, _, _ = clus_diff(x_tw, gp, day_tw, wm & dec_tw & okp)
            if np.isfinite(dp) and abs(dp) > abs(pm): pm, pt = dp, tpp
        gs, oks = near_of(T_tw, Jf, N, shifted=True)
        ds, ses, ts, _, _, _ = clus_diff(x_tw, gs, day_tw, wm & dec_tw & oks)
        frac = g[msk].mean()
        gr = np.zeros(len(x_tw), bool); sel = np.flatnonzero(msk)
        gr[rng.choice(sel, int(round(frac * len(sel))), replace=False)] = True
        dr, ser, trr, _, _, _ = clus_diff(x_tw, gr, day_tw, msk)
        PLC[(wn, N)] = dict(pm=pm, pt=pt, ds=ds, ts=ts, dr=dr, trr=trr)
        say(f"| {wn} | {N} | {100*dx:+.2f} ({t:+.2f}) | {100*pm:+.2f} ({pt:+.2f}) | **{100*ds:+.2f} ({ts:+.2f})** | {100*dr:+.2f} ({trr:+.2f}) |")
say("")

# ---------------- 3. c72 §5 の決着: 2×2 DiD ----------------
say("## 3. **c72 §5 最重大反証の決着** — 実本 near/far × 双子 near/far の 2×2 と DiD")
say("DiD = [x(実 near) − x(実 far)] − [x(双 near) − x(双 far)]。")
say("DiD ≈ 0 → c72 の near−far null は『地平差』ではなく**水準効果そのものの null**（反証 解消）。")
say("DiD ≠ 0 → 我々の壁の水準は、無作為に置いた同じ水準と違うふるまいをする（エンジン固有の情報）。")
say("")
say("| 窓 | N | x 実 near | x 実 far | Δx 実 (t) | x 双 near | x 双 far | Δx 双 (t) | **DiD pp (t)** | MDE 2.80se | n 実 near/far |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
DID = {}
for wn in W_re:
    for N in (72, 288):
        wmr = W_re[wn]; wmt = W_tw[wn]
        gr_, okr = near_of(T, ix, N); mr = wmr & dec & okr
        dxr, ser, tr_, n1r, n0r, ndr = clus_diff(x_real, gr_, day_r, mr)
        gt_, okt = near_of(T_tw, Jf, N); mt = wmt & dec_tw & okt
        dxt, set_, tt_, _, _, _ = clus_diff(x_tw, gt_, day_tw, mt)
        did = dxr - dxt; sed = float(np.sqrt(ser ** 2 + set_ ** 2)); td = did / sed if sed > 0 else np.nan
        DID[(wn, N)] = dict(did=did, sed=sed, td=td, dxr=dxr, tr=tr_, dxt=dxt, tt=tt_)
        say(f"| {wn} | {N} | {100*x_real[mr&gr_].mean():+.2f} | {100*x_real[mr&~gr_].mean():+.2f} | "
            f"{100*dxr:+.2f} ({tr_:+.2f}) | {100*x_tw[mt&gt_].mean():+.2f} | {100*x_tw[mt&~gt_].mean():+.2f} | "
            f"{100*dxt:+.2f} ({tt_:+.2f}) | **{100*did:+.2f} ({td:+.2f})** | {280*sed:.2f} | {n1r}/{n0r} |")
say("")
say("同定率の対比（我々の壁が極値に乗る率 vs 無作為足に置いた壁が偶然乗る率）")
say("| 窓 | N | 実本 near 率 | 双子 near 率 | 差 pp |")
say("|---|---|---|---|---|")
for wn in W_re:
    for N in (72, 288):
        gr_, okr = near_of(T, ix, N); gt_, okt = near_of(T_tw, Jf, N)
        a = 100 * gr_[W_re[wn] & okr].mean(); c = 100 * gt_[W_tw[wn] & okt].mean()
        say(f"| {wn} | {N} | {a:.2f}% | {c:.2f}% | {a-c:+.2f} |")
say("")

# ---------------- 4. 統制（候補 137・c72d の再演） ----------------
say("## 4. 統制 — b 10 分位 FE／q 連続統制の後の Δx（双子・N=72）")
say("| 窓 | 生 Δx (t) | b 10 分位 FE (t) | q 連続統制 (t) | 層内 b̄ 残差差 |")
say("|---|---|---|---|---|")
for wn, wm in W_tw.items():
    g, ok = near_of(T_tw, Jf, 72); msk = wm & dec_tw & ok
    dx = MAIN[(wn, 72)]["dx"]; t = MAIN[(wn, 72)]["t"]
    bq = pd.qcut(pd.Series(b_f[msk]), 10, labels=False, duplicates="drop").to_numpy()
    xv = x_tw[msk]; gv = g[msk]; dv = day_tw[msk]; bv = b_f[msk]
    xr = xv - pd.Series(xv).groupby(bq).transform("mean").to_numpy()
    br = bv - pd.Series(bv).groupby(bq).transform("mean").to_numpy()
    d1, s1, t1_, _, _, _ = clus_diff(xr, gv, dv, np.ones(len(xr), bool))
    qv = q_f[msk]; A = np.column_stack([np.ones(len(qv)), qv, qv ** 2])
    beta = np.linalg.lstsq(A, xv, rcond=None)[0]; xr2 = xv - A @ beta
    d2, s2, t2_, _, _, _ = clus_diff(xr2, gv, dv, np.ones(len(xr2), bool))
    dbr = br[gv].mean() - br[~gv].mean()
    say(f"| {wn} | {100*dx:+.2f} ({t:+.2f}) | {100*d1:+.2f} ({t1_:+.2f}) | {100*d2:+.2f} ({t2_:+.2f}) | {dbr:+.4f} |")
say("")

# ---------------- 5. クラスタの選び方（反証 ii） ----------------
say("## 5. クラスタ単位の感度（反証 (ii)・双子 N=72）: 双子の建玉日 vs 実本 id vs 実本の建玉日")
say("| 窓 | 双子日 se (t) | 実本 id se (t) | 実本日 se (t) |")
say("|---|---|---|---|")
for wn, wm in W_tw.items():
    g, ok = near_of(T_tw, Jf, 72); msk = wm & dec_tw & ok
    _, s1, t1_, _, _, _ = clus_diff(x_tw, g, day_tw, msk)
    _, s2, t2_, _, _, _ = clus_diff(x_tw, g, id_tw, msk)
    _, s3, t3_, _, _, _ = clus_diff(x_tw, g, np.repeat(day_r, K), msk)
    say(f"| {wn} | {100*s1:.3f} ({t1_:+.2f}) | {100*s2:.3f} ({t2_:+.2f}) | {100*s3:.3f} ({t3_:+.2f}) |")
say("")

# ---------------- 6. 対照 ----------------
say("## 6. 陽性対照・負の対照")
g72, ok72 = near_of(T_tw, Jf, 72)
for wn, wm in W_tw.items():
    msk = wm & dec_tw & ok72
    tpi = tp_tw.copy(); sl_idx = np.flatnonzero(msk & g72 & (tp_tw == 0))
    nfl = int(round(0.02 * (msk & g72).sum()))
    if nfl > 0 and len(sl_idx) >= nfl:
        tpi[rng.choice(sl_idx, nfl, replace=False)] = 1
    d1, s1, t1_, _, _, _ = clus_diff(tpi - q_f, g72, day_tw, msk)
    decd = RSd >= 0; xd = (RSd == 1).astype(float) - q_f
    mdd = wm & decd & ok72
    d2, s2, t2_, _, _, _ = clus_diff(xd, g72, day_tw, mdd)
    say(f"- {wn}: 陽性① near 群 SL→TP を 2% 反転 → Δx {100*d1:+.2f} pp (t {t1_:+.2f}) ／ "
        f"陽性② 双子に +0.0005R/本 ドリフト注入 → 全双子 x̄ {100*xd[mdd].mean():+.2f} pp（無注入 {100*x_tw[wm&dec_tw&ok72].mean():+.2f}）・Δx(near−far) {100*d2:+.2f} (t {t2_:+.2f})")
for wn, wm in W_tw.items():
    say(f"- {wn}: 負の対照（無作為群・N=72）Δx {100*PLC[(wn,72)]['dr']:+.2f} pp (t {PLC[(wn,72)]['trr']:+.2f})")
say("")

# ---------------- 判定 ----------------
say("## 判定（事前固定・1 セル = 双子 SET S・N=72・T_tw・x・在/外）")
i_ = MAIN[("在 2010-2020", 72)]; o_ = MAIN[("外 2021-26H1", 72)]
pi = PLC[("在 2010-2020", 72)]
cond = (abs(i_["dx"]) >= 0.010 and abs(i_["t"]) >= 2.0
        and np.sign(o_["dx"]) == np.sign(i_["dx"]) and abs(o_["t"]) >= 1.5
        and abs(pi["pm"]) < abs(i_["dx"]) / 2 and abs(pi["ds"]) < abs(i_["dx"]) / 2)
verdict = "PASS" if cond else "null（事前固定 FAIL）"
say(f"- **H73: {verdict}** — 在 Δx {100*i_['dx']:+.2f} pp (t {i_['t']:+.2f}・MDE 2.80se {280*i_['se']:.2f}・n {i_['n1']}/{i_['n0']}・nd {i_['nd']})"
    f"／外 {100*o_['dx']:+.2f} (t {o_['t']:+.2f}・MDE 2.80se {280*o_['se']:.2f})"
    f"；プラセボ 内部点 max {100*pi['pm']:+.2f}・境界ずらし {100*pi['ds']:+.2f}・無作為 {100*pi['dr']:+.2f}")
dd = DID[("在 2010-2020", 72)]; do = DID[("外 2021-26H1", 72)]
say(f"- **c72 §5 の決着（DiD）**: 在 {100*dd['did']:+.2f} pp (t {dd['td']:+.2f}・MDE 2.80se {280*dd['sed']:.2f})"
    f"／外 {100*do['did']:+.2f} (t {do['td']:+.2f}・MDE {280*do['sed']:.2f})")
say(f"- ゲート ㉛（在 Δμ ≥ +0.05R）: 双子 near−far Δμ {i_['dm']:+.4f}R (t {i_['tm']:+.2f}) → "
    + ("通過" if i_["dm"] >= 0.05 else "不通過"))
say("")
say(f"総時間 {time.time()-t0:.1f} s")
