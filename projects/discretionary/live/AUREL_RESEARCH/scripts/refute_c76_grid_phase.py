# -*- coding: utf-8 -*-
"""
[REFUTE c76 / A] キリ番グリッド調和検定を壊しにいく（反証レーン・読取専用）

標的 = findings/2026-12-02.md [cycle76]。主セルは既に null なので、狙うのは
**c76 が生かした主張**:
  事実 2  「合否条件 |a1|≥0.5pp ∧ |t|≥2 は論理的に同時成立しない（候補 158 の 2 例目）」
  事実 3/§5「二値バンドの方が機構形に 4 倍強い → 主統計の選択自体が誤り（候補 164）」
  事実 10 「位相を建玉 close で取る対照も同大 ＝ 『バリアであること』固有の署名は無い」
  §9     「DATA_MAP §8 の空白を『正弦型は測った・null』に差し替える」

走る前の予測（事前固定・本 docstring が正本）
  A1 予測: T_tw = ent + s·b·risk で b·risk の中央値 3.56 USD = G=50 の **7%** しか離れていない。
     したがって cos(2πT/50) と cos(2π·ent/50) は **ρ > 0.9** で、事実 10 の「対照」は対照でない
     （同じ回帰子）。「同大だから固有署名なし」は**恒等式に近い**。さらに主セル自身が
     「標的の位相」と「建玉価格の位相」を**分離できていない** → §9 の「バリア効果を測った」は過大。
     決着: 位相差 dφ = frac(b·risk/50) ∈ [0.2,0.3]∪[0.7,0.8] の**脱相関部分集合**で
     標的位相と建玉位相を同時に入れて、どちらが載るかを見る。
  A2 予測: se ≈ 0.288 pp なので |t|≥2 ⟺ |a1| ≥ 0.576 ≥ 0.5 → **両条件は同時成立する**
     （0.5 の閾値は拘束していないだけ）。真値 0.5 pp での合否確率は 0 でなく **≈ 40%**。
     → 事実 2 は「到達不能（候補 158）」ではなく「閾値が冗長＋閾値での検出力 40%」。
     また「0.81 pp 以上を排除」は MDE を信頼区間に流用した誤り。正しくは 95%CI 上限。
  A5 予測: 「バンドが 4 倍強い」は帯幅 δ=1 USD を**スパイク半幅 w=1 USD に当てた oracle 一致**で、
     w を知らない事前固定の段階では選べない。w が大きい側に交差点があるはず。
     さらに c76 は「局所（バンド）vs 大域（調和）」の二択にしたが、**高次調和の同時 Wald**という
     第三の選択肢を試していない。機構形換算 MDE 曲線を 3 族で引いて候補 164 を訂正する。

データ = data/refute_c75_twins.npz（既存・c76 と同一）＋ data/macro/XAU_m5_ohlc.npz のみ。
  **M5 scan 無し・MT5 無し・外部通信無し・発注無し・本番ファイル非編集。**
  書込は data/refute_c76_grid_phase.md のみ。seed 20261202。
推定器は c76 の harm_fit / infl_diff を**そのまま移植**（主セルのビット一致を §0 で確認）。
"""
import os, time
import numpy as np
import pandas as pd
from scipy import stats as st

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c76_grid_phase.md")
rng = np.random.default_rng(20261202)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; mon_tw = z["mon_tw"]
x_tw = z["x_tw"]; q_f = z["q_f"]; b_f = z["b_f"]; rk_f = z["rk_f"]; sg_f = z["sg_f"]
T_tw = z["T_tw"]; u = z["u"]; ok = z["ok"]; dec_tw = z["dec_tw"]; R6 = z["R6"]
N = len(Jf)
zo = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = zo["ts"].astype(np.int64); HI = zo["high"]; LO = zo["low"]; CL = zo["close"]
ent_tw = CL[Jf]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE; REC = (yr_tw >= 2024) & BASE

say(f"# [REFUTE c76 / A] グリッド位相の同定・閾値の論理・機構形 MDE — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c76_grid_phase.py・事前固定は docstring が正本・seed 20261202・既存キャッシュのみ・読取専用)")
say("")


# ---------------- c76 の推定器をそのまま移植 ----------------
def harm_fit(y, price, G, msk, cl, extra=None):
    i = np.flatnonzero(msk)
    if len(i) < 200: return None
    th = 2 * np.pi * price[i] / G
    cols = [np.ones(len(i)), np.cos(th), np.sin(th)]
    if extra is not None:
        for e in extra: cols.append(e[i])
    X = np.column_stack(cols); yy = np.asarray(y, float)[i]
    XtX = X.T @ X; XtXi = np.linalg.inv(XtX)
    beta = XtXi @ (X.T @ yy); e = yy - X @ beta
    _, inv = np.unique(np.asarray(cl)[i], return_inverse=True); nd = inv.max() + 1
    Xe = X * e[:, None]
    agg = np.column_stack([np.bincount(inv, weights=Xe[:, k], minlength=nd) for k in range(X.shape[1])])
    V = XtXi @ (agg.T @ agg) @ XtXi
    a1, a2 = beta[1], beta[2]
    se1 = float(np.sqrt(V[1, 1]))
    Vh = V[1:3, 1:3]; bh = beta[1:3]
    wald = float(bh @ np.linalg.solve(Vh, bh))
    # iid（非クラスタ）se も返す: §4 の退化則で使う
    s2 = float(e @ e) / (len(i) - X.shape[1])
    se1_iid = float(np.sqrt(s2 * XtXi[1, 1]))
    return dict(a1=float(a1), se1=se1, t1=float(a1 / se1), a2=float(a2), wald=wald,
                n=len(i), nd=int(nd), se1_iid=se1_iid, beta=beta, V=V)


def infl_diff(y, g, msk, cl):
    yy = np.asarray(y, float); gg = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(gg.sum()); n0 = int(g0.sum())
    if n1 < 10 or n0 < 10: return dict(d=np.nan, se=np.nan, t=np.nan, n1=n1, n0=n0)
    h = np.zeros(len(yy))
    m1 = yy[gg].mean(); m0 = yy[g0].mean()
    h[gg] = (yy[gg] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return dict(d=float(m1 - m0), se=se, t=float((m1 - m0) / se), n1=n1, n0=n0)


# ================= 0 再現（ビット一致の確認） =================
say("## 0 — c76 主セルの再現（数字を継承せず自分で計算・12-01 レーンの手続きに従う）")
say("")
say("| 窓 | n | a1 pp | se pp | t | Wald | c76 公表 |")
say("|---|---|---|---|---|---|---|")
MAIN = {}
pub = {"在": "+0.321 / t +1.11 / W 1.41", "外": "-0.213 / t -0.61 / W 4.00", "近年": "-0.248 / t -0.54 / W 2.08"}
for wn, wm in (("在", IN), ("外", OUTW), ("近年", REC)):
    r = harm_fit(x_tw, T_tw, 50.0, wm, day_tw); MAIN[wn] = r
    say(f"| {wn} | {r['n']} | {100*r['a1']:+.3f} | {100*r['se1']:.3f} | {r['t1']:+.2f} | {r['wald']:.2f} | {pub[wn]} |")
say("")

# ================= 1 攻撃 A1: 「建玉 close 位相」は対照でない =================
say("## 1 — [攻撃 A1] 事実 10 の「対照」は対照か（標的位相 vs 建玉位相の同定）")
say("")
dphi = np.mod(sg_f * b_f * rk_f / 50.0, 1.0)      # 標的と建玉の位相差（サイクル単位）
CT = np.cos(2 * np.pi * T_tw / 50.0); ST = np.sin(2 * np.pi * T_tw / 50.0)
CE = np.cos(2 * np.pi * ent_tw / 50.0); SE = np.sin(2 * np.pi * ent_tw / 50.0)
say("| 窓 | ρ(cosT, cosE) | ρ(sinT, sinE) | b·risk 中央値 USD | 位相差 \\|dφ\\| 中央値（サイクル） | dφ<0.05 の比率 |")
say("|---|---|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    i = np.flatnonzero(wm)
    dd = np.minimum(dphi[i], 1 - dphi[i])
    say(f"| {wn} | **{np.corrcoef(CT[i],CE[i])[0,1]:+.4f}** | **{np.corrcoef(ST[i],SE[i])[0,1]:+.4f}** | "
        f"{np.median(b_f[i]*rk_f[i]):.2f} | **{np.median(dd):.3f}** | {100*float((dd<0.05).mean()):.1f}% |")
say("")
d1T = np.minimum(np.mod(T_tw, 50.0), 50 - np.mod(T_tw, 50.0)) <= 1.0
d1E = np.minimum(np.mod(ent_tw, 50.0), 50 - np.mod(ent_tw, 50.0)) <= 1.0
for wn, wm in (("在", IN), ("外", OUTW)):
    i = np.flatnonzero(wm)
    agree = float((d1T[i] == d1E[i]).mean())
    jac = float((d1T[i] & d1E[i]).sum()) / max(float((d1T[i] | d1E[i]).sum()), 1.0)
    say(f"- {wn}: on-grid(δ=1 USD) 指標の一致率 **{100*agree:.2f}%**・Jaccard **{jac:.3f}**"
        f"（標的 on {100*d1T[i].mean():.2f}% / 建玉 on {100*d1E[i].mean():.2f}%）")
say("")
say("### 1b 脱相関部分集合（dφ ∈ [0.2,0.3]∪[0.7,0.8] = 標的位相と建玉位相がほぼ直交）")
say("")
DEC = (dphi >= 0.2) & (dphi <= 0.3) | (dphi >= 0.7) & (dphi <= 0.8)
say("| 窓 | 部分集合 | n | ρ(cosT,cosE) | **a1(標的位相)** t | **a1(建玉位相)** t | 同時投入 標的 Wald | 建玉 Wald |")
say("|---|---|---|---|---|---|---|---|")
for wn, wm0 in (("在", IN), ("外", OUTW)):
    for sn, sm in (("全体", wm0), ("脱相関", wm0 & DEC)):
        i = np.flatnonzero(sm)
        if len(i) < 500: continue
        rho = float(np.corrcoef(CT[i], CE[i])[0, 1])
        rT = harm_fit(x_tw, T_tw, 50.0, sm, day_tw)
        rE = harm_fit(x_tw, ent_tw, 50.0, sm, day_tw)
        # 同時投入: x = a0 + (cosT,sinT) + (cosE,sinE)
        rj = harm_fit(x_tw, T_tw, 50.0, sm, day_tw, extra=[CE, SE])
        bj = rj["beta"]; Vj = rj["V"]
        wT = float(bj[1:3] @ np.linalg.solve(Vj[1:3, 1:3], bj[1:3]))
        wE = float(bj[3:5] @ np.linalg.solve(Vj[3:5, 3:5], bj[3:5]))
        say(f"| {wn} | {sn} | {len(i)} | {rho:+.4f} | {100*rT['a1']:+.3f} ({rT['t1']:+.2f}) | "
            f"{100*rE['a1']:+.3f} ({rE['t1']:+.2f}) | {wT:.2f} (p {1-st.chi2.cdf(wT,2):.3f}) | "
            f"{wE:.2f} (p {1-st.chi2.cdf(wE,2):.3f}) |")
say("")

# ================= 2 攻撃 A2: 事実 2 の「論理的に同時成立しない」 =================
say("## 2 — [攻撃 A2] 事実 2「|a1|≥0.5pp ∧ |t|≥2 は論理的に同時成立しない」の検査")
say("")
say("| 窓 | se pp | \\|t\\|≥2 が含意する \\|a1\\| 下限 pp | 0.5 pp 閾値は拘束するか | 真値 0.5 pp での合否確率 | MDE(80%) pp | **95%CI** pp |")
say("|---|---|---|---|---|---|---|")
for wn in ("在", "外", "近年"):
    r = MAIN[wn]; se = r["se1"] * 100
    lo_implied = 2.0 * se
    pw = float(st.norm.sf((lo_implied - 0.5) / se) + st.norm.cdf((-lo_implied - 0.5) / se))
    ci = (100 * r["a1"] - 1.96 * se, 100 * r["a1"] + 1.96 * se)
    say(f"| {wn} | {se:.3f} | **{lo_implied:.3f}** | {'拘束する' if lo_implied<0.5 else '**拘束しない（冗長）**'} | "
        f"**{100*pw:.1f}%** | {2.80*se:.3f} | [{ci[0]:+.3f}, {ci[1]:+.3f}] |")
say("")

# ================= 5 攻撃 A5: 機構形換算 MDE（候補 164 の検査） =================
say("## 3 — [攻撃 A5] 候補 164 の「バンドが 4 倍強い」は帯幅と半幅の oracle 一致か")
say("")
dist50 = np.minimum(np.mod(T_tw, 50.0), 50 - np.mod(T_tw, 50.0))
G = 50.0
# (i) 調和 k=1..12 のクラスタ se を実測
say("### 3a 高次調和のクラスタ se（c76 が試していない第三の統計量の母数）")
say("")
HSE = {}
for wn, wm in (("在", IN), ("外", OUTW)):
    ses = []
    for k in range(1, 13):
        r = harm_fit(x_tw, T_tw, G / k, wm, day_tw)
        ses.append(r["se1"])
    HSE[wn] = np.array(ses)
    say(f"- {wn}: se(a_k) k=1..12 pp = " + " ".join(f"{100*s:.3f}" for s in ses))
say("")
# (ii) バンドの実測クラスタ se
say("### 3b 帯幅別のクラスタ se（実測）")
say("")
BSE = {}
say("| δ USD | 在 n(on) | 在 se pp | 外 n(on) | 外 se pp |")
say("|---|---|---|---|---|")
for dv in (0.25, 0.5, 1.0, 2.0, 5.0):
    row = [f"| {dv:g} "]
    for wn, wm in (("在", IN), ("外", OUTW)):
        r = infl_diff(x_tw, dist50 <= dv, wm, day_tw)
        BSE[(dv, wn)] = r["se"]; row.append(f"| {r['n1']} | {100*r['se']:.3f} ")
    say("".join(row) + "|")
say("")


def lam_crit(df, power=0.80):
    q = st.chi2.ppf(0.95, df)
    lo, hi = 0.0, 400.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if st.ncx2.sf(q, df, mid) < power: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)


LAM = {k: lam_crit(2 * k) for k in range(1, 13)}
say("### 3c 機構形（半幅 w・高さ h の矩形スパイク）に換算した h の MDE(80%)")
say("")
say("a_k = (2h/(kπ))·sin(2πkw/G)（Fourier・導出は本文）／バンド: Δx = h·[min(w,δ)/δ − max(0,w−δ)/(G/2−δ)]")
say("")
for wn in ("在", "外"):
    say(f"**{wn}**")
    say("")
    say("| w USD | 第1調和のみ | 同時 Wald k≤3 | 同時 Wald k≤6 | 同時 Wald k≤12 | バンド δ=0.25 | δ=0.5 | δ=1 | δ=2 | δ=5 | **最良** |")
    say("|---|---|---|---|---|---|---|---|---|---|---|")
    for w in (0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.5):
        cells = {}
        # 第1調和（|t|≥2 基準で 2.80se）
        g1 = (2.0 / (1 * np.pi)) * np.sin(2 * np.pi * 1 * w / G)
        cells["h1"] = 2.80 * HSE[wn][0] / g1 if g1 > 1e-12 else np.inf
        # 同時 Wald k≤K: λ = Σ (a_k/se_k)^2 ≥ λ_crit(2K)
        for K in (3, 6, 12):
            s = 0.0
            for k in range(1, K + 1):
                gk = (2.0 / (k * np.pi)) * np.sin(2 * np.pi * k * w / G)
                s += (gk / HSE[wn][k - 1]) ** 2
            cells[f"w{K}"] = np.sqrt(LAM[K] / s) if s > 0 else np.inf
        for dv in (0.25, 0.5, 1.0, 2.0, 5.0):
            gb = min(w, dv) / dv - max(0.0, w - dv) / (G / 2 - dv)
            cells[f"b{dv}"] = 2.80 * BSE[(dv, wn)] / gb if gb > 1e-12 else np.inf
        best = min(cells, key=lambda kk: cells[kk])
        nm = {"h1": "調和1", "w3": "Wald≤3", "w6": "Wald≤6", "w12": "Wald≤12"}
        bl = nm.get(best, f"バンドδ={best[1:]}")
        say(f"| {w:g} | {100*cells['h1']:.2f} | {100*cells['w3']:.2f} | {100*cells['w6']:.2f} | {100*cells['w12']:.2f} | "
            + " | ".join(f"{100*cells[f'b{dv}']:.2f}" for dv in (0.25, 0.5, 1.0, 2.0, 5.0))
            + f" | **{bl}** |")
    say("")
say("- 単位は pp（h = スパイクの高さ）。c76 §5 は w=1 USD で「調和 10.1 / バンド(δ=1) 2.64 = 4 倍」と書いた。")
say("- 事前固定の段階では w は未知。w 未知（[0.1, 2] USD）での **maximin**（最悪 w での MDE が最小）を計算:")
for wn in ("在", "外"):
    rows = {}
    for nmk, f in (("調和1", None),):
        pass
    cand = {}
    for w in (0.1, 0.25, 0.5, 1.0, 2.0):
        g1 = (2.0 / np.pi) * np.sin(2 * np.pi * w / G)
        cand.setdefault("調和1", []).append(2.80 * HSE[wn][0] / g1)
        for K in (3, 6, 12):
            s = sum(((2.0 / (k * np.pi)) * np.sin(2 * np.pi * k * w / G) / HSE[wn][k - 1]) ** 2 for k in range(1, K + 1))
            cand.setdefault(f"Wald≤{K}", []).append(np.sqrt(LAM[K] / s))
        for dv in (0.25, 0.5, 1.0, 2.0, 5.0):
            gb = min(w, dv) / dv - max(0.0, w - dv) / (G / 2 - dv)
            cand.setdefault(f"バンドδ={dv:g}", []).append(2.80 * BSE[(dv, wn)] / gb)
    mm = {k: 100 * max(v) for k, v in cand.items()}
    bst = min(mm, key=lambda kk: mm[kk])
    say(f"  - {wn}: " + " / ".join(f"{k} {v:.2f}" for k, v in mm.items()) + f" → **maximin = {bst} ({mm[bst]:.2f} pp)**")
say("")
say(f"実行 {time.time()-t0:.1f} s")
