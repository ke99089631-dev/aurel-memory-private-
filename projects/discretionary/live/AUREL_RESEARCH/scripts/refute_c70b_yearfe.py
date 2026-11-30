# -*- coding: utf-8 -*-
"""
[REFUTE c70b] 2026-11-30 反証レーン
標的 = 本日 07:10 の cycle70 §2(a)＋方法論候補 131
  「年 FE（within）回帰の帰無の中心は 0 でない。観測 β_within −132/−286 に対し帰無 −84/−218、
   4/4 非有意（p 0.135〜0.665・機械項 64〜143%）。よって『t −4.4』『年別 β 14/15 が負』は
   帰無を 0 に置いた誤りの産物。遡及適用の第 1 候補 = c41 の年別 γ × 年間リターン Spearman、
   c58/c62 の年別 α_y Spearman。」

標的の選定理由: c70 の主仮説は既に null（＝壊すものが無い）。生存している肯定形の主張は
  §2(a) の方法論的主張だけで、しかもこれは **既存 findings の読み方を遡及的に変える**（131）。
  誤っていれば正しい発見が誤って撤回される。レーン最大のレバレッジ。

== 事前固定（走る前に確定・このファイルが正本）==
c70b の帰無生成器は良く出来ている（z2 = z_fast(lc2) で**合成パスから z を再計算**しており、
年境界の水準は厳密に固定される）。よって「同一パス由来」という構造的欠陥は無い。攻撃面は別:

G1 再現: 独立実装（窓ごとの lstsq）で z と β_within を再計算。
   閾値 |Δβ_within| ≤ 1 bp（4/4 セル）、|Δz| ≤ 1e-8。
G2 帰無の再現: 自分の BL=21 帰無平均が c70b の −84（在 h=21）の ±3 MC se 以内。

T1 スケールの交絡: β = Cov/Var なので、帰無のパスが観測と違う 年内 sd(z) を持つなら
   観測と帰無の β は違う尺度で比べられている。観測 sd_within(z)=0.80 が帰無分布の
   [2.5%, 97.5%] の外なら交絡ありと判定し、尺度不変な ρ_within = corr(dz, dfw) を主判定に昇格。
T2 つまみ依存（帰無生成器の自由度）: 帰無の中心を
   BL ∈ {1,5,10,21,42,63,126} × 族 {F1 ブロック置換, F2 年内 iid 置換, F3 年別 sd 一致 Gauss,
   F4 年内 符号反転, F5 年内 循環シフト} で測る。
   在 h=21 の帰無平均の範囲が **33 bp（|観測 132| の 25%）** を超えるなら
   「機械項 64%」は測定ではなく**つまみの選択**。
T3 比の統計量（候補 128 を c70b 自身に当てる）: 機械項の割合 = 帰無平均/観測 の 95% CI。
   幅が 50pp を超えるなら headline の「64%」「143%」は判定に使えない。
   併せて 超過 = 観測 − 帰無平均 の CI を出し、何を排除できていないかを明示。
T4 検出力（候補 129 を c70b 自身に当てる）: 真の予測力を注入した合成データで
   c70b の規則（観測 < 帰無 2.5% 点）の棄却率を測る。
   注入は逐次シミュレーション d_{t+1} = eps_{t+1} + g·z_t（z_t は合成パスの回転 OLS 残差・
   eps は実リターンの年内ブロック置換）。g グリッドで実現 β を印字。
   **真の超過 ≈ −50 bp（在 h=21 の観測超過）で棄却率 < 0.50 なら「4/4 非有意」は無情報**。
T5 未検定の半分（本命）: c70 は「t −4.4」と「14/15 年が負」の**両方**を機械項と断じたが、
   c70b が帰無の中心を測ったのは β_within だけで、**年別 β の符号カウントは一度も測っていない**。
   同じ帰無で #(β_y<0)/15 の分布を出す。
   14 が帰無の 97.5% 点より上なら「14/15 は帰無を 0 に置いた誤りの産物」は**未確立＝broken**。
   判定: E[#neg] ≥ 12.5 なら c70 の主張は支持。≤ 10 かつ 14 > 97.5% 点なら broken。
T6 131 の遡及適用の妥当性: 同じ帰無で Spearman(β_y, 年間リターン) の中心を測る。
   |帰無平均| ≤ 0.15 かつ 0 が帰無の中央 50% に入るなら、
   「年別係数 × 年成績の Spearman 表」という**形**にはこの機構が効かない
   ⇒ 131 の遡及第 1 候補 ①c41 ②c58/c62 は**過剰一般化**。
   （注意: c41/c58 は別データ・別回帰。ここで検定できるのは統計量の**形**だけで、
    それ以上は主張しない。）
T7 脆さ: 年別の num/den 分解を保存して LOYO と別分割（別の在/外の切り方）を O(1) で回す。
   1 年抜きで p が 0.05 を跨ぐ／割合が 50pp 動くなら headline は 1 年の産物。
T8 衛生: c70b §2 は seed を 20261130 に再設定しているので、プール帰無 150 本は §1 の
   最初の 150 本と**同一のパス**（独立でない）。年群の n も印字（2 行年群は |ρ|=1 を注入する）。

判定規則（事前固定）:
  - c70b の**中核**（帰無の中心 ≠ 0 ⇒ t を 0 に対して読むのは誤り）が全族で保つなら中核は survived。
  - T5 が破れたら c70 本文の「14/15 も産物」は broken（中核とは別に記録）。
  - T2 が閾値超なら「64%」は broken。T4 が 0.50 未満なら「無情報」の主張は broken。
  - T6 が条件を満たせば 131 の遡及適用は narrowed（broken の一種）。
多重検定: 自分が出す p 値の族に BH q=0.10 を当てる。
コスト倍/レジーム: 本件は PnL を持たない方法論的帰無なので「コスト倍」は不適用。
  代替として T2（族/つまみ）と T7（別分割・LOYO）を頑健性の軸に当てる。

書き込みは AUREL_RESEARCH/ 配下のみ。発注なし・本番ファイル非編集・プロセス非接触。
"""
import os
import numpy as np
import pandas as pd

SEED = 20261130
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "data")
MAC = os.path.join(D, "macro")
OUT = []
EPOCH = pd.Timestamp("1970-01-01", tz="UTC")


def p(s=""):
    print(s)
    OUT.append(str(s))


def to_epoch_s(s):
    return ((s - EPOCH) // pd.Timedelta(seconds=1)).astype(np.int64)


# ---------------------------------------------------------------- data (c70b と同一)
g = pd.read_csv(os.path.join(MAC, "XAU_daily_er.csv")).dropna(subset=["lc"]).copy()
g["ts"] = g["ts_last"].astype(np.int64)
g["known"] = g["known"].astype(np.int64)
g["dt"] = pd.to_datetime(g["ts"], unit="s", utc=True)
g = g[g["dt"].dt.weekday <= 4].reset_index(drop=True)

yd = pd.read_csv(os.path.join(MAC, "DFII10.csv"))
yd.columns = ["date", "val"]
yd = yd[yd["val"] != "."].copy()
yd["val"] = yd["val"].astype(float)
yd["d"] = pd.to_datetime(yd["date"], utc=True)
yd["known"] = to_epoch_s(yd["d"] + pd.Timedelta(hours=22) + pd.Timedelta(days=1))
m = pd.merge_asof(g[["known", "dt", "lc"]].sort_values("known"),
                  yd[["known", "val"]].sort_values("known"),
                  on="known", direction="backward").dropna(subset=["val"]).reset_index(drop=True)
lc = m["lc"].to_numpy()
yv = m["val"].to_numpy()
yr = m["dt"].dt.year.to_numpy()
N = len(m)
W = 500
IS, OS = (yr <= 2020), (yr >= 2021)

p("# [REFUTE c70b] 年 FE 帰無（候補 131）を壊しにいく")
p("")
p("- 行 %d（%s〜%s）・W=%d・seed %d・numpy %s / pandas %s"
  % (N, m["dt"].iloc[0].date(), m["dt"].iloc[-1].date(), W, SEED, np.__version__, pd.__version__))


# ---------------------------------------------------------------- z (c70b と同じ高速版)
def rs(a, W):
    c = np.concatenate([[0.0], np.cumsum(a)])
    out = np.full(len(a), np.nan)
    out[W - 1:] = c[W:] - c[:len(a) - W + 1]
    return out


Sy = rs(yv, W)
Syy = rs(yv * yv, W)
det = W * Syy - Sy * Sy


def z_fast(lcv):
    S0 = rs(lcv, W)
    S1 = rs(yv * lcv, W)
    SYY = rs(lcv * lcv, W)
    b0 = (Syy * S0 - Sy * S1) / det
    b1 = (W * S1 - Sy * S0) / det
    rss = SYY - (b0 * S0 + b1 * S1)
    sd = np.sqrt(np.maximum(rss, 0) / (W - 2))
    e_last = lcv - (b0 + b1 * yv)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(sd > 0, e_last / sd, np.nan)


# G1: 独立実装（窓ごと lstsq・7 点に 1 つ）
def z_indep(lcv, ts):
    out = {}
    for t in ts:
        s = slice(t - W + 1, t + 1)
        X = np.column_stack([np.ones(W), yv[s]])
        b, *_ = np.linalg.lstsq(X, lcv[s], rcond=None)
        e = lcv[s] - X @ b
        sd = e.std(ddof=2)
        out[t] = e[-1] / sd if sd > 0 else np.nan
    return out


zf = z_fast(lc)
ts_chk = list(range(W - 1, N, 7))
zi = z_indep(lc, ts_chk)
g1z = max(abs(zf[t] - zi[t]) for t in ts_chk)
p("- **G1a** 独立実装 z（窓ごと lstsq・%d 点）vs 高速 z 最大差 %.2e（閾値 1e-8）→ %s"
  % (len(ts_chk), g1z, "一致" if g1z < 1e-8 else "不一致"))
assert g1z < 1e-8


# ---------------------------------------------------------------- 年別 num/den 分解
def decomp(zv, lcv, h, msk):
    """年ごとの (Σdz·dfw, Σdz², n) を返す。β_within(任意の年集合) = Σnum/Σden。"""
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lcv[h:] - lcv[:N - h]) * 1e4
    mm = msk & np.isfinite(zv) & np.isfinite(fwd)
    zz, ff, yy = zv[mm], fwd[mm], yr[mm]
    years = np.unique(yy)
    num = np.zeros(len(years))
    den = np.zeros(len(years))
    nn = np.zeros(len(years), int)
    ssf = np.zeros(len(years))
    for i, Y in enumerate(years):
        s = yy == Y
        dz = zz[s] - zz[s].mean()
        df = ff[s] - ff[s].mean()
        num[i] = dz @ df
        den[i] = dz @ dz
        ssf[i] = df @ df
        nn[i] = int(s.sum())
    return years, num, den, nn, ssf


def bw(num, den, sel=None):
    if sel is None:
        n_, d_ = num.sum(), den.sum()
    else:
        n_, d_ = num[sel].sum(), den[sel].sum()
    return n_ / d_ if d_ > 0 else np.nan


def rho_w(num, den, ssf, sel=None):
    sl = slice(None) if sel is None else sel
    n_ = num[sl].sum()
    d_ = den[sl].sum() * ssf[sl].sum()
    return n_ / np.sqrt(d_) if d_ > 0 else np.nan


CELLS = [(21, "在", IS), (21, "外", OS), (63, "在", IS), (63, "外", OS)]
PUB = {(21, "在"): -132.0, (21, "外"): -68.0, (63, "在"): -286.0, (63, "外"): -283.0}
PUB_NULL = {(21, "在"): -84.0, (21, "外"): -97.0, (63, "在"): -218.0, (63, "外"): -197.0}
PUB_SD = {(21, "在"): 41.0, (21, "外"): 60.0, (63, "在"): 93.0, (63, "外"): 136.0}
PUB_T = {(21, "在"): -4.41, (21, "外"): -1.50, (63, "在"): -4.51, (63, "外"): -4.15}

obs_dec = {}
p("")
p("## G1b 再現（観測 β_within）")
p("")
p("| h | 窓 | 私の β_within | c70b 公表 | 差 | 年群数 | 最小年群 n | ρ_within |")
p("|---|---|---|---|---|---|---|---|")
g1b = 0.0
for h, wn, msk in CELLS:
    years, num, den, nn, ssf = decomp(zf, lc, h, msk)
    obs_dec[(h, wn)] = (years, num, den, nn, ssf)
    b = bw(num, den)
    g1b = max(g1b, abs(b - PUB[(h, wn)]))
    p("| %d | %s | %+.1f | %+.0f | %.2f | %d | %d | %+.4f |"
      % (h, wn, b, PUB[(h, wn)], abs(b - PUB[(h, wn)]), len(years), nn.min(),
         rho_w(num, den, ssf)))
p("")
p("- **G1b** 4 セル最大差 %.2f bp（閾値 1.0）→ %s" % (g1b, "再現" if g1b <= 1.0 else "不一致"))

# T8 衛生: 年群の n と寄与
years_is, num_is, den_is, nn_is, ssf_is = obs_dec[(21, "在")]
sh = num_is / num_is.sum()
p("- **T8** 在 h=21 の年群 n: " + " / ".join("%d:%d" % (Y, n) for Y, n in zip(years_is, nn_is)))
p("  - 分子寄与の割合: " + " / ".join("%d:%+.0f%%" % (Y, 100 * s) for Y, s in zip(years_is, sh)))

# ---------------------------------------------------------------- 帰無生成器（5 族）
rng = np.random.default_rng(SEED)
dl = np.concatenate([[0.0], np.diff(lc)])
years_all = np.unique(yr)
yidx = {Y: np.where(yr == Y)[0] for Y in years_all}
ysd = {Y: dl[yidx[Y]].std() for Y in years_all}


def blocks_for(BL):
    return {Y: [yidx[Y][i:i + BL] for i in range(0, len(yidx[Y]), BL)] for Y in years_all}


def gen_path(fam, BL, blk, rg):
    """合成 lc を返す。F1 ブロック置換 / F2 年内 iid / F3 年別 sd 一致 Gauss /
       F4 年内 符号反転 / F5 年内 循環シフト"""
    d2 = dl.copy()
    for Y in years_all:
        idx = yidx[Y]
        if fam == "F1":
            bl = blk[Y]
            pick = rg.permutation(len(bl))
            d2[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
        elif fam == "F2":
            d2[idx] = rg.permutation(dl[idx])
        elif fam == "F3":
            d2[idx] = rg.normal(0.0, ysd[Y], len(idx))
        elif fam == "F4":
            d2[idx] = dl[idx] * rg.choice(np.array([-1.0, 1.0]), len(idx))
        elif fam == "F5":
            bl = blk[Y]
            k = int(rg.integers(len(bl)))
            order = list(range(k, len(bl))) + list(range(k))
            d2[idx] = dl[np.concatenate([bl[j] for j in order])][:len(idx)]
    return lc[0] + np.cumsum(d2)


def rank(a):
    o = np.argsort(np.argsort(a))
    return o.astype(float)


def spearman(a, b):
    ra, rb = rank(a), rank(b)
    ra -= ra.mean()
    rb -= rb.mean()
    dd = np.sqrt((ra @ ra) * (rb @ rb))
    return (ra @ rb) / dd if dd > 0 else np.nan


# 年間リターン（実データ・固定: c41 型の Spearman の相手）
yret_obs = {Y: dl[yidx[Y]].sum() * 1e4 for Y in years_all}

NSIM = 600
blk21 = blocks_for(21)
p("")
p("## T2 帰無生成器の自由度 — 帰無の中心は「測定」か「つまみ」か")
p("")
p("| 族/BL | 在 h=21 帰無平均 | sd | 在 h=63 | 外 h=21 | 外 h=63 | 在 sd_within(z) |")
p("|---|---|---|---|---|---|---|")

knob = {}
main_null = None
main_extra = None
for fam, BL in [("F1", 1), ("F1", 5), ("F1", 10), ("F1", 21), ("F1", 42), ("F1", 63),
                ("F1", 126), ("F2", 0), ("F3", 0), ("F4", 0), ("F5", 21)]:
    ns = NSIM if (fam == "F1" and BL == 21) else 300
    blk = blocks_for(BL) if BL > 0 else blk21
    rg = np.random.default_rng(SEED + 7 * BL + 101 * ord(fam[1]))
    acc = {k: np.empty(ns) for k in PUB}
    sdw = np.empty(ns)
    extra = dict(nyear_neg=np.empty(ns), spear=np.empty(ns), per_year=[],
                 num=[], den=[], ssf=[], rho=np.empty(ns))
    for s in range(ns):
        lc2 = gen_path(fam, BL, blk, rg)
        z2 = z_fast(lc2)
        for h, wn, msk in CELLS:
            yy2, n2, d2_, nn2, sf2 = decomp(z2, lc2, h, msk)
            acc[(h, wn)][s] = bw(n2, d2_)
            if h == 21 and wn == "在":
                sdw[s] = np.sqrt(d2_.sum() / nn2.sum())
                extra["rho"][s] = rho_w(n2, d2_, sf2)
                if fam == "F1" and BL == 21:
                    assert len(n2) == len(years_is) and np.array_equal(yy2, years_is)
                    extra["num"].append(n2)
                    extra["den"].append(d2_)
                    extra["ssf"].append(sf2)
        # T5/T6: 年別 β_y（h=21・全期間・c70 §3 と同じ n≥60 規則）
        yy2, n2, d2_, nn2, sf2 = decomp(z2, lc2, 21, np.ones(N, bool))
        ok = (nn2 >= 60) & (yy2 >= 2012)
        by = np.where(d2_[ok] > 0, n2[ok] / np.where(d2_[ok] > 0, d2_[ok], 1), np.nan)
        extra["nyear_neg"][s] = np.sum(by < 0)
        yrt = np.array([(lc2[yidx[Y][-1]] - lc2[yidx[Y][0]]) * 1e4 for Y in yy2[ok]])
        extra["spear"][s] = spearman(by, yrt)
        extra["per_year"].append(by)
    row = [fam + ("/%d" % BL if BL else "")]
    for k in [(21, "在"), (63, "在"), (21, "外"), (63, "外")]:
        a = acc[k][np.isfinite(acc[k])]
        if k == (21, "在"):
            row.append("%+.0f" % a.mean())
            row.append("%.0f" % a.std())
            knob[(fam, BL)] = a.mean()
        else:
            row.append("%+.0f" % a.mean())
    row.append("%.3f" % sdw.mean())
    p("| " + " | ".join(row) + " |")
    if fam == "F1" and BL == 21:
        main_null = acc
        main_extra = extra
        main_sdw = sdw

kv = np.array(list(knob.values()))
p("")
p("- 在 h=21 の帰無平均: 範囲 **%+.0f 〜 %+.0f（幅 %.0f bp）**・閾値 33 bp（|観測 132| の 25%%）→ **%s**"
  % (kv.min(), kv.max(), kv.max() - kv.min(),
     "つまみ依存" if (kv.max() - kv.min()) > 33 else "つまみに非依存"))
p("- **G2** 私の F1/BL=21 帰無平均 %+.1f vs c70b 公表 %+.0f（MC se %.1f・±3se → %s）"
  % (main_null[(21, "在")].mean(), PUB_NULL[(21, "在")],
     main_null[(21, "在")].std() / np.sqrt(NSIM),
     "一致" if abs(main_null[(21, "在")].mean() - PUB_NULL[(21, "在")]) <
     3 * main_null[(21, "在")].std() / np.sqrt(NSIM) + 1 else "不一致"))

# ---------------------------------------------------------------- T1 スケール交絡
obs_sdw = np.sqrt(den_is.sum() / nn_is.sum())
pct = 100 * np.mean(main_sdw <= obs_sdw)
p("")
p("## T1 スケールの交絡（β = Cov/Var なので帰無と観測の 年内 sd(z) が違えば尺度が違う）")
p("")
p("- 観測 年内 sd(z) = **%.3f**・帰無（F1/21）平均 %.3f [2.5%% %.3f, 97.5%% %.3f]・観測の百分位 **%.1f%%**"
  % (obs_sdw, main_sdw.mean(), np.percentile(main_sdw, 2.5), np.percentile(main_sdw, 97.5), pct))
conf = (pct < 2.5) or (pct > 97.5)
p("- → %s" % ("**交絡あり**: 尺度不変な ρ_within を主判定に昇格" if conf else "交絡なし（β の比較は同一尺度）"))
obs_rho = rho_w(num_is, den_is, ssf_is)
nr = main_extra["rho"][np.isfinite(main_extra["rho"])]
p("- 参考 ρ_within: 観測 **%+.4f**・帰無 平均 %+.4f・sd %.4f・2.5%% 点 %+.4f・片側 p **%.3f**"
  % (obs_rho, nr.mean(), nr.std(), np.percentile(nr, 2.5), float(np.mean(nr <= obs_rho))))

# ---------------------------------------------------------------- T3 比の CI
p("")
p("## T3 「機械項が占める割合」の CI（候補 128 を c70b 自身に当てる）")
p("")
p("| h | 窓 | 観測 | 公表 se(obs) | 帰無平均 | 割合 点推定 | 割合 95% CI | 超過(obs−null) 95% CI |")
p("|---|---|---|---|---|---|---|---|")
rg3 = np.random.default_rng(SEED + 3)
for h, wn, msk in CELLS:
    o = bw(*obs_dec[(h, wn)][1:3])
    se_o = abs(PUB[(h, wn)] / PUB_T[(h, wn)])
    nmean = main_null[(h, wn)].mean()
    nse = main_null[(h, wn)].std() / np.sqrt(NSIM)
    nsd = main_null[(h, wn)].std()
    od = rg3.normal(o, se_o, 200000)
    nd = rg3.normal(nmean, nse, 200000)
    share = 100 * nd / od
    share = share[np.abs(od) > 0.15 * abs(o)]  # 分母 ≈ 0 を落とす（残した件数も印字）
    ex_sd = np.sqrt(se_o ** 2 + nse ** 2)
    ex_sd2 = np.sqrt(nsd ** 2 + nse ** 2)
    p("| %d | %s | %+.0f | %.1f | %+.0f | %.0f%% | [%.0f%%, %.0f%%] | [%+.0f, %+.0f] (boot se) / [%+.0f, %+.0f] (帰無 sd) |"
      % (h, wn, o, se_o, nmean, 100 * nmean / o,
         np.percentile(share, 2.5), np.percentile(share, 97.5),
         (o - nmean) - 1.96 * ex_sd, (o - nmean) + 1.96 * ex_sd,
         (o - nmean) - 1.96 * ex_sd2, (o - nmean) + 1.96 * ex_sd2))

# ---------------------------------------------------------------- T5 / T6 未検定の半分
p("")
p("## T5 **c70b が一度も測っていない半分**: 年別 β の符号カウント 14/15 の帰無")
p("")
yy_o, n_o, d_o, nn_o, sf_o = decomp(zf, lc, 21, np.ones(N, bool))
ok_o = (nn_o >= 60) & (yy_o >= 2012)
by_o = n_o[ok_o] / d_o[ok_o]
cnt_o = int(np.sum(by_o < 0))
nneg = main_extra["nyear_neg"]
p("- 観測: 年別 β<0 は **%d/%d** 年（c70 §3 公表 14/15）・β_y = " % (cnt_o, ok_o.sum())
  + " ".join("%d %+.0f" % (Y, b) for Y, b in zip(yy_o[ok_o], by_o)))
p("- 帰無（F1/21・%d 本）: 平均 **%.2f/%d**・sd %.2f・2.5%% 点 %.0f・97.5%% 点 %.0f・片側 p(≥観測) **%.4f**"
  % (NSIM, nneg.mean(), ok_o.sum(), nneg.std(),
     np.percentile(nneg, 2.5), np.percentile(nneg, 97.5), float(np.mean(nneg >= cnt_o))))
t5_broken = (nneg.mean() <= 10.0) and (cnt_o > np.percentile(nneg, 97.5))
t5_support = nneg.mean() >= 12.5
p("- → **%s**" % ("c70 の「14/15 も帰無を 0 に置いた産物」は**未確立 = broken**" if t5_broken
                 else ("c70 の主張を支持（帰無が 14/15 をほぼ再現）" if t5_support
                       else "中間（どちらの事前固定条件も満たさない = inconclusive）")))

p("")
p("## T6 131 の遡及適用（c41 の年別 γ × 年間リターン Spearman 型）の帰無の中心")
p("")
yrt_o = np.array([yret_obs[Y] for Y in yy_o[ok_o]])
sp_o = spearman(by_o, yrt_o)
sp = main_extra["spear"][np.isfinite(main_extra["spear"])]
p("- 観測 Spearman(β_y, 年間リターン) = **%+.3f**（n=%d 年）" % (sp_o, ok_o.sum()))
p("- 帰無: 平均 **%+.3f**・sd %.3f・中央 50%% [%+.3f, %+.3f]・95%% [%+.3f, %+.3f]"
  % (sp.mean(), sp.std(), np.percentile(sp, 25), np.percentile(sp, 75),
     np.percentile(sp, 2.5), np.percentile(sp, 97.5)))
t6_narrow = (abs(sp.mean()) <= 0.15) and (np.percentile(sp, 25) <= 0 <= np.percentile(sp, 75))
p("- → **%s**" % ("131 の遡及第 1 候補（Spearman 表）は**過剰一般化 = narrowed**"
                 if t6_narrow else "Spearman 表にも機構が効く（131 の遡及適用は支持）"))

# ---------------------------------------------------------------- T7 LOYO / 別分割
p("")
p("## T7 脆さ（LOYO・別分割）— 在 h=21")
p("")
nmat = np.array(main_extra["num"])
dmat = np.array(main_extra["den"])
p("| 落とす年 | 観測 β_within | 帰無平均 | 片側 p | 割合 |")
p("|---|---|---|---|---|")
loyo_p, loyo_sh = [], []
for i, Y in enumerate(years_is):
    sel = np.arange(len(years_is)) != i
    o = num_is[sel].sum() / den_is[sel].sum()
    nn_ = nmat[:, sel].sum(1) / dmat[:, sel].sum(1)
    pv = float(np.mean(nn_ <= o))
    loyo_p.append(pv)
    loyo_sh.append(100 * nn_.mean() / o)
    p("| %d | %+.0f | %+.0f | %.3f | %.0f%% |" % (Y, o, nn_.mean(), pv, 100 * nn_.mean() / o))
p("")
p("- LOYO の p 範囲 **%.3f〜%.3f**・割合範囲 **%.0f%%〜%.0f%%**（幅 %.0f pp）"
  % (min(loyo_p), max(loyo_p), min(loyo_sh), max(loyo_sh), max(loyo_sh) - min(loyo_sh)))

p("")
p("### 別分割（在/外 の切り方を変える）")
p("")
p("| 分割 | 年 | 観測 β_within | 帰無平均 | 帰無 sd | 片側 p | 割合 |")
p("|---|---|---|---|---|---|---|")
alt = [("A 前半 2012-16", (years_is >= 2012) & (years_is <= 2016)),
       ("A 後半 2017-20", (years_is >= 2017) & (years_is <= 2020)),
       ("B 偶数年", (years_is % 2 == 0)),
       ("B 奇数年", (years_is % 2 == 1))]
for lab, sel in alt:
    if sel.sum() == 0:
        continue
    o = num_is[sel].sum() / den_is[sel].sum()
    nn_ = nmat[:, sel].sum(1) / dmat[:, sel].sum(1)
    p("| %s | %d | %+.0f | %+.0f | %.0f | %.3f | %.0f%% |"
      % (lab, sel.sum(), o, nn_.mean(), nn_.std(), float(np.mean(nn_ <= o)),
         100 * nn_.mean() / o))

# ---------------------------------------------------------------- T4 検出力
p("")
p("## T4 c70b の規則の**検出力**（候補 129 を c70b 自身に当てる）")
p("")
p("注入 d_{t+1} = eps_{t+1} + g·z_t（z_t は合成パスの W=500 回転 OLS 残差/sd・")
p("eps は実リターンの年内ブロック置換 BL=21）。g=0 は c70b の帰無と同一構成。")
p("")


def sim_feedback(gcoef, rg, blk):
    """逐次: z_t を合成パスから O(1) で更新しつつ d_{t+1} = eps_{t+1} + g·z_t"""
    eps = np.empty(N)
    e0 = dl.copy()
    for Y in years_all:
        idx = yidx[Y]
        bl = blk[Y]
        pick = rg.permutation(len(bl))
        e0[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
    eps[:] = e0
    x = np.empty(N)
    x[0] = lc[0] + eps[0]
    # 走る前に W-1 本は eps のみ
    for t in range(1, min(W, N)):
        x[t] = x[t - 1] + eps[t]
    # running sums over window [t-W+1, t]
    S0 = x[0:W].sum()
    S1 = (yv[0:W] * x[0:W]).sum()
    SL = (x[0:W] ** 2).sum()
    for t in range(W - 1, N - 1):
        dd = det[t]
        b0 = (Syy[t] * S0 - Sy[t] * S1) / dd
        b1 = (W * S1 - Sy[t] * S0) / dd
        rssv = SL - (b0 * S0 + b1 * S1)
        sdv = np.sqrt(rssv / (W - 2)) if rssv > 0 else 0.0
        zt = (x[t] - b0 - b1 * yv[t]) / sdv if sdv > 0 else 0.0
        x[t + 1] = x[t] + eps[t + 1] + gcoef * zt
        if t + 1 >= W:
            o_ = t + 1 - W + 1
            S0 += x[t + 1] - x[o_ - 1]
            S1 += yv[t + 1] * x[t + 1] - yv[o_ - 1] * x[o_ - 1]
            SL += x[t + 1] ** 2 - x[o_ - 1] ** 2
    return x


GG = [0.0, -1.0e-4, -3.0e-4, -6.0e-4, -1.2e-3]
NP_ = 200
ref = None
p("| g | 実現 β_within 平均 | 実現 β_pool 平均 | 真の超過(対 g=0) | 棄却率（c70b 規則） | 「主因は機械項」と誤判定する率 |")
p("|---|---|---|---|---|---|")
pw_rows = []
for gc in GG:
    rgp = np.random.default_rng(SEED + 991 + int(abs(gc) * 1e7))
    bws = np.empty(NP_)
    bps = np.empty(NP_)
    for s in range(NP_):
        x = sim_feedback(gc, rgp, blk21)
        z2 = z_fast(x)
        yy2, n2, d2_, nn2, sf2 = decomp(z2, x, 21, IS)
        bws[s] = bw(n2, d2_)
        fwd = np.full(N, np.nan)
        fwd[:N - 21] = (x[21:] - x[:N - 21]) * 1e4
        mm = IS & np.isfinite(z2) & np.isfinite(fwd)
        X = np.column_stack([np.ones(mm.sum()), z2[mm]])
        bb, *_ = np.linalg.lstsq(X, fwd[mm], rcond=None)
        bps[s] = bb[1]
    if ref is None:
        ref = bws.copy()
        ref_mean = bws.mean()
        crit = np.percentile(main_null[(21, "在")], 2.5)
    rej = float(np.mean(bws <= crit))
    # 「主因は機械項」= 帰無平均 / 観測 > 50%
    mis = float(np.mean(np.abs(main_null[(21, "在")].mean() / bws) > 0.5))
    pw_rows.append((gc, bws.mean(), bps.mean(), bws.mean() - ref_mean, rej, mis))
    p("| %.1e | %+.0f | %+.0f | %+.0f | **%.3f** | %.3f |"
      % (gc, bws.mean(), bps.mean(), bws.mean() - ref_mean, rej, mis))

p("")
p("- c70b 規則の臨界値（帰無 2.5%% 点）= %+.0f bp・g=0 の棄却率（size）= **%.3f**（名目 0.025）"
  % (crit, pw_rows[0][4]))
# 観測超過に最も近い g の検出力
obs_excess = bw(num_is, den_is) - main_null[(21, "在")].mean()
cand = min(pw_rows[1:], key=lambda r: abs(r[3] - obs_excess))
p("- 観測の超過 **%+.0f bp** に最も近い注入（g=%.1e・実現超過 %+.0f）の検出力 = **%.3f**"
  % (obs_excess, cand[0], cand[3], cand[4]))
p("- → %s" % ("**「4/4 非有意」は無情報 = broken**（観測規模の真の効果を検出できない）"
             if cand[4] < 0.50 else "規則は観測規模の効果を検出できる（非有意は情報を持つ）"))

# ---------------------------------------------------------------- BH
p("")
p("## 多重検定（自分が出した p 値の族・BH q=0.10）")
fam_p = [("T1 ρ_within", float(np.mean(nr <= obs_rho))),
         ("T5 年別符号カウント", float(np.mean(nneg >= cnt_o))),
         ("T7 LOYO 最小 p", min(loyo_p))]
ps = sorted(fam_p, key=lambda x: x[1])
mq = len(ps)
p("")
p("| 検定 | p | BH 閾値 (q=0.10) | 通過 |")
p("|---|---|---|---|")
for i, (nm, pv) in enumerate(ps, 1):
    thr = 0.10 * i / mq
    p("| %s | %.4f | %.4f | %s |" % (nm, pv, thr, "○" if pv <= thr else "×"))

res = os.path.join(D, "refute_c70b_yearfe.md")
with open(res, "w", encoding="utf-8") as f:
    f.write("\n".join(OUT) + "\n")
print("\n[written] %s" % res)
