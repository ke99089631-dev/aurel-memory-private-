# -*- coding: utf-8 -*-
"""
cycle70 (2026-11-30) AURELIAN 研究レーン
【探索】金の「実質金利アンカー」からの乖離は多週リターンを予測するか
         （水準の不均衡＝誤差修正・cointegration 型。§8 に行が無い＝未検証領域）

== 事前固定（憲章 5 条・走る前に確定・このファイルが正本）==
仮説（経済機構）: 金は配当の無い実物資産で、保有の機会費用は「実質金利」。
  Barsky–Summers 1988（Gibson's paradox）・Erb–Harvey 2013 の線。
  → log P と 10y 実質金利 y には長期の負の関係があり、
    価格が「実質金利から見て割高（割安）」に乖離した分 z は、以後の多週リターンで戻る。
  なぜ消えないか: 金スポットと実質金利の間に cash-and-carry の裁定経路が無い
    （TIPS を売って金を買う取引は資金制約・ベーシスリスク・ヘッジ期間リスクを負う）
    → 乖離は数か月残り得る。
  何が起これば成立しない: b（感応度）が不安定でアンカー自体が動く／
    z が結局「金自身の長期反転」の別名である（＝下の B1 で潰す）。

予測方向: β < 0（z が高い=割高 → その後のリターンは低い）。

データ（今あるものだけ・取得なし）:
  - data/macro/XAU_daily_er.csv（擬似日次 log close lc・既知時刻 known・DATA_MAP §1 の規約）
  - data/macro/DFII10.csv（FRED 10y 実質金利・§6・2003+）
  - data/refute_c4_scan_paths_2010_2026.json（ゲート ㉛ 用・19404 本）
  利用可能時刻の規則（§6 結合規則の保守版）: FRED 日付 D の値は D の 22:00 UTC + 24h
  以降にのみ使う（NY 17:00 ET 確定に 1 日の余裕）。merge_asof backward。

主セル（事前固定）:
  M1: r_fwd(21) = α + β·z_EC  （z_EC = 直近 W=500 営業日の lc on [1,y] 回転 OLS 残差 / 残差sd）
  M2: r_fwd(63) = α + β·z_EC
  在 = 最初の有効日〜2020-12-31 ／ 外 = 2021-01-01〜2026-06-30（レーン規約）
  推論: HAC NW(lag=1.5h) と 非重複ブロック bootstrap（block=h, B=2000）の両方。
        判定は **ブロック bootstrap の t**（重複窓で NW も楽観になり得る）。
  MDE = 2·se_block。

合否基準:
  PASS = 在で β<0 ∧ |t_block|≥2 ∧ **B1 統制後も** β_EC<0 ∧ |t|≥2
         → そのうえで 外 同符号 ∧ |t_block|≥1.5 で「再現」と呼ぶ。
  それ以外は null（MDE を併記）。

単純ベースライン（憲章 5 条・これが本当の対抗仮説）:
  B1: z_own = 同じ W=500 の「定数のみ」回転 OLS 残差/sd ＝ 金自身の水準からの乖離。
      z_EC は z_own と高相関になるはず。z_EC が B1 を超えないなら
      「実質金利アンカー」は何も足していない（＝長期反転の別名）。
  B2(プラセボ): y を 3 年（756 営業日）過去にずらした偽アンカー y_plc で同じ z を作る。
      偽アンカーで同じ β が出るなら、効果は y の情報ではない。

ゲート ㉛（本番 scan への接続・在のみ）:
  期待方向 d = −sign(z_EC)。aligned = side が d と一致。Δμ = μ(aligned) − μ(against)。
  |Δμ| < MDE なら不通過（外は走らせない）。

衛生（印字を必須にする）:
  - 行数・期間・曜日分布・週末行の除去・staleness 分布（㉔/⑩）
  - 二値状態の少数側件数（方法論候補 112）
  - 非重複ブロック数（有効 n）・β の年別符号
  - 残差 DF t（単位根の近さ）＝ cointegration の弱さを隠さない
"""
import json
import os
import sys
import numpy as np
import pandas as pd

np.random.seed(20261130)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "data")
MAC = os.path.join(D, "macro")
OUT = []


def p(s=""):
    print(s)
    OUT.append(str(s))


# ---------------------------------------------------------------- 1. load gold daily
g = pd.read_csv(os.path.join(MAC, "XAU_daily_er.csv"))
g = g.dropna(subset=["lc"]).copy()
g["ts"] = g["ts_last"].astype(np.int64)
g["known"] = g["known"].astype(np.int64)
g["dt"] = pd.to_datetime(g["ts"], unit="s", utc=True)
g["wd"] = g["dt"].dt.weekday  # Mon=0
n_all = len(g)
wd_all = g["wd"].value_counts().sort_index().to_dict()
g = g[g["wd"] <= 4].reset_index(drop=True)  # 土(5)日(6) の擬似日終値は flat/薄い → 落とす
p("# c70 金の実質金利アンカー（誤差修正）— 多週リターンの予測可能性")
p("")
p("## 0. データ衛生")
p("- XAU_daily_er.csv 全行 %d（曜日分布 %s）→ 月〜金 終値のみ %d 行" % (n_all, wd_all, len(g)))
p("- 期間 %s 〜 %s（終値時刻 UTC）" % (g["dt"].iloc[0].strftime("%Y-%m-%d %H:%M"),
                                   g["dt"].iloc[-1].strftime("%Y-%m-%d %H:%M")))

# ---------------------------------------------------------------- 2. load DFII10
y = pd.read_csv(os.path.join(MAC, "DFII10.csv"))
y.columns = ["date", "val"]
y = y[y["val"] != "."].copy()
y["val"] = y["val"].astype(float)
y["d"] = pd.to_datetime(y["date"], utc=True)
# 利用可能時刻 = 当日 22:00 UTC + 24h（保守）
# 衛生（pandas 3.0 の罠・下の §0 参照）: datetime の .astype(np.int64) は **マイクロ秒**を返す
# （pandas 2 は ナノ秒）→ レーン既存の「// 10**9」は全行を最後の 1 行に潰す。
# バージョン非依存の epoch 秒変換だけを使う。
EPOCH = pd.Timestamp("1970-01-01", tz="UTC")


def to_epoch_s(s):
    return ((s - EPOCH) // pd.Timedelta(seconds=1)).astype(np.int64)


y["ts_avail"] = to_epoch_s(y["d"] + pd.Timedelta(hours=22) + pd.Timedelta(days=1))
y["ts_obs"] = to_epoch_s(y["d"])
y = y[["d", "val", "ts_avail", "ts_obs"]].sort_values("ts_avail").reset_index(drop=True)
p("- DFII10 有効行 %d（%s 〜 %s・水準 %.2f〜%.2f%%）"
  % (len(y), y["d"].iloc[0].date(), y["d"].iloc[-1].date(), y["val"].min(), y["val"].max()))

m = pd.merge_asof(g[["ts", "known", "dt", "lc"]].sort_values("known"),
                  y.rename(columns={"ts_avail": "known"}).sort_values("known"),
                  on="known", direction="backward")
m = m.dropna(subset=["val"]).reset_index(drop=True)
m["stale_d"] = (m["known"] - m["ts_obs"]) / 86400.0
p("- 結合後 %d 行（%s 〜 %s）・staleness 日 中央値 %.1f / p90 %.1f / max %.1f"
  % (len(m), m["dt"].iloc[0].date(), m["dt"].iloc[-1].date(),
     m["stale_d"].median(), m["stale_d"].quantile(.9), m["stale_d"].max()))
p("- y の異なる値 %d・sd %.3f・staleness ≤ 7 日 %.3f（**結合 assert**: いずれかが潰れていたら"
  " pandas 3 の単位の罠を疑う）" % (m["val"].nunique(), m["val"].std(),
                                   float((m["stale_d"] <= 7).mean())))
assert m["val"].nunique() > 100 and m["val"].std() > 0.3 and m["stale_d"].max() < 12, \
    "merge_asof が潰れている（y が定数化 / staleness 異常）"

lc = m["lc"].to_numpy()
yv = m["val"].to_numpy()
dtv = m["dt"].to_numpy()
N = len(m)

# ---------------------------------------------------------------- 3. rolling residuals
W = 500


def rolling_resid(lc, x, W):
    """直近 W 本（t を含む・未来なし）の OLS 残差を sd で標準化。x=None なら定数のみ。"""
    z = np.full(len(lc), np.nan)
    b1 = np.full(len(lc), np.nan)
    for t in range(W - 1, len(lc)):
        s = slice(t - W + 1, t + 1)
        Y = lc[s]
        if x is None:
            X = np.ones((W, 1))
        else:
            xs = x[s]
            if not np.isfinite(xs).all():
                continue
            X = np.column_stack([np.ones(W), xs])
        beta, *_ = np.linalg.lstsq(X, Y, rcond=None)
        e = Y - X @ beta
        sd = e.std(ddof=X.shape[1])
        if sd <= 0:
            continue
        z[t] = e[-1] / sd
        if x is not None:
            b1[t] = beta[1]
    return z, b1


z_ec, b_roll = rolling_resid(lc, yv, W)
z_own, _ = rolling_resid(lc, None, W)
# プラセボ: y を 756 営業日（≈3 年）過去にずらした偽アンカー
SH = 756
y_plc = np.full(N, np.nan)
y_plc[SH:] = yv[:N - SH]
z_plc, _ = rolling_resid(lc, y_plc, W)

ok = np.isfinite(z_ec)
p("- z_EC 有効 %d 行（W=%d・最初 %s）・ρ(z_EC, z_own) = %.3f"
  % (ok.sum(), W, pd.Timestamp(dtv[np.argmax(ok)]).date(),
     np.corrcoef(z_ec[ok], z_own[ok])[0, 1]))
p("- 回転 b（lc on y の傾き）: 負の割合 %.3f・中央値 %.4f・2010-20 %.4f / 2021+ %.4f"
  % (np.nanmean(b_roll[ok] < 0), np.nanmedian(b_roll[ok]),
     np.nanmedian(b_roll[ok & (m["dt"].dt.year <= 2020).to_numpy()]),
     np.nanmedian(b_roll[ok & (m["dt"].dt.year >= 2021).to_numpy()])))

# 残差の単位根の近さ（DF t・AR(1) on 全期間残差・記述）
be, *_ = np.linalg.lstsq(np.column_stack([np.ones(N), yv]), lc, rcond=None)
res_full = lc - np.column_stack([np.ones(N), yv]) @ be
dr = np.diff(res_full)
rl = res_full[:-1]
Xd = np.column_stack([np.ones(len(dr)), rl])
bd, *_ = np.linalg.lstsq(Xd, dr, rcond=None)
ed = dr - Xd @ bd
s2 = ed @ ed / (len(dr) - 2)
V = s2 * np.linalg.inv(Xd.T @ Xd)
df_t = bd[1] / np.sqrt(V[1, 1])
p("- 全期間 OLS b = %.4f（log価格/%%）・残差の DF t = %.2f（臨界 ≈ −3.4 で単位根棄却）"
  % (be[1], df_t))

# ---------------------------------------------------------------- 4. inference tools
def ols_hac(Xc, Yc, L):
    beta, *_ = np.linalg.lstsq(Xc, Yc, rcond=None)
    e = Yc - Xc @ beta
    n, k = Xc.shape
    XtXi = np.linalg.inv(Xc.T @ Xc)
    S = np.zeros((k, k))
    Xe = Xc * e[:, None]
    for l in range(0, L + 1):
        w = 1.0 if l == 0 else 1.0 - l / (L + 1.0)
        G = Xe[l:].T @ Xe[:n - l]
        S += w * (G if l == 0 else G + G.T)
    Vb = XtXi @ S @ XtXi
    return beta, np.sqrt(np.diag(Vb)), e


def block_boot_beta(Xc, Yc, h, B=2000):
    n = Xc.shape[0]
    nb = n // h
    if nb < 4:
        return np.nan, 0
    idx = [np.arange(i * h, (i + 1) * h) for i in range(nb)]
    out = np.empty(B)
    for b in range(B):
        pick = np.random.randint(0, nb, nb)
        ii = np.concatenate([idx[j] for j in pick])
        try:
            bb, *_ = np.linalg.lstsq(Xc[ii], Yc[ii], rcond=None)
            out[b] = bb[1]
        except Exception:
            out[b] = np.nan
    return np.nanstd(out), nb


def cell(zv, h, mask, label, extra=None, B=2000):
    """r_fwd(h) = a + b z (+ extra). bp 単位。"""
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lc[h:] - lc[:N - h]) * 1e4
    mm = mask & np.isfinite(zv) & np.isfinite(fwd)
    if extra is not None:
        mm = mm & np.isfinite(extra)
    Yc = fwd[mm]
    cols = [np.ones(mm.sum()), zv[mm]]
    if extra is not None:
        cols.append(extra[mm])
    Xc = np.column_stack(cols)
    L = int(1.5 * h)
    beta, se_hac, _ = ols_hac(Xc, Yc, L)
    se_b, nb = block_boot_beta(Xc, Yc, h, B)
    t_hac = beta[1] / se_hac[1]
    t_b = beta[1] / se_b if se_b and np.isfinite(se_b) else np.nan
    row = dict(label=label, h=h, n=int(mm.sum()), nb=nb, beta=beta[1],
               se_hac=se_hac[1], t_hac=t_hac, se_b=se_b, t_b=t_b, mde=2 * se_b,
               beta_extra=(beta[2] if extra is not None else np.nan))
    return row, mm


yr = m["dt"].dt.year.to_numpy()
IS = (yr <= 2020)
OS = (yr >= 2021)

p("")
p("## 1. 主セル M1/M2（r_fwd on z_EC）と単純ベースライン B1・プラセボ B2")
p("")
p("| セル | h | 窓 | n | 独立block | β (bp/1sd) | NW t | boot se | **boot t** | MDE(2se) |")
p("|---|---|---|---|---|---|---|---|---|---|")
rows = []
for h in (21, 63):
    for wname, msk in (("在 2010-20", IS), ("外 2021-26H1", OS)):
        for zl, zz in (("z_EC", z_ec), ("B1 z_own", z_own), ("B2 z_plc", z_plc)):
            r, _ = cell(zz, h, msk, "%s %s" % (zl, wname))
            rows.append(r)
            p("| %s | %d | %s | %d | %d | %+.1f | %+.2f | %.1f | **%+.2f** | %.1f |"
              % (zl, h, wname, r["n"], r["nb"], r["beta"], r["t_hac"],
                 r["se_b"], r["t_b"], r["mde"]))

p("")
p("## 2. 増分（B1 統制後の z_EC）= 「実質金利アンカー」が長期反転に足すもの")
p("")
p("| h | 窓 | β_zEC\\|z_own | NW t | boot t | β_zown\\|zEC |")
p("|---|---|---|---|---|---|")
inc = []
for h in (21, 63):
    for wname, msk in (("在 2010-20", IS), ("外 2021-26H1", OS)):
        r, _ = cell(z_ec, h, msk, "inc %s" % wname, extra=z_own)
        inc.append((h, wname, r))
        p("| %d | %s | %+.1f | %+.2f | %+.2f | %+.1f |"
          % (h, wname, r["beta"], r["t_hac"], r["t_b"], r["beta_extra"]))

# 年別 β（記述・h=21）
p("")
p("## 3. 年別 β（h=21・z_EC・記述）")
ys, bs = [], []
for Y in range(2012, 2027):
    msk = (yr == Y)
    if msk.sum() < 60:
        continue
    r, _ = cell(z_ec, 21, msk, str(Y), B=200)
    ys.append(Y)
    bs.append(r["beta"])
p("- " + " / ".join("%d %+.0f" % (a, b) for a, b in zip(ys, bs)))
p("- β<0 の年 %d/%d" % (int(np.sum(np.array(bs) < 0)), len(bs)))

# --- 3b. 年内 vs 年間（事後・記述）: 年 FE で within 変換した版 -----------------
# 注意: 年平均での除去は **その年の未来を使う**（実時間で不可能）。
# 目的は「年別 β が一斉に負なのに プールで 0」という矛盾の正体を特定することだけ。
p("")
p("## 3b. 年内 vs プール の分解（事後・記述・年 FE は look-ahead）")
p("")
p("| h | 窓 | β_within(年FE) | boot t | β_pool | sd(z) 全体 | sd(z) 年内 |")
p("|---|---|---|---|---|---|---|")
for h in (21, 63):
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lc[h:] - lc[:N - h]) * 1e4
    for wname, msk in (("在 2010-20", IS), ("外 2021-26H1", OS)):
        mm = msk & np.isfinite(z_ec) & np.isfinite(fwd)
        zz, ff, yy = z_ec[mm], fwd[mm], yr[mm]
        dz = np.empty_like(zz)
        df_ = np.empty_like(ff)
        for Y in np.unique(yy):
            s = yy == Y
            dz[s] = zz[s] - zz[s].mean()
            df_[s] = ff[s] - ff[s].mean()
        Xc = np.column_stack([np.ones(len(dz)), dz])
        bw, *_ = np.linalg.lstsq(Xc, df_, rcond=None)
        se_b, nb = block_boot_beta(Xc, df_, h, 2000)
        bp_, _ = cell(z_ec, h, msk, "pool")
        p("| %d | %s | %+.0f | %+.2f | %+.1f | %.2f | %.2f |"
          % (h, wname, bw[1], bw[1] / se_b if se_b else np.nan, bp_["beta"],
             zz.std(), np.sqrt(np.mean(dz ** 2))))

# --- 6. 水準 vs 変化（この行の本当の構造）--------------------------------------
p("")
p("## 6. 水準（アンカー）vs 変化（同時共変動）— どちらに関係が在るか")
dl = np.diff(lc) * 1e4
dy = np.diff(yv)
p("")
p("| 窓 | ρ(Δlc, Δy) 日次 | ρ(Δ21 lc, Δ21 y) | ρ(水準 lc, y) |")
p("|---|---|---|---|")
for wname, msk in (("在 2010-20", IS), ("外 2021-26H1", OS), ("全 2010-26H1", np.ones(N, bool))):
    m1 = msk[1:] & np.isfinite(dl) & np.isfinite(dy)
    r1 = np.corrcoef(dl[m1], dy[m1])[0, 1]
    l21 = (lc[21:] - lc[:-21]) * 1e4
    y21 = yv[21:] - yv[:-21]
    m2 = msk[21:] & np.isfinite(l21) & np.isfinite(y21)
    r2 = np.corrcoef(l21[m2], y21[m2])[0, 1]
    r3 = np.corrcoef(lc[msk], yv[msk])[0, 1]
    p("| %s | %+.3f | %+.3f | %+.3f |" % (wname, r1, r2, r3))
p("")
p("- 読み: **変化は負（理論どおり）・水準は窓で符号が変わる** → 「実質金利が決める")
p("  水準（アンカー）」が存在しないので、そこからの乖離 z は誤差修正項として機能しない。")
p("- Engle–Granger: 残差 DF t = %.2f（≫ −3.4）＝共和分なし。主仮説は前提の段階で不成立。" % df_t)

# 二値状態の少数側（候補 112）
p("")
p("## 7. 二値状態の少数側件数（方法論候補 112）")
for wname, msk in (("在", IS), ("外", OS)):
    mm = msk & np.isfinite(z_ec)
    hi = int(np.sum(z_ec[mm] > 0))
    p("- %s: z_EC>0（割高）日 %d / z_EC<0 日 %d（少数側 %d）"
      % (wname, hi, int(mm.sum()) - hi, min(hi, int(mm.sum()) - hi)))

# ---------------------------------------------------------------- 5. gate 31
p("")
p("## 4. ゲート ㉛（本番 scan への接続・在のみ）")
tr = pd.DataFrame(json.load(open(os.path.join(D, "refute_c4_scan_paths_2010_2026.json")))["trades"])
zt = pd.DataFrame({"known": m["known"].to_numpy(), "z": z_ec, "zo": z_own})
zt = zt.dropna().sort_values("known")
tr = tr.sort_values("entry_time")
tr = pd.merge_asof(tr, zt, left_on="entry_time", right_on="known", direction="backward")
tr["stale"] = (tr["entry_time"] - tr["known"]) / 86400.0
tr = tr.dropna(subset=["z"])
p("- 付与 %d/19404 本・staleness 日 中央値 %.2f / max %.2f（look-ahead なし: known ≤ entry_time）"
  % (len(tr), tr["stale"].median(), tr["stale"].max()))
tr["d_exp"] = -np.sign(tr["z"])
tr["aligned"] = np.where(tr["side"] == "BUY", tr["d_exp"] > 0, tr["d_exp"] < 0)
for wname, msk in (("在 2010-20", tr["year"] <= 2020), ("外 2021-26H1", tr["year"] >= 2021)):
    a = tr.loc[msk & tr["aligned"], "R"].to_numpy()
    b = tr.loc[msk & ~tr["aligned"], "R"].to_numpy()
    dmu = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    p("- %s: n %d:%d・Δμ %+.4fR・Welch t %+.2f・MDE %.3fR → %s"
      % (wname, len(a), len(b), dmu, dmu / se, 2 * se,
         "通過" if abs(dmu) > 2 * se else "不通過"))
    if wname.startswith("在") and abs(dmu) <= 2 * se:
        p("  （事前固定どおり 在 不通過 → 外 は参考値のみ）")

# |z| 上位三分位に限った版（記述）
q = tr["z"].abs().quantile(2 / 3)
sub = tr[tr["z"].abs() >= q]
for wname, msk in (("在", sub["year"] <= 2020), ("外", sub["year"] >= 2021)):
    a = sub.loc[msk & sub["aligned"], "R"].to_numpy()
    b = sub.loc[msk & ~sub["aligned"], "R"].to_numpy()
    if len(a) > 30 and len(b) > 30:
        dmu = a.mean() - b.mean()
        se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        p("- |z| 上位1/3 %s: n %d:%d・Δμ %+.4fR・t %+.2f・MDE %.3fR"
          % (wname, len(a), len(b), dmu, dmu / se, 2 * se))

# ---------------------------------------------------------------- 6. economics
p("")
p("## 5. 経済性（受け取れるか）")
sd_fwd21 = np.nanstd((lc[21:] - lc[:-21]) * 1e4)
p("- r_fwd(21) の sd %.0f bp・r_fwd(63) %.0f bp（金 21/63 営業日のボラ）"
  % (sd_fwd21, np.nanstd((lc[63:] - lc[:-63]) * 1e4)))
p("- 往復スプレッド 0.30〜0.42 USD ≈ 2.2〜3.1 bp（§4・中位価格 1900 前後）＋ swap【要取得】")
p("- 21 営業日に 1 回の建替えなら 月 2.2〜3.1 bp のコスト → β·1sd がこれを超えるかで判定")

# ---------------------------------------------------------------- write
res = os.path.join(D, "c70_real_rate_anchor_result.md")
with open(res, "w", encoding="utf-8") as f:
    f.write("\n".join(OUT) + "\n")
print("\n[written] %s" % res)
