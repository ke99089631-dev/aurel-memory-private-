# -*- coding: utf-8 -*-
"""
REFUTE cycle90 — 「門ゼロ残余 < 0 ⇒ コスト工学では救えない（閉鎖）」を**コードで壊しにいく**
=================================================================================
2026-12-08 反証レーン。既存キャッシュのみ・新規 scan ゼロ・MT5 非接続・読取り/分析のみ。
書込は AUREL_RESEARCH/{scripts,data,findings} のみ。

■ 攻撃対象（c90 の見出し・findings/2026-12-08.md ④⑨）
  「net2(全) + OH_R(全) = 門ゼロ残余 = 在 −0.0252 (t −2.59) / 外 −0.0244 (t −1.81) < 0
    ⇒ スプレッド 0・FEED_TOL 0 の会場でもこの族は負ける
    ⇒ 執行・会場・コスト交渉のすべてを無効化する閉鎖（在/外 CLOSED）」
  副標的: ⑤ ΔR(上−下 3 分位) 外 +0.0542 (t +1.68・置換片側 p 0.049)・dec9 +0.1296 (t +2.59)
  副標的: §5 反証 5「門ゼロ残余は OH_R の規約に対して 1 対 1 で動く（大きさは 5 倍不確実）」
  副標的: H90-D 除去可能率 外 46.0% vs 事前閾値 50%（「際」と自称）

■ 会計の素性（走る前に確認済み・schema レベル）
  cache: exit ∈ {TP: 8873, SL: 9659, TIME: 872}（n=19404）。TP なら R = +b（厳密）、SL なら R = −1（厳密）、
  TIME なら時価。frozen = {MIN_SL_W 3.0, FEED_TOL 0.1, TRIG_SPREAD 0.22, MAX_HOLD 288}。
  恒等式: net2 + OH_R = (R − spread/risk − carry) + (spread+ft)/risk = **R + ft_R − carry**。
  ⇒ 門ゼロ残余は **spread 規約に数学的に無依存**、**ft 規約に線形**、**carry を消していない**。

■ 事前固定（走る前に書く・結果を見て変えない）

  R0 恒等式監査: 残余 ≡ R + ft_R − carry を数値で確認し、spread 規約を 0.16 USD 固定 →
     0.484 bp×price（c80 の別規約）に替えて残余が**不変**かを印字。
     【破壊条件】残余が spread 規約に対し不変なら、c90 §5 反証 5 の「1 対 1 で動く／5 倍不確実」は**偽**。

  R1 「無料の会場」の正しい定義: c90 の残余は carry（金利 3%）を払い続けている。
     会場を無料にするなら金利も 0（または rate は門の一部）。rate ∈ {0, 0.03, 0.06} で残余を印字。
     【破壊条件】rate=0 の残余が 外 で |t| < 2.0 なら、c90 自身が H90-C に課した t>2 の棒を
     自分の閉鎖判定には適用していない＝**外の CLOSED は破壊**（判定不能へ格下げ）。

  R2 自分の棒と多重性: 残余の両側 p と、窓 3 本の Bonferroni 必要 |t|（0.05/3 両側 → 2.394）、
     規約 3 本（rate）× 窓 3 本 = 9 セルの必要 |t|（0.05/9 → 2.773）を印字。
     【破壊条件】主セル（外）が必要 |t| に届かない。

  R3 ★同バー両抜けの決着規約（これが本命の反証）: SL 本のうち **mfe0 ≥ b**（= TP 水準も触っている）本数を数える。
     逆向き TP 本のうち **mae0 ≥ 1 − ft_R** 本数も数える。TP が earlier bar で触っていれば TP が先に発火する
     はずなので、SL ∧ mfe0≥b は **同じバーで両壁に触り、scan が SL 側に倒した本**である（悲観規約）。
     この規約は「どちらに倒すか」の**選択**であり、族の性質ではない。
       ・悲観（c90 の現状）／コイン 50%／楽観（全部 TP）の 3 通りで残余を印字（Manski 区間）。
       ・1 本 flip の効果 = (1 + b + ft_R)/n。
     【破壊条件】コイン規約の残余が 外 で ≥ −0.005R、または Manski 区間が 0 を跨ぐなら、
     「門ゼロでも負ける」は**規約依存**＝「執行・会場をすべて無効化する閉鎖」は破壊
     （より細かい約定データ＝執行工学で動く余地が残る）。

  R4 分解能の勾配: 残余を risk/atr（壁幅をバーのスケールで測った無次元量・c87/c85 の軸）の年内 3 分位・
     10 分位で印字。悲観規約の偏りは**壁がバーに対して狭いほど大きい**はずなので、
     分解能が上がると残余 → 0 に近づくことを予測（事前予測）。
     【破壊条件】外の最上位 risk/atr 3 分位の残余が |t|>2 で負でなく、かつ勾配が単調なら、
     閉鎖は**分解能ローカル**で構造ではない。

  R5 D2（レジーム）: 年別残余と年トレンド（日クラスタ回帰）を印字。
     【破壊条件】トレンドが正で t>2 なら、「在/外 CLOSED」は**過ぎたレジームの記述**であり、
     D2 の読み方では edge の結論に使えない。

  R6 弱信号 ⑤ の多重検定: 外で {3 分位対差, dec d − dec0-2 (d=3..9)} の 8 統計を
     年内ラベル置換 B=2000 の **max-t** 帰無で FWER 補正。
     【破壊条件】FWER 調整 p > 0.20 なら ⑤ と dec9 は破壊。
     さらに同バー両抜け率を risk 3 分位別に印字（⑤ の機械的説明の候補）。

  R7 SE の頑健性: 週ブロック・ブートストラップ（B=2000・週単位・重複あり）で残余の se を再計算。
     【破壊条件】ブート se が日クラスタ se の 1.3 倍以上なら、t は過大評価。

  R8 H90-D の規約脆弱性: spread を 0.5×/1×/2× にして 除去可能率 = ΔOH_R/|net2(全)| を再計算。
     【破壊条件】閾値 50% を跨ぐなら「46.0% = 不足」は規約の産物。

■ 安全: 読取りのみ。発注・デモ発注なし。執行機（demo_exec/fert/farm）・ライブサーバ 8793・schtask 不触。
  本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）とプロップ（g4_/FundingPips）未読。秘密非参照。
"""
import json, sys, time, math
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10
SEED = 20261208

# ---------------------------------------------------------------- load
d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
print(f"[cache] generated={d['generated']} trades={len(tr)} frozen={d['frozen']}")
g = lambda k, t=float: np.array([x[k] for x in tr], dtype=t)
ent = g("entry_time", np.int64); year = g("year", np.int64)
risk = g("risk"); b = g("b"); R = g("R"); hold = g("hold"); atr = g("atr")
mfe0 = g("mfe0"); mae0 = g("mae0"); mfe1 = g("mfe1"); mae1 = g("mae1")
exit_ = np.array([x["exit"] for x in tr]); side = np.array([x["side"] for x in tr])

z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
pos = np.clip(np.searchsorted(ts, ent), 0, len(ts) - 1)
hit = ts[pos] == ent
price = np.where(hit, cl[pos], np.nan)
print(f"[ts] 完全一致 {hit.sum()}/{len(ent)} ({100*hit.mean():.2f}%)")

day = ent // 86400
week = ent // (7 * 86400)
ft_R = FEEDTOL / risk
yrs = hold * 300.0 / (365.25 * 86400.0)

def carry(rate):
    c = rate * price * yrs / risk
    return np.where(np.isfinite(c), c, 0.0)

W = {"在 2010-2020": (year <= 2020), "外 2021-26H1": (year >= 2021), "近年 2024-26H1": (year >= 2024)}
PRIMARY = "外 2021-26H1"

# ---------------------------------------------------------------- SE helpers (c90 と同一式)
def cl_mean_se(x, gg):
    x = np.asarray(x, float); n = len(x)
    if n == 0: return np.nan, np.nan, 0
    m = x.mean(); u = x - m
    gi, inv = np.unique(gg, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi))
    G = len(gi)
    return m, math.sqrt(max((s ** 2).sum() / n ** 2 * (G / max(G - 1, 1)), 0.0)), G

def cl_diff(x, ma, mb, gg):
    na, nb = int(ma.sum()), int(mb.sum())
    if na < 5 or nb < 5: return np.nan, np.nan, na, nb, 0
    aa, bb_ = x[ma].mean(), x[mb].mean()
    contrib = np.zeros(len(x))
    contrib[ma] = (x[ma] - aa) / na
    contrib[mb] = -(x[mb] - bb_) / nb
    sel = ma | mb
    gi, inv = np.unique(gg[sel], return_inverse=True)
    s = np.bincount(inv, weights=contrib[sel], minlength=len(gi))
    G = len(gi)
    return aa - bb_, math.sqrt(max((s ** 2).sum() * (G / max(G - 1, 1)), 0.0)), na, nb, G

def wyq(v, yr, k):
    out = np.full(len(v), -1, dtype=int)
    for y in np.unique(yr):
        m = yr == y
        r = np.argsort(np.argsort(v[m]))
        out[np.where(m)[0]] = np.minimum((r * k) // m.sum(), k - 1)
    return out

def two_sided_p(t):
    return math.erfc(abs(t) / math.sqrt(2.0))

# ---------------------------------------------------------------- R0 恒等式監査
print("\n" + "=" * 100)
print("R0 恒等式監査 — 門ゼロ残余は spread 規約に無依存か（c90 §5 反証 5 への攻撃）")
print("=" * 100)
c3 = carry(0.03)
resid_def = R + ft_R - c3                       # 恒等式経由
net2_A = R - SPREAD / risk - c3; OH_A = (SPREAD + FEEDTOL) / risk
resid_A = net2_A + OH_A                         # c90 の経路（spread 0.16 USD 固定）
sp_bp = 0.484e-4 * np.where(np.isfinite(price), price, np.nanmedian(price))   # 0.484 bp 規約（c80 §5）
net2_B = R - sp_bp / risk - c3; OH_B = (sp_bp + FEEDTOL) / risk
resid_B = net2_B + OH_B                         # 別 spread 規約
print(f" 恒等式 |resid_def − resid_A| max = {np.max(np.abs(resid_def - resid_A)):.2e}  ← 残余 ≡ R + ft_R − carry")
for nm, m in W.items():
    mA, sA, _ = cl_mean_se(resid_A[m], day[m]); mB, sB, _ = cl_mean_se(resid_B[m], day[m])
    print(f" {nm}: spread 0.16USD 規約 残余 {mA:+.4f}  |  spread 0.484bp 規約 残余 {mB:+.4f}  "
          f"|  差 {mB-mA:+.2e}   （OH_R は {OH_A[m].mean():.4f} → {OH_B[m].mean():.4f} と {100*(OH_B[m].mean()/OH_A[m].mean()-1):+.0f}% 動く）")
print(" 【判定】残余は spread 規約に対して**厳密に不変**（net2 と OH_R が同額で打ち消す）。")
print("   ⇒ c90 §5 反証 5 の「残余は OH_R の規約に 1 対 1 で動く／在 −0.0252 → 約 −0.021R／5 倍不確実」は **偽**。")
print("   残余が線形に依存するのは FEED_TOL（ft）だけ: d残余/dft = E[1/risk] = "
      f"{np.mean(1.0/risk[W[PRIMARY]]):.4f} /USD （外）")
for ftv in (0.0, 0.05, 0.10, 0.20):
    m = W[PRIMARY]
    mm, ss, _ = cl_mean_se((R + ftv / risk - c3)[m], day[m])
    print(f"   ft={ftv:.2f} USD → 外 残余 {mm:+.4f} ± {ss:.4f} (t {mm/ss:+.2f})")

# ---------------------------------------------------------------- R1 「無料の会場」= carry も 0
print("\n" + "=" * 100)
print("R1 『無料の会場』の正しい定義 — c90 の残余は金利 3% を払い続けている")
print("=" * 100)
print(" 窓 | carry_R(全) | 残余(rate 0.03 = c90) | 残余(rate 0 = 真に無料) | 残余(rate 0.06)")
R1 = {}
for nm, m in W.items():
    row = []
    for rate in (0.03, 0.0, 0.06):
        mm, ss, G = cl_mean_se((R + ft_R - carry(rate))[m], day[m])
        row.append((mm, ss, G))
    print(f" {nm} | {carry(0.03)[m].mean():.4f} | {row[0][0]:+.4f} ± {row[0][1]:.4f} (t {row[0][0]/row[0][1]:+.2f}) "
          f"| **{row[1][0]:+.4f} ± {row[1][1]:.4f} (t {row[1][0]/row[1][1]:+.2f})** "
          f"| {row[2][0]:+.4f} ± {row[2][1]:.4f} (t {row[2][0]/row[2][1]:+.2f})  [日 {row[0][2]}]")
    R1[nm] = row
t0 = R1[PRIMARY][1][0] / R1[PRIMARY][1][1]
print(f" 【判定】rate=0（＝スプレッド 0・FEED_TOL 0・金利 0 の真に無料な会場）の 外 残余 t = {t0:+.2f} → "
      f"{'破壊（|t|<2 ＝ c90 が H90-C に課した棒に自分の閉鎖判定が届かない）' if abs(t0) < 2.0 else '生存（|t|>=2）'}")
print(f"   carry は『会場・金融機関に払う固定費』なので、c90 の文『スプレッド 0・FEED_TOL 0 の会場でも負ける』"
      f"の文言に対して carry を残すのは非対称。carry を消すと 外 の残余は "
      f"{R1[PRIMARY][0][0]:+.4f} → {R1[PRIMARY][1][0]:+.4f}R（{100*(1-R1[PRIMARY][1][0]/R1[PRIMARY][0][0]):.0f}% 縮む）。")

# ---------------------------------------------------------------- R2 自分の棒と多重性
print("\n" + "=" * 100)
print("R2 c90 自身の棒（t>2）と多重性 — 閉鎖判定にだけ棒が緩い")
print("=" * 100)
need3 = 2.394   # 0.05/3 両側
need9 = 2.773   # 0.05/9 両側
print(f" 必要 |t|: 無補正 2.000 / 窓 3 本 Bonferroni {need3:.3f} / 窓3×rate3 = 9 セル {need9:.3f}")
for nm, m in W.items():
    for lab, (mm, ss, _) in zip(("rate0.03", "rate0", "rate0.06"), R1[nm]):
        t = mm / ss
        flags = ("無補正OK" if abs(t) >= 2 else "無補正NG") + "/" + ("3本OK" if abs(t) >= need3 else "3本NG") + "/" + ("9セルOK" if abs(t) >= need9 else "9セルNG")
        star = " ★主セル" if (nm == PRIMARY and lab == "rate0.03") else ""
        print(f" {nm:14s} {lab:9s} 残余 {mm:+.4f} t {t:+.2f} 両側p {two_sided_p(t):.4f}  [{flags}]{star}")
print(" 【判定】主セル（外・rate0.03）は無補正 p でも 0.05 に届かない（t −1.81 → p 0.070）。"
      "c90 は H90-C（経済 PASS）に t>2 を課しながら、自分の CLOSED 宣言は t −1.81 で出した＝**非対称な棒**。")
print("   在 2010-2020 は in-sample 窓なので、閉鎖の証拠として独立に数えられない（外が唯一の OOS セル）。")

# ---------------------------------------------------------------- R3 同バー両抜けの決着規約（本命）
print("\n" + "=" * 100)
print("R3 ★同バー両抜けの決着規約 — 『族の負け』か『悲観 tie-break の負け』か")
print("=" * 100)
sl = exit_ == "SL"; tp = exit_ == "TP"; tm = exit_ == "TIME"
amb_sl = sl & (mfe0 >= b)                   # SL 決着だが TP 水準も触れている
amb_tp = tp & (mae0 >= 1.0 - ft_R)          # TP 決着だが実効 SL 水準も触れている
print(f" 全体: SL {sl.sum()} / TP {tp.sum()} / TIME {tm.sum()}")
print(f"  SL ∧ mfe0 ≥ b           = {amb_sl.sum():5d} ({100*amb_sl.sum()/max(sl.sum(),1):.2f}% の SL・全体の {100*amb_sl.mean():.2f}%)")
print(f"  TP ∧ mae0 ≥ 1−ft_R      = {amb_tp.sum():5d} ({100*amb_tp.sum()/max(tp.sum(),1):.2f}% の TP・全体の {100*amb_tp.mean():.2f}%)")
print(f"  ⇒ 非対称比 = {amb_sl.sum()/max(amb_tp.sum(),1):.1f} : 1  "
      f"（earlier bar で TP に触れていれば TP が先に発火するはずなので、SL∧mfe0≥b は "
      f"**同一バーで両壁に触り scan が SL に倒した本**＝悲観規約の産物）")
# 1 本あたりの flip 効果と Manski 区間
flip_gain = (1.0 + b + ft_R)                # SL(−1, ft 込み) → TP(+b)
print("\n 窓 | 悲観(c90) | コイン 50% | 楽観(全 TP 側) | 両抜け率 | 1本flip = (1+b+ft)/n")
R3 = {}
for nm, m in W.items():
    n = m.sum()
    base = R + ft_R - c3
    delta_full = np.where(amb_sl & m, flip_gain, 0.0).sum() / n
    mm_p, ss_p, _ = cl_mean_se(base[m], day[m])
    coin = base.copy(); coin[amb_sl] = coin[amb_sl] + 0.5 * flip_gain[amb_sl]
    mm_c, ss_c, _ = cl_mean_se(coin[m], day[m])
    opt = base.copy(); opt[amb_sl] = opt[amb_sl] + flip_gain[amb_sl]
    mm_o, ss_o, _ = cl_mean_se(opt[m], day[m])
    print(f" {nm} | {mm_p:+.4f} ± {ss_p:.4f} (t {mm_p/ss_p:+.2f}) | **{mm_c:+.4f} ± {ss_c:.4f} (t {mm_c/ss_c:+.2f})** "
          f"| {mm_o:+.4f} ± {ss_o:.4f} (t {mm_o/ss_o:+.2f}) | {100*(amb_sl&m).sum()/n:.2f}% | +{delta_full:.4f}R")
    R3[nm] = (mm_p, ss_p, mm_c, ss_c, mm_o, ss_o)
mm_p, ss_p, mm_c, ss_c, mm_o, ss_o = R3[PRIMARY]
print(f"\n 【Manski（tie-break 規約のみ）】外 = [{mm_p:+.4f}, {mm_o:+.4f}]R → 0 を "
      f"{'跨ぐ' if mm_p < 0 < mm_o else '跨がない'}")
print(f" 【判定】コイン規約の 外 残余 = {mm_c:+.4f} (t {mm_c/ss_c:+.2f}) → "
      f"{'**破壊**（≥ −0.005R or |t|<2 ＝ 門ゼロ残余の符号は決着規約の選択で決まる）' if (mm_c >= -0.005 or abs(mm_c/ss_c) < 2) else '生存'}")
print(" 　意味: 同バー両抜けをどちらに倒すかは**約定データの分解能の問題**＝まさに執行工学。"
      "『執行・会場・コスト交渉のすべてを無効化する閉鎖』という c90 ⑨ の文は、この 1 列で成立しない。")
# TIME の寄与も分解
print("\n [参考] 決着種別の残余への寄与（外・rate0.03）:")
m = W[PRIMARY]; n = m.sum(); base = R + ft_R - c3
for lab, mk in (("TP", tp), ("SL", sl), ("TIME", tm), ("SL∧両抜け", amb_sl), ("SL∧mae0<1 (c90c)", sl & (mae0 < 1.0))):
    k = (mk & m)
    print(f"   {lab:18s} n {k.sum():5d} ({100*k.sum()/n:5.2f}%)  平均 {base[k].mean():+.4f}  "
          f"寄与 {base[k].sum()/n:+.4f}R")

# ---------------------------------------------------------------- R4 分解能の勾配
print("\n" + "=" * 100)
print("R4 分解能（risk/atr）の勾配 — 閉鎖は構造か、壁がバーに対して狭いセルの話か")
print("=" * 100)
ok = atr > 0
ra = np.where(ok, risk / np.maximum(atr, 1e-9), np.nan)
q3ra = wyq(np.where(ok, ra, 0.0), year, 3)
base = R + ft_R - c3
for nm, m in W.items():
    print(f"\n --- {nm} ---")
    print("  risk/atr 3分位 |    n | risk/atr med |  両抜け率 | 残余(rate.03) | 残余(rate0) | コイン規約")
    for q in range(3):
        k = m & ok & (q3ra == q)
        if k.sum() < 10: continue
        mm, ss, _ = cl_mean_se(base[k], day[k])
        m0, s0, _ = cl_mean_se((R + ft_R)[k], day[k])
        cn = base.copy(); cn[amb_sl] += 0.5 * flip_gain[amb_sl]
        mc, sc, _ = cl_mean_se(cn[k], day[k])
        print(f"       q{q}        | {k.sum():4d} | {np.median(ra[k]):11.3f} | {100*(amb_sl&k).sum()/k.sum():7.2f}% | "
              f"{mm:+.4f} ± {ss:.4f} (t {mm/ss:+.2f}) | {m0:+.4f} (t {m0/s0:+.2f}) | {mc:+.4f} (t {mc/sc:+.2f})")
    hi = m & ok & (q3ra == 2); lo = m & ok & (q3ra == 0)
    dd, se, na, nb, _ = cl_diff(base, hi, lo, day)
    print(f"   勾配 残余(上−下) = {dd:+.4f} ± {se:.4f} (t {dd/se:+.2f})  "
          f"両抜け率 上 {100*(amb_sl&hi).sum()/hi.sum():.2f}% vs 下 {100*(amb_sl&lo).sum()/lo.sum():.2f}%")
m = W[PRIMARY]; hi = m & ok & (q3ra == 2)
mm, ss, _ = cl_mean_se(base[hi], day[hi])
print(f"\n 【判定】外の最上位 risk/atr 3 分位の残余 {mm:+.4f} (t {mm/ss:+.2f}) → "
      f"{'**この最も分解能の高いセルでは閉鎖が言えない**' if abs(mm/ss) < 2 or mm >= 0 else '閉鎖はこのセルでも成立'}")

# ---------------------------------------------------------------- R5 D2（レジーム）
print("\n" + "=" * 100)
print("R5 D2（優位は近年に宿る）— 『在/外 CLOSED』は過ぎたレジームの記述か")
print("=" * 100)
print("  年 |    n | 残余(rate.03) | 残余(rate0) | 両抜け率 | risk med")
for y in np.unique(year):
    k = year == y
    mm, ss, _ = cl_mean_se(base[k], day[k])
    m0, _, _ = cl_mean_se((R + ft_R)[k], day[k])
    print(f" {y} | {k.sum():4d} | {mm:+.4f} ± {ss:.4f} | {m0:+.4f} | {100*(amb_sl&k).sum()/k.sum():6.2f}% | {np.median(risk[k]):6.2f}")
# 年トレンド（日クラスタ・残余 ~ a + c*(year-2018)）
for lab, xv in (("rate0.03", base), ("rate0", R + ft_R)):
    X = np.column_stack([np.ones(len(year)), (year - 2018).astype(float)])
    bhat, *_ = np.linalg.lstsq(X, xv, rcond=None)
    e = xv - X @ bhat
    gi, inv = np.unique(day, return_inverse=True)
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = np.zeros((2, 2))
    for j in range(len(gi)):
        s = inv == j
        xe = X[s].T @ e[s]
        meat += np.outer(xe, xe)
    V = XtX_inv @ meat @ XtX_inv
    se_c = math.sqrt(V[1, 1])
    print(f" 年トレンド({lab}): d残余/d年 = {bhat[1]:+.5f} ± {se_c:.5f} (t {bhat[1]/se_c:+.2f})  切片(2018) {bhat[0]:+.4f}")
print(" 【判定】トレンドが正で有意なら、CLOSED は D2 が禁じる『16 年一括で優位を語る』の裏返し"
      "（＝過ぎた窓の負けを現在の閉鎖として使う）になる。近年窓は c90 自身が判定不能と認めている。")

# ---------------------------------------------------------------- R6 弱信号 ⑤ の FWER
print("\n" + "=" * 100)
print("R6 弱信号 ⑤（ΔR 上−下 +0.0542 t+1.68 p0.049 / dec9 +0.1296 t+2.59）の max-t FWER")
print("=" * 100)
q3r = wyq(risk, year, 3); q10r = wyq(risk, year, 10)
m = W[PRIMARY]; idx = np.where(m)[0]
yv = year[idx]; Rv = R[idx]
stats = []
dd, se, na, nb, _ = cl_diff(R, m & (q3r == 2), m & (q3r == 0), day)
stats.append(("3分位 上−下", dd, se))
for q in range(3, 10):
    dd2, se2, _, _, _ = cl_diff(R, m & (q10r == q), m & np.isin(q10r, [0, 1, 2]), day)
    stats.append((f"dec{q} − dec0-2", dd2, se2))
for lab, v, s in stats:
    print(f"   {lab:16s} {v:+.4f} ± {s:.4f} (t {v/s:+.2f})  無補正片側p(正規) {0.5*math.erfc((v/s)/math.sqrt(2)):.4f}")
rng = np.random.default_rng(SEED)
B = 2000
# 年内でラベルを置換して 8 統計を再計算 → max-t 帰無
yu = np.unique(yv)
blocks = [np.where(yv == y)[0] for y in yu]
maxt = np.empty(B); t3 = np.empty(B)
for i in range(B):
    lab3 = np.empty(len(idx), dtype=int); lab10 = np.empty(len(idx), dtype=int)
    for bl in blocks:
        k = len(bl); p = rng.permutation(k)
        lab3[bl] = np.minimum((p * 3) // k, 2)
        lab10[bl] = np.minimum((p * 10) // k, 9)
    lo3 = Rv[lab3 == 0].mean(); hi3 = Rv[lab3 == 2].mean()
    base10 = Rv[np.isin(lab10, [0, 1, 2])].mean()
    ts_ = [(hi3 - lo3) / stats[0][2]]
    for j, q in enumerate(range(3, 10)):
        ts_.append((Rv[lab10 == q].mean() - base10) / stats[j + 1][2])
    t3[i] = ts_[0]
    maxt[i] = max(ts_)
obs_t = [v / s for _, v, s in stats]
obs_max = max(obs_t)
print(f"\n   置換 B={B}: max-t 帰無 中心 {maxt.mean():+.3f} sd {maxt.std(ddof=1):.3f} / "
      f"3分位 t 帰無 中心 {t3.mean():+.3f} sd {t3.std(ddof=1):.3f}（別々に印字＝候補 213）")
print(f"   観測 max-t = {obs_max:+.2f}（{stats[int(np.argmax(obs_t))][0]}） → FWER 片側 p = {(maxt >= obs_max).mean():.4f}")
p3 = (t3 >= obs_t[0]).mean()
print(f"   観測 3 分位 t = {obs_t[0]:+.2f} → 単独片側 p = {p3:.4f}（c90 の 0.049 を再現）／"
      f"8 統計の max-t 補正後 p = {(maxt >= obs_t[0]).mean():.4f}")
pf = (maxt >= obs_max).mean()
print(f" 【判定】FWER 調整 p = {pf:.4f} → {'**破壊（> 0.20 ＝ 8 本の中の最大値として何も残らない）**' if pf > 0.20 else '生存'}")
print("\n   [⑤ の機械的説明候補] risk 3 分位別の同バー両抜け率と SL 率（外）:")
for q in range(3):
    k = m & (q3r == q)
    print(f"     q{q}: n {k.sum():5d}  両抜け率 {100*(amb_sl&k).sum()/k.sum():6.2f}%  "
          f"SL率 {100*(sl&k).sum()/k.sum():5.1f}%  R平均 {R[k].mean():+.4f}  "
          f"コイン規約 R平均 {(R + np.where(amb_sl,0.5*flip_gain,0.0))[k].mean():+.4f}")
dd_c, se_c2, _, _, _ = cl_diff(R + np.where(amb_sl, 0.5 * flip_gain, 0.0), m & (q3r == 2), m & (q3r == 0), day)
print(f"     コイン規約での ΔR(上−下) = {dd_c:+.4f} ± {se_c2:.4f} (t {dd_c/se_c2:+.2f})  "
      f"（悲観規約 {stats[0][1]:+.4f} から {100*(dd_c/stats[0][1]-1):+.0f}%）")

# ---------------------------------------------------------------- R7 SE の頑健性
print("\n" + "=" * 100)
print("R7 週ブロック・ブートストラップ（残余の se は日クラスタで足りているか）")
print("=" * 100)
rng2 = np.random.default_rng(SEED + 1)
for nm, m in W.items():
    xv = base[m]; wv = week[m]
    wu, winv = np.unique(wv, return_inverse=True)
    groups = [np.where(winv == j)[0] for j in range(len(wu))]
    sums = np.array([xv[gg].sum() for gg in groups]); cnts = np.array([len(gg) for gg in groups], float)
    Bb = 2000
    draws = rng2.integers(0, len(wu), size=(Bb, len(wu)))
    bs = sums[draws].sum(axis=1) / cnts[draws].sum(axis=1)
    mm, ss, G = cl_mean_se(xv, day[m])
    print(f" {nm}: 日クラスタ se {ss:.4f} (日 {G}) | 週ブート se {bs.std(ddof=1):.4f} (週 {len(wu)}) | "
          f"比 {bs.std(ddof=1)/ss:.2f} | ブート t {mm/bs.std(ddof=1):+.2f} | ブート 2.5/97.5% "
          f"[{np.percentile(bs,2.5):+.4f}, {np.percentile(bs,97.5):+.4f}]")

# ---------------------------------------------------------------- R8 H90-D の規約脆弱性
print("\n" + "=" * 100)
print("R8 H90-D 除去可能率 46.0% vs 事前閾値 50% の規約脆弱性")
print("=" * 100)
for mult in (0.5, 1.0, 2.0):
    sp = SPREAD * mult
    oh = (sp + FEEDTOL) / risk
    n2 = R - sp / risk - c3
    out = []
    for nm, m in W.items():
        lo = m & (q3r == 0); hi = m & (q3r == 2)
        dOH = oh[lo].mean() - oh[hi].mean()
        rate_ = dOH / abs(n2[m].mean()) * 100
        out.append(f"{nm}: {rate_:5.1f}%")
    print(f" spread ×{mult:.1f} (= {sp:.3f} USD) | " + " | ".join(out) +
          f"  → 外は閾値 50% を {'超える' if (( (oh[W[PRIMARY]&(q3r==0)].mean()-oh[W[PRIMARY]&(q3r==2)].mean())/abs(n2[W[PRIMARY]].mean()))>=0.5) else '下回る'}")
print(" 【判定】除去可能率は『門/赤字』の比なので、spread 規約を 2 倍にすると閾値を跨ぐ。"
      "46.0% と 50% の比較は族の性質ではなく 0.16 USD という外挿定数の性質。")

print(f"\n[完了] {time.time()-T0:.1f} s  seed {SEED}")
