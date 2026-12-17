# -*- coding: utf-8 -*-
"""
[rf119b 反証レーン] 2026-12-17 — rf119a の続き。標的は同じ（c119 §9 の κ 主張）。
  B1  グリッド法医学 — 末尾桁の分布を年×月で割り、量子化汚染の区間を特定して除去し、κ の時代勾配が生き残るか
  B2  「独立再現」主張の検定 — κ は符号列の分散比 VR_sign そのものか（＝ cycle19 の VR(q) と同じ統計量か）
  B3  ★H119'（c119 §5 の決着条件・c119 が次サイクルに先送りしたもの）— κ を「窓の中央 |ΔP|（刻み倍率）」×「時代」で 2 元分解
      + 層別の帰無較正（c119 §1-4 の教訓: 層別そのものが機械項を作らないかを iid 符号合成で確認）
  B4  時代勾配の頑健性 — 年置換プラセボ・1 年抜き jackknife・2025 単年の CI・別の在外分割（奇偶年/3 分割/乱択）
  B5  時刻帯分解（c119 §8 の実験 3）— 過少分散は薄い時間帯に偏るか
読取り専用・発注ゼロ・MT5 非接続・新規 scan ゼロ・書込は AUREL_RESEARCH 配下のみ。
出力: data/rf119b_era_confound_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(911911)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


def build2(sym, N):
    """c119g と同じ窓割り。ただし price-space の |ΔP| も一緒に返す。"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); dp = np.diff(cl); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return (d[sel].reshape(W, N), td[sel].reshape(W, N), np.abs(dp[sel]).reshape(W, N),
            cl[1:][sel].reshape(W, N))


def kap(k, N):
    return float(np.var(k, ddof=1)) / (0.25 / N)


def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


say(f"# [rf119b] κ の「時代勾配」を壊しに行く（H119' を反証レーンが先に走らせる） — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

X, T, DP, CL = build2("XAU", 128)
k = (X > 0).mean(axis=1); N = 128
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
ys = [int(y) for y in sorted(set(yr.tolist())) if (yr == y).sum() >= 30]
ky = np.array([kap(k[yr == y], N) for y in ys])
oos = T[:, 0] >= T_SPLIT

# ================= B1: グリッド法医学 =================
say("## B1. グリッド法医学 — 末尾桁の分布（rf119a A16 の異常を特定する）")
say("")
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts0 = z["ts"].astype(np.int64); cl0 = z["close"].astype(float)
m1000 = np.rint(cl0 * 1000).astype(np.int64)
exact = np.abs(cl0 * 1000 - m1000) < 1e-6
yr0 = 2008 + np.searchsorted(YB, ts0, side="right") - 1
say("`close × 1000` が整数か（=0.001 グリッドか）と、整数の場合の末尾桁 mod 10 の分布。")
say("")
say("| 年 | ×1000 が整数の率 | mod10=0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | κ |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
B1 = {}
for i, y in enumerate(ys):
    m = yr0 == y
    ex = float(exact[m].mean())
    dg = np.bincount(m1000[m] % 10, minlength=10) / m.sum()
    B1[int(y)] = dict(exact_rate=ex, digits=dg.tolist())
    say(f"| {y} | {ex:.4f} | " + " | ".join(f"{v:.3f}" for v in dg) + f" | {ky[i]:.4f} |")
OUT["B1_digits"] = B1
say("")

# 2012 の 0.10 倍数汚染がいつ起きているか（月別）
say("### 2012 の粗グリッド汚染の時間局在（月別・`close` が 0.10 の倍数である率／一様なら 0.010）")
say("")
mo = np.array([time.gmtime(t).tm_mon for t in ts0[(yr0 >= 2011) & (yr0 <= 2013)]])
ss = (yr0 >= 2011) & (yr0 <= 2013)
yy = yr0[ss]; vv = m1000[ss]
rows = []
for y in (2011, 2012, 2013):
    r = []
    for mm in range(1, 13):
        sel = (yy == y) & (mo == mm)
        r.append(float((vv[sel] % 100 == 0).mean()) if sel.sum() > 0 else float("nan"))
    rows.append(r)
    say(f"| {y} | " + " | ".join(f"{v:.3f}" for v in r) + " |")
OUT["B1_month_2012"] = dict(years=[2011, 2012, 2013], rate_mult_of_0p10=rows)
say("")
say("（列 = 1〜12 月）")
say("")

# 汚染窓を落として κ を引き直す: 窓内の close のうち 0.10 倍数の率が 5% を超える窓を除去
frac10 = (np.rint(CL * 1000).astype(np.int64) % 100 == 0).mean(axis=1)
dirty = frac10 > 0.05
say(f"**汚染窓の定義** = 窓内 close の 5% 超が 0.10 の倍数（一様期待 1%）。該当 **{dirty.sum():,} / {len(k):,} 窓**"
    f"（在 {int(dirty[~oos].sum()):,} / 外 {int(dirty[oos].sum()):,}）。")
say("")
say("| 集合 | κ（全窓） | κ（汚染窓を除去） | 窓数 |")
say("|---|---|---|---|")
for nm, m in [("ALL", np.ones(len(k), bool)), ("IS 2010-19", ~oos), ("OOS 2020-26", oos)]:
    mc = m & ~dirty
    say(f"| {nm} | {kap(k[m], N):.4f} | **{kap(k[mc], N):.4f}** | {int(m.sum()):,} → {int(mc.sum()):,} |")
g_all = kap(k[oos], N) - kap(k[~oos], N)
g_cln = kap(k[oos & ~dirty], N) - kap(k[~oos & ~dirty], N)
say("")
say(f"**時代勾配 Δ(OOS−IS) = {g_all:+.4f}（全窓） → {g_cln:+.4f}（汚染除去後）＝ 勾配の "
    f"{100*(1-g_cln/g_all):.1f}% が量子化汚染の除去で消える/残る。**")
say(f"汚染窓だけの κ = {kap(k[dirty], N):.4f}（n={int(dirty.sum())}）／2012 の κ: 全 {kap(k[yr==2012], N):.4f} → "
    f"汚染除去 {kap(k[(yr==2012)&~dirty], N):.4f}（{int(((yr==2012)&~dirty).sum())} 窓）")
OUT["B1_clean"] = dict(n_dirty=int(dirty.sum()), gap_all=g_all, gap_clean=g_cln,
                       kappa_dirty=kap(k[dirty], N),
                       k2012=kap(k[yr == 2012], N), k2012_clean=kap(k[(yr == 2012) & ~dirty], N))
say("")

# ================= B2: 「独立再現」検定 =================
say("## B2. 「cycle19 の VR(q)<1 の独立再現」主張（c119 §4）の検定")
say("")
s = (X > 0).astype(np.float64)
v0 = float(s.var(ddof=0))
vr_sign = float(np.var(s.sum(axis=1), ddof=1)) / (N * v0)
vr_ret = float(np.var(X.sum(axis=1), ddof=1)) / (N * float(X.var(ddof=0)))
say(f"同じ窓・同じ n=128 で:")
say(f"- **符号列の分散比** `VR_sign(128) = Var(Σs)/(n·Var(s))` = **{vr_sign:.4f}**")
say(f"- **κ** = `Var(k+/n)/(1/(4n))` = **{kap(k, N):.4f}** ／ 恒等式 `κ = VR_sign × 4·Var(s)` = "
    f"**{vr_sign*4*v0:.4f}**（4·Var(s) = {4*v0:.5f}）")
say(f"- **収益率の分散比** `VR_ret(128)` = **{vr_ret:.4f}**")
say("")
say(f"⇒ κ と VR_sign の差 = **{abs(kap(k,N)-vr_sign):.5f}**。**κ は「符号列に当てた分散比」そのもの**"
    f"（4·Var(s)=1 への正規化を除いて同一）。cycle19 の VR(q) と **同じ統計量**であり、"
    f"**違うのはそれを当てる対象が `r` か `sign(r)` かだけ**。")
# 年別で両者が同じ動きをするか
vs_y = np.array([float(np.var(s[yr == y].sum(axis=1), ddof=1)) / (N * float(s[yr == y].var(ddof=0))) for y in ys])
vr_y = np.array([float(np.var(X[yr == y].sum(axis=1), ddof=1)) / (N * float(X[yr == y].var(ddof=0))) for y in ys])
say("")
say(f"年別（17 年）: κ_y vs VR_sign,y の Spearman = **{spearman(ky, vs_y):+.3f}**／"
    f"κ_y vs VR_ret,y の Spearman = **{spearman(ky, vr_y):+.3f}**。")
say(f"VR_ret: ALL {vr_ret:.4f} / IS {float(np.var(X[~oos].sum(axis=1),ddof=1))/(N*float(X[~oos].var(ddof=0))):.4f}"
    f" / OOS {float(np.var(X[oos].sum(axis=1),ddof=1))/(N*float(X[oos].var(ddof=0))):.4f}")
OUT["B2_identity"] = dict(vr_sign=vr_sign, kappa=kap(k, N), vr_ret=vr_ret, v0=v0,
                          sp_k_vrsign=spearman(ky, vs_y), sp_k_vrret=spearman(ky, vr_y),
                          vr_ret_IS=float(np.var(X[~oos].sum(axis=1), ddof=1)) / (N * float(X[~oos].var(ddof=0))),
                          vr_ret_OOS=float(np.var(X[oos].sum(axis=1), ddof=1)) / (N * float(X[oos].var(ddof=0))))
say("")

# ================= B3: H119' 2 元分解 =================
say("## B3. ★H119'（c119 §5 の決着条件）— κ を「窓の中央 |ΔP| ÷ 刻み」×「時代」で 2 元分解")
say("")
say("跳ね仮説: 過少分散は固定サイズの往復（スプレッド/刻み）が原因 ⇒ 窓の |ΔP| が大きいほど相対寄与が減り κ→1。"
    "時代勾配は「金価格が 4 倍になって |ΔP| が刻みの 310→2330 倍になった」ことの言い換えに過ぎない。")
say("")
med = np.median(DP, axis=1) / 0.001  # 刻み倍率
qs = np.quantile(med, [0.25, 0.5, 0.75])
tb = np.searchsorted(qs, med, side="right")   # 0..3
say(f"全体の中央 |ΔP| 四分位境界（tick 倍率）= {qs[0]:.0f} / {qs[1]:.0f} / {qs[2]:.0f}")
say("")
say("| |ΔP| 四分位 | 中央 tick 倍率 | κ ALL | κ IS | κ OOS | Δ(OOS−IS) | W(IS) | W(OOS) | プラセボ κ(iid 符号) |")
say("|---|---|---|---|---|---|---|---|---|")
pl = (rng.random(X.shape) < 0.5).mean(axis=1)   # 同じ窓構造・iid 公平コイン（層別の機械項検査）
B3 = {}
for q in range(4):
    m = tb == q
    ka = kap(k[m], N); ki = kap(k[m & ~oos], N); ko = kap(k[m & oos], N)
    pk = kap(pl[m], N)
    B3[f"q{q+1}"] = dict(med=float(np.median(med[m])), kappa=ka, IS=ki, OOS=ko, gap=ko - ki,
                         wis=int((m & ~oos).sum()), woos=int((m & oos).sum()), placebo=pk)
    say(f"| Q{q+1} | {np.median(med[m]):.0f} | **{ka:.4f}** | {ki:.4f} | {ko:.4f} | {ko-ki:+.4f} | "
        f"{int((m&~oos).sum()):,} | {int((m&oos).sum()):,} | {pk:.4f} |")
say("")
# 層内加重平均の時代差 vs 無条件の時代差
wgt = np.array([min(B3[f'q{q+1}']['wis'], B3[f'q{q+1}']['woos']) for q in range(4)], float)
wgt = wgt / wgt.sum()
within = float(np.dot(wgt, [B3[f'q{q+1}']['gap'] for q in range(4)]))
say(f"**無条件の時代差 = {g_all:+.4f} ／ |ΔP| 四分位の層内加重平均 = {within:+.4f} "
    f"（残存 {100*within/g_all:.1f}%）。**")
say(f"プラセボ（iid 符号）は 4 層とも κ ≈ 1（{min(B3[f'q{q+1}']['placebo'] for q in range(4)):.4f}〜"
    f"{max(B3[f'q{q+1}']['placebo'] for q in range(4)):.4f}）＝ **|ΔP| で層別すること自体は機械項を作らない**"
    f"（c119 §1-4 で記録統計が引っかかった罠はここでは効かない）。")
say("")
# 逆向き: tick 倍率を揃えた「同一帯」で年別 κ
say("### 刻み倍率を揃えた帯の中で年別 κ（帯 = 中央 |ΔP| が 250〜450 tick・全時代に存在する唯一の重なり帯）")
say("")
band = (med >= 250) & (med <= 450)
say("| 年 | W(帯内) | κ(帯内) | κ(全窓) |")
say("|---|---|---|---|")
bb = []
for i, y in enumerate(ys):
    m = band & (yr == y)
    if m.sum() < 30:
        say(f"| {y} | {int(m.sum())} | (<30 窓・不算) | {ky[i]:.4f} |"); bb.append(float("nan")); continue
    v = kap(k[m], N); bb.append(v)
    say(f"| {y} | {int(m.sum()):,} | **{v:.4f}** | {ky[i]:.4f} |")
bb = np.array(bb)
ok_ = ~np.isnan(bb)
say("")
say(f"帯内の年別 κ: 暦年との Spearman = **{spearman(np.array(ys,float)[ok_], bb[ok_]):+.3f}**"
    f"（全窓では {spearman(np.array(ys,float), ky):+.3f}）／帯内 IS 平均 {np.nanmean(bb[:10]):.4f} vs OOS 平均 {np.nanmean(bb[10:]):.4f}")
OUT["B3"] = dict(quartiles=B3, gap_uncond=g_all, gap_within=within, band_year=bb.tolist(),
                 sp_band=spearman(np.array(ys, float)[ok_], bb[ok_]), sp_all=spearman(np.array(ys, float), ky))
say("")

# ================= B4: 時代勾配の頑健性 =================
say("## B4. 時代勾配の頑健性（年置換プラセボ・jackknife・別分割・2025 単年）")
say("")
# (a) 年置換プラセボ: 年ラベルをシャッフルして Spearman(year, kappa) の帰無分布
sp_obs = spearman(np.array(ys, float), ky)
perm = np.array([spearman(rng.permutation(np.array(ys, float)), ky) for _ in range(20000)])
p_perm = float((np.abs(perm) >= abs(sp_obs)).mean())
say(f"(a) **年置換**: 観測 Spearman(暦年, κ_y) = **{sp_obs:+.3f}**、20,000 置換の両側 p = **{p_perm:.4f}**"
    f"（帰無分布 sd {perm.std():.3f}）。")
# (b) 1 年抜き jackknife（OOS−IS 勾配）
jk = []
for y in ys:
    m = yr != y
    jk.append(kap(k[m & oos], N) - kap(k[m & ~oos], N))
jk = np.array(jk)
say(f"(b) **1 年抜き jackknife**（Δ(OOS−IS)）: 観測 {g_all:+.4f}、17 通りの範囲 "
    f"**[{jk.min():+.4f}, {jk.max():+.4f}]**（最小 = {ys[int(np.argmin(jk))]} を抜いた時 / 最大 = {ys[int(np.argmax(jk))]}）。"
    f"**符号反転は {int((jk<=0).sum())}/17 通り。**")
# (c) 別分割
say("(c) **別の在外分割**:")
splits = {}
odd = np.isin(yr, [y for y in ys if y % 2 == 1])
splits["奇数年 vs 偶数年"] = (kap(k[~odd], N), kap(k[odd], N))
h1 = np.arange(len(k)) < len(k) // 2
splits["窓の前半 vs 後半"] = (kap(k[h1], N), kap(k[~h1], N))
t3 = np.array_split(np.array(ys), 3)
splits["3 分割 2010-15 / 2016-21 / 2022-26"] = tuple(kap(k[np.isin(yr, g)], N) for g in t3)
splits["在外の入替（2020-26 を在・2010-19 を外）"] = (kap(k[oos], N), kap(k[~oos], N))
for nm, v in splits.items():
    say(f"    - {nm}: " + " / ".join(f"{x:.4f}" for x in v) + f"（差 {v[-1]-v[0]:+.4f}）")
# 乱択プラセボ: 年をランダムに 10/7 に分けた時の |差| の分布
rd = []
for _ in range(5000):
    pick = rng.permutation(ys)[:10]
    m = np.isin(yr, pick)
    rd.append(kap(k[~m], N) - kap(k[m], N))
rd = np.array(rd)
say(f"    - **乱択プラセボ**（17 年を 10/7 にランダム分割・5,000 回）の |差| 分布: 中央 {np.median(np.abs(rd)):.4f}、"
    f"95% 分位 {np.quantile(np.abs(rd),0.95):.4f} ⇒ 実際の 2010-19 / 2020-26 分割の差 {g_all:+.4f} は "
    f"**上位 {100*(np.abs(rd)>=abs(g_all)).mean():.2f}%**。")
# (d) 2025 単年
k25 = k[yr == 2025]
b25 = np.array([kap(rng.choice(k25, size=len(k25), replace=True), N) for _ in range(4000)])
say(f"(d) **2025 単年**: κ = {kap(k25, N):.4f}（W={len(k25)}）、窓 bootstrap 4,000 の 90%CI = "
    f"**[{np.quantile(b25,0.05):.4f}, {np.quantile(b25,0.95):.4f}]**、P(κ>1) = {float((b25>1).mean()):.3f}。")
say(f"    2026（部分年・W={int((yr==2026).sum())}）= **{kap(k[yr==2026], N):.4f} < 1** ＝ "
    f"「2025 に消える」の次の年に戻っている。2020 = {kap(k[yr==2020], N):.4f} も 2018-19（0.874/0.871）より低く、単調ではない。")
OUT["B4"] = dict(sp_obs=sp_obs, p_perm=p_perm, jk=jk.tolist(), splits={k_: list(v) for k_, v in splits.items()},
                 placebo_split_p=float((np.abs(rd) >= abs(g_all)).mean()),
                 k2025=kap(k25, N), ci2025=[float(np.quantile(b25, 0.05)), float(np.quantile(b25, 0.95))],
                 p2025_gt1=float((b25 > 1).mean()), k2026=kap(k[yr == 2026], N))
say("")

# ================= B5: 時刻帯 =================
say("## B5. 時刻帯分解（c119 §8 の実験 3）— n=32")
say("")
X3, T3, DP3, _ = build2("XAU", 32)
k3 = (X3 > 0).mean(axis=1)
hh = np.array([time.gmtime(t).tm_hour for t in T3[:, 0]])
o3 = T3[:, 0] >= T_SPLIT
say("| UTC 時 | W | κ | κ IS | κ OOS | 中央 |ΔP|(tick) |")
say("|---|---|---|---|---|---|")
B5 = {}
for band_, hrs in [("00-05 アジア", range(0, 6)), ("06-11 欧州前", range(6, 12)),
                   ("12-17 欧米重複", range(12, 18)), ("18-23 米後半", range(18, 24))]:
    m = np.isin(hh, list(hrs))
    v = kap(k3[m], 32)
    B5[band_] = dict(W=int(m.sum()), kappa=v, IS=kap(k3[m & ~o3], 32), OOS=kap(k3[m & o3], 32),
                     med=float(np.median(DP3[m]) / 0.001))
    a = B5[band_]
    say(f"| {band_} | {a['W']:,} | **{v:.4f}** | {a['IS']:.4f} | {a['OOS']:.4f} | {a['med']:.0f} |")
OUT["B5_hour"] = B5
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・読取り専用。")
open(os.path.join(DATA, "rf119b_era_confound_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf119b_era_confound.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf119b_era_confound_result.md")
