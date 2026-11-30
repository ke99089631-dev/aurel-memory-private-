# -*- coding: utf-8 -*-
"""
[REFUTE c70b] b 走（2026-11-30）— a 走の自分の verdict への最重大の反証を自分で潰す。

a 走の T4 は「c70b 規則の検出力は観測規模（超過 −44 bp）で 0.15 しかない ⇒ 『4/4 非有意』は無情報」
と結論した。だがこれは **注入の形を 1 つしか試していない**:
  d_{t+1} = eps_{t+1} + g·z_t（全期間・全年・一定の feedback）。
真の年内誤差修正が**集中している**形（特定の年だけ／|z| が大きいときだけ）なら、
同じ平均効果でも検出力はもっと高いかもしれない。その場合 a 走の「無情報」は注入形依存の主張になる。

== 事前固定（走る前）==
同じ実現超過（対 g=0 の β_within 平均差）になるように強度を合わせた 3 つの注入形を比べる:
  S1 一定（a 走と同じ・対照）
  S2 集中（奇数年だけ効果・g を 2 倍）
  S3 |z| ゲート（|z_t| > 1 のときだけ効果・g を 1/P(|z|>1) 倍）
判定: 実現超過が同程度（±30% 以内）のペアで、S2/S3 の棄却率が S1 の **2 倍以上**なら
  a 走の「無情報」は**注入形依存＝私の過剰主張**として取り下げる。
  2 倍未満なら「規則は観測規模の効果に対して形に依らず盲」として a 走の verdict を維持。
GATE: g=0 の 3 形は同一構成なので β_within 平均が ±8 bp 以内で一致すること。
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


g = pd.read_csv(os.path.join(MAC, "XAU_daily_er.csv")).dropna(subset=["lc"]).copy()
g["ts"] = g["ts_last"].astype(np.int64)
g["dt"] = pd.to_datetime(g["ts"], unit="s", utc=True)
g["known"] = g["known"].astype(np.int64)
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
IS = (yr <= 2020)

p("# [REFUTE c70b] b 走 — a 走の T4「規則は盲」が注入形に依るか")
p("")
p("- 行 %d・W=%d・seed %d" % (N, W, SEED))


def rs(a, W):
    c = np.concatenate([[0.0], np.cumsum(a)])
    out = np.full(len(a), np.nan)
    out[W - 1:] = c[W:] - c[:len(a) - W + 1]
    return out


Sy, Syy = rs(yv, W), rs(yv * yv, W)
det = W * Syy - Sy * Sy


def z_fast(lcv):
    S0, S1, SYY = rs(lcv, W), rs(yv * lcv, W), rs(lcv * lcv, W)
    b0 = (Syy * S0 - Sy * S1) / det
    b1 = (W * S1 - Sy * S0) / det
    rss = SYY - (b0 * S0 + b1 * S1)
    sd = np.sqrt(np.maximum(rss, 0) / (W - 2))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(sd > 0, (lcv - (b0 + b1 * yv)) / sd, np.nan)


def beta_within(zv, lcv, h, msk):
    fwd = np.full(N, np.nan)
    fwd[:N - h] = (lcv[h:] - lcv[:N - h]) * 1e4
    mm = msk & np.isfinite(zv) & np.isfinite(fwd)
    zz, ff, yy = zv[mm], fwd[mm], yr[mm]
    num = den = 0.0
    for Y in np.unique(yy):
        s = yy == Y
        dz = zz[s] - zz[s].mean()
        df = ff[s] - ff[s].mean()
        num += dz @ df
        den += dz @ dz
    return num / den if den > 0 else np.nan


dl = np.concatenate([[0.0], np.diff(lc)])
years_all = np.unique(yr)
yidx = {Y: np.where(yr == Y)[0] for Y in years_all}
BL = 21
blk = {Y: [yidx[Y][i:i + BL] for i in range(0, len(yidx[Y]), BL)] for Y in years_all}
odd_year = np.array([(Y % 2 == 1) for Y in yr])

# |z| > 1 の実データ上の割合（ゲートの強度補正に使う・定数）
z_obs = z_fast(lc)
P_GATE = float(np.mean(np.abs(z_obs[np.isfinite(z_obs)]) > 1.0))
p("- 実データ上の P(|z|>1) = %.3f（S3 の強度補正 1/P = %.2f 倍）" % (P_GATE, 1.0 / P_GATE))


def sim(gcoef, shape, rg):
    eps = dl.copy()
    for Y in years_all:
        idx, bl = yidx[Y], blk[Y]
        pick = rg.permutation(len(bl))
        eps[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
    x = np.empty(N)
    x[0] = lc[0] + eps[0]
    for t in range(1, min(W, N)):
        x[t] = x[t - 1] + eps[t]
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
        if shape == "S1":
            add = gcoef * zt
        elif shape == "S2":
            add = (2.0 * gcoef * zt) if odd_year[t + 1] else 0.0
        else:
            add = (gcoef / P_GATE * zt) if abs(zt) > 1.0 else 0.0
        x[t + 1] = x[t] + eps[t + 1] + add
        o_ = t + 1 - W + 1
        S0 += x[t + 1] - x[o_ - 1]
        S1 += yv[t + 1] * x[t + 1] - yv[o_ - 1] * x[o_ - 1]
        SL += x[t + 1] ** 2 - x[o_ - 1] ** 2
    return x


# 参照帰無（a 走と同じ F1/BL=21・規則の臨界値）
rg0 = np.random.default_rng(SEED + 555)
NREF = 600
ref = np.empty(NREF)
for s in range(NREF):
    d2 = dl.copy()
    for Y in years_all:
        idx, bl = yidx[Y], blk[Y]
        pick = rg0.permutation(len(bl))
        d2[idx] = dl[np.concatenate([bl[j] for j in pick])][:len(idx)]
    ref[s] = beta_within(z_fast(lc[0] + np.cumsum(d2)), lc[0] + np.cumsum(d2), 21, IS)
crit = np.percentile(ref, 2.5)
p("- 参照帰無 %d 本: 平均 %+.1f・sd %.1f・2.5%% 点（規則の臨界値）**%+.0f**"
  % (NREF, ref.mean(), ref.std(), crit))

NS = 200
GRID = {"S1": [0.0, -3.0e-4, -6.0e-4], "S2": [0.0, -3.0e-4, -6.0e-4], "S3": [0.0, -3.0e-4, -6.0e-4]}
p("")
p("## 注入形 × 強度: 実現超過をそろえて棄却率を比べる")
p("")
p("| 形 | g | 実現 β_within 平均 | 実現超過 | 棄却率 |")
p("|---|---|---|---|---|")
base = {}
rows = []
for shape in ("S1", "S2", "S3"):
    for gc in GRID[shape]:
        rg = np.random.default_rng(SEED + 4242 + int(abs(gc) * 1e8) + ord(shape[1]))
        b = np.empty(NS)
        for s in range(NS):
            x = sim(gc, shape, rg)
            b[s] = beta_within(z_fast(x), x, 21, IS)
        if gc == 0.0:
            base[shape] = b.mean()
        ex = b.mean() - base[shape]
        rej = float(np.mean(b <= crit))
        rows.append((shape, gc, b.mean(), ex, rej))
        p("| %s | %.1e | %+.0f | %+.0f | **%.3f** |" % (shape, gc, b.mean(), ex, rej))

gate = max(abs(base[s] - base["S1"]) for s in base)
p("")
p("- **GATE** g=0 の 3 形の β_within 平均: " + " / ".join("%s %+.1f" % (k, v) for k, v in base.items())
  + "（最大差 %.1f bp・閾値 8）→ %s" % (gate, "一致" if gate <= 8 else "不一致"))

p("")
p("## 判定（事前固定）")
p("")
s1 = {r[1]: r for r in rows if r[0] == "S1"}
verdict_rows = []
for shape in ("S2", "S3"):
    for gc in GRID[shape]:
        if gc == 0.0:
            continue
        r = [x for x in rows if x[0] == shape and x[1] == gc][0]
        # 実現超過が近い S1 の点を探す
        cands = [x for x in rows if x[0] == "S1" and x[1] != 0.0]
        bestm = min(cands, key=lambda x: abs(x[3] - r[3]))
        ratio = (r[4] / bestm[4]) if bestm[4] > 0 else np.inf
        close = abs(r[3] - bestm[3]) <= 0.30 * abs(bestm[3]) if bestm[3] != 0 else False
        verdict_rows.append((shape, gc, r[3], r[4], bestm[3], bestm[4], ratio, close))
        p("- %s g=%.1e: 実現超過 %+.0f・棄却率 %.3f ／ 超過が最も近い S1（%+.0f）の棄却率 %.3f → 比 **%.2f 倍**%s"
          % (shape, gc, r[3], r[4], bestm[3], bestm[4], ratio,
             "" if close else "（超過が ±30% 以内で揃っていない＝参考）"))
ok_pairs = [v for v in verdict_rows if v[7]]
worst = max((v[6] for v in ok_pairs), default=np.nan)
p("")
if ok_pairs:
    p("- 超過が揃ったペアでの棄却率比の最大 = **%.2f 倍**（閾値 2.0）→ **%s**"
      % (worst, "a 走の「無情報」は注入形依存＝取り下げ" if worst >= 2.0
         else "形に依らず盲＝a 走の verdict を維持"))
else:
    p("- 超過が ±30% 以内で揃ったペアが無い（判定不能・全ペアの比を上に記載）")

res = os.path.join(D, "refute_c70b_yearfe_b.md")
with open(res, "w", encoding="utf-8") as f:
    f.write("\n".join(OUT) + "\n")
print("\n[written] %s" % res)
