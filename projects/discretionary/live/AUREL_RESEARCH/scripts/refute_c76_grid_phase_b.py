# -*- coding: utf-8 -*-
"""
[REFUTE c76 / B] c76 で唯一生き残った在の信号（水準密度 m の用量反応）と
                 候補 165（置換帰無の退化診断）を壊しにいく。読取専用。

標的 1 = c76 事実 5 / E4: 「在 m≥1 − m=0 −0.786 pp (t −2.40) → b 10 分位層化 −1.053 (t −3.19)
         → b×u 100 セル層化 −1.262 (t −3.55)・m≥2 −2.320 (t −3.88) ＝ **幾何の交絡では説明できない**」
         c76 §9 はこれを「在にだけ居る水準効果の 4 例目」として記述継続にした。

走る前の予測（事前固定・本 docstring が正本）
  B1 予測（本命）: m は水準の変数ではなく **尺度（直近レンジ ÷ risk）の変数**である。
     T = ent + s·b·risk なので「6h 極値が T の 0.25·risk 以内」⟺「entry から順方向の 6h 極値までの
     距離 ÷ risk が b ± 0.25」。つまり m≥1 は (b, 直近レンジ/risk) 空間の**帯領域**の指示変数で、
     b と u を層化しても**レンジ/risk 次元が自由なまま残る**（c76b R3 の層化はこの次元を押さえていない）。
     → 決着: **標的を Δ·risk だけずらした設計保存プラセボ** T_sh = T + s·Δ·risk で同じ m を作る。
       「水準が標的にあること」が効いているなら Δ≠0 で 0。尺度の別名なら Δ≠0 でも同大。
       予測: Δ = ±0.75〜±2 risk でも在の層化 t は |t| ≥ 2 相当が出る（＝水準説は死ぬ）。
  B2 予測: 順方向 6h 極値距離 ÷ risk（dup6）の 10 分位で層化すると在の −1.26 pp は半分以下に落ちる。
  B3 予測: 「外は 0」は検出力不足で、在−外 の差自体は有意でない（|t| < 2）。
     ＝ c76 の「㊶ 型（在のみ）」というラベルは**データが支持していない**（どちらの向きにも）。
  B4 予測: m 族は 3 対比 × 2 窓 × 3 層化 = 18 セル以上。プラセボ shift 族の max|t| 帰無で
     Δ=0 の観測 t は帰無の内側に入る。
  B5 予測（候補 165 の訂正）: 日内置換帰無の a1 の sd は **sqrt(回帰子の日内分散シェア) × iid se**
     で閉形式に決まる。**結果 y の日間分散シェアは比に入らない**。
     → c76 事実 7 の「位相は結果より 18〜11 倍クラスタ化している（だから退化）」という診断は
       比の取り方が誤り。y に日レベル雑音を足して y の日間シェアを 0.027 → 0.5 に上げても
       sd/iid se は動かないはず。動かなければ候補 165 の処方（両方の分散シェアを印字して比べる）は
       **回帰子側だけ見れば足りる**に差し替わる。

データ = data/refute_c75_twins.npz ＋ data/macro/XAU_m5_ohlc.npz のみ。
  **M5 scan 無し・MT5 無し・外部通信無し・発注無し・本番ファイル非編集。**
  書込は data/refute_c76_grid_phase_b.md のみ。seed 20261202。
"""
import os, time
import numpy as np
import pandas as pd
from scipy import stats as st

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c76_grid_phase_b.md")
rng = np.random.default_rng(20261202)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

z = np.load(os.path.join(DATA, "refute_c75_twins.npz"))
Jf = z["Jf"]; day_tw = z["day_tw"]; yr_tw = z["yr_tw"]; mon_tw = z["mon_tw"]
x_tw = z["x_tw"]; q_f = z["q_f"]; b_f = z["b_f"]; rk_f = z["rk_f"]; sg_f = z["sg_f"]
T_tw = z["T_tw"]; hx = z["hx"]; lx = z["lx"]; u = z["u"]; ok = z["ok"]; dec_tw = z["dec_tw"]; R6 = z["R6"]
N = len(Jf)
zo = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
HI = zo["high"]; LO = zo["low"]; CL = zo["close"]
h24 = pd.Series(HI).rolling(288).max().shift(1).to_numpy()[Jf]
l24 = pd.Series(LO).rolling(288).min().shift(1).to_numpy()[Jf]
ent_tw = CL[Jf]
BASE = dec_tw & ok
IN = (yr_tw <= 2020) & BASE; OUTW = (yr_tw >= 2021) & BASE

say(f"# [REFUTE c76 / B] 用量反応 m は水準か尺度か ＋ 置換帰無の退化則 — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/refute_c76_grid_phase_b.py・事前固定は docstring が正本・seed 20261202・既存キャッシュのみ・読取専用)")
say("")


def dec10(v, msk, nq=10):
    e = np.nanquantile(v[msk], np.linspace(0, 1, nq + 1)); e[0] = -np.inf; e[-1] = np.inf
    Q = np.full(len(v), -1, np.int64); f = np.isfinite(v)
    Q[f] = np.clip(np.searchsorted(e, v[f], side="right") - 1, 0, nq - 1); return Q


def strat_diff(y, g, msk, strat, cl, min_cell=10):
    """c76b の strat_diff をそのまま移植（層サイズ重み・クラスタ se）"""
    yy = np.asarray(y, float); gg = np.asarray(g, bool); mm = np.asarray(msk, bool)
    stt = np.asarray(strat); idx = np.flatnonzero(mm); h = np.zeros(len(yy))
    labs = np.unique(stt[idx]); labs = labs[labs >= 0]
    nq = {}; dq = {}
    for L in labs:
        sel = idx[stt[idx] == L]; g1 = sel[gg[sel]]; g0 = sel[~gg[sel]]
        if len(g1) < min_cell or len(g0) < min_cell: continue
        nq[L] = len(sel); dq[L] = (yy[g1].mean(), yy[g0].mean(), g1, g0)
    tot = sum(nq.values())
    if tot == 0: return np.nan, np.nan, np.nan, 0.0
    delta = 0.0
    for L, n in nq.items():
        w = n / tot; m1, m0, g1, g0 = dq[L]
        delta += w * (m1 - m0)
        h[g1] = w * (yy[g1] - m1) / len(g1); h[g0] = -w * (yy[g0] - m0) / len(g0)
    use = np.flatnonzero(h != 0)
    _, inv = np.unique(np.asarray(cl)[use], return_inverse=True)
    se = float(np.sqrt((np.bincount(inv, weights=h[use]) ** 2).sum()))
    return float(delta), float(se), float(delta / se), tot / max(int(mm.sum()), 1)


dd = 0.25 * rk_f
OKM = ok & np.isfinite(h24) & np.isfinite(l24)
QB = dec10(b_f, OKM & dec_tw); QU = dec10(u, OKM & dec_tw)
CELL = QB * 10 + QU; CELL[(QB < 0) | (QU < 0)] = -1
ZERO = np.zeros(N, np.int64)


def build_m(Tc):
    f6 = (np.minimum(np.abs(Tc - hx), np.abs(Tc - lx)) <= dd) & ok
    f24 = (np.minimum(np.abs(Tc - h24), np.abs(Tc - l24)) <= dd) & np.isfinite(h24) & np.isfinite(l24)
    d50 = np.minimum(np.mod(Tc, 50.0), 50.0 - np.mod(Tc, 50.0))
    frd = d50 <= dd
    return f6.astype(int) + f24.astype(int) + frd.astype(int)


M0 = build_m(T_tw)

# ================= 1 再現 =================
say("## 1 — c76 事実 5 / c76b R3 の再現（数字を継承せず自分で計算）")
say("")
say("| 窓 | 対比 | n(処置/対照) | 素 Δx pp | t | b 10 分位層化 | t | **b×u 100 セル** | t | c76 公表 |")
say("|---|---|---|---|---|---|---|---|---|---|")
pub = {("在", "m≥1 − m=0"): "-0.786/-2.40 → -1.053/-3.19 → -1.262/-3.55",
       ("在", "m≥2 − m=0"): "→ -2.320/-3.88",
       ("外", "m≥1 − m=0"): "-0.192/-0.49 → -0.374/-0.95 → -0.215/-0.51",
       ("外", "m≥2 − m=0"): "+0.422/+0.62 → … → …"}
REP = {}
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
    for lab, g in (("m≥1 − m=0", M0 >= 1), ("m≥2 − m=0", M0 >= 2)):
        sub = wm0 & (g | (M0 == 0))
        d0, s0, t0_, _ = strat_diff(x_tw, g, sub, ZERO, day_tw)
        d1, s1, t1_, _ = strat_diff(x_tw, g, sub, QB, day_tw)
        d2, s2, t2_, c2 = strat_diff(x_tw, g, sub, CELL, day_tw)
        REP[(wn, lab)] = (d2, s2, t2_)
        say(f"| {wn} | {lab} | {int((sub&g).sum())}/{int((sub&(M0==0)).sum())} | {100*d0:+.3f} | {t0_:+.2f} | "
            f"{100*d1:+.3f} | {t1_:+.2f} | **{100*d2:+.3f}** | **{t2_:+.2f}** | {pub.get((wn,lab),'')} |")
say("")

# ================= 2 攻撃 B1: 標的ずらしの設計保存プラセボ =================
say("## 2 — [攻撃 B1] 標的を Δ·risk ずらした設計保存プラセボ（m は水準か尺度か）")
say("")
say("T_sh = T + s·Δ·risk で同じ 3 水準族・同じ δ=0.25·risk の m を作り、**実物の x_tw** に当てる。")
say("|Δ| > 0.5 なら実物の帯と重ならない（帯は ±0.25·risk）。水準説なら Δ≠0 は 0 でなければならない。")
say("")
SHIFTS = [-3.0, -2.0, -1.5, -1.0, -0.75, 0.0, 0.75, 1.0, 1.5, 2.0, 3.0]
say("| Δ (risk 単位) | 在 m≥1 比率 % | **在 b×u 層化 Δx pp** | **在 t** | 外 層化 Δx pp | 外 t |")
say("|---|---|---|---|---|---|")
SH = {}
for D in SHIFTS:
    Tc = T_tw + sg_f * D * rk_f
    mm = build_m(Tc)
    row = [f"| {D:+.2f} "]
    for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
        g = mm >= 1
        sub = wm0 & (g | (mm == 0))
        d2, s2, t2_, _ = strat_diff(x_tw, g, sub, CELL, day_tw)
        SH[(D, wn)] = (d2, s2, t2_)
        if wn == "在":
            row.append(f"| {100*float(g[wm0].mean()):.2f} | **{100*d2:+.3f}** | **{t2_:+.2f}** ")
        else:
            row.append(f"| {100*d2:+.3f} | {t2_:+.2f} ")
    say("".join(row) + "|")
say("")
tt_in = np.array([SH[(D, "在")][2] for D in SHIFTS if D != 0.0])
dd_in = np.array([SH[(D, "在")][0] for D in SHIFTS if D != 0.0])
obs_t = SH[(0.0, "在")][2]; obs_d = SH[(0.0, "在")][0]
say(f"- 在のプラセボ 10 腕（Δ≠0）: t の平均 **{tt_in.mean():+.2f}**・sd {tt_in.std(ddof=1):.2f}・"
    f"max|t| **{np.abs(tt_in).max():.2f}**・|t|≥2 の腕数 **{int((np.abs(tt_in)>=2).sum())}/10**")
say(f"- 観測 Δ=0 の t = {obs_t:+.2f} は プラセボ族の分位 **{100*float((np.abs(tt_in) <= abs(obs_t)).mean()):.0f}%**"
    f"（max|t| 帰無での p = **{float((np.abs(tt_in) >= abs(obs_t)).mean()):.3f}**）")
say(f"- Δx の大きさ: 観測 {100*obs_d:+.3f} pp vs プラセボ平均 {100*dd_in.mean():+.3f} pp → "
    f"水準固有の上乗せは **{100*(obs_d-dd_in.mean()):+.3f} pp**")
say("")

# ================= 3 攻撃 B2: 尺度（レンジ/risk）での層化 =================
say("## 3 — [攻撃 B2] m は「直近レンジ ÷ risk」の別名か（c76b R3 が押さえていない次元）")
say("")
# 順方向/逆方向の 6h 極値距離（risk 単位）
fav6 = np.where(sg_f > 0, hx - ent_tw, ent_tw - lx) / rk_f
adv6 = np.where(sg_f > 0, ent_tw - lx, hx - ent_tw) / rk_f
r6r = R6 / rk_f
say("| 変数 | 定義 | 在 m=0 群 中央値 | 在 m≥1 群 中央値 | 標準化差 (Cohen d) |")
say("|---|---|---|---|---|")
wm_in = (yr_tw <= 2020) & OKM & dec_tw
for nm, v in (("fav6", fav6), ("adv6", adv6), ("R6/risk", r6r), ("b", b_f), ("u", u)):
    a = v[wm_in & (M0 >= 1)]; b0 = v[wm_in & (M0 == 0)]
    a = a[np.isfinite(a)]; b0 = b0[np.isfinite(b0)]
    sp = np.sqrt(0.5 * (a.var() + b0.var()))
    say(f"| {nm} | — | {np.median(b0):.3f} | {np.median(a):.3f} | **{(a.mean()-b0.mean())/sp:+.3f}** |")
say("")
QF = dec10(fav6, OKM & dec_tw & np.isfinite(fav6)); QR = dec10(r6r, OKM & dec_tw)
CELL_BF = QB * 10 + QF; CELL_BF[(QB < 0) | (QF < 0)] = -1
CELL_BR = QB * 10 + QR; CELL_BR[(QB < 0) | (QR < 0)] = -1
say("| 窓 | 対比 | 層化なし | b×u(c76b) | **fav6 10 分位** | **b×fav6 100 セル** | **b×(R6/risk) 100 セル** |")
say("|---|---|---|---|---|---|---|")
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
    for lab, g in (("m≥1 − m=0", M0 >= 1), ("m≥2 − m=0", M0 >= 2)):
        sub = wm0 & (g | (M0 == 0))
        out = []
        for S in (ZERO, CELL, QF, CELL_BF, CELL_BR):
            d_, s_, t_, c_ = strat_diff(x_tw, g, sub, S, day_tw)
            out.append(f"{100*d_:+.3f} ({t_:+.2f})" + (f" cov {100*c_:.0f}%" if S is CELL_BF else ""))
        say(f"| {wn} | {lab} | " + " | ".join(out) + " |")
say("")

# ================= 4 攻撃 B3: 在−外 の差・交互分割 =================
say("## 4 — [攻撃 B3] 「外は 0（㊶ 型）」は示されているか（在−外 の差と交互分割）")
say("")
say("| 対比 | 在 Δx (se) | 外 Δx (se) | **在−外 の差** | se | **t** | p(両側) | 逆分散プール | se | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
for lab, g in (("m≥1 − m=0", M0 >= 1), ("m≥2 − m=0", M0 >= 2)):
    si = ((yr_tw <= 2020) & OKM & dec_tw) & (g | (M0 == 0))
    so = ((yr_tw >= 2021) & OKM & dec_tw) & (g | (M0 == 0))
    di, sei, _, _ = strat_diff(x_tw, g, si, CELL, day_tw)
    do, seo, _, _ = strat_diff(x_tw, g, so, CELL, day_tw)
    dif = di - do; sed = np.sqrt(sei ** 2 + seo ** 2)
    wi = 1 / sei ** 2; wo = 1 / seo ** 2
    dp = (di * wi + do * wo) / (wi + wo); sp = 1 / np.sqrt(wi + wo)
    say(f"| {lab} | {100*di:+.3f} ({100*sei:.3f}) | {100*do:+.3f} ({100*seo:.3f}) | **{100*dif:+.3f}** | "
        f"{100*sed:.3f} | **{dif/sed:+.2f}** | {2*st.norm.sf(abs(dif/sed)):.3f} | "
        f"**{100*dp:+.3f}** | {100*sp:.3f} | **{dp/sp:+.2f}** |")
say("")
ym = yr_tw.astype(np.int64) * 100 + mon_tw.astype(np.int64)
umo = np.unique(ym); rank = {v: k for k, v in enumerate(umo)}
par = np.array([rank[v] % 2 for v in ym])
say("- 交互分割（暦月を奇偶に割る＝両半に全 era が入る・12-01 レーンの手続き）")
say("")
say("| 半分 | m≥1 − m=0 (b×u 層化) | t | n |")
say("|---|---|---|---|")
for pn, pv in (("偶数月", 0), ("奇数月", 1)):
    g = M0 >= 1
    sub = OKM & dec_tw & (g | (M0 == 0)) & (par == pv)
    d_, s_, t_, _ = strat_diff(x_tw, g, sub, CELL, day_tw)
    say(f"| {pn} | {100*d_:+.3f} | {t_:+.2f} | {int(sub.sum())} |")
say("")

# ================= 5 攻撃 B4: m 族の多重検定 =================
say("## 5 — [攻撃 B4] m 族の多重性（c76 が引用した t −3.55 / −3.88 は族の中でどこか）")
say("")
fam = []
for wn, wm0 in (("在", (yr_tw <= 2020) & OKM & dec_tw), ("外", (yr_tw >= 2021) & OKM & dec_tw)):
    for lab, g in (("m≥1", M0 >= 1), ("m=1", M0 == 1), ("m≥2", M0 >= 2)):
        sub = wm0 & (g | (M0 == 0))
        for sn, S in (("raw", ZERO), ("b10", QB), ("bxu", CELL)):
            d_, s_, t_, _ = strat_diff(x_tw, g, sub, S, day_tw)
            fam.append((wn, lab, sn, d_, t_))
ts = np.array([abs(f[4]) for f in fam])
ps = 2 * st.norm.sf(ts)
order = np.argsort(ps)
say(f"- 族サイズ {len(fam)}（窓 2 × 対比 3 × 層化 3）・Bonferroni 5% 閾値 |t| ≥ {st.norm.isf(0.025/len(fam)):.2f}")
say("")
say("| 順 | 窓 | 対比 | 層化 | Δx pp | t | p | Holm 閾値 | Holm 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
rej = True
for k, oi in enumerate(order[:6]):
    wn, lab, sn, d_, t_ = fam[oi]
    thr = 0.05 / (len(fam) - k)
    ok_h = (ps[oi] <= thr) and rej
    if not ok_h: rej = False
    say(f"| {k+1} | {wn} | {lab} | {sn} | {100*d_:+.3f} | {t_:+.2f} | {ps[oi]:.4f} | {thr:.4f} | "
        f"{'**棄却**' if ok_h else '非棄却'} |")
say("")

# ================= 6 攻撃 B5: 置換帰無の退化則（候補 165 の訂正） =================
say("## 6 — [攻撃 B5] 日内置換帰無の退化は閉形式（候補 165 の診断の訂正）")
say("")
C50 = np.cos(2 * np.pi * T_tw / 50.0); S50 = np.sin(2 * np.pi * T_tw / 50.0)


def day_share(v, i, inv, cnt):
    mu = np.bincount(inv, weights=v[i]) / cnt
    return 1 - (v[i] - mu[inv]).var() / v[i].var()


def perm_null(y, msk, B=200, G=50.0):
    i = np.flatnonzero(msk); d = day_tw[i]; yv = np.asarray(y, float)[i]; p = T_tw[i]
    th = 2 * np.pi * p / G; X = np.column_stack([np.ones(len(i)), np.cos(th), np.sin(th)])
    XtXi = np.linalg.inv(X.T @ X)
    _, inv = np.unique(d, return_inverse=True); nd = inv.max() + 1
    ordd = np.argsort(inv, kind="stable")
    a1s = np.empty(B); t1s = np.empty(B)
    for bb in range(B):
        key = rng.random(len(i))
        perm = ordd[np.lexsort((key[ordd], inv[ordd]))]
        yp = np.empty(len(i)); yp[ordd] = yv[perm]
        beta = XtXi @ (X.T @ yp); e = yp - X @ beta
        Xe = X * e[:, None]
        agg = np.column_stack([np.bincount(inv, weights=Xe[:, k], minlength=nd) for k in range(3)])
        V = XtXi @ (agg.T @ agg) @ XtXi
        a1s[bb] = beta[1]; t1s[bb] = beta[1] / np.sqrt(V[1, 1])
    return a1s, t1s, i, inv, nd


def analytic_perm_sd(y, i, inv, nd, cvec):
    """日内置換の a1 の帰無 sd の閉形式（単回帰近似・cos を他列に直交化）"""
    yv = np.asarray(y, float)[i]
    c = cvec[i]
    # 定数と sin に直交化
    X = np.column_stack([np.ones(len(i)), S50[i]])
    c = c - X @ np.linalg.lstsq(X, c, rcond=None)[0]
    den = float(c @ c)
    cnt = np.bincount(inv, minlength=nd)
    cm = np.bincount(inv, weights=c) / cnt
    ym = np.bincount(inv, weights=yv) / cnt
    ssc = np.bincount(inv, weights=(c - cm[inv]) ** 2, minlength=nd)
    ssy = np.bincount(inv, weights=(yv - ym[inv]) ** 2, minlength=nd)
    good = cnt > 1
    var = float((ssc[good] * ssy[good] / (cnt[good] - 1)).sum()) / den ** 2
    mean = float((c * ym[inv]).sum()) / den
    return np.sqrt(var), mean


say("単回帰の恒等式: a1 = Σc̃y/Σc̃²。日内置換は **日平均 ȳ_d を保存する**ので")
say("  帰無中心 = Σc̃·ȳ_d/Σc̃²（≠0・c76 事実 7 の +0.130 pp の正体）")
say("  帰無分散 = Σ_d SS_c,d·SS_y,d/(n_d−1) ÷ (Σc̃²)² → **sd/iid se ≈ sqrt(回帰子の日内分散シェア)**")
say("  ＝ **結果 y の日間シェアは比に入らない**。")
say("")
say("| 窓 | 回帰子 | y | 回帰子の日間シェア | y の日間シェア | MC 帰無 mean pp | MC 帰無 sd pp | 閉形式 sd pp | iid se pp | **sd/iid se** | sqrt(1−回帰子日間シェア) | 名目 t の sd |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in (("在", IN), ("外", OUTW)):
    i0 = np.flatnonzero(wm); _, inv0 = np.unique(day_tw[i0], return_inverse=True); cnt0 = np.bincount(inv0)
    nd0 = inv0.max() + 1
    sh_c = day_share(C50, i0, inv0, cnt0)
    # y の日間シェアを人為的に上げた対照
    mu_d = rng.normal(0, 1, nd0)
    y_hi = x_tw.copy()
    y_hi[i0] = x_tw[i0] + 0.30 * mu_d[inv0]
    for yn, yv in (("x_tw（実物）", x_tw), ("x_tw + 日レベル雑音", y_hi)):
        sh_y = day_share(yv, i0, inv0, cnt0)
        a1s, t1s, i, inv, nd = perm_null(yv, wm, B=200)
        sd_an, mn_an = analytic_perm_sd(yv, i, inv, nd, C50)
        # iid se
        th = 2 * np.pi * T_tw[i] / 50.0
        X = np.column_stack([np.ones(len(i)), np.cos(th), np.sin(th)])
        XtXi = np.linalg.inv(X.T @ X); be = XtXi @ (X.T @ np.asarray(yv, float)[i])
        e = np.asarray(yv, float)[i] - X @ be
        s2 = float(e @ e) / (len(i) - 3); se_iid = float(np.sqrt(s2 * XtXi[1, 1]))
        say(f"| {wn} | cos(2πT/50) | {yn} | **{sh_c:.4f}** | {sh_y:.4f} | {100*a1s.mean():+.4f} | "
            f"**{100*a1s.std(ddof=1):.4f}** | {100*sd_an:.4f} | {100*se_iid:.4f} | "
            f"**{a1s.std(ddof=1)/se_iid:.3f}** | {np.sqrt(1-sh_c):.3f} | {t1s.std(ddof=1):.3f} |")
say("")
say("- 対照（回帰子を日内で動く変数に替える）: 回帰子 = u（設計情報・日内で変わる）のとき比は 1 に戻るか")
say("")
say("| 窓 | 回帰子 | 回帰子の日間シェア | MC 帰無 sd pp | iid se pp | sd/iid se | sqrt(1−日間シェア) |")
say("|---|---|---|---|---|---|---|")
for wn, wm in (("在", IN),):
    i0 = np.flatnonzero(wm); _, inv0 = np.unique(day_tw[i0], return_inverse=True); cnt0 = np.bincount(inv0)
    for cn, cv, Gg in (("cos(2πT/0.5)（日内で動く位相）", None, 0.5),):
        Cc = np.cos(2 * np.pi * T_tw / Gg)
        sh_c = day_share(Cc, i0, inv0, cnt0)
        # perm_null は G を引数で受ける
        a1s, t1s, i, inv, nd = perm_null(x_tw, wm, B=200, G=Gg)
        th = 2 * np.pi * T_tw[i] / Gg
        X = np.column_stack([np.ones(len(i)), np.cos(th), np.sin(th)])
        XtXi = np.linalg.inv(X.T @ X); be = XtXi @ (X.T @ x_tw[i]); e = x_tw[i] - X @ be
        s2 = float(e @ e) / (len(i) - 3); se_iid = float(np.sqrt(s2 * XtXi[1, 1]))
        say(f"| {wn} | {cn} | **{sh_c:.4f}** | {100*a1s.std(ddof=1):.4f} | {100*se_iid:.4f} | "
            f"**{a1s.std(ddof=1)/se_iid:.3f}** | {np.sqrt(1-sh_c):.3f} |")
say("")
say(f"実行 {time.time()-t0:.1f} s")
