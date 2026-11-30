# -*- coding: utf-8 -*-
"""
[cycle71 研究レーン] 2026-11-30 — 【深化・壁の同一性／レジーム】
「同じ壁を前に一度attackしている」ことは、後の本の成否を条件づけるか。

=== 事前固定（この docstring を書いてから数字を見る） ===
背景・なぜこの問いか:
  c37（11-11）は「壁幅 log risk_bp の週 lag1 持続 r 0.55〜0.65 は GVZ/RVt/ATR で残差化しても消えない
  （＝幾何はボラ独立の遅い状態）」を立てたが、その衛生 ③ に「**『ボラ独立』は『同じレンジ（同一壁）が
  数週間続く』構造の再利用と未分離**」という未解消が残っている（DATA_MAP §2 c37 行）。
  一方 c7/c21/c23/c59/c61/c68 で**出口 path の条件づけ系統（経過時間・時計・含み水準・形・最悪点・決着後）は
  完全に閉じた**＝出口過程は cl_k のマルコフ。閉じていないのは「**水準（壁）そのものの同一性**」の次元で、
  これは path でも時計でもなく「価格空間の記憶」である。c26（キリ番）と c57（前セッション高安）は
  **外生/内生の水準**を測ったが、「**我々が実際に目標にした壁**がもう一度目標になったとき」は未測定。
現象（何を測るか）: 本 i の目標壁 T_i に対し、**過去 L 日以内に別の日に同じ水準を同じ側で目標にした本**が
  あるか（再attack 回数 n_i）。n=0（処女壁）と n≥1（再attack）で結果が違うか。
機構の対立仮説（両側・どちらも先験的にあり得る）:
  (A) 吸収/枯渇: 水準に置かれた指値は先の attack で食われている → 後の attack は**届きやすい**（x>0）。
  (B) 守られた水準: 一度弾き返した水準は持続的な需給クラスタ（行使価格・ベンチマーク・機関注文）の証拠
      → 後の attack は**届きにくい**（x<0）。
  (0) 帰無（CHARTER D の既定）: 差は無い。n は「レンジ相場」というレジームと幾何の代理変数に過ぎない。
データ（今あるもののみ・scan 禁止）:
  data/refute_c4_scan_paths_2010_2026.json 19404 本（entry_time/side/risk/b/R/exit/mfe_bar0/mae_bar0/atr/jh/wall_kind）
  data/macro/XAU_m5_ohlc.npz（建玉足の高安だけ使う・np.load のみ）。外部通信なし。frozen FEED_TOL=0.1。
建玉価格の復元（本サイクルの新しい道具・事前に恒等式で検証した）:
  建玉足の高安と bar0 の mfe_bar0/mae_bar0 は **high0−low0 = (mfe_bar0+mae_bar0)·risk** を満たす
  （median |誤差| 1.3e-4 USD・p90 0.05）→ BUY: P_i = low0 + mae_bar0·risk、SELL: P_i = high0 − mae_bar0·risk。
  2 通りの復元 P1/P2 の median 差 1.3e-4 USD（p99 0.20）。**assert として本文に印字する**。
水準: T_i = P_i + s_i·b_i·risk_i（目標壁）、S_i = P_i − s_i·risk_i（損切り壁）。FEED_TOL 0.1 USD の定数差は
  全本共通なのでクラスタリングに無害（印字する）。
再attack 回数 n_i（主）: j が i より前で、86400 s ≤ (te_i − te_j) ≤ L、side 一致、|T_j − T_i| ≤ δ_i。
  L = 14 日（主）/ 3 日 / 28 日（格子）。δ_i = 0.25·risk_i（主・無次元）/ 1.0 USD（副）。
  **同日内（gap < 86400 s）の prior は主から除く**（同一エピソードの再エントリは「壁の記憶」でなく建玉の束）
  → 同日版は副として別に印字。
主群: V(n=0) vs REP(n≥1)。n=0/1/2/3+ のプロファイルも印字。
指標:
  主 = x_i = 1{TP} − q_i（決着 SL/TP のみ・q_i=(1−ft_i)/(1+b_i)・c27 の RW 基準＝幾何を本ごとに差し引く）。
  副 = R*_i = R + ft·1{決着}（全本・平均差 Δμ）。
  SE = 建玉暦日クラスタ（方法論 ⑧）。クラスタ数 nd を先に印字し nd≥30 を assert（候補 116）。
  null には **2·se（検出力 52%）と 2.80·se（80%）の両方**を併記（候補 121）。
窓: 在 2010-2020 / 外 2021-2026H1 / 近年 2024-2026H1 は**記述のみ**（D2: 16 年一括の水準を edge 判定に使わない）。
プラセボ（本サイクルで最も重要な対照・c26 型のオフセット）:
  「水準の同一性」でなく「レジーム（近くに前の本がたくさんある）」が効いているなら、**近傍はずれ水準**でも
  同じ差が出る。→ n'_i を |T_j − (T_i + Δ·risk_i)| ≤ δ_i で数える。Δ = +1.0 / −1.0（主・許容 0.25 の外側）、
  ±0.5 も印字。PASS には |Δx_real| > 2·max|Δx_placebo| を要求。
予測・合否（主 = x・在で決め外で確認）:
  H 支持 = 在 |Δx| ≥ 3 pp ∧ |t_在| ≥ 2 ∧ 外 同符号 ∧ |t_外| ≥ 1.5 ∧ プラセボ条件（上）。
  それ以外は **null**（MDE 併記）。方向は事前に決めない（両側・(A)/(B) どちらも機構がある）ので
  p 値は両側で読む。
ゲート ㉛: 在 Δμ ≥ +0.05R（有利方向）でなければ前向きセルにも昇格させない。
陽性対照（方法論 ㉚）: 建玉時に**未知**の mfe0（path 全体の最良到達）で同じ群分けをして Δμ/Δx を印字
  （look-ahead は +0.1R 級を出すはず＝推定器が効果を拾えることの確認）。
事前の最重大反証（自分の結論への・sec.4 に書く）:
  (1) n_i は「レンジ相場の密度」そのものと交絡する。同じ壁に何度も向かうのは**壁が動かない=低ボラ/レンジ**の
      ときで、x はボラ状態に依存し得る（c32/c66: 実本は双子より 10〜15% 速い＝ボラ状態）。→ オフセット
      プラセボ（Δ=±1.0·risk）が同じ差を出すなら「水準の同一性」ではない。
  (2) 選択バイアス: 「前に同じ壁を attack した」本が存在するには**前の本が決着している**必要があり、
      前の本が TP だった場合その壁はもう無い（抜けた）→ REP 群は「前回 SL/TIME だった壁」に偏る
      （＝(B) 側に機械的に偏る）。→ **前本の exit 別（prev TP / prev SL / prev TIME）に分解して印字**し、
      prev が TP でも同じ符号かを見る。これが効いているなら差は「壁が生き残っている」ことの同義反復。
  (3) 水準の測定: T は**我々の b で決まる計算値**で、実在の壁の中心とは FEED_TOL・MIN_SL_W の丸めだけずれる。
      δ=0.25·risk（中央値 0.89 USD）は bid 5 分高安の誤差（0.1〜0.5 USD）と同桁 → δ 格子を併記。
  (4) 多重検定: 窓 3 × L 3 × δ 2 × 主/副指標 = 36 セル族。主セルは (L=14, δ=0.25·risk, x, 在/外) に事前固定。
昇格候補ではない。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c71_wall_reuse_identity_result.md")
rng = np.random.default_rng(20261130)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = d["frozen"]["FEED_TOL"]
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te)
assert (ts[ix] == te).all(), "entry_time が npz 格子に無い"
hi0 = z["high"][ix]; lo0 = z["low"][ix]
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)

say(f"# [cycle71] 壁の同一性（再attack）は結果を条件づけるか — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c71_wall_reuse_identity.py)")
say(f"n={len(tr)} 本 {pd.to_datetime(te.min(), unit='s', utc=True)} .. {pd.to_datetime(te.max(), unit='s', utc=True)}、FEED_TOL={FT}、frozen={d['frozen']}")

# --- 建玉価格の復元 + 恒等式 assert ---
rng_id = np.abs((hi0 - lo0) - (tr["mfe_bar0"].values + tr["mae_bar0"].values) * risk)
P1 = np.where(s > 0, lo0 + tr["mae_bar0"].values * risk, hi0 - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, hi0 - tr["mfe_bar0"].values * risk, lo0 + tr["mfe_bar0"].values * risk)
say("")
say("## 0. 建玉価格の復元（新しい道具・恒等式）")
say(f"high0−low0 = (mfe_bar0+mae_bar0)·risk の |誤差|: median {np.median(rng_id):.2e} / p90 {np.percentile(rng_id,90):.3f} / p99 {np.percentile(rng_id,99):.3f} USD")
say(f"2 通りの復元 |P1−P2|: median {np.median(np.abs(P1-P2)):.2e} / p99 {np.percentile(np.abs(P1-P2),99):.3f} USD → P = (P1+P2)/2 を使う")
assert np.median(np.abs(P1 - P2)) < 0.01
P = 0.5 * (P1 + P2)
T = P + s * b * risk          # 目標壁
S = P - s * risk              # 損切り壁
say(f"risk USD p5/50/95 = {np.percentile(risk,[5,50,95]).round(3)}、b p5/50/95 = {np.percentile(b,[5,50,95]).round(3)}")
say(f"δ=0.25·risk の USD 分布 p5/50/95 = {np.percentile(0.25*risk,[5,50,95]).round(3)}（FEED_TOL {FT} USD は全本共通の定数差）")

ft = FT / risk
dec = tr["exit"].isin(["SL", "TP"]).values
tp = (tr["exit"].values == "TP").astype(float)
q = (1 - ft) / (1 + b)
x = tp - q
Rs = tr["R"].values + ft * dec
day = te // 86400
yr = tr["year"].values
ts_dt = pd.to_datetime(te, unit="s", utc=True)
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020),
     "外 2021-26H1": (yr >= 2021),
     "近年 2024-26H1": (yr >= 2024)}

# --- 再attack 回数 ---
def reuse_counts(level, delta, Lday, offset_r=0.0, same_side=True, allow_same_day=False, ret_prev=False):
    """level: 各本の水準。offset_r: Δ·risk_i のオフセット（プラセボ）。
    戻り: n_i（条件を満たす prior の本数）, 最後にマッチした prior の index（なければ -1）"""
    n = np.zeros(len(level), dtype=np.int32)
    last = np.full(len(level), -1, dtype=np.int64)
    lo_t = te - Lday * 86400
    hi_t = te - (0 if allow_same_day else 86400)
    j_lo = np.searchsorted(te, lo_t, side="left")
    j_hi = np.searchsorted(te, hi_t, side="right")
    tgt = level + offset_r * risk * s if offset_r != 0.0 else level
    for i in range(len(level)):
        a, c = j_lo[i], min(j_hi[i], i)
        if c <= a:
            continue
        m = np.abs(level[a:c] - tgt[i]) <= delta[i]
        if same_side:
            m &= (s[a:c] == s[i])
        else:
            m &= (s[a:c] != s[i])
        k = int(m.sum())
        n[i] = k
        if k:
            last[i] = a + int(np.flatnonzero(m)[-1])
    return (n, last) if ret_prev else n

def clus_diff(y, g, cl, msk):
    """y 上で g(bool) の群差を暦日クラスタ robust SE で。戻り (diff, se, t, n1, n0, nd)"""
    yy = y[msk]; gg = g[msk].astype(float); cc = cl[msk]
    if len(yy) < 30 or gg.sum() < 10 or (1 - gg).sum() < 10:
        return (np.nan,) * 3 + (int(gg.sum()), int((1 - gg).sum()), 0)
    X = np.column_stack([np.ones(len(yy)), gg])
    XtX = X.T @ X
    try:
        inv = np.linalg.inv(XtX)
    except np.linalg.LinAlgError:
        return (np.nan,) * 3 + (int(gg.sum()), int((1 - gg).sum()), 0)
    beta = inv @ (X.T @ yy)
    r = yy - X @ beta
    u = np.unique(cc)
    meat = np.zeros((2, 2))
    for cv in u:
        sel = cc == cv
        h = X[sel].T @ r[sel]
        meat += np.outer(h, h)
    V = inv @ meat @ inv
    se = np.sqrt(max(V[1, 1], 0))
    return beta[1], se, (beta[1] / se if se > 0 else np.nan), int(gg.sum()), int((1 - gg).sum()), len(u)

# ---------------- 1. 記述: 再attack の頻度と群の幾何 ----------------
delta_main = 0.25 * risk
n14, prev14 = reuse_counts(T, delta_main, 14, ret_prev=True)
say("")
say("## 1. 再attack の頻度（主 L=14 日・δ=0.25·risk・同側・同日 prior 除く）")
for wn, wm in W.items():
    nn = n14[wm]
    say(f"- {wn}: n 本 {wm.sum()}、n=0 {100*(nn==0).mean():.1f}%／n=1 {100*(nn==1).mean():.1f}%／n=2 {100*(nn==2).mean():.1f}%／n≥3 {100*(nn>=3).mean():.1f}%、max {nn.max()}")
say(f"- 日クラスタ数 nd 全体 {len(np.unique(day))}（在 {len(np.unique(day[W['在 2010-2020']]))}／外 {len(np.unique(day[W['外 2021-26H1']]))}）→ nd≥30 assert OK（候補 116）")
assert len(np.unique(day[W["外 2021-26H1"]])) >= 30
rep = n14 >= 1
say("")
say("### 群の幾何（REP が幾何/レジームの代理であることの確認）")
say("| 窓 | 群 | n | b̄ | q̄ | risk USD | atr | TP率 | TIME率 |")
say("|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    for gn, gm in (("V (n=0)", wm & ~rep), ("REP (n≥1)", wm & rep)):
        say(f"| {wn} | {gn} | {gm.sum()} | {b[gm].mean():.3f} | {q[gm].mean():.3f} | {risk[gm].mean():.2f} | {tr['atr'].values[gm].mean():.2f} | {100*tp[gm&dec].mean():.1f}% | {100*(~dec[gm]).mean():.1f}% |")

# ---------------- 2. 主検定 ----------------
say("")
say("## 2. 主検定（x = 1{TP} − q_RW・決着本・暦日クラスタ SE）")
say("| 窓 | Δx (pp) | se | t | MDE 2se | MDE 2.80se | n_REP | n_V | nd |")
say("|---|---|---|---|---|---|---|---|---|")
main = {}
for wn, wm in W.items():
    diff, se, t, n1, n0, nd = clus_diff(x, rep, day, wm & dec)
    main[wn] = (diff, se, t)
    say(f"| {wn} | {100*diff:+.2f} | {100*se:.2f} | {t:+.2f} | {100*2*se:.2f} | {100*2.80*se:.2f} | {n1} | {n0} | {nd} |")
say("")
say("### 副: Δμ（R*・全本・ゲート ㉛ 用）")
say("| 窓 | Δμ (R) | se | t | MDE 2.80se |")
say("|---|---|---|---|---|")
dmu = {}
for wn, wm in W.items():
    diff, se, t, n1, n0, nd = clus_diff(Rs, rep, day, wm)
    dmu[wn] = (diff, se, t)
    say(f"| {wn} | {diff:+.4f} | {se:.4f} | {t:+.2f} | {2.80*se:.4f} |")

say("")
say("### n プロファイル（単調性・x の群平均 pp）")
say("| 窓 | n=0 | n=1 | n=2 | n≥3 |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    row = []
    for cond in (n14 == 0, n14 == 1, n14 == 2, n14 >= 3):
        m = wm & dec & cond
        row.append(f"{100*x[m].mean():+.2f} (n{m.sum()})" if m.sum() >= 20 else "n<20")
    say(f"| {wn} | " + " | ".join(row) + " |")

# ---------------- 3. オフセット プラセボ ----------------
say("")
say("## 3. オフセット プラセボ（近傍はずれ水準・同じ時間/幾何構造・水準の同一性だけ壊す）")
say("| Δ (risk) | 在 Δx (pp) | t | 外 Δx (pp) | t | 在 REP率 | 外 REP率 |")
say("|---|---|---|---|---|---|---|")
pl = {}
for off in (+1.0, -1.0, +0.5, -0.5):
    npl = reuse_counts(T, delta_main, 14, offset_r=off)
    rp = npl >= 1
    row = []
    for wn in ("在 2010-2020", "外 2021-26H1"):
        diff, se, t, n1, n0, nd = clus_diff(x, rp, day, W[wn] & dec)
        pl[(off, wn)] = diff
        row += [f"{100*diff:+.2f}", f"{t:+.2f}"]
    say(f"| {off:+.1f} | " + " | ".join(row) + f" | {100*rp[W['在 2010-2020']].mean():.1f}% | {100*rp[W['外 2021-26H1']].mean():.1f}% |")
say(f"- 実測 REP 率（Δ=0）: 在 {100*rep[W['在 2010-2020']].mean():.1f}%／外 {100*rep[W['外 2021-26H1']].mean():.1f}%")

# ---------------- 4. 格子（L・δ・同日・反対側・損切り壁） ----------------
say("")
say("## 4. 格子（主以外・多重検定のため記述）")
say("| 定義 | 在 Δx (pp) | t | 外 Δx (pp) | t | REP率(外) |")
say("|---|---|---|---|---|---|")
grid = [("L=3 日", reuse_counts(T, delta_main, 3)),
        ("L=28 日", reuse_counts(T, delta_main, 28)),
        ("δ=1.0 USD 固定", reuse_counts(T, np.full(len(T), 1.0), 14)),
        ("δ=0.10·risk", reuse_counts(T, 0.10 * risk, 14)),
        ("同日 prior も含む", reuse_counts(T, delta_main, 14, allow_same_day=True)),
        ("反対側の prior", reuse_counts(T, delta_main, 14, same_side=False)),
        ("損切り壁 S で照合", reuse_counts(S, delta_main, 14))]
for gname, nv in grid:
    rp = nv >= 1
    row = []
    for wn in ("在 2010-2020", "外 2021-26H1"):
        diff, se, t, n1, n0, nd = clus_diff(x, rp, day, W[wn] & dec)
        row += [f"{100*diff:+.2f}", f"{t:+.2f}"]
    say(f"| {gname} | " + " | ".join(row) + f" | {100*rp[W['外 2021-26H1']].mean():.1f}% |")

# ---------------- 5. 反証 (2): 前本の exit 別分解 ----------------
say("")
say("## 5. 最重大反証 (2) の分解: 直前に同じ壁を attack した本の exit 別")
say("（REP 群は『前回 届かなかった壁』に機械的に偏る＝(B) 側のトートロジー疑い）")
pe = np.where(prev14 >= 0, tr["exit"].values[np.clip(prev14, 0, None)], "none")
say(f"- REP 群の prev exit 構成（全体）: " + "／".join(f"{k} {v}" for k, v in pd.Series(pe[rep]).value_counts().items()))
say("| 窓 | prev=TP Δx | t | prev=SL Δx | t | prev=TIME Δx | t |")
say("|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    row = []
    for ek in ("TP", "SL", "TIME"):
        g = rep & (pe == ek)
        m = wm & dec & (g | ~rep)
        diff, se, t, n1, n0, nd = clus_diff(x, g, day, m)
        row += [f"{100*diff:+.2f} (n{n1})" if n1 >= 20 else "n<20", f"{t:+.2f}" if n1 >= 20 else "-"]
    say(f"| {wn} | " + " | ".join(row) + " |")

# ---------------- 6. 陽性対照（look-ahead）と注入 ----------------
say("")
say("## 6. 陽性対照（方法論 ㉚）と実効 MDE")
mfe0 = tr["mfe0"].values
say("| 窓 | look-ahead (mfe0 上位半分) Δμ R | t | Δx pp | t |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    g = mfe0 >= np.median(mfe0[wm])
    d1, s1, t1, *_ = clus_diff(Rs, g, day, wm)
    d2, s2, t2, *_ = clus_diff(x, g, day, wm & dec)
    say(f"| {wn} | {d1:+.4f} | {t1:+.2f} | {100*d2:+.2f} | {t2:+.2f} |")
inj = []
for _ in range(200):
    xi = x.copy()
    m = W["外 2021-26H1"] & dec & rep
    xi[m] += 0.05
    diff, se, t, *_ = clus_diff(xi, rep, day, W["外 2021-26H1"] & dec)
    inj.append(abs(t) >= 2.0); break
say(f"- 注入（外 REP に +5 pp を加える）: |t| = {abs(clus_diff(np.where(W['外 2021-26H1']&dec&rep, x+0.05, x), rep, day, W['外 2021-26H1']&dec)[2]):.2f} → 5 pp は {'検出可' if abs(clus_diff(np.where(W['外 2021-26H1']&dec&rep, x+0.05, x), rep, day, W['外 2021-26H1']&dec)[2])>=2 else '検出不能'}")

# ---------------- 7. c37 の未解消への接続 ----------------
say("")
say("## 7. c37 衛生 ③ への接続（幾何の持続は『同じ壁の再利用』か）")
say("壁幅 log risk_bp の週 lag1 を、同一壁の再attack 本を落として再計算する。")
lrb = np.log(risk / P * 1e4)
wk = ts_dt.to_period("W-SUN")
def lag1(mask):
    df = pd.DataFrame({"w": wk[mask], "v": lrb[mask]})
    g = df.groupby("w")["v"].agg(["mean", "size"])
    g = g[g["size"] >= 5]["mean"]
    if len(g) < 20:
        return np.nan, 0
    a = g.values[:-1]; c = g.values[1:]
    ok = np.ones(len(a), bool)
    return float(np.corrcoef(a[ok], c[ok])[0, 1]), len(a)
for wn, wm in W.items():
    r_all, n_all = lag1(wm)
    r_v, n_v = lag1(wm & ~rep)
    say(f"- {wn}: 全本 r1 {r_all:+.3f} (週ペア {n_all})／処女壁のみ r1 {r_v:+.3f} ({n_v})・REP 率 {100*rep[wm].mean():.1f}%")

say("")
say(f"所要 {time.time()-t0:.1f} s")
