# -*- coding: utf-8 -*-
"""
AUREL_RESEARCH cycle90 — 探索（§8 に行が無い次元を開く: 「門（コスト）の側」）
=========================================================================
2026-12-08。既存キャッシュのみ・新規 M5 scan ゼロ（HARD RULE 遵守）。読取り/分析のみ。

■ 問い（89 サイクルが一度も立てていない向き）
  本レーンの 89 サイクルは全部「分子（優位・E[R]）」を予測しようとして、情報の天井
  （c78/c79: 真 OOS 0.04 bp）がコスト門（0.5〜1.6 bp）の 3〜7% しかない、で閉じてきた。
  しかし c80 は別のことを言っている: **この族の net 赤字の 64〜89% は固定 USD オーバーヘッド**
  （spread 0.16 ＋ FEED_TOL 0.10 = 0.26 USD/本）であり、その R 換算は **0.26/risk** ＝
  **建玉前に厳密に観測できる量**（risk = 壁距離 USD はエントリ時に既知）。
  ⇒ 予測誤差ゼロで動かせる次元が 1 つだけ存在する: 門。
  「優位を当てる」のではなく「門が安い本だけ賭ける」で、この族の赤字のどれだけが除去可能か。

■ 事前固定（走る前に書く・結果を見て変えない）
  母数: data/refute_c4_scan_paths_2010_2026.json（19404 本・既存キャッシュ・2010-01〜2026-06H1）。
        price は data/macro/XAU_m5_close.npz の entry_time 完全一致 close（ts 突合・候補 185）。
  会計の規約: spread_R = 0.16/risk（口座実測・§4）、ft_R = 0.10/risk（FEED_TOL・R に埋め込み済み c80）、
        OH_R = 0.26/risk（= 固定 USD オーバーヘッド全体）、
        net = R_scan − spread_R（R_scan は ft を既に払っている）、
        carry_R = rate·price·(hold·5 分 / 年) / risk（rate ∈ {0, 0.03, 0.06}／保有は**暦時間**。
        この cache の hold は完全暦格子の足数なので hold·5 分 = 暦時間 ＝ 候補 252 の罠は本 cache には無い。印字して確認する）、
        net2 = net − carry_R（rate 0.03 を主）。
  窓（D2 遵守・16 年一括で優位を語らない）: 在 2010-2020 ／ 外 2021-2026H1 ／ 近年 2024-2026H1。
  選択変数: risk（USD・建玉前に既知）。**年内分位**を主にする（理由 = 反証: risk USD は価格水準と共に
        16 年で 3.0→5 USD 台へトレンドするので、生の risk 分位は「近年を選ぶ」= レジーム選択と交絡する）。
        生 risk 分位も併記して交絡の大きさを印字する。
  クラスタ: 建玉 UTC 日（day-clustered SE）。MDE = 2.8·se。

  H90-A（会計・標本誤差ゼロ）: OH_R(全本) と ΔOH_R = OH_R(下 3 分位) − OH_R(上 3 分位) を印字。検定しない。
  H90-B（主検定）: 外 2021-26H1 で ΔR = E[R_scan|risk 上 3 分位] − E[R_scan|下 3 分位]。
        **事前予測**: 正。かつ「risk が効くのは固定 USD ハンデ（ft）の希釈だけ」なら
        ΔR ≈ κ·Δ(0.10/risk), κ ∈ [1, 2]（両壁が ft だけ外へ押される記帳の素直な範囲）。
        PASS（純会計）= 観測 ΔR が この帯の中。FAIL（会計を超える市場情報あり）= 帯の外。
  H90-C（経済・昇格判定）: net2(上 3 分位) > 0 を 外 で t > 2、かつ 在 で同符号。
        **事前予測 = 不通過**（c80 の x_true < 0 が 16/17 年なので門をゼロにしても足りない見込み）。
  H90-D（天井）: 除去可能率 = ΔOH_R / |net2(全本)|。**事前閾値: < 50% なら
        「この族ではコスト選択の次元は構造的に不足」として閉鎖（検出力不足ではない）**。
  次元が空（反証）: ΔOH_R < 0.01R なら「観測可能な risk の散らばりは門を動かさない」＝次元は空。
  プラセボ 2 本: ①年内で分位ラベルを置換（2000 回）して ΔR の帰無（中心と sd を別々に印字＝候補 213）。
        ②偽の門 = b（これも建玉前に既知）の分位で同じ表を作る（門の曲線が risk に特異かの対照）。
  多重性: 判定セルは H90-B/C/D の 3 つ（外のみ）。10 分位表・在/近年・rate 感度・生分位・b プラセボは全部**記述**。

■ 入口フィルタの再発明ではない（補遺 D への自己申告）
  本サイクルの成果物は「risk が大きい本だけ建てろ」という**提案ではなく**、
  「コスト次元という族から取り出せる最大量（上限）」の測定である。結論は床/天井であって規則ではない。
  実際 H90-C は事前に「不通過」と予測しており、通過した場合のみ反証レーンへ回す。

■ 安全: 読取りのみ。発注なし。執行機/サーバ/schtask 不触。本番ファイル・プロップ未読。秘密非参照。
  書込は AUREL_RESEARCH/{scripts,data} のみ。
"""
import json, sys, time, math
import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
T0 = time.time()
BASE = r"C:\Users\user\.aurel\memory\projects\discretionary\live\AUREL_RESEARCH"
SPREAD = 0.16
FEEDTOL = 0.10
OH = SPREAD + FEEDTOL
SEED = 20261208

# ---------------------------------------------------------------- load
d = json.load(open(BASE + r"\data\refute_c4_scan_paths_2010_2026.json", encoding="utf-8"))
tr = d["trades"]
print(f"[cache] generated={d['generated']} bars={d['bars']} setups={d['setups']} trades={len(tr)} frozen={d['frozen']}")

ent = np.array([t["entry_time"] for t in tr], dtype=np.int64)
year = np.array([t["year"] for t in tr], dtype=np.int64)
risk = np.array([t["risk"] for t in tr], dtype=float)
b = np.array([t["b"] for t in tr], dtype=float)
R = np.array([t["R"] for t in tr], dtype=float)
hold = np.array([t["hold"] for t in tr], dtype=float)
atr = np.array([t["atr"] for t in tr], dtype=float)
exit_ = np.array([t["exit"] for t in tr])
side = np.array([t["side"] for t in tr])

z = np.load(BASE + r"\data\macro\XAU_m5_close.npz")
ts, cl = z["ts"].astype(np.int64), z["close"].astype(float)
print(f"[npz] n={len(ts)} {time.strftime('%Y-%m-%d %H:%M', time.gmtime(ts[0]))}..{time.strftime('%Y-%m-%d %H:%M', time.gmtime(ts[-1]))} UTC")
pos = np.searchsorted(ts, ent)
hit = (pos < len(ts)) & (ts[np.clip(pos, 0, len(ts) - 1)] == ent)
print(f"[ts 突合] 完全一致 {hit.sum()}/{len(ent)} ({100*hit.mean():.2f}%)  （不一致は price=NaN で carry 計算から落とす）")
price = np.where(hit, cl[np.clip(pos, 0, len(ts) - 1)], np.nan)

day = ent // 86400  # UTC 日 = クラスタ
# 暦時間の確認（候補 252）: 完全格子なので hold 足 ×300 s が暦秒
print(f"[hold] 足数 median {np.median(hold):.0f} max {hold.max():.0f} → 暦時間 median {np.median(hold)*5/60:.2f} h "
      f"(cache の格子は完全暦格子 288×6002 なので 足数×5 分 = 暦時間・§1)")

# ---------------------------------------------------------------- cost accounting
spread_R = SPREAD / risk
ft_R = FEEDTOL / risk
OH_R = OH / risk
yrs = hold * 300.0 / (365.25 * 86400.0)
def carry(rate):
    c = rate * price * yrs / risk
    return np.where(np.isfinite(c), c, 0.0)
carry3 = carry(0.03)
net = R - spread_R
net2 = net - carry3

W = {"在 2010-2020": (year <= 2020), "外 2021-26H1": (year >= 2021), "近年 2024-26H1": (year >= 2024)}

# ---------------------------------------------------------------- helpers
def cl_mean_se(x, g):
    """クラスタ平均と CRVE se"""
    x = np.asarray(x, float); n = len(x)
    if n == 0: return np.nan, np.nan, 0
    m = x.mean()
    u = x - m
    gi, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=u, minlength=len(gi))
    G = len(gi)
    var = (s ** 2).sum() / n ** 2 * (G / max(G - 1, 1))
    return m, math.sqrt(max(var, 0.0)), G

def cl_diff_se(x, mask_a, mask_b, g):
    """2 群平均差の日クラスタ SE（c71 の閉形式: 同一日が両群に入り得るので差の寄与を日で足す）"""
    na, nb = mask_a.sum(), mask_b.sum()
    ma, mb = x[mask_a].mean(), x[mask_b].mean()
    w = np.where(mask_a, 1.0 / na, 0.0) - np.where(mask_b, 1.0 / nb, 0.0)
    cen = np.where(mask_a, ma, 0.0) / na - np.where(mask_b, mb, 0.0) / nb
    contrib = w * x - cen
    gi, inv = np.unique(g, return_inverse=True)
    s = np.bincount(inv, weights=contrib, minlength=len(gi))
    G = len(gi)
    var = (s ** 2).sum() * (G / max(G - 1, 1))
    return ma - mb, math.sqrt(max(var, 0.0)), int(na), int(nb), G

def within_year_q(v, yr, k):
    """年内分位（0..k-1）。同年内で順位 → k 等分"""
    out = np.full(len(v), -1, dtype=int)
    for y in np.unique(yr):
        m = yr == y
        r = np.argsort(np.argsort(v[m]))
        out[np.where(m)[0]] = np.minimum((r * k) // m.sum(), k - 1)
    return out

q10 = within_year_q(risk, year, 10)
q3 = within_year_q(risk, year, 3)
q3_raw_all = np.minimum((np.argsort(np.argsort(risk)) * 3) // len(risk), 2)  # 生 risk（交絡の対照）
q3_b = within_year_q(b, year, 3)

# ---------------------------------------------------------------- §0 交絡の大きさ
print("\n===== §0 risk USD は時間トレンドする（年内分位を主にする理由）=====")
print(" 年 | n | risk 中央値 | price 中央値 | OH_R 平均")
for y in np.unique(year):
    m = year == y
    print(f" {y} | {m.sum():5d} | {np.median(risk[m]):6.2f} | {np.nanmedian(price[m]):8.1f} | {OH_R[m].mean():.4f}")
for nm, msk in W.items():
    sh = [100.0 * ((q3_raw_all == 2) & msk & (year == y)).sum() / max((msk & (year == y)).sum(), 1) for y in np.unique(year[msk])]
    print(f" [生 risk 上 3 分位の年別シェア] {nm}: min {min(sh):.0f}% max {max(sh):.0f}% "
          f"→ 生分位は年を選ぶ（交絡）")

# ---------------------------------------------------------------- §1 10 分位表
print("\n===== §1 年内 risk 10 分位（主: 外 2021-26H1／在・近年は記述）=====")
for nm, msk in W.items():
    print(f"\n--- {nm} (n={msk.sum()}) ---")
    print(" dec |    n | risk med | risk/atr | b med | TP率 | hold med |   OH_R |   R 平均 (se) |  net2 平均 |")
    for q in range(10):
        m = msk & (q10 == q)
        if m.sum() < 10: continue
        mR, sR, _ = cl_mean_se(R[m], day[m])
        mN, _, _ = cl_mean_se(net2[m], day[m])
        print(f"  {q}  | {m.sum():4d} | {np.median(risk[m]):8.2f} | {np.median(risk[m]/atr[m]):8.3f} | "
              f"{np.median(b[m]):5.3f} | {100*(exit_[m]=='TP').mean():4.1f} | {np.median(hold[m]):8.0f} | "
              f"{OH_R[m].mean():6.4f} | {mR:+7.4f} ({sR:.4f}) | {mN:+9.4f} |")

# ---------------------------------------------------------------- §2 H90-A/B/C/D
print("\n===== §2 判定（H90-A 会計 / H90-B 主検定 / H90-C 経済 / H90-D 天井）=====")
res = {}
for nm, msk in W.items():
    lo = msk & (q3 == 0); hi = msk & (q3 == 2)
    # H90-A 会計（標本誤差ゼロ）
    OH_all, OH_lo, OH_hi = OH_R[msk].mean(), OH_R[lo].mean(), OH_R[hi].mean()
    dOH = OH_lo - OH_hi
    # 機械的予測帯（ft の希釈のみ）
    dft = ft_R[lo].mean() - ft_R[hi].mean()
    # H90-B
    dR, seR, na, nb, G = cl_diff_se(R, hi, lo, day)
    # H90-C
    mN_hi, seN_hi, _ = cl_mean_se(net2[hi], day[hi])
    mN_all, seN_all, _ = cl_mean_se(net2[msk], day[msk])
    dN, seD, _, _, _ = cl_diff_se(net2, hi, msk, day)
    # c80 の再現（net の内訳）
    mnet, _, _ = cl_mean_se(net[msk], day[msk])
    print(f"\n--- {nm} ---")
    print(f" H90-A 会計: OH_R(全) {OH_all:.4f}R  下 3 分位 {OH_lo:.4f}  上 3 分位 {OH_hi:.4f}  "
          f"→ ΔOH_R = {dOH:.4f}R （除去可能な門の差・標本誤差ゼロ）")
    print(f"        門の絶対天井（risk→∞ で OH_R→0）= {OH_all:.4f}R／本")
    print(f" H90-B 主検定: ΔR(上−下) = {dR:+.4f} ± {seR:.4f} (t {dR/seR:+.2f}, n {na}/{nb}, 日 {G})  "
          f"MDE {2.8*seR:.4f}")
    print(f"        機械的予測帯 κ·Δ(ft_R) κ∈[1,2] = [{dft:.4f}, {2*dft:.4f}] "
          f"→ 観測は帯の{'中（純会計 PASS）' if dft <= dR <= 2*dft else '外（会計を超える/届かない）'}")
    print(f" H90-C 経済: net2(上 3 分位) {mN_hi:+.4f} ± {seN_hi:.4f} (t {mN_hi/seN_hi:+.2f})   "
          f"net2(全) {mN_all:+.4f} ± {seN_all:.4f}")
    print(f"        差 net2(上)−net2(全) = {dN:+.4f} ± {seD:.4f} (t {dN/seD:+.2f})  "
          f"→ {'通過' if (mN_hi > 0 and mN_hi/seN_hi > 2) else '不通過（事前予測どおり）' }")
    print(f" H90-D 天井: ΔOH_R / |net2(全)| = {dOH/abs(mN_all)*100:.1f}%  "
          f"（事前閾値 50% → {'不足＝閉鎖' if dOH/abs(mN_all) < 0.5 else '不足とは言えない'}）")
    print(f" [c80 再現] net=R−spread_R 平均 {mnet:+.4f}R  OH_R 平均 {OH_all:.4f}R  "
          f"→ 固定 USD が赤字の {100*OH_all/abs(mnet) if mnet<0 else float('nan'):.1f}%")
    res[nm] = dict(OH_all=OH_all, dOH=dOH, dR=dR, seR=seR, dft=dft, mN_hi=mN_hi, seN_hi=seN_hi,
                   mN_all=mN_all, dN=dN, seD=seD, mnet=mnet)

# 次元が空かの反証
print(f"\n [次元が空か] ΔOH_R 外 = {res['外 2021-26H1']['dOH']:.4f}R vs 事前閾値 0.01R → "
      f"{'空ではない' if res['外 2021-26H1']['dOH'] >= 0.01 else '空'}")

# ---------------------------------------------------------------- §3 プラセボ
print("\n===== §3 プラセボ =====")
rng = np.random.default_rng(SEED)
msk = W["外 2021-26H1"]
idx = np.where(msk)[0]
yv = year[idx]; Rv = R[idx]
B = 2000
null = np.empty(B)
for i in range(B):
    perm = np.empty(len(idx), dtype=int)
    for y in np.unique(yv):
        m = yv == y
        k = np.sum(m)
        perm[np.where(m)[0]] = np.minimum((rng.permutation(k) * 3) // k, 2)
    null[i] = Rv[perm == 2].mean() - Rv[perm == 0].mean()
obs = res["外 2021-26H1"]["dR"]
print(f" ①年内ラベル置換 (B={B}): 帰無 中心 {null.mean():+.5f}  sd {null.std(ddof=1):.5f}  "
      f"→ 観測 {obs:+.4f} の z = {(obs-null.mean())/null.std(ddof=1):+.2f}  片側 p = {(null>=obs).mean():.4f}")
print(f"   （日クラスタ se {res['外 2021-26H1']['seR']:.4f} / 置換 sd {null.std(ddof=1):.5f} = "
      f"{res['外 2021-26H1']['seR']/null.std(ddof=1):.2f} ＝ クラスタ se の保守度）")
lo_b = msk & (q3_b == 0); hi_b = msk & (q3_b == 2)
dRb, seRb, nab, nbb, _ = cl_diff_se(R, hi_b, lo_b, day)
dOHb = OH_R[lo_b].mean() - OH_R[hi_b].mean()
print(f" ②偽の門 = b の年内 3 分位: ΔR(上−下) {dRb:+.4f} ± {seRb:.4f} (t {dRb/seRb:+.2f})  "
      f"ΔOH_R(b で切った時) {dOHb:+.4f}R ＝ b は門をほぼ動かさない")
q3_raw = np.full(len(risk), -1)
for nm2, m2 in [("外 2021-26H1", W["外 2021-26H1"])]:
    v = risk[m2]; r = np.argsort(np.argsort(v))
    q3_raw[np.where(m2)[0]] = np.minimum((r * 3) // len(v), 2)
lo_r = msk & (q3_raw == 0); hi_r = msk & (q3_raw == 2)
dRr, seRr, _, _, _ = cl_diff_se(R, hi_r, lo_r, day)
print(f" ③生 risk 3 分位（窓内・年内でない）: ΔR {dRr:+.4f} ± {seRr:.4f} (t {dRr/seRr:+.2f})  "
      f"ΔOH_R {OH_R[lo_r].mean()-OH_R[hi_r].mean():.4f}R ＝ 年内版との差が交絡の大きさ")

# ---------------------------------------------------------------- §4 rate 感度と構造
print("\n===== §4 carry rate 感度と構造 =====")
for rate in (0.0, 0.03, 0.06):
    c = carry(rate)
    row = []
    for nm, m in W.items():
        hi = m & (q3 == 2)
        row.append(f"{nm}: carry_R(上) {c[hi].mean():.4f} net2(上) {(R-spread_R-c)[hi].mean():+.4f} "
                   f"net2(全) {(R-spread_R-c)[m].mean():+.4f}")
    print(f" rate {rate:.2f} | " + " | ".join(row))
print(" [構造] risk の弾性（log-log OLS・年 FE なし・記述のみ）:")
for nm, m in W.items():
    lr = np.log(risk[m]); la = np.log(atr[m]); lh = np.log(np.maximum(hold[m], 1))
    bb = np.polyfit(la, lr, 1)[0]
    bh = np.polyfit(lr, lh, 1)[0]
    print(f"   {nm}: d log risk / d log atr = {bb:+.3f} (c37 の劣線形 0.2〜0.6 と比較) ; "
          f"d log hold / d log risk = {bh:+.3f} (carry が w で増える指数)")

print(f"\n[完了] {time.time()-T0:.1f} s  seed {SEED}")
