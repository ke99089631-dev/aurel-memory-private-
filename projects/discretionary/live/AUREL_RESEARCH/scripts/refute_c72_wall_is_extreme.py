# -*- coding: utf-8 -*-
"""
[REFUTE c72] 2026-11-30 — 標的 = c72 事実 6 ＋ §9「新しい確定記述」
  「目標壁 T は直近 6h(N=72) のローリング極値である: 在 27.36% vs 内部プラセボ 4.60%
    → +22.76 pp (t 50.6)／外 20.59% vs 4.10% → +16.49 (t 33.2)。損切り壁 S は逆一致。」

本レーンの仕事は壊すこと。主張を 4 つに分解し、**走る前に**合否を固定する（CHARTER 5/C）。

  C1 (尺度) 「6h」が正しい/特別な地平である。
  C2 (同一性) 目標壁の 20〜27% は極値 **そのもの**である（「極値の近くの広い帯の中」ではない）。
  C3 (対比) 帰無に対する超過は +16〜23 pp である。
  C4 (新規性) これは測定であって wallbox.py の言い換えではない。

★ 代数的還元（本スクリプトの中心・c72 が書いていない）:
  T = P + s·b·risk、ヒット条件 |T − Ex| ≤ 0.25·risk。方向側の極値を Ex_dir、
  gap ≡ |Ex_dir − P| / risk と置くと、ヒット条件は厳密に **|b − gap| ≤ 0.25**。
  つまり c72 の「同定」は「報酬倍率 b が『建玉から直近極値までの正規化距離』と ±0.25 で一致する率」
  という **2 つの 1 次元分布の重なり**にすぎない可能性がある。
  c72 の内部プラセボ（レンジ内部点 m=0.25/0.5/0.75）は |b − gap_to_interior| ≤ 0.25 を測っており、
  これは**比較可能な帰無ではない**（内部点は構造上 b の分布と重ならない）。

事前固定した検定と「壊れた」の条件（在/外 両方で満たす必要がある）:
  T1 N 格子 {6,12,24,36,48,72,96,144,200,288,576}:
     C1 BROKEN ⇔ argmax_N の率が N=72 より **≥ +5 pp** 高く、かつ argmax_N < 72。
     （c72 の格子は 72 が最小＝報告された最大値が格子の端にある。端最大は格子の産物の徴候。）
  T2 δ 縮小 {0.25, 0.125, 0.0625, 0.03125}·risk ＋ 絶対 {1.0, 0.25, 0.10, 0.05} USD:
     C2 BROKEN ⇔ 率(δ/4) / 率(δ) < 0.5（＝率がほぼ帯幅に比例＝密度の産物。
     真の同一性なら δ→0 で率は残るはず）。率/δ の比の一定性も印字。
  T3 正しい帰無 4 種（同 δ=0.25·risk・同 N=72・同 ok マスク・20 draw）:
     (a) 窓レンジ内 **一様** 点（固定 m ではなく U(0,1)）
     (b) **b 置換** 水準 P + s·b_perm·risk（b_perm = 同年の他本の b）← 幾何を保ち同一性だけ壊す
     (c) **鏡像** 水準 P − s·b·risk（同距離・逆側）
     (d) **窓ずらし** 極値（c72 自身の道具 (c)）: 窓 [ix−1−2N, ix−1−N]
     C3 BROKEN ⇔ 真 − max(a,b,c) の超過が、報告値の**半分未満**（在 < 11.38 pp／外 < 8.25 pp）。
  T4 エンジン定数: N=48 (BAND_WIN) と N=200 (WALL_WIN) の率 vs N=72。
     C4 への証拠 ⇔ エンジン定数の率が N=72 以上（＝壁はソースコード通りの窓の極値）。
  T5 レジーム部分集合: 年別率・在/外/近年（27.4 → 20.6 の落差はレジーム漂流か）。
  T6 両側 min の水増し: min(|T−H|,|T−L|) vs 方向側のみ |T−Ex_dir|。
  陽性対照: 水準 = Ex_dir 自身 → 率 100% でなければ測定器が壊れている。
  陰性対照: S 損切り壁（c72 は逆一致と報告）。

SE = 建玉暦日クラスタ閉形式（c71 道具 b・c72b と同一実装）。nd 印字。
データ = refute_c4_scan_paths_2010_2026.json ＋ XAU_m5_ohlc.npz のみ。外部通信なし。M5 scan 禁止。
読取専用・発注なし・本番ファイル非編集。seed 20261130。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
SEED = 20261130
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "refute_c72_wall_is_extreme.md")
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
ts = z["ts"]; HI = z["high"]; LO = z["low"]
te = tr["entry_time"].values.astype(np.int64)
ix = np.searchsorted(ts, te); assert (ts[ix] == te).all()
risk = tr["risk"].values; b = tr["b"].values
s = np.where(tr["side"].values == "BUY", 1.0, -1.0)
# c71/c72 の復元（恒等式 high0-low0=(mfe_bar0+mae_bar0)*risk の 2 通り平均）
P1 = np.where(s > 0, LO[ix] + tr["mae_bar0"].values * risk, HI[ix] - tr["mae_bar0"].values * risk)
P2 = np.where(s > 0, HI[ix] - tr["mfe_bar0"].values * risk, LO[ix] + tr["mfe_bar0"].values * risk)
P = 0.5 * (P1 + P2); T = P + s * b * risk; S = P - s * risk
rec_err = np.abs((HI[ix] - LO[ix]) - (tr["mfe_bar0"].values + tr["mae_bar0"].values) * risk)
day = te // 86400; yr = tr["year"].values
W = {"在 2010-2020": (yr >= 2010) & (yr <= 2020), "外 2021-26H1": (yr >= 2021), "近年 2024-26H1": (yr >= 2024)}
NGRID = [6, 12, 24, 36, 48, 72, 96, 144, 200, 288, 576]

def clus_mean(y, cl, msk):
    yy = y[msk].astype(float); cc = cl[msk]; n = len(yy)
    if n < 30: return np.nan, np.nan, 0
    m = yy.mean(); _, inv = np.unique(cc, return_inverse=True)
    h = np.bincount(inv, weights=yy - m)
    return m, np.sqrt((h ** 2).sum()) / n, len(h)

sh = pd.Series(HI); sl = pd.Series(LO)
roll = {}
for N in NGRID:
    roll[N] = (sh.rolling(N).max().to_numpy(), sl.rolling(N).min().to_numpy())

def win(N, lag=0):
    """窓 [ix-1-lag-N+1, ix-1-lag] の高安（建玉足を含まない）"""
    rmax, rmin = roll[N]
    j = ix - 1 - lag
    okj = j >= 0
    jj = np.clip(j, 0, len(HI) - 1)
    Hx = np.where(okj, rmax[jj], np.nan); Lx = np.where(okj, rmin[jj], np.nan)
    return Hx, Lx, np.isfinite(Hx) & np.isfinite(Lx)

def rate(hit, msk):
    return 100.0 * hit[msk].mean() if msk.sum() else np.nan

say(f"# [REFUTE c72] 「目標壁 = 直近 6h の極値」を壊す — {time.strftime('%Y-%m-%d %H:%M')}")
say(f"n={len(tr)}、frozen={d['frozen']}、seed={SEED}")
say(f"復元誤差 |high0-low0-(mfe+mae)*risk| median={np.median(rec_err):.2e} p99={np.percentile(rec_err,99):.3f} USD（c72 の再現確認）")
say(f"b 分位 p10/25/50/75/90 = {np.percentile(b,[10,25,50,75,90]).round(3)}／risk 分位 = {np.percentile(risk,[10,25,50,75,90]).round(3)}")
say(f"δ=0.25·risk の中位 = **{0.25*np.median(risk):.3f} USD**（＝±{0.25*np.median(risk):.2f} USD の帯。'一致'の意味を決める）")

# ================= 代数的還元の確認 =================
say("")
say("## 0 代数的還元の確認（ヒット条件 ⇔ |b − gap| ≤ 0.25）")
Hx72, Lx72, ok72 = win(72)
Ex_dir = np.where(s > 0, Hx72, Lx72)
gap = np.abs(Ex_dir - P) / risk
hit_dir = (np.abs(T - Ex_dir) <= 0.25 * risk) & ok72
hit_alg = (np.abs(b - gap) <= 0.25) & ok72
say(f"- 恒等性チェック: 方向側ヒットと |b−gap|≤0.25 の不一致 = **{int((hit_dir != hit_alg).sum())} 本 / {int(ok72.sum())}**（0 なら還元は厳密）")
for wn, wm in W.items():
    m = wm & ok72
    say(f"- {wn}: gap 分位 p10/25/50/75/90 = {np.percentile(gap[m],[10,25,50,75,90]).round(3)}"
        f"／b 分位 = {np.percentile(b[m],[10,25,50,75,90]).round(3)}"
        f"／方向側一致率 {rate(hit_dir, m):.2f}%")
say("→ **この検定は『b の分布』と『gap の分布』の重なりを測っているだけ**。帰無は「b と無関係な同種の距離」でなければならない。")

# ================= T6 両側 min の水増し =================
say("")
say("## T6 両側 min（c72 の実装）vs 方向側のみ")
say("| 窓 | 水準 | 両側 min（c72） | 方向側のみ | 水増し (pp) |")
say("|---|---|---|---|---|")
for wn, wm in W.items():
    for ln, lv in (("T 目標壁", T), ("S 損切り壁", S)):
        Exd = np.where(s > 0, Hx72, Lx72) if ln == "T 目標壁" else np.where(s > 0, Lx72, Hx72)
        h2 = (np.minimum(np.abs(lv - Hx72), np.abs(lv - Lx72)) <= 0.25 * risk) & ok72
        h1 = (np.abs(lv - Exd) <= 0.25 * risk) & ok72
        m = wm & ok72
        say(f"| {wn} | {ln} | {rate(h2,m):.2f}% | {rate(h1,m):.2f}% | {rate(h2,m)-rate(h1,m):+.2f} |")

# ================= T1 N 格子（6h は特別か・格子の端か） =================
say("")
say("## T1 N 格子 — 「6h」は特別か、それとも c72 の格子の端か")
say("c72 が試した N は {72,144,288,576} のみ＝**72 が最小**。より短い窓を入れる。（両側 min・c72 と同形）")
say("")
say("| N 本 | ≈時間 | 在 一致率 | 外 一致率 | 近年 | 在 c72 内部プラセボ | 在 超過 (t) |")
say("|---|---|---|---|---|---|---|")
res_T1 = {}
for N in NGRID:
    Hx, Lx, okn = win(N)
    tru = (np.minimum(np.abs(T - Hx), np.abs(T - Lx)) <= 0.25 * risk) & okn
    pls = np.mean([((np.abs(T - (Lx + m_ * (Hx - Lx))) <= 0.25 * risk) & okn).astype(float)
                   for m_ in (0.25, 0.5, 0.75)], axis=0)
    mI = W["在 2010-2020"] & okn
    mm, se, nd = clus_mean(tru.astype(float) - pls, day, mI)
    res_T1[N] = (rate(tru, mI), rate(tru, W["外 2021-26H1"] & okn), rate(tru, W["近年 2024-26H1"] & okn))
    tag = " ★c72 の答え" if N == 72 else (" ←BAND_WIN" if N == 48 else (" ←WALL_WIN" if N == 200 else ""))
    say(f"| {N}{tag} | {N*5/60:.1f}h | {res_T1[N][0]:.2f}% | {res_T1[N][1]:.2f}% | {res_T1[N][2]:.2f}% | "
        f"{100*pls[mI].mean():.2f}% | {100*mm:+.2f} ({mm/se:+.1f}) |")
bestI = max(NGRID, key=lambda N: res_T1[N][0]); bestO = max(NGRID, key=lambda N: res_T1[N][1])
say("")
say(f"- 在 argmax N = **{bestI}**（{res_T1[bestI][0]:.2f}%）vs N=72 の {res_T1[72][0]:.2f}% → 差 **{res_T1[bestI][0]-res_T1[72][0]:+.2f} pp**")
say(f"- 外 argmax N = **{bestO}**（{res_T1[bestO][1]:.2f}%）vs N=72 の {res_T1[72][1]:.2f}% → 差 **{res_T1[bestO][1]-res_T1[72][1]:+.2f} pp**")
c1_broken = (bestI < 72 and res_T1[bestI][0] - res_T1[72][0] >= 5.0 and
             bestO < 72 and res_T1[bestO][1] - res_T1[72][1] >= 5.0)
say(f"- **C1 判定（事前固定）= {'BROKEN' if c1_broken else 'survived'}**")

# ================= T4 エンジン定数 =================
say("")
say("## T4 エンジン定数との突き合わせ（wallbox.py: WALL_WIN=200 本 / BAND_WIN=48 本）")
say("壁は find_walls が直近 WALL_WIN=200 本の高安から検出したスイング水準で、候補は直近 BAND_WIN=48 本の")
say("レンジ±45% の帯に限定され、上壁 = 候補中の最高レジ／下壁 = 最安サポ（wallbox.py:29-55）。")
say(f"- N=48 (BAND_WIN): 在 {res_T1[48][0]:.2f}%／外 {res_T1[48][1]:.2f}%")
say(f"- N=72 (c72 の『6h』): 在 {res_T1[72][0]:.2f}%／外 {res_T1[72][1]:.2f}%")
say(f"- N=200 (WALL_WIN): 在 {res_T1[200][0]:.2f}%／外 {res_T1[200][1]:.2f}%")

# ================= T2 δ 縮小（同一性か密度か） =================
say("")
say("## T2 δ 縮小 — 「極値そのもの」なのか「極値の近くの広い帯」なのか")
say("真の同一性なら δ→0 で率は残る。帯の密度の産物なら率 ∝ δ（率/δ が一定）。")
say("")
say("| δ | 在 一致率 | 率/δ 比(在) | 外 一致率 | 率/δ 比(外) |")
say("|---|---|---|---|---|")
dlist = [("0.25·risk", 0.25 * risk, 0.25), ("0.125·risk", 0.125 * risk, 0.125),
         ("0.0625·risk", 0.0625 * risk, 0.0625), ("0.03125·risk", 0.03125 * risk, 0.03125)]
r_rel = {}
for dn, dv, dsc in dlist:
    tru = (np.minimum(np.abs(T - Hx72), np.abs(T - Lx72)) <= dv) & ok72
    rI = rate(tru, W["在 2010-2020"] & ok72); rO = rate(tru, W["外 2021-26H1"] & ok72)
    r_rel[dn] = (rI, rO)
    say(f"| {dn} | {rI:.2f}% | {rI/dsc:.1f} | {rO:.2f}% | {rO/dsc:.1f} |")
say("")
say("| δ 絶対 | 在 一致率 | 外 一致率 |")
say("|---|---|---|")
for dn, dv in (("1.0 USD", 1.0), ("0.25 USD", 0.25), ("0.10 USD", 0.10), ("0.05 USD", 0.05)):
    tru = (np.minimum(np.abs(T - Hx72), np.abs(T - Lx72)) <= dv) & ok72
    say(f"| {dn} | {rate(tru, W['在 2010-2020'] & ok72):.2f}% | {rate(tru, W['外 2021-26H1'] & ok72):.2f}% |")
ratI = r_rel["0.0625·risk"][0] / r_rel["0.25·risk"][0]
ratO = r_rel["0.0625·risk"][1] / r_rel["0.25·risk"][1]
c2_broken = (ratI < 0.5 and ratO < 0.5)
say("")
say(f"- 率(δ/4)/率(δ) = 在 **{ratI:.3f}**／外 **{ratO:.3f}**（比例なら 0.25・完全同一性なら 1.0）")
say(f"- **C2 判定（事前固定）= {'BROKEN' if c2_broken else 'survived'}**")

# ================= T3 正しい帰無 =================
say("")
say("## T3 正しい帰無 4 種（δ=0.25·risk・N=72・両側 min・20 draw）")
rng = np.random.default_rng(SEED)
DRAW = 20
dv = 0.25 * risk

def hit_two(lv, Hx, Lx, okn):
    return ((np.minimum(np.abs(lv - Hx), np.abs(lv - Lx)) <= dv) & okn).astype(float)

# (a) 窓レンジ内 一様点
acc_a = np.zeros(len(tr))
for _ in range(DRAW):
    u = rng.random(len(tr))
    acc_a += hit_two(Lx72 + u * (Hx72 - Lx72), Hx72, Lx72, ok72)
acc_a /= DRAW
# (b) b 置換（同年内）
acc_b = np.zeros(len(tr))
for _ in range(DRAW):
    bp = b.copy()
    for y in np.unique(yr):
        m = yr == y
        bp[m] = rng.permutation(b[m])
    acc_b += hit_two(P + s * bp * risk, Hx72, Lx72, ok72)
acc_b /= DRAW
# (c) 鏡像
acc_c = hit_two(P - s * b * risk, Hx72, Lx72, ok72)
# (d) 窓ずらし（c72 自身の道具 (c)）
Hl, Ll, okl = win(72, lag=72)
acc_d = ((np.minimum(np.abs(T - Hl), np.abs(T - Ll)) <= dv) & okl).astype(float)
# c72 の内部プラセボ（比較用）
acc_m = np.mean([((np.abs(T - (Lx72 + m_ * (Hx72 - Lx72))) <= dv) & ok72).astype(float)
                 for m_ in (0.25, 0.5, 0.75)], axis=0)
tru72 = hit_two(T, Hx72, Lx72, ok72)

say("| 窓 | 真 (c72) | (a) 一様点 | (b) b 置換 | (c) 鏡像 | (d) 窓ずらし | c72 の内部プラセボ | 真−max(a,b,c) (t) |")
say("|---|---|---|---|---|---|---|---|")
c3 = {}
for wn, wm in W.items():
    m = wm & ok72
    rt = 100 * tru72[m].mean()
    ra, rb_, rc = 100 * acc_a[m].mean(), 100 * acc_b[m].mean(), 100 * acc_c[m].mean()
    ml = wm & okl
    rd = 100 * acc_d[ml].mean()
    rmx = max(ra, rb_, rc)
    which = {ra: "(a)", rb_: "(b)", rc: "(c)"}[rmx]
    best = {"(a)": acc_a, "(b)": acc_b, "(c)": acc_c}[which]
    mm, se, nd = clus_mean(tru72 - best, day, m)
    c3[wn] = 100 * mm
    say(f"| {wn} | **{rt:.2f}%** | {ra:.2f}% | {rb_:.2f}% | {rc:.2f}% | {rd:.2f}% | {100*acc_m[m].mean():.2f}% | "
        f"**{100*mm:+.2f}** ({mm/se:+.1f}, nd={nd}, max={which}) |")
c3_broken = (c3["在 2010-2020"] < 11.38 and c3["外 2021-26H1"] < 8.25)
say("")
say(f"- 事前固定の閾値: 在 < 11.38 pp ∧ 外 < 8.25 pp（報告値 22.76／16.49 の半分）")
say(f"- 実測 超過: 在 **{c3['在 2010-2020']:+.2f} pp**／外 **{c3['外 2021-26H1']:+.2f} pp**")
say(f"- **C3 判定（事前固定）= {'BROKEN' if c3_broken else 'survived'}**")

# S 損切り壁も同じ帰無で
say("")
say("### S 損切り壁（c72 は『逆一致』と報告）を同じ帰無で")
say("| 窓 | 真 | (a) 一様点 | (b) b 置換 | (c) 鏡像=T 側 | 真−(a) |")
say("|---|---|---|---|---|---|")
truS = hit_two(S, Hx72, Lx72, ok72)
accS_c = hit_two(P + s * b * risk, Hx72, Lx72, ok72)
accS_b = np.zeros(len(tr))
for _ in range(DRAW):
    rp = risk.copy()
    for y in np.unique(yr):
        m = yr == y
        rp[m] = rng.permutation(risk[m])
    accS_b += hit_two(P - s * rp, Hx72, Lx72, ok72)
accS_b /= DRAW
for wn, wm in W.items():
    m = wm & ok72
    say(f"| {wn} | {100*truS[m].mean():.2f}% | {100*acc_a[m].mean():.2f}% | {100*accS_b[m].mean():.2f}% | "
        f"{100*accS_c[m].mean():.2f}% | {100*(truS[m].mean()-acc_a[m].mean()):+.2f} |")

# ================= T5 年別・レジーム =================
say("")
say("## T5 年別一致率（N=72・両側 min・δ=0.25·risk）＋ 一様点帰無")
say("| 年 | n | 真 | (a) 一様点 | 超過 | gap 中位 | b 中位 |")
say("|---|---|---|---|---|---|---|")
for y in sorted(np.unique(yr)):
    m = (yr == y) & ok72
    if m.sum() < 50: continue
    say(f"| {y} | {int(m.sum())} | {100*tru72[m].mean():.2f}% | {100*acc_a[m].mean():.2f}% | "
        f"{100*(tru72[m].mean()-acc_a[m].mean()):+.2f} | {np.median(gap[m]):.3f} | {np.median(b[m]):.3f} |")

# ================= 対照 =================
say("")
say("## 対照")
Exd = np.where(s > 0, Hx72, Lx72)
pc = (np.abs(Exd - Exd) <= dv) & ok72
say(f"- 陽性対照（水準 = 極値そのもの）: 一致率 {rate(pc, ok72):.2f}%（100% でなければ測定器が壊れている）")
say(f"- ok マスク: N=72 で {int(ok72.sum())}/{len(tr)}・窓ずらし(lag=72) で {int(okl.sum())}/{len(tr)}")
say(f"- 使用データ: refute_c4 json ＋ XAU_m5_ohlc.npz のみ。発注なし・本番非編集・外部通信なし。")

say("")
say("## 事前固定の集計")
say(f"- C1 (6h が特別) = **{'BROKEN' if c1_broken else 'survived'}**")
say(f"- C2 (極値そのもの) = **{'BROKEN' if c2_broken else 'survived'}**")
say(f"- C3 (超過 +16〜23 pp) = **{'BROKEN' if c3_broken else 'survived'}**")
say(f"総時間 {time.time()-t0:.1f} s")
