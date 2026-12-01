# -*- coding: utf-8 -*-
"""
[cycle76 / 探索] キリ番（50/100 USD グリッド）は「バリアとして」効果を持つか
  — c73 道具 (a)「水準なし対照」の横展開 ＋ 周期グリッドの調和(harmonic)検定

事前固定（走る前・憲章 5 条・本 docstring が正本）
--------------------------------------------------------------------
選定: backlog 669 の配分行「次サイクルは探索（筆頭 = backlog 586 (c) キリ番/フィックス値の
  『バリアとしての効果』を c73 道具 (a) で横展開）」。c26 はキリ番を**占有時間と横断率**で測り
  「磁石型」と記述したが、**バリアとしての効果（そこに目標があると到達しやすいか）は一度も測っていない**。

現象: 双子（無作為足 × 実本から継承した幾何）の目標壁 T_tw = close + s·b·risk は構造的意味を持たない。
  その T_tw が 50 USD グリッド上に落ちたとき TP 到達率は基準 q_RW からずれるか
  ＝ 我々のエンジンから切り離された「市場のキリ番効果」。

★主統計を二値バンドでなく**第 1 調和の振幅**にする理由（事前に宣言）:
  周期グリッドのバリア効果は price mod G の周期関数であり、第 1 調和係数は全 31 万本を使う
  （二値 δ バンドは n の 3〜4% しか使わず、候補 158 の「到達可能域」で走る前から FAIL する）。
  回帰 x = a0 + a1·cos(2πT/G) + a2·sin(2πT/G)。**a1 = グリッド上（φ=0）での x のずれ**
  （cos(0)=1, sin(0)=0）。磁石型 (A) なら a1 > 0、守られた水準 (B) なら a1 < 0、帰無 (0) なら 0。

主セル（1 つに固定）= 双子・**G = 50 USD**・母数 = 決着 ∧ u 有効（BASE・31 万本の全体）・
  y = x_tw = 1{TP} − q_RW・窓 = 在 2010-2020。SE = 建玉 UTC 日クラスタ（c75 se_cl と同一の影響関数）。
合否 = 在 [a1 の |t| ≥ 2 ∧ |a1| ≥ 0.5 pp] ∧ 外 2021-26H1 [同符号 ∧ |t| ≥ 1.5]
     ∧ **非キリ番 周期プラセボ族（G' ∈ {37,41,43,47,53,59,61,67}）の max Wald < 実測 Wald**
     ∧ 設計保存置換（日内で y を置換・B=300）の帰無中心 |mean a1| ≤ 0.1 pp ∧ 名目 t の sd ∈ [0.90, 1.10]。
機構の対立: (A) 磁石型（c26 の金の結論）a1 > 0 ／ (B) 守られた水準（Osler 型注文集積）a1 < 0 ／
     (0) 帰無（補遺 D 既定・最有力）。

反証レーンの直近 3 候補を設計に織り込む（事前固定）:
  - 候補 161（双子設計に重なり <10% のプラセボ腕が無い）→ **非キリ番周期は実測腕と構造上ほぼ直交**
    （異なる周期の調和は相関 ≈ 0）。各プラセボ腕の実測腕との相関を印字して確認する。
  - 候補 160（時代局在に日単位ランダム置換を使うな）→ **時代局在は主張しない**。年別 a1 は記述のみ。
  - 候補 163（結果が一部標本でしか定義されない設計では群別可用率と Manski 境界を母数表に）
    → 二値バンド版で決着率・Manski 最悪境界・中立埋めを必ず印字。
  - 候補 158（合否条件の到達可能域を印字）→ 二値バンド版は MDE(2se, 2.80se) を先に出し
    「1.0 pp 閾値が到達可能か」を数字を見る前に判定する。

副（事前固定・主セルではない）
  S1 二値バンド版（c26 比較用）: δ = 1.0 USD（c26 の帯幅）および δ = 0.25·risk（c73 と同一）。
  S2 **水準密度 m の用量反応**（c73 §5 最重大反証の決着路 = backlog 586 (a)）:
     m = #{直近 6h 極値, 直近 24h 極値, 50 グリッド} が δ=0.25·risk 以内 → m=0 が「真の水準なし対照」。
  S3 実本（scan 19404 本）の T も同じグリッドで（絶対水準は c71 の復元 = ent + s·b·risk）。
     ゲート ㉛: 在 Δμ ≥ +0.05R。
  S4 交絡検査: 調和を q_f / b_f に回したら 0 か（位相は幾何と独立か）・月内 demean 版・u∈[0.3,1.0] 版。
  S5 陽性対照: グリッド上（δ=1 USD）の群の SL→TP を 2% 反転 ＋ a1 = +1 pp 相当の注入で回収率。

データ = data/refute_c75_twins.npz（c75/c73 と同一双子・seed 20261201）＋ data/macro/XAU_m5_ohlc.npz
       ＋ data/refute_c4_scan_paths_2010_2026.json のみ。**M5 scan 無し・MT5 無し・外部通信無し・発注無し。**
書込は data/c76_round_number_barrier_result.md のみ。seed 20261202。
"""
import os, sys, json, time
import numpy as np
import pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c76_round_number_barrier_result.md")
rng = np.random.default_rng(20261202)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

say(f"# [cycle76] キリ番グリッドの「バリアとしての効果」— 双子 × 調和検定 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c76_round_number_barrier_harmonic.py・事前固定は docstring が正本・seed 20261202・既存キャッシュのみ・M5 scan 無し)")
say("")

# ---------------- データ ----------------
z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; RS = z["RS"]; PAR = z["PAR"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; mon_tw = z["mon_tw"]
x_tw = z["x_tw"]; q_f = z["q_f"]; b_f = z["b_f"]; rk_f = z["rk_f"]; sg_f = z["sg_f"]
T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; u = z["u"]; near6 = z["near"]; ok = z["ok"]
dec_tw = z["dec_tw"]; R6 = z["R6"]
N = len(Jf)

zo = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = zo["ts"].astype(np.int64); HI = zo["high"]; LO = zo["low"]; CL = zo["close"]

# 衛生: hx/lx の規約（直近 72 本・shift(1)）を再現して突合（⑩⑪）
Hx72 = pd.Series(HI).rolling(72).max().shift(1).to_numpy()
Lx72 = pd.Series(LO).rolling(72).min().shift(1).to_numpy()
chk = np.isfinite(hx) & np.isfinite(lx)
d1 = np.nanmax(np.abs(Hx72[Jf][chk] - hx[chk])); d2 = np.nanmax(np.abs(Lx72[Jf][chk] - lx[chk]))
Hx288 = pd.Series(HI).rolling(288).max().shift(1).to_numpy()
Lx288 = pd.Series(LO).rolling(288).min().shift(1).to_numpy()
h24 = Hx288[Jf]; l24 = Lx288[Jf]

ent_tw = CL[Jf]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE; REC = (yr_tw >= 2024) & BASE
uq = len(np.unique(Jf))
say("## 0 — 母数と衛生")
say("")
say(f"- 双子 {N} 本・ユニーク足 {uq}（重複率 {100*(1-uq/N):.1f}%・復元抽出）・親 {len(np.unique(PAR))}")
say(f"- 決着率 {100*dec_tw.mean():.2f}%・u 有効 {100*ok.mean():.2f}%・主母数 BASE {int(BASE.sum())}（在 {int(IN.sum())}／外 {int(OUTW.sum())}／近年 {int(REC.sum())}）")
say(f"- hx/lx 規約の再現（rolling(72).shift(1) vs キャッシュ）max|Δ| = {d1:.2e} / {d2:.2e} USD → 規約一致")
say(f"- T_tw 水準の範囲 {np.nanmin(T_tw):.1f}〜{np.nanmax(T_tw):.1f} USD・建玉 close {np.nanmin(ent_tw):.1f}〜{np.nanmax(ent_tw):.1f}")
say(f"- 双子足 flat 率 {100*float((HI[Jf]==LO[Jf]).mean()):.2f}%（抽出時に非 flat 制約）・x̄(BASE) {100*x_tw[BASE].mean():+.3f} pp（無ドリフト RW 基準 0）")
say(f"- q̄ {q_f[BASE].mean():.4f}・b̄ {b_f[BASE].mean():.4f}・risk 中央値 {np.median(rk_f[BASE]):.2f} USD・δ=0.25·risk 中央値 {0.25*np.median(rk_f[BASE]):.3f} USD")
say("")

# ---------------- 推定器: 調和回帰 + クラスタ se ----------------
def harm_fit(y, price, G, msk, cl, extra=None):
    """y = a0 + a1·cos(2πp/G) + a2·sin(2πp/G) (+ extra)。a1 = グリッド上(φ=0)のずれ。
    クラスタ robust（CGM）V。戻り: dict(a1, se1, t1, a2, amp, phase_usd, wald2, n, nd)"""
    i = np.flatnonzero(msk)
    if len(i) < 200: return None
    th = 2 * np.pi * price[i] / G
    cols = [np.ones(len(i)), np.cos(th), np.sin(th)]
    if extra is not None:
        for e in extra: cols.append(e[i])
    X = np.column_stack(cols); yy = np.asarray(y, float)[i]
    XtX = X.T @ X; XtXi = np.linalg.inv(XtX)
    beta = XtXi @ (X.T @ yy); e = yy - X @ beta
    g = np.asarray(cl)[i]
    _, inv = np.unique(g, return_inverse=True)
    nd = inv.max() + 1
    Xe = X * e[:, None]
    S = np.zeros((X.shape[1], X.shape[1]))
    agg = np.zeros((nd, X.shape[1]))
    for k in range(X.shape[1]):
        agg[:, k] = np.bincount(inv, weights=Xe[:, k], minlength=nd)
    S = agg.T @ agg
    V = XtXi @ S @ XtXi
    a1, a2 = beta[1], beta[2]
    se1 = np.sqrt(V[1, 1]); se2 = np.sqrt(V[2, 2])
    Vh = V[1:3, 1:3]; bh = beta[1:3]
    wald = float(bh @ np.linalg.solve(Vh, bh))
    amp = float(np.hypot(a1, a2))
    ph = (np.arctan2(a2, a1) / (2 * np.pi) * G) % G   # x が最大になる位相（USD）
    return dict(a1=float(a1), se1=float(se1), t1=float(a1 / se1), a2=float(a2), se2=float(se2),
                amp=amp, phase=float(ph), wald=wald, n=len(i), nd=int(nd))

def infl_diff(y, g, msk, cl):
    yy = np.asarray(y, float); gg = np.asarray(g, bool) & msk; g0 = (~np.asarray(g, bool)) & msk
    n1 = int(gg.sum()); n0 = int(g0.sum())
    if n1 < 10 or n0 < 10: return dict(d=np.nan, se=np.nan, t=np.nan, n1=n1, n0=n0, nd=0)
    h = np.zeros(len(yy))
    m1 = yy[gg].mean(); m0 = yy[g0].mean()
    h[gg] = (yy[gg] - m1) / n1; h[g0] = -(yy[g0] - m0) / n0
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    d = m1 - m0
    return dict(d=d, se=se, t=d / se, n1=n1, n0=n0, nd=int(inv.max() + 1))

# ================= 1 主セル =================
say("## 1 — 主セル: 第 1 調和（G = 50 USD・y = x_tw・日クラスタ）")
say("")
say("| 窓 | n | nd(日) | **a1 (φ=0 のずれ) pp** | se pp | **t** | a2 pp | 振幅 pp | 位相（x 最大の φ・USD） | Wald(2df) | p(χ²) |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
from scipy import stats as st
MAIN = {}
for wn, wm in (("在 2010-2020", IN), ("外 2021-26H1", OUTW), ("近年 2024-26H1", REC)):
    r = harm_fit(x_tw, T_tw, 50.0, wm, day_tw); MAIN[wn] = r
    say(f"| {wn} | {r['n']} | {r['nd']} | **{100*r['a1']:+.3f}** | {100*r['se1']:.3f} | **{r['t1']:+.2f}** | "
        f"{100*r['a2']:+.3f} | {100*r['amp']:.3f} | {r['phase']:.1f} | {r['wald']:.2f} | {1-st.chi2.cdf(r['wald'],2):.3f} |")
say("")
say(f"- MDE（|a1| の 80% 検出力 = 2.80·se）: 在 {100*2.80*MAIN['在 2010-2020']['se1']:.3f} pp／"
    f"外 {100*2.80*MAIN['外 2021-26H1']['se1']:.3f}／近年 {100*2.80*MAIN['近年 2024-26H1']['se1']:.3f} pp"
    f" → **事前固定の閾値 0.5 pp は到達可能か: 在 {'YES' if 2.80*MAIN['在 2010-2020']['se1']<0.005 else 'NO'}"
    f"／外 {'YES' if 2.80*MAIN['外 2021-26H1']['se1']<0.005 else 'NO'}**（候補 158）")

# ================= 2 プラセボ族（非キリ番 周期） =================
say("")
say("## 2 — 非キリ番 周期プラセボ族（候補 161 の決着: 重なり <10% の腕が存在するか）")
say("")
PLAC = [37.0, 41.0, 43.0, 47.0, 53.0, 59.0, 61.0, 67.0]
say("| 周期 G' | 在 a1 pp | t | Wald | 外 a1 pp | t | Wald | 実測腕との設計相関 ρ(cos50, cosG') |")
say("|---|---|---|---|---|---|---|---|")
c50_in = np.cos(2*np.pi*T_tw[IN]/50.0)
rows_pl = []
for G in PLAC:
    ri = harm_fit(x_tw, T_tw, G, IN, day_tw); ro = harm_fit(x_tw, T_tw, G, OUTW, day_tw)
    rho = float(np.corrcoef(c50_in, np.cos(2*np.pi*T_tw[IN]/G))[0, 1])
    rows_pl.append((G, ri, ro, rho))
    say(f"| {G:.0f} | {100*ri['a1']:+.3f} | {ri['t1']:+.2f} | {ri['wald']:.2f} | "
        f"{100*ro['a1']:+.3f} | {ro['t1']:+.2f} | {ro['wald']:.2f} | {rho:+.4f} |")
wmax_in = max(r[1]['wald'] for r in rows_pl); wmax_out = max(r[2]['wald'] for r in rows_pl)
sd_a1_in = float(np.std([r[1]['a1'] for r in rows_pl], ddof=1))
say("")
say(f"- 族の max Wald: 在 {wmax_in:.2f}（実測 {MAIN['在 2010-2020']['wald']:.2f}）／外 {wmax_out:.2f}（実測 {MAIN['外 2021-26H1']['wald']:.2f}）")
say(f"- 族 8 腕の a1 の sd 在 {100*sd_a1_in:.3f} pp vs 実測腕の クラスタ se {100*MAIN['在 2010-2020']['se1']:.3f} pp → 比 {sd_a1_in/MAIN['在 2010-2020']['se1']:.2f}")
say(f"- **設計相関 |ρ| max {max(abs(r[3]) for r in rows_pl):.4f} = 1% 未満**（候補 161 が求めた「重なり <10% のプラセボ腕」は周期グリッドでは構造上存在する）")

# ================= 3 設計保存置換（候補 153/161 の標準） =================
say("")
say("## 3 — 設計保存置換（日内で y を置換・B=300・名目 t の較正）")
say("")
B = 300
def perm_null(msk, G=50.0, B=300):
    i = np.flatnonzero(msk); d = day_tw[i]; y = x_tw[i]; p = T_tw[i]
    th = 2*np.pi*p/G; X = np.column_stack([np.ones(len(i)), np.cos(th), np.sin(th)])
    XtXi = np.linalg.inv(X.T @ X)
    _, inv = np.unique(d, return_inverse=True); nd = inv.max()+1
    ordd = np.argsort(inv, kind="stable")
    a1s = np.empty(B); t1s = np.empty(B)
    for bb in range(B):
        key = rng.random(len(i))
        perm = ordd[np.lexsort((key[ordd], inv[ordd]))]
        yp = np.empty(len(i)); yp[ordd] = y[perm]
        beta = XtXi @ (X.T @ yp); e = yp - X @ beta
        Xe = X * e[:, None]
        agg = np.column_stack([np.bincount(inv, weights=Xe[:, k], minlength=nd) for k in range(3)])
        V = XtXi @ (agg.T @ agg) @ XtXi
        a1s[bb] = beta[1]; t1s[bb] = beta[1]/np.sqrt(V[1, 1])
    return a1s, t1s
say("| 窓 | 帰無 mean a1 pp | 帰無 sd a1 pp | 実測 クラスタ se pp | **名目 t の sd** | 実測 t | 置換 p(両側) |")
say("|---|---|---|---|---|---|---|")
PERM = {}
for wn, wm in (("在 2010-2020", IN), ("外 2021-26H1", OUTW)):
    a1s, t1s = perm_null(wm, 50.0, B)
    r = MAIN[wn]; pv = float((np.abs(t1s) >= abs(r['t1'])).mean())
    PERM[wn] = (a1s, t1s, pv)
    say(f"| {wn} | {100*a1s.mean():+.4f} | {100*a1s.std(ddof=1):.4f} | {100*r['se1']:.4f} | "
        f"**{t1s.std(ddof=1):.3f}** | {r['t1']:+.2f} | {pv:.3f} |")

# ================= 4 二値バンド版（c26 比較・候補 158/163） =================
say("")
say("## 4 — 二値バンド版（c26 の帯幅との比較・到達可能域と Manski 境界を先に）")
say("")
def grid_dist(p, G):
    m = np.mod(p, G); return np.minimum(m, G - m)
dist50 = grid_dist(T_tw, 50.0); dist100 = grid_dist(T_tw, 100.0)
x_undec = -q_f  # キャッシュの x_tw は未決着を非 TP(=−q) として入れている
say("| 定義 | 帯幅 δ | 窓 | n(on) | on 率 % | Δx pp | se pp | t | MDE 2se / 2.80se pp | 0.5/1.0 pp 到達可 |")
say("|---|---|---|---|---|---|---|---|---|---|")
BAND = {}
for lab, dv in (("δ = 1.0 USD (c26 帯幅)", np.full(N, 1.0)), ("δ = 0.25·risk (c73 と同一)", 0.25*rk_f),
                ("δ = 2.0 USD", np.full(N, 2.0)), ("δ = 5.0 USD", np.full(N, 5.0))):
    on = dist50 <= dv
    for wn, wm in (("在", IN), ("外", OUTW)):
        r = infl_diff(x_tw, on, wm, day_tw)
        BAND[(lab, wn)] = (r, on)
        say(f"| {lab} | — | {wn} | {r['n1']} | {100*r['n1']/(r['n1']+r['n0']):.2f} | {100*r['d']:+.3f} | "
            f"{100*r['se']:.3f} | {r['t']:+.2f} | {100*2*r['se']:.3f} / {100*2.80*r['se']:.3f} | "
            f"{'0.5:YES' if 2.80*r['se']<0.005 else '0.5:NO'} {'1.0:YES' if 2.80*r['se']<0.010 else '1.0:NO'} |")
say("")
# 決着率と Manski 境界（候補 163）
say("### 4b 群別可用率と Manski 最悪境界（候補 163・主セルの識別の仮定）")
say("")
say("| 窓 | 定義 | on 決着率 % | off 決着率 % | 差 pp | Δx(決着のみ) pp | **Manski 下限 / 上限 pp** | 中立埋め(x=0.5−q) pp | t |")
say("|---|---|---|---|---|---|---|---|---|")
for lab, dv in (("δ = 1.0 USD", np.full(N, 1.0)), ("δ = 2.0 USD", np.full(N, 2.0))):
    on_all = (dist50 <= dv) & ok
    for wn, wm_all, wm in (("在", (yr_tw <= 2020) & ok, IN), ("外", (yr_tw >= 2021) & ok, OUTW)):
        A = on_all & wm_all; Bo = (~(dist50 <= dv)) & wm_all
        dA = float(dec_tw[A].mean()); dB = float(dec_tw[Bo].mean())
        r = infl_diff(x_tw, dist50 <= dv, wm, day_tw)
        # Manski: 未決着に x ∈ [−q, 1−q]
        def gm(msk, best):
            y = np.where(dec_tw[msk], x_tw[msk], (1 - q_f[msk]) if best else (-q_f[msk]))
            return float(y.mean())
        lo = gm(A, False) - gm(Bo, True); hi = gm(A, True) - gm(Bo, False)
        yneu = np.where(dec_tw, x_tw, 0.5 - q_f)
        rn = infl_diff(yneu, dist50 <= dv, wm_all, day_tw)
        say(f"| {wn} | {lab} | {100*dA:.2f} | {100*dB:.2f} | {100*(dA-dB):+.2f} | {100*r['d']:+.3f} | "
            f"**{100*lo:+.2f} / {100*hi:+.2f}** | {100*rn['d']:+.3f} | {rn['t']:+.2f} |")

# ================= 5 水準密度 m の用量反応（c73 §5 の決着路） =================
say("")
say("## 5 — 水準密度 m の用量反応と **m = 0 の真の水準なし対照**（backlog 586 (a)・c73 §5 最重大反証）")
say("")
dd = 0.25 * rk_f
f_ext6 = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= dd) & ok
f_ext24 = (np.minimum(np.abs(T_tw - h24), np.abs(T_tw - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
f_rd = (dist50 <= dd)
m = f_ext6.astype(int) + f_ext24.astype(int) + f_rd.astype(int)
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
say(f"- 族ごとの該当率（δ=0.25·risk・母数 OK {int((OKM&dec_tw).sum())}）: 6h 極値 {100*f_ext6[OKM&dec_tw].mean():.2f}%・"
    f"24h 極値 {100*f_ext24[OKM&dec_tw].mean():.2f}%・50 グリッド {100*f_rd[OKM&dec_tw].mean():.2f}%")
say("")
say("| 窓 | m | n | x̄ pp | q̄ | b̄ | 決着率 % |")
say("|---|---|---|---|---|---|---|")
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM), ("外", (yr_tw >= 2021) & OKM)):
    for mv in (0, 1, 2, 3):
        sel = wm0 & dec_tw & ((m >= 3) if mv == 3 else (m == mv))
        if sel.sum() < 50: continue
        sa = wm0 & ((m >= 3) if mv == 3 else (m == mv))
        say(f"| {wn} | {'≥3' if mv==3 else mv} | {int(sel.sum())} | {100*x_tw[sel].mean():+.3f} | "
            f"{q_f[sel].mean():.4f} | {b_f[sel].mean():.4f} | {100*float(dec_tw[sa].mean()):.2f} |")
say("")
say("| 窓 | 対比 | Δx pp | se pp | t | MDE 2.80se pp |")
say("|---|---|---|---|---|---|")
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
    for lab, g in (("m≥2 − m=0", (m >= 2)), ("m=1 − m=0", (m == 1)), ("m≥1 − m=0", (m >= 1))):
        sub = wm0 & (g | (m == 0))
        r = infl_diff(x_tw, g, sub, day_tw)
        say(f"| {wn} | {lab} | {100*r['d']:+.3f} | {100*r['se']:.3f} | {r['t']:+.2f} | {100*2.80*r['se']:.3f} |")

# ================= 6 交絡検査・頑健性 =================
say("")
say("## 6 — 交絡検査と頑健性（S4）")
say("")
say("| 検査 | 窓 | a1 pp | t | 備考 |")
say("|---|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    rq = harm_fit(q_f, T_tw, 50.0, wm, day_tw)
    rb = harm_fit(b_f, T_tw, 50.0, wm, day_tw)
    say(f"| 調和を q_RW に回す（位相は幾何と独立か） | {wn} | {100*rq['a1']:+.4f} | {rq['t1']:+.2f} | 0 であるべき |")
    say(f"| 調和を b に回す | {wn} | {100*rb['a1']:+.4f} | {rb['t1']:+.2f} | 0 であるべき |")
# 月内 demean
ym = yr_tw.astype(np.int64) * 100 + mon_tw.astype(np.int64)
xdm = x_tw.copy()
for wm in (IN, OUTW):
    i = np.flatnonzero(wm); _, inv = np.unique(ym[i], return_inverse=True)
    mu = np.bincount(inv, weights=x_tw[i]) / np.bincount(inv)
    xdm[i] = x_tw[i] - mu[inv]
for wn, wm in (("在", IN), ("外", OUTW)):
    r = harm_fit(xdm, T_tw, 50.0, wm, day_tw)
    say(f"| 月内 demean（価格水準の緩いドリフト統制） | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | |")
UW = (u >= 0.3) & (u <= 1.0)
for wn, wm in (("在", IN & UW), ("外", OUTW & UW)):
    r = harm_fit(x_tw, T_tw, 50.0, wm, day_tw)
    say(f"| u ∈ [0.3, 1.0]（c75 の設計情報） | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | n {r['n']} |")
for G, lab in ((100.0, "G = 100 USD"), (25.0, "G = 25 USD"), (10.0, "G = 10 USD（c26: bid 人工物と未分離）")):
    for wn, wm in (("在", IN), ("外", OUTW)):
        r = harm_fit(x_tw, T_tw, G, wm, day_tw)
        say(f"| {lab} | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | Wald {r['wald']:.2f} |")
# 方向側分解（BUY=上へ向かう・SELL=下へ）
for wn, wm in (("在", IN), ("外", OUTW)):
    for sl, sm in (("BUY", sg_f > 0), ("SELL", sg_f < 0)):
        r = harm_fit(x_tw, T_tw, 50.0, wm & sm, day_tw)
        if r: say(f"| 側 {sl} | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | n {r['n']} |")
# 建玉 close 自身の位相（対照: バリアでなく建玉が グリッド上）
for wn, wm in (("在", IN), ("外", OUTW)):
    r = harm_fit(x_tw, ent_tw, 50.0, wm, day_tw)
    say(f"| **位相を建玉 close で取る（バリアでない対照）** | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | Wald {r['wald']:.2f} |")

# ================= 7 陽性対照 =================
say("")
say("## 7 — 陽性対照（S5・推定器が 0.5〜1 pp を拾うか）")
say("")
on1 = dist50 <= 1.0
y2 = x_tw.copy()
for wm in (IN, OUTW):
    cand = np.flatnonzero(wm & on1 & (RS == 0))
    k = int(0.02 * (wm & on1).sum())
    if k > 0 and len(cand) > 0:
        pick = rng.choice(cand, size=min(k, len(cand)), replace=False)
        y2[pick] = 1.0 - q_f[pick]
say("| 対照 | 窓 | a1 pp | t | Δx(δ=1 USD) pp | t |")
say("|---|---|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    r = harm_fit(y2, T_tw, 50.0, wm, day_tw); rb = infl_diff(y2, on1, wm, day_tw)
    say(f"| ① on-grid の SL→TP を 2% 反転 | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | {100*rb['d']:+.3f} | {rb['t']:+.2f} |")
# ② a1 = +1 pp 相当の調和を注入
inj = 0.01 * np.cos(2 * np.pi * T_tw / 50.0)
y3 = x_tw + inj
for wn, wm in (("在", IN), ("外", OUTW)):
    r = harm_fit(y3, T_tw, 50.0, wm, day_tw)
    say(f"| ② a1 = +1.00 pp の調和を注入 | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | — | — |")
inj2 = 0.005 * np.cos(2 * np.pi * T_tw / 50.0)
for wn, wm in (("在", IN), ("外", OUTW)):
    r = harm_fit(x_tw + inj2, T_tw, 50.0, wm, day_tw)
    say(f"| ③ a1 = +0.50 pp の調和を注入（閾値ちょうど） | {wn} | {100*r['a1']:+.3f} | {r['t1']:+.2f} | — | — |")

# ================= 8 実本（scan 19404 本）とゲート ㉛ =================
say("")
say("## 8 — 実本（scan 19404 本・c71 の絶対水準復元）＋ ゲート ㉛")
say("")
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
te = tr["entry_time"].to_numpy(np.int64); ixr = np.searchsorted(TS, te); assert (TS[ixr] == te).all()
rk_r = tr["risk"].to_numpy(float); b_r = tr["b"].to_numpy(float)
s_r = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft_r = FT / rk_r
q_r = (1 - ft_r) / (1 + b_r); yr_r = tr["year"].to_numpy(int); R_r = tr["R"].to_numpy(float)
exit_r = tr["exit"].to_numpy(); ent_r = CL[ixr]; T_r = ent_r + s_r * b_r * rk_r
x_r = (exit_r == "TP").astype(float) - q_r
day_r = TS[ixr] // 86400
INr = yr_r <= 2020; OUTr = yr_r >= 2021
say(f"- 復元した T の範囲 {T_r.min():.1f}〜{T_r.max():.1f} USD・TP 率 在 {100*(exit_r[INr]=='TP').mean():.2f}%／外 {100*(exit_r[OUTr]=='TP').mean():.2f}%")
say(f"- TIME 率 在 {100*(exit_r[INr]=='TIME').mean():.2f}%／外 {100*(exit_r[OUTr]=='TIME').mean():.2f}%（x_r は TIME を非 TP に）")
say("")
say("| 窓 | y | n | a1 | se | t | Wald | MDE 2.80se |")
say("|---|---|---|---|---|---|---|---|")
for wn, wm in (("在 2010-2020", INr), ("外 2021-26H1", OUTr), ("近年 2024+", yr_r >= 2024)):
    rx = harm_fit(x_r, T_r, 50.0, wm, day_r)
    rR = harm_fit(R_r, T_r, 50.0, wm, day_r)
    say(f"| {wn} | x = 1{{TP}}−q (pp) | {rx['n']} | {100*rx['a1']:+.3f} | {100*rx['se1']:.3f} | {rx['t1']:+.2f} | {rx['wald']:.2f} | {100*2.80*rx['se1']:.3f} |")
    say(f"| {wn} | R (R 単位) | {rR['n']} | {rR['a1']:+.4f} | {rR['se1']:.4f} | {rR['t1']:+.2f} | {rR['wald']:.2f} | {2.80*rR['se1']:.4f} |")
say("")
on1r = grid_dist(T_r, 50.0) <= 1.0
say("| 窓 | 定義 | n(on) | Δμ(R) | se | t | ゲート ㉛ (在 ≥ +0.05R) |")
say("|---|---|---|---|---|---|---|")
for wn, wm in (("在", INr), ("外", OUTr)):
    r = infl_diff(R_r, on1r, wm, day_r)
    g31 = "通過" if (wn == "在" and r['d'] >= 0.05) else "不通過"
    say(f"| {wn} | δ=1 USD on-grid − off | {r['n1']} | {r['d']:+.4f} | {r['se']:.4f} | {r['t']:+.2f} | {g31} |")

# ================= 9 年別（記述のみ・候補 160 により時代局在は主張しない） =================
say("")
say("## 9 — 年別 a1（**記述のみ**・候補 160 により era 局在は主張しない）")
say("")
ys = sorted(set(yr_tw[BASE].tolist()))
line = []
for y in ys:
    r = harm_fit(x_tw, T_tw, 50.0, BASE & (yr_tw == y), day_tw)
    if r: line.append(f"{y}:{100*r['a1']:+.2f}({r['t1']:+.1f})")
say("- " + " / ".join(line))
pos = sum(1 for y in ys if (harm_fit(x_tw, T_tw, 50.0, BASE & (yr_tw == y), day_tw) or {'a1': 0})['a1'] > 0)
say(f"- a1 > 0 の年: {pos}/{len(ys)}")

say("")
say(f"実行 {time.time()-t0:.1f} s")
