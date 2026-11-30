# -*- coding: utf-8 -*-
"""
[cycle72 研究レーン] 2026-11-30 — 【探索】「我々の壁の正体」＝壁は市場の外生水準か

=== 事前固定（この docstring を書いてから数字を見る） ===
背景・なぜこの問いか:
  c71（11-30）で **scan キャッシュから建玉価格 P が恒等式で厳密復元できる**（high0−low0 =
  (mfe_bar0+mae_bar0)·risk・median |誤差| 1.3e-4 USD）ことが分かった → 19404 本の
  **目標壁 T = P + s·b·risk／損切り壁 S = P − s·risk の絶対価格水準**が M5 scan なしで取れる。
  これまで本レーンは「外生水準の側」（c26 キリ番・c30 行使価格・c50/c54 フィックス・c57 前セッション高安）と
  「我々の本の側」（refute_c4 の R 単位の相対量）を**別々にしか**測れなかった。
  backlog (b)（探索側の筆頭）= **我々の壁は市場の語彙では何の水準なのか**を初めて問う。
  これは入口フィルタの再発明ではない（CHARTER D・禁止事項）: 測るのは「壁の同定」であり、
  「どの本を取るか」ではない。同定が立てば、出口 path 系統（c7/c21/c23/c59/c61/c68 で閉じた）と
  水準の記憶（c71 で閉じた）の次の次元＝**価格空間の外生構造**に接続できる。
現象（何を測るか・2 段）:
  (I) 同定（記述・主目的）: T／S／P の絶対水準は、外生水準の近傍に偏るか。
      族 A = キリ番格子 G ∈ {100, 50, 25, 10} USD。族 B = 前セッション高値/安値（c57 の定義）。
  (II) 条件づけ（検定）: 「T が外生水準と一致する本」で x = 1{TP} − q_RW が違うか。
      S 側も同じ（損切り壁が外生水準に一致する本）。
機構の対立仮説（両側・どちらも先験的にあり得る）:
  (A) 磁石型: c26 は 50/100 USD 近傍の**占有時間が 21〜25% 少なく・接近後の横断率が +2.6〜3.2 pp 高い**
      ＝キリ番は反発型でなく磁石型と結論した。→ T がキリ番にあるなら**届きやすい**（Δx > 0）。
  (B) 守られた水準（Osler 型の注文集積）: キリ番には指値・逆指値が集積する。
      → T がキリ番にあるなら**届きにくい**（Δx < 0）、かつ **S がキリ番にあるなら狩られる**（Δx < 0）。
  (0) 帰無（CHARTER D の既定・最有力）: 一致は幾何（risk・b）とレジームの代理に過ぎず差は無い。
  予測（事前に書く）: 族 A × T は (A) に賭けて **Δx > 0**、族 A × S は (B') に賭けて **Δx < 0**。
  族 B × T は符号を決めない（前セッション高安は我々の壁の生成元そのものである可能性が高く、
  一致は同定の記述であって処置ではない）。
データ（今あるもののみ・M5 scan 禁止・外部通信なし）:
  data/refute_c4_scan_paths_2010_2026.json 19404 本（entry_time/side/risk/b/R/exit/mfe_bar0/mae_bar0/mfe0/atr/jh）
  data/macro/XAU_m5_ohlc.npz（建玉足の高安＋セッション高安のみ・np.load）。frozen FEED_TOL=0.1。
水準の作り方:
  P = (P1+P2)/2（c71 の 2 通り復元の平均・恒等式 assert を印字）、T = P + s·b·risk、S = P − s·risk。
  **注意（事前に明記）**: 実際の TP 発火水準は T + s·FEED_TOL（0.1 USD）・SL は S − s·FEED_TOL。
  全本共通の定数なので格子の位相を 0.1 USD ずらすだけ → δ_near ≥ 0.5 USD の判定には無害（印字する）。
族 A（キリ番格子）の近傍定義と**プラセボ**:
  d(level; G, φ) = |((level − φ + G/2) mod G) − G/2|、near = d ≤ δ_G。
  δ_G = 1.0（G=100, 50）／0.5（G=25）／0.2（G=10・c26 と同じ・bid 人工物の注意つき）。
  **プラセボ = 位相オフセット φ = G·f, f ∈ {0.17, 0.31, 0.43, 0.68, 0.83}**（小さいキリ番の倍数を避ける）。
  帰無の近傍率は 2δ_G/G（G=100 なら 2.0%）。同定は「実格子 φ=0 の率 − プラセボ 5 本の平均率」で測る。
族 B（前セッション高安）の近傍定義と**プラセボ**:
  セッション日 = (ET 現地 +6h) の暦日（18:00 ET 始まり・c31/c57 と同じ）。有効セッション = 非 flat 足 ≥100。
  本 i の直前の有効セッションの高 H／安 L。near_B = min(|T−H|, |T−L|) ≤ δ_B、δ_B = 0.25·risk_i（c71 と同じ・
  中央値 0.89 USD）／副 1.0 USD。**プラセボ = レンジ内部の擬似水準 X_m = L + m·(H−L), m ∈ {0.25, 0.5, 0.75}**（c57 の設計）。
指標:
  主 = x_i = 1{TP} − q_i（決着 SL/TP のみ・q_i = (1−ft_i)/(1+b_i)・c27 の RW 基準＝幾何を本ごとに差し引く）。
  副 = R*_i = R + ft·1{決着}（全本・Δμ）。群比較表には **n・Δμ・Δx・q̄・b̄ を必ず同時に出す**（候補 137）。
  SE = 建玉暦日クラスタの閉形式（c71 の道具 (b)）。クラスタ数 nd を先に印字し nd ≥ 30 を assert（候補 116）。
  null には **2·se（検出力 52%）と 2.80·se（80%）の両方**を併記（候補 121）。
  null には **プラセボ族の max|効果| と |t|** を必ず併記（候補 136）。
窓: 在 2010-2020（決める）／外 2021-2026H1（確認）／近年 2024-2026H1 は**記述のみ**
  （D2: 16 年一括の平均 R・勝率を edge 判定に使わない。x は幾何中立なので水準の記述に使うが判定は在/外で）。
主セル（事前固定・1 つ）: 族 A・G=100・level=T・指標 x・窓 在/外。
  合否 = 在 |Δx| ≥ 3 pp ∧ |t_在| ≥ 2 ∧ 外 同符号 ∧ |t_外| ≥ 1.5 ∧ プラセボ max|Δx_φ| < |Δx|/2。
  それ以外は null（MDE 2se/2.80se ＋ プラセボ max 併記）。
多重検定: 族 A 4 格子 × 2 水準(T,S) × 3 窓 ＋ 族 B 2 δ × 2 水準 × 3 窓 = 36 セル族 → 主セルのみ事前固定。
  副セルは記述（Bonferroni 閾値 |t| 3.0 を併記）。
ゲート ㉛: 在 Δμ ≥ +0.05R（有利方向）でなければ前向きセルにも昇格させない。
陽性対照（方法論 ㉚）: 建玉時に**未知**の mfe0（path 全体の最良到達）の中位分割で同じ推定器を走らせ
  Δμ/Δx を印字（look-ahead は大きな値を出すはず＝推定器が効果を拾えることの確認）。
事前の最重大反証（自分の結論への・sec.4 に書く）:
  (1) **位相の自明性**: T = P + s·b·risk で b·risk の分布が連続なら、T mod G はほぼ一様になる＝
      「同定」は P（価格が居た場所）の非一様性の写しに過ぎない可能性。→ P/T/S の 3 水準を同じ表で出し、
      c26 の「占有は キリ番近傍で 21〜25% 少ない」と符号が一致するかを見る（P の方が負に出るはず）。
  (2) **族 B は同義反復の疑い**: 我々の壁生成器が直近スイングの高安を使っているなら T≈前セッション高安は
      設計の記述であって発見ではない。→ 一致率の水準そのものをプラセボ（レンジ内部点）と比べ、
      「どのくらい前セッション高安なのか」を数で言う。条件づけ (II) の解釈はそこから切り離す。
  (3) **幾何との交絡**: near は b·risk が大きい本で機械的に起きにくい/起きやすい（T の分散が大きい）。
      → 群の b̄・q̄・risk を必ず印字（候補 137）。差が q̄ で説明されるなら x で消える。
  (4) **bid のみ**: 水準は bid 5 分高安から作った価格に乗る。参加者の見る水準（ask/mid）とは 0.1〜0.5 USD
      ずれ、δ_G = 1.0 USD と同桁（XAU ask M1【要取得】10 問目・c71 と同じ未解決）。
昇格候補ではない（同定＝記述が主目的）。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c72_wall_identity_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

# ---------------- データ ----------------
d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te)
assert (ts[ix] == te).all(), "entry_time が npz 格子に無い"
hi0 = HI[ix]; lo0 = LO[ix]
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)

say(f"# [cycle72] 我々の壁の正体 — 壁は市場の外生水準か — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c72_wall_identity_exogenous.py)")
say(f"n={len(tr)} 本 {pd.to_datetime(te.min(), unit='s', utc=True)} .. {pd.to_datetime(te.max(), unit='s', utc=True)}、FEED_TOL={FT}、frozen={d['frozen']}")

# ---------------- 0. 水準の復元 ----------------
err_id = np.abs((hi0 - lo0) - (tr["mfe_bar0"].values + tr["mae_bar0"].values) * risk)
P1 = np.where(s > 0, lo0 + tr["mae_bar0"].values * risk, hi0 - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, hi0 - tr["mfe_bar0"].values * risk, lo0 + tr["mfe_bar0"].values * risk)
say("")
say("## 0. 水準の復元（c71 の道具・恒等式 assert）")
say(f"high0−low0 = (mfe_bar0+mae_bar0)·risk の |誤差|: median {np.median(err_id):.2e} / p90 {np.percentile(err_id,90):.3f} / p99 {np.percentile(err_id,99):.3f} USD")
say(f"2 通りの復元 |P1−P2|: median {np.median(np.abs(P1-P2)):.2e} / p99 {np.percentile(np.abs(P1-P2),99):.3f} USD")
assert np.median(np.abs(P1 - P2)) < 0.01
P = 0.5 * (P1 + P2)
T = P + s * b * risk
S = P - s * risk
LEV = {"P 建玉": P, "T 目標壁": T, "S 損切り壁": S}
say(f"P p5/50/95 = {np.percentile(P,[5,50,95]).round(1)} USD、b·risk p5/50/95 = {np.percentile(b*risk,[5,50,95]).round(2)}、risk p5/50/95 = {np.percentile(risk,[5,50,95]).round(2)}")
say(f"FEED_TOL の位相ずれ: 実発火水準は T+s·{FT}／S−s·{FT} USD（全本共通の定数・δ_near ≥ 0.5 では無害）")

ft = FT / risk
dec = tr["exit"].isin(["SL", "TP"]).values
tp = (tr["exit"].values == "TP").astype(float)
q = (1 - ft) / (1 + b)
x = tp - q
Rs = tr["R"].values + ft * dec
day = te // 86400
yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020),
     "外 2021-26H1": (yr >= 2021),
     "近年 2024-26H1": (yr >= 2024)}
say(f"決着本 {dec.sum()}（TP {int(tp[dec].sum())}／SL {int((1-tp[dec]).sum())}）、日クラスタ nd 全体 {len(np.unique(day))}"
    f"（在 {len(np.unique(day[W['在 2010-2020']]))}／外 {len(np.unique(day[W['外 2021-26H1']]))}）")
assert len(np.unique(day[W["外 2021-26H1"]])) >= 30

# ---------------- 道具 ----------------
def clus_mean(y, cl, msk):
    """平均と暦日クラスタ robust SE（閉形式・O(n)）"""
    yy = y[msk].astype(float); cc = cl[msk]
    n = len(yy)
    if n < 30:
        return np.nan, np.nan, 0
    m = yy.mean()
    _, inv = np.unique(cc, return_inverse=True)
    h = np.bincount(inv, weights=yy - m)
    return m, np.sqrt((h ** 2).sum()) / n, len(h)

def clus_diff(y, g, cl, msk):
    """2 群平均差 + 暦日クラスタ robust SE 閉形式（c71 の道具 (b)）"""
    yy = y[msk].astype(float); gg = g[msk].astype(bool); cc = cl[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10:
        return np.nan, np.nan, np.nan, n1, n0, 0
    _, inv = np.unique(cc, return_inverse=True)
    nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc)
    y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc)
    c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    se = np.sqrt((h ** 2).sum())
    return m1 - m0, se, ((m1 - m0) / se if se > 0 else np.nan), n1, n0, nc

def grid_dist(level, G, phi):
    return np.abs(((level - phi + G / 2.0) % G) - G / 2.0)

# ---------------- 1. 族 A: 同定（キリ番格子） ----------------
GRIDS = [(100.0, 1.0), (50.0, 1.0), (25.0, 0.5), (10.0, 0.2)]
FRACS = [0.17, 0.31, 0.43, 0.68, 0.83]
say("")
say("## 1. 族 A 同定 — 我々の水準はキリ番格子の近傍に偏るか")
say("近傍率（% 本）: 実格子 φ=0 vs 位相プラセボ 5 本（φ=G·f, f=0.17/0.31/0.43/0.68/0.83）。帰無 = 2δ/G。")
say("Δ = 実 − プラセボ平均（本ごとの差分系列の暦日クラスタ SE）。")
say("")
say("| 窓 | 水準 | G | δ | 帰無率 | 実率 | プラセボ平均 | プラセボ min..max | Δ (pp) | se | t |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
nearA = {}
for wn, wm in W.items():
    for ln, lv in LEV.items():
        for G, dG in GRIDS:
            nr = (grid_dist(lv, G, 0.0) <= dG).astype(float)
            pls = np.array([(grid_dist(lv, G, G * f) <= dG).astype(float) for f in FRACS])
            diff = nr - pls.mean(axis=0)
            m, se, nd = clus_mean(diff, day, wm)
            prates = [100 * p[wm].mean() for p in pls]
            nearA[(ln, G)] = nr.astype(bool)
            say(f"| {wn} | {ln} | {G:.0f} | {dG} | {200*dG/G:.2f}% | {100*nr[wm].mean():.2f}% | "
                f"{np.mean(prates):.2f}% | {min(prates):.2f}..{max(prates):.2f}% | {100*m:+.2f} | {100*se:.2f} | {m/se if se>0 else np.nan:+.2f} |")
say("")
say("（参考）T が G=100 近傍である本のうち P も G=100 近傍の割合 / 全本での P 近傍率:")
for wn, wm in W.items():
    nT = nearA[("T 目標壁", 100.0)]; nP = nearA[("P 建玉", 100.0)]
    say(f"- {wn}: P|T近傍 {100*nP[wm & nT].mean():.2f}%（n {int((wm&nT).sum())}）／P 全体 {100*nP[wm].mean():.2f}%")

# ---------------- 2. 族 A: 条件づけ（主検定） ----------------
say("")
say("## 2. 族 A 条件づけ — 「壁がキリ番にある本」で x が違うか（主セル = G=100・T・x・在/外）")
say("")
say("| 窓 | 水準 | G | Δx (pp) | se | t | MDE 2se | MDE 2.80se | プラセボ max\\|Δx\\| (t) | n_near | n_far | nd |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
res2 = {}
for wn, wm in W.items():
    for ln in ("T 目標壁", "S 損切り壁"):
        for G, dG in GRIDS:
            lv = LEV[ln]
            g = grid_dist(lv, G, 0.0) <= dG
            diff, se, t, n1, n0, nd = clus_diff(x, g, day, wm & dec)
            pm, pt = 0.0, 0.0
            for f in FRACS:
                gp = grid_dist(lv, G, G * f) <= dG
                dp, sp, tp_, _, _, _ = clus_diff(x, gp, day, wm & dec)
                if not np.isnan(dp) and abs(dp) > abs(pm):
                    pm, pt = dp, tp_
            res2[(wn, ln, G)] = (diff, se, t, pm, pt)
            say(f"| {wn} | {ln} | {G:.0f} | {100*diff:+.2f} | {100*se:.2f} | {t:+.2f} | {100*2*se:.2f} | {100*2.80*se:.2f} | "
                f"{100*pm:+.2f} ({pt:+.2f}) | {n1} | {n0} | {nd} |")
say("")
say("### 群の幾何（候補 137・G=100・T 近傍 vs 非近傍）")
say("| 窓 | 群 | n | b̄ | q̄ | risk USD | TP率 | Δμ(R*) | se | t |")
say("|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    g = nearA[("T 目標壁", 100.0)]
    dmu, sem, tm, _, _, _ = clus_diff(Rs, g, day, wm)
    for gn, gm in (("near (±1 USD of 100)", wm & g), ("far", wm & ~g)):
        tail = f"{dmu:+.4f} | {sem:.4f} | {tm:+.2f} |" if gn.startswith("near") else "— | — | — |"
        say(f"| {wn} | {gn} | {gm.sum()} | {b[gm].mean():.3f} | {q[gm].mean():.3f} | {risk[gm].mean():.2f} | "
            f"{100*tp[gm&dec].mean():.1f}% | " + tail)

# ---------------- 3. 族 B: 前セッション高安 ----------------
say("")
say("## 3. 族 B — 前セッション高値/安値（c57 の内生的水準）との一致")
tt0 = time.time()
idx_et = pd.DatetimeIndex(pd.to_datetime(ts, unit="s", utc=True)).tz_convert("America/New_York")
# 候補 130: 単位を仮定した整数化を禁止 → Timedelta で割る
loc_naive = (idx_et + pd.Timedelta(hours=6)).tz_localize(None)
sess = ((loc_naive - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).to_numpy()
assert sess.dtype.kind == "i" and len(np.unique(sess)) > 4000, f"セッション日の整数化が壊れた: {len(np.unique(sess))}"
nf = HI > LO
us, inv = np.unique(sess, return_inverse=True)
cnt = np.bincount(inv, weights=nf.astype(float)).astype(int)
big = np.where(nf, HI, -np.inf); small = np.where(nf, LO, np.inf)
SH = np.full(len(us), -np.inf); SL = np.full(len(us), np.inf)
np.maximum.at(SH, inv, big); np.minimum.at(SL, inv, small)
ok = cnt >= 100
say(f"セッション数 {len(us)}（有効 非flat≥100: {ok.sum()}）、算出 {time.time()-tt0:.1f} s、"
    f"有効セッション レンジ中央値 {np.median(SH[ok]-SL[ok]):.2f} USD")
vs = us[ok]; vH = SH[ok]; vL = SL[ok]
sess_tr = sess[ix]
j = np.searchsorted(vs, sess_tr) - 1          # 直前の有効セッション
hasB = j >= 0
Hp = np.where(hasB, vH[np.clip(j, 0, None)], np.nan)
Lp = np.where(hasB, vL[np.clip(j, 0, None)], np.nan)
Rg = Hp - Lp
say(f"前セッションが取れた本 {hasB.sum()}/{len(tr)}、prior レンジ中央値 {np.nanmedian(Rg):.2f} USD")
say("")
say("近傍率（% 本）: 真 = min(|lev−H|,|lev−L|) ≤ δ、プラセボ = レンジ内部点 X_m = L+m·(H−L), m=0.25/0.5/0.75")
say("")
say("| 窓 | 水準 | δ | 真 一致率 | プラセボ平均 | プラセボ max | Δ (pp) | se | t |")
say("|---|---|---|---|---|---|---|---|---|")
DB = {"0.25·risk": 0.25 * risk, "1.0 USD": np.full(len(tr), 1.0)}
nearB = {}
for wn, wm in W.items():
    for ln, lv in LEV.items():
        for dn, dv in DB.items():
            tru = (np.minimum(np.abs(lv - Hp), np.abs(lv - Lp)) <= dv) & hasB
            pls = []
            for m_ in (0.25, 0.5, 0.75):
                Xm = Lp + m_ * Rg
                pls.append(((np.abs(lv - Xm) <= dv) & hasB).astype(float))
            pls = np.array(pls)
            diff = tru.astype(float) - pls.mean(axis=0)
            mm, se, nd = clus_mean(diff, day, wm & hasB)
            nearB[(ln, dn)] = tru
            say(f"| {wn} | {ln} | {dn} | {100*tru[wm&hasB].mean():.2f}% | {100*pls.mean(axis=0)[wm&hasB].mean():.2f}% | "
                f"{100*max(p[wm&hasB].mean() for p in pls):.2f}% | {100*mm:+.2f} | {100*se:.2f} | {mm/se if se>0 else np.nan:+.2f} |")
say("")
say("### 族 B 条件づけ（x・決着本）")
say("| 窓 | 水準 | δ | Δx (pp) | se | t | MDE 2.80se | プラセボ max\\|Δx\\| (t) | n_near | n_far |")
say("|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for ln in ("T 目標壁", "S 損切り壁"):
        for dn, dv in DB.items():
            lv = LEV[ln]
            g = nearB[(ln, dn)]
            diff, se, t, n1, n0, nd = clus_diff(x, g, day, wm & dec & hasB)
            pm, pt = 0.0, 0.0
            for m_ in (0.25, 0.5, 0.75):
                gp = (np.abs(lv - (Lp + m_ * Rg)) <= dv) & hasB
                dp, sp, tp_, _, _, _ = clus_diff(x, gp, day, wm & dec & hasB)
                if not np.isnan(dp) and abs(dp) > abs(pm):
                    pm, pt = dp, tp_
            say(f"| {wn} | {ln} | {dn} | {100*diff:+.2f} | {100*se:.2f} | {t:+.2f} | {100*2.80*se:.2f} | "
                f"{100*pm:+.2f} ({pt:+.2f}) | {n1} | {n0} |")

# ---------------- 4. 陽性対照 ----------------
say("")
say("## 4. 陽性対照（方法論 ㉚・look-ahead: mfe0 中位分割）")
say("| 窓 | Δx (pp) | t | Δμ (R) | t |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    med = np.median(tr["mfe0"].values[wm])
    g = tr["mfe0"].values > med
    dx, sx, txx, _, _, _ = clus_diff(x, g, day, wm & dec)
    dm, sm, tmm, _, _, _ = clus_diff(Rs, g, day, wm)
    say(f"| {wn} | {100*dx:+.2f} | {txx:+.2f} | {dm:+.4f} | {tmm:+.2f} |")

# ---------------- 5. ゲート 31 ----------------
say("")
say("## 5. ゲート ㉛（主セル・在 Δμ ≥ +0.05R か）")
g = nearA[("T 目標壁", 100.0)]
for wn, wm in W.items():
    dm, sm, tmm, n1, n0, nd = clus_diff(Rs, g, day, wm)
    say(f"- {wn}: Δμ {dm:+.4f}R (se {sm:.4f}・t {tmm:+.2f}・MDE 2.80se {2.80*sm:.4f}) n_near {n1}/n_far {n0} → "
        + ("通過" if dm >= 0.05 and wn.startswith("在") else "不通過"))
say("")
say(f"総時間 {time.time()-t0:.1f} s")
