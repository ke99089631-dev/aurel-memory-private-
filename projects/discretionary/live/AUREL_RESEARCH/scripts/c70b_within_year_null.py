# -*- coding: utf-8 -*-
"""
cycle70b（2026-11-30）— c70 §3b「年内 β_within = −132〜−286 bp/sd (t −4.1〜−4.5)」の
帰無の中心を測る（方法論候補 102 の一般形: 帰無が 0 でない推定子を 0 と比べない）。

== 事前固定（走る前に確定）==
疑い: z_t は「lc 自身から回転 OLS で引いた残差」なので、
  ① 予測子が高持続（near unit root）
  ② 被説明変数が重複する前向きリターン
  ③ 年内平均での除去（= その年の未来を使う）
の 3 つが重なると、**予測力がゼロでも β_within は負に出る**（Stambaugh 1999・Nelson–Kim 1993 型）。

帰無模型: lc を「予測不能」にする = 日次リターンを年内ブロック bootstrap で並べ替えた
  ランダムウォーク（ボラのクラスタは block で保存・y は実データのまま固定）。
  同じ z 生成パイプライン（W=500 回転 OLS）を通して β_within を計算し、その分布を見る。

判定（事前固定）:
  - 観測 β_within が帰無分布の 2.5% 点より下なら「機械項では説明できない」
  - 帰無平均 |β_null| が観測の 50% を超えるなら「主因は機械項」
GATE: 高速（ベクトル化）実装の z が c70 のループ実装と最大差 ≤ 1e-8 で一致すること。
"""
import os
import numpy as np
import pandas as pd

np.random.seed(20261130)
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


# ------------------------------------------------- data (c70 と同一)
g = pd.read_csv(os.path.join(MAC, "XAU_daily_er.csv")).dropna(subset=["lc"]).copy()
g["ts"] = g["ts_last"].astype(np.int64)
g["known"] = g["known"].astype(np.int64)
g["dt"] = pd.to_datetime(g["ts"], unit="s", utc=True)
g = g[g["dt"].dt.weekday <= 4].reset_index(drop=True)

y = pd.read_csv(os.path.join(MAC, "DFII10.csv"))
y.columns = ["date", "val"]
y = y[y["val"] != "."].copy()
y["val"] = y["val"].astype(float)
y["d"] = pd.to_datetime(y["date"], utc=True)
y["known"] = to_epoch_s(y["d"] + pd.Timedelta(hours=22) + pd.Timedelta(days=1))
m = pd.merge_asof(g[["known", "dt", "lc"]].sort_values("known"),
                  y[["known", "val"]].sort_values("known"),
                  on="known", direction="backward").dropna(subset=["val"]).reset_index(drop=True)
lc = m["lc"].to_numpy()
yv = m["val"].to_numpy()
yr = m["dt"].dt.year.to_numpy()
N = len(m)
W = 500
IS, OS = (yr <= 2020), (yr >= 2021)
p("# c70b 年内 β_within の帰無の中心（機械項）")
p("")
p("- 行 %d（%s〜%s）・W=%d" % (N, m["dt"].iloc[0].date(), m["dt"].iloc[-1].date(), W))


# ------------------------------------------------- fast rolling residual
def rs(a, W):
    """窓 W の移動和（index t = 窓の末尾・先頭 W-1 は nan）"""
    c = np.concatenate([[0.0], np.cumsum(a)])
    out = np.full(len(a), np.nan)
    out[W - 1:] = c[W:] - c[:len(a) - W + 1]
    return out


Sy = rs(yv, W)
Syy = rs(yv * yv, W)
det = W * Syy - Sy * Sy  # X'X の行列式（y のみで決まる・全 sim 共通）


def z_fast(lcv):
    S0 = rs(lcv, W)
    S1 = rs(yv * lcv, W)
    SYY = rs(lcv * lcv, W)
    # b = (X'X)^-1 [S0,S1]
    b0 = (Syy * S0 - Sy * S1) / det
    b1 = (W * S1 - Sy * S0) / det
    rss = SYY - (b0 * S0 + b1 * S1)
    sd = np.sqrt(np.maximum(rss, 0) / (W - 2))
    e_last = lcv - (b0 + b1 * yv)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(sd > 0, e_last / sd, np.nan)


# GATE: c70 のループ実装と一致するか
def z_loop(lcv, x, W, tmax=None):
    z = np.full(len(lcv), np.nan)
    rng = range(W - 1, len(lcv) if tmax is None else tmax)
    for t in rng:
        s = slice(t - W + 1, t + 1)
        X = np.column_stack([np.ones(W), x[s]])
        beta, *_ = np.linalg.lstsq(X, lcv[s], rcond=None)
        e = lcv[s] - X @ beta
        sd = e.std(ddof=2)
        z[t] = e[-1] / sd if sd > 0 else np.nan
    return z


zf = z_fast(lc)
zl = z_loop(lc, yv, W, tmax=W - 1 + 400)
sel = np.isfinite(zl)
gate = np.nanmax(np.abs(zf[sel] - zl[sel]))
p("- **GATE** 高速 z vs ループ z（先頭 400 点）最大差 %.2e（閾値 1e-8）→ %s"
  % (gate, "一致" if gate < 1e-8 else "不一致"))
assert gate < 1e-8


# ------------------------------------------------- within-year beta
def beta_within(zv, lcv, h, msk):
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lcv[h:] - lcv[:N - h]) * 1e4
    mm = msk & np.isfinite(zv) & np.isfinite(fwd)
    zz, ff, yy = zv[mm], fwd[mm], yr[mm]
    dz = np.empty_like(zz)
    dfw = np.empty_like(ff)
    for Y in np.unique(yy):
        s = yy == Y
        dz[s] = zz[s] - zz[s].mean()
        dfw[s] = ff[s] - ff[s].mean()
    v = dz @ dz
    return (dz @ dfw) / v if v > 0 else np.nan


obs = {}
for h in (21, 63):
    for wn, msk in (("在", IS), ("外", OS)):
        obs[(h, wn)] = beta_within(zf, lc, h, msk)

# 帰無: 日次リターンを年内ブロック（長さ 21）で並べ替えた RW
dl = np.diff(lc)
dl = np.concatenate([[0.0], dl])
BL = 21
NSIM = 400
p("- 帰無 %d 回・block 長 %d（年内で並べ替え・y は実データ固定）" % (NSIM, BL))
null = {k: np.empty(NSIM) for k in obs}
years = np.unique(yr)
blocks = {}
for Y in years:
    idx = np.where(yr == Y)[0]
    blocks[Y] = [idx[i:i + BL] for i in range(0, len(idx), BL)]

for s in range(NSIM):
    d2 = dl.copy()
    for Y in years:
        bl = blocks[Y]
        idx = np.concatenate(bl)
        pick = np.random.permutation(len(bl))
        d2[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
    lc2 = lc[0] + np.cumsum(d2)
    z2 = z_fast(lc2)
    for h in (21, 63):
        for wn, msk in (("在", IS), ("外", OS)):
            null[(h, wn)][s] = beta_within(z2, lc2, h, msk)

p("")
p("## 1. 年内 β_within: 観測 vs 帰無（予測力ゼロの RW）")
p("")
p("| h | 窓 | 観測 β_within | 帰無 平均 | 帰無 sd | 帰無 2.5% | 片側 p | 機械項が占める割合 |")
p("|---|---|---|---|---|---|---|---|")
for h in (21, 63):
    for wn in ("在", "外"):
        o = obs[(h, wn)]
        nn = null[(h, wn)]
        nn = nn[np.isfinite(nn)]
        pv = float(np.mean(nn <= o))
        p("| %d | %s | %+.0f | %+.0f | %.0f | %+.0f | %.3f | %.0f%% |"
          % (h, wn, o, nn.mean(), nn.std(), np.percentile(nn, 2.5), pv,
             100 * nn.mean() / o if o != 0 else np.nan))

# 参考: プール（年 FE なし）版の帰無も見る
def beta_pool(zv, lcv, h, msk):
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lcv[h:] - lcv[:N - h]) * 1e4
    mm = msk & np.isfinite(zv) & np.isfinite(fwd)
    X = np.column_stack([np.ones(mm.sum()), zv[mm]])
    b, *_ = np.linalg.lstsq(X, fwd[mm], rcond=None)
    return b[1]


p("")
p("## 2. 参考: プール（年 FE なし）の帰無の中心")
p("")
p("| h | 窓 | 観測 β_pool | 帰無 平均 | 帰無 sd | 片側 p(≤観測) |")
p("|---|---|---|---|---|---|")
np.random.seed(20261130)
poolnull = {(h, wn): [] for h in (21, 63) for wn in ("在", "外")}
for s in range(150):
    d2 = dl.copy()
    for Y in years:
        bl = blocks[Y]
        idx = np.concatenate(bl)
        pick = np.random.permutation(len(bl))
        d2[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
    lc2 = lc[0] + np.cumsum(d2)
    z2 = z_fast(lc2)
    for h in (21, 63):
        for wn, msk in (("在", IS), ("外", OS)):
            poolnull[(h, wn)].append(beta_pool(z2, lc2, h, msk))
for h in (21, 63):
    for wn, msk in (("在", IS), ("外", OS)):
        o = beta_pool(zf, lc, h, msk)
        nn = np.array(poolnull[(h, wn)])
        nn = nn[np.isfinite(nn)]
        p("| %d | %s | %+.1f | %+.1f | %.1f | %.3f |"
          % (h, wn, o, nn.mean(), nn.std(), float(np.mean(nn <= o))))

p("")
p("## 3. z の持続（なぜ機械項が出るか）")
zz = zf[np.isfinite(zf)]
p("- z_EC の lag1 自己相関 %.4f・lag21 %.3f・lag63 %.3f（near unit root）"
  % (np.corrcoef(zz[1:], zz[:-1])[0, 1],
     np.corrcoef(zz[21:], zz[:-21])[0, 1],
     np.corrcoef(zz[63:], zz[:-63])[0, 1]))

res = os.path.join(D, "c70b_within_year_null_result.md")
with open(res, "w", encoding="utf-8") as f:
    f.write("\n".join(OUT) + "\n")
print("\n[written] %s" % res)
