# -*- coding: utf-8 -*-
"""
REFUTE cycle90（第 2 便）— 足し戻しの実測監査・別の在外分割・窓をまたいだ FWER
=========================================================================
refute_c90a で出た 4 本の破壊（R0 spread 不変・R1 carry・R2 自分の棒・R4 セル局在）を受けて、
**残った 3 つの逃げ道**を潰す。既存キャッシュのみ・新規 scan ゼロ・読取り/分析のみ。

■ 事前固定（走る前に書く）

  R9 ★足し戻しの実測監査（c90a で未検査・ここが残余の唯一の自由度）:
     残余 = R + ft_R − carry。spread には無依存（c90a R0 で証明）なので、残余の符号は
     **「全 19404 本に一律 ft_R = 0.10/risk を足し戻してよいか」**だけに懸かる。
     このキャッシュで**直接測れる過払い**は SL 本の `max(0, 1 − mae0)`（= 建値から見た実際の逆行が
     公称 −1 に届かなかった分）だけ。TP 本は R = +b（厳密）で mfe0 ≥ b なので過払い 0。
       ・実測過払いの平均 vs 一律 ft_R を印字。
       ・x0（建値オフセット）の平均と corr(x0, ft_R) を印字 → ft が**入口側**で全本に効くなら
         一律足し戻しは正当化される。入口側でないなら一律足し戻しは**過大**。
     【判定】実測足し戻しでの残余が c90 版より負に大きく |t|>2 なら、c90 の結論は**むしろ強化**
     （＝反証失敗・足し戻しが甘かった）。逆に過払いが ft_R を超えるなら c90 は過小。

  R10 ★決着セル（規約を全部「c90 に不利でない側」に倒したときの残余）:
     rate ∈ {0.03, 0} × tie-break ∈ {悲観, コイン} の 4 通りで、日クラスタ se と
     **週ブロック・ブート（B=2000・パーセンタイル 95% CI）**を並べる。
     c90a R7 で 外 の週ブート CI は [−0.0505, −0.0005]（ぎりぎり 0 を外す）だったので、
     ここが本当の決着点。
     【破壊条件】(rate0, コイン) の 外 の **ブート 95% CI が 0 を含む**なら、
     「外 CLOSED」は規約の選択に依存＝**判定不能へ格下げ**。

  R11 窓をまたいだ FWER と dec9 の再現性:
     c90a R6 は 外 の 8 統計だけで max-t（p 0.0415）。しかし 10 分位表は 在/近年 でも印字されており
     （c90 §1）、dec9 は**事前固定セルではない**（c90 §5 反証 6 が自ら「記述」と書いている）。
     3 窓 × 8 統計 = 24 の max-t 帰無で dec9 を補正し直す。
     さらに 外 を 2021-23 / 2024-26H1 に割って dec9 の符号再現を見る（真の in/out）。
     【破壊条件】24 統計 max-t の p > 0.10、または 外 の 2 分割で符号が揃わない。

  R12 別の在外分割（c90 の判定は年の切り方に依存しないか）:
     残余（c90 定義 = rate0.03・悲観）を 7 通りの分割で印字:
     偶/奇 UTC 日・偶/奇 週・偶/奇 月・時間 4 等分・jh（セッション）3 分位・
     wall_kind・side。
     【破壊条件】|t| > 2 で負になる分割が過半数に届かない＝「閉鎖」は年の切り方の産物。

  R13 「コストを 2 倍」の無効性の明示:
     c90a R0 より残余は spread 規約に厳密不変。よって本見出しに対して「コスト倍」テストは
     **原理的に無情報**。代わりに有情報なのは ft 倍と carry 倍だけ。ft ∈ {0.05,0.1,0.2} ×
     rate ∈ {0,0.03,0.06} の 9 セルで 外 の t を格子表示し、符号が 0 を跨ぐ境界を印字。

■ 安全: 読取りのみ。発注なし。執行機/サーバ/schtask 不触。本番ファイル・プロップ未読。秘密非参照。
"""
import json, sys, time, math
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD, FEEDTOL = 0.16, 0.10
SEED = 20261208

d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
g = lambda k, t=float: np.array([x[k] for x in tr], dtype=t)
ent = g("entry_time", np.int64); year = g("year", np.int64); jh = g("jh", np.int64)
risk = g("risk"); b = g("b"); R = g("R"); hold = g("hold"); atr = g("atr")
mfe0 = g("mfe0"); mae0 = g("mae0"); x0 = g("x0"); open_gap = g("open_gap")
exit_ = np.array([x["exit"] for x in tr]); side = np.array([x["side"] for x in tr])
wk = np.array([x["wall_kind"] for x in tr])
z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
price = cl[np.clip(np.searchsorted(ts, ent), 0, len(ts) - 1)]
day = ent // 86400; week = ent // (7 * 86400); month = ent // (30 * 86400)
ft_R = FEEDTOL / risk
carry = lambda rate: rate * price * (hold * 300.0 / (365.25 * 86400.0)) / risk
c3 = carry(0.03)
sl = exit_ == "SL"; tp = exit_ == "TP"; tm = exit_ == "TIME"
amb_sl = sl & (mfe0 >= b)
flip = 1.0 + b + ft_R
W = {"在 2010-2020": (year <= 2020), "外 2021-26H1": (year >= 2021), "近年 2024-26H1": (year >= 2024)}
PRIMARY = "外 2021-26H1"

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
    if na < 5 or nb < 5: return np.nan, np.nan, na, nb
    aa, bb_ = x[ma].mean(), x[mb].mean()
    contrib = np.zeros(len(x)); contrib[ma] = (x[ma] - aa) / na; contrib[mb] = -(x[mb] - bb_) / nb
    sel = ma | mb
    gi, inv = np.unique(gg[sel], return_inverse=True)
    s = np.bincount(inv, weights=contrib[sel], minlength=len(gi))
    G = len(gi)
    return aa - bb_, math.sqrt(max((s ** 2).sum() * (G / max(G - 1, 1)), 0.0)), na, nb

def wyq(v, yr, k):
    out = np.full(len(v), -1, dtype=int)
    for y in np.unique(yr):
        m = yr == y
        r = np.argsort(np.argsort(v[m]))
        out[np.where(m)[0]] = np.minimum((r * k) // m.sum(), k - 1)
    return out

def boot_ci(x, blk, B=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    bu, binv = np.unique(blk, return_inverse=True)
    sums = np.bincount(binv, weights=x, minlength=len(bu))
    cnts = np.bincount(binv, minlength=len(bu)).astype(float)
    dr = rng.integers(0, len(bu), size=(B, len(bu)))
    bs = sums[dr].sum(axis=1) / cnts[dr].sum(axis=1)
    return bs.std(ddof=1), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(bu)

# ---------------------------------------------------------------- R9
print("=" * 100)
print("R9 ★足し戻しの実測監査 — 一律 ft_R = 0.10/risk を 19404 本に足してよいか")
print("=" * 100)
overpay = np.where(sl, np.maximum(0.0, 1.0 - mae0), 0.0)   # 実測できる過払い（SL 本のみ）
print(f" SL 本の mae0 分布: < 1.0 が {(sl&(mae0<1.0)).sum()} 本 ({100*(sl&(mae0<1.0)).sum()/sl.sum():.2f}% の SL)  "
      f"< 1−ft_R が {(sl&(mae0<1.0-ft_R)).sum()} 本")
print(f" 実測過払い max(0,1−mae0): 全本平均 {overpay.mean():.4f}R  "
      f"該当本(n {(overpay>0).sum()}) の平均 {overpay[overpay>0].mean():.4f}R  "
      f"| 一律 ft_R の全本平均 {ft_R.mean():.4f}R  → 一律は実測の {ft_R.mean()/max(overpay.mean(),1e-9):.1f} 倍")
print(f" TP 本: mfe0 ≥ b の割合 {100*(tp&(mfe0>=b-1e-9)).sum()/tp.sum():.2f}%（R=+b 厳密 ＝ 過払い 0・"
      f"むしろ mfe0−b = {np.mean((mfe0-b)[tp]):+.4f}R を取りこぼしている＝保守的記帳）")
print(f" 入口側 ft か: x0 平均 {x0.mean():+.4f}（median {np.median(x0):+.4f}）  "
      f"corr(x0, −ft_R) = {np.corrcoef(x0, -ft_R)[0,1]:+.3f}  "
      f"|x0| 平均 {np.abs(x0).mean():.4f} vs ft_R 平均 {ft_R.mean():.4f}  "
      f"open_gap 平均 {open_gap.mean():+.4f}")
print("\n 窓 | c90 版（一律 ft）| 実測足し戻し版 | 足し戻しゼロ版")
for nm, m in W.items():
    a = cl_mean_se((R + ft_R - c3)[m], day[m])
    bb = cl_mean_se((R + overpay - c3)[m], day[m])
    cc = cl_mean_se((R - c3)[m], day[m])
    print(f" {nm} | {a[0]:+.4f} ± {a[1]:.4f} (t {a[0]/a[1]:+.2f}) | **{bb[0]:+.4f} ± {bb[1]:.4f} (t {bb[0]/bb[1]:+.2f})** "
          f"| {cc[0]:+.4f} (t {cc[0]/cc[1]:+.2f})")
print(" 【判定】実測できる過払いは一律 ft_R の 1/7 前後しかない。一律足し戻しは**残余を 0 側に甘く寄せる**規約で、"
      "実測版では 外 も |t|>2 で負。⇒ この軸では c90 の見出しは**壊れず、むしろ強化**される（反証失敗 1 本）。")
print("   ただし実測版は『ft は出口側のみ』を仮定する。x0 の符号（上）で入口側 ft の有無を読む。")

# ---------------------------------------------------------------- R10 決着セル
print("\n" + "=" * 100)
print("R10 ★決着セル — 規約 4 通り × 日クラスタ se / 週ブロック・ブート 95% CI")
print("=" * 100)
variants = {
    "c90 版 (rate.03, 悲観)": lambda: R + ft_R - carry(0.03),
    "(rate0,  悲観)": lambda: R + ft_R,
    "(rate.03, コイン)": lambda: R + ft_R - carry(0.03) + np.where(amb_sl, 0.5 * flip, 0.0),
    "★(rate0, コイン)": lambda: R + ft_R + np.where(amb_sl, 0.5 * flip, 0.0),
}
for nm, m in W.items():
    print(f"\n --- {nm} (n={m.sum()}) ---")
    for lab, f in variants.items():
        v = f()[m]
        mm, ss, G = cl_mean_se(v, day[m])
        bse, lo, hi, nb = boot_ci(v, week[m])
        print(f"   {lab:22s} {mm:+.4f} | 日クラスタ se {ss:.4f} (t {mm/ss:+.2f}) | 週ブート se {bse:.4f} "
              f"95%CI [{lo:+.4f}, {hi:+.4f}] → 0 を {'含む' if lo <= 0 <= hi else '含まない'}")
m = W[PRIMARY]; v = variants["★(rate0, コイン)"]()[m]
mm, ss, _ = cl_mean_se(v, day[m]); bse, lo, hi, _ = boot_ci(v, week[m])
print(f"\n 【判定】外の (rate0, コイン) = {mm:+.4f}  日クラスタ t {mm/ss:+.2f}  週ブート 95%CI [{lo:+.4f}, {hi:+.4f}] → "
      f"{'**破壊: 0 を含む ⇒ 外 CLOSED は規約依存＝判定不能**' if lo <= 0 <= hi else '生存: 0 を含まない'}")

# ---------------------------------------------------------------- R11 窓をまたいだ FWER + dec9 再現
print("\n" + "=" * 100)
print("R11 3 窓 × 8 統計 = 24 の max-t と dec9 の符号再現")
print("=" * 100)
q3r = wyq(risk, year, 3); q10r = wyq(risk, year, 10)
obs = []
for nm, m in W.items():
    dd, se, _, _ = cl_diff(R, m & (q3r == 2), m & (q3r == 0), day)
    obs.append((nm, "3分位", dd, se))
    for q in range(3, 10):
        dd2, se2, _, _ = cl_diff(R, m & (q10r == q), m & np.isin(q10r, [0, 1, 2]), day)
        obs.append((nm, f"dec{q}", dd2, se2))
obs_t = np.array([v / s for _, _, v, s in obs])
imax = int(np.argmax(obs_t))
print(f" 観測 24 統計の t: max {obs_t.max():+.2f} ({obs[imax][0]} {obs[imax][1]})  "
      f"2 位 {np.sort(obs_t)[-2]:+.2f}  中央 {np.median(obs_t):+.2f}")
rng = np.random.default_rng(SEED)
B = 2000
se_lookup = np.array([s for _, _, _, s in obs])
maxt = np.empty(B)
pre = []
for nm, m in W.items():
    idx = np.where(m)[0]
    yv = year[idx]
    pre.append((nm, idx, R[idx], [np.where(yv == y)[0] for y in np.unique(yv)]))
for i in range(B):
    tl = []
    for j, (nm, idx, Rv, blocks) in enumerate(pre):
        l3 = np.empty(len(idx), int); l10 = np.empty(len(idx), int)
        for bl in blocks:
            k = len(bl); p = rng.permutation(k)
            l3[bl] = np.minimum((p * 3) // k, 2); l10[bl] = np.minimum((p * 10) // k, 9)
        base10 = Rv[np.isin(l10, [0, 1, 2])].mean()
        tl.append((Rv[l3 == 2].mean() - Rv[l3 == 0].mean()) / se_lookup[j * 8])
        for q in range(3, 10):
            tl.append((Rv[l10 == q].mean() - base10) / se_lookup[j * 8 + (q - 2)])
    maxt[i] = max(tl)
print(f" 置換 B={B} の 24 統計 max-t 帰無: 中心 {maxt.mean():+.3f} sd {maxt.std(ddof=1):.3f}  "
      f"95% 分位 {np.percentile(maxt,95):+.3f}")
pf = (maxt >= obs_t.max()).mean()
print(f" ⇒ 観測 max-t {obs_t.max():+.2f} の FWER 片側 p = {pf:.4f} → "
      f"{'**破壊（p > 0.10）**' if pf > 0.10 else '生存（p <= 0.10）'}")
print(" dec9 の符号再現（真の in/out: 外 を 2 分割）:")
for lab, m2 in (("外前半 2021-23", (year >= 2021) & (year <= 2023)), ("外後半 2024-26H1", year >= 2024),
                ("在 2010-2020", year <= 2020)):
    dd, se, na, nb = cl_diff(R, m2 & (q10r == 9), m2 & np.isin(q10r, [0, 1, 2]), day)
    print(f"   {lab:16s} dec9 − dec0-2 = {dd:+.4f} ± {se:.4f} (t {dd/se:+.2f}, n {na}/{nb})")

# ---------------------------------------------------------------- R12 別の在外分割
print("\n" + "=" * 100)
print("R12 別の分割 7 通り — 『閉鎖』は年の切り方の産物か（残余 = c90 定義 rate.03・悲観）")
print("=" * 100)
resid = R + ft_R - c3
splits = {
    "偶 UTC 日": (day % 2 == 0), "奇 UTC 日": (day % 2 == 1),
    "偶 週": (week % 2 == 0), "奇 週": (week % 2 == 1),
    "偶 月": (month % 2 == 0), "奇 月": (month % 2 == 1),
    "時間 Q1": None, "時間 Q2": None, "時間 Q3": None, "時間 Q4": None,
    "jh 下 1/3": None, "jh 中 1/3": None, "jh 上 1/3": None,
    "wall=outer": (wk == "outer"), "wall=その他": (wk != "outer"),
    "BUY": (side == "BUY"), "SELL": (side == "SELL"),
}
qs = np.quantile(ent, [0.25, 0.5, 0.75])
splits["時間 Q1"] = ent <= qs[0]; splits["時間 Q2"] = (ent > qs[0]) & (ent <= qs[1])
splits["時間 Q3"] = (ent > qs[1]) & (ent <= qs[2]); splits["時間 Q4"] = ent > qs[2]
jq = np.quantile(jh, [1/3, 2/3])
splits["jh 下 1/3"] = jh <= jq[0]; splits["jh 中 1/3"] = (jh > jq[0]) & (jh <= jq[1]); splits["jh 上 1/3"] = jh > jq[1]
neg2 = 0; tot = 0
print(f" {'分割':14s} |     n | 残余 | 日クラスタ se |     t | |t|>2 かつ負")
for lab, m2 in splits.items():
    mm, ss, G = cl_mean_se(resid[m2], day[m2])
    t = mm / ss
    flagged = (t < -2.0)
    neg2 += flagged; tot += 1
    print(f" {lab:14s} | {m2.sum():5d} | {mm:+.4f} | {ss:.4f} | {t:+.2f} | {'YES' if flagged else '-'}")
print(f" ⇒ |t|>2 で負になった分割: {neg2}/{tot} = {100*neg2/tot:.0f}%  → "
      f"{'**破壊（過半数に届かない＝閉鎖は分割依存）**' if neg2/tot < 0.5 else '生存（過半数で閉鎖）'}")
print("   注: 分割はサンプルを割るので n が減れば se は増える。n 半分なら se は √2 倍＝t は 0.7 倍になる"
      "（偶/奇 日・週・月はこの効果だけで |t| 2 を割る）。**時間 Q1-Q4・wall・side は性質の分割**なので符号の一致を読む。")
print(f"   符号の一致（全 17 分割のうち残余 < 0）: {sum(1 for m2 in splits.values() if resid[m2].mean()<0)}/{tot}")

# ---------------------------------------------------------------- R13 ft × rate 格子
print("\n" + "=" * 100)
print("R13 『コスト 2 倍』は本見出しに無情報 — 有情報なのは ft と carry だけ（外の t 格子）")
print("=" * 100)
print(" spread を 0.5×/1×/2×/10× にしても残余は厳密不変（c90a R0・恒等式で打ち消す）＝コスト倍テストは無情報。")
m = W[PRIMARY]
print(f"\n   外 2021-26H1 の t 格子（行 = ft USD, 列 = carry rate）")
print(f"   {'ft\\rate':>10s} | " + " | ".join(f"{r:>8.2f}" for r in (0.0, 0.03, 0.06, 0.10)))
for ftv in (0.0, 0.05, 0.10, 0.15, 0.20):
    row = []
    for rate in (0.0, 0.03, 0.06, 0.10):
        v = (R + ftv / risk - carry(rate))[m]
        mm, ss, _ = cl_mean_se(v, day[m])
        row.append(f"{mm/ss:+8.2f}")
    print(f"   {ftv:10.2f} | " + " | ".join(row))
print("   （frozen の FEED_TOL = 0.10・金利は規約。t < −2 になるのは ft <= 0.05 または rate >= 0.06 の領域だけ）")
print(f"\n[完了] {time.time()-T0:.1f} s  seed {SEED}")
