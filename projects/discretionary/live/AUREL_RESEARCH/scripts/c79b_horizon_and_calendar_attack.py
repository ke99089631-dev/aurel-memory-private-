"""
c79b — c79 への同サイクル内 自己反証（補遺 C: 文章でなくコードで壊す）
AURELIAN 研究レーン cycle79 / 2026-12-02

攻撃 A（最も重大な反証）: c79 の閉鎖は **h=1（5 分）だけ**の結果である。
  非自己（暦・ボラ状態・他資産）が効くとしたらむしろ**長い地平**のはず（発表後の継続・
  レジーム依存のドリフト）。しかも G は地平を伸ばすと概ね √h で増えるのに**コスト門 c は一定**
  （反証レーン 12-02 の指摘）。h ∈ {12, 48}（1 時間・4 時間）で ΔG と per-bet を測り、
  「非自己の次元は閉じた」が地平を伸ばすと壊れるかを見る。
  ※ h>1 は重なり標本 → 帰無は巡回シフト（候補 178）、se は建玉 UTC 日クラスタ（重なりは
    ほぼ日内なので日クラスタが吸収する・日境界をまたぐ重なりは残る＝自己申告の限界）。

攻撃 B: c79 §3 で **Z_C 暦 だけ**が機械的対照を +2.76 sd 上回った（ΔG +0.0057 bp）。
  これが本物なら「暦は方向情報を持つ」ことになる。しかしそれは
  (i) 4 水準のどの class が担っているか（pre / post / FOMC）
  (ii) 既知の c44/c46（発表後反応）の言い換えでないか
  (iii) 在/外/近年で持続するか
  を分解しないと主張できない。class 別の OOS 貢献と年代を印字する。

事前固定: 攻撃 A の合否 = 「どれかの h で per-bet G の 95% **下限** > c」なら c79 の閉鎖は broken。
  「全 h で 95% 上限 < c」なら閉鎖は地平にも頑健。ΔG_req = c − G_self(h) を各 h で印字。
データ = 既存 npz/csv のみ・M5 scan 無し・発注無し。seed 791。
"""
import os, time
import numpy as np
import pandas as pd

t_start = time.time()
np.random.seed(791)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def load_npz(name):
    z = np.load(os.path.join(MAC, name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def prep(ts, close):
    lc = np.log(close)
    r = np.zeros(len(lc))
    r[1:] = np.diff(lc)
    contig = np.zeros(len(ts), bool)
    contig[1:] = (np.diff(ts) == 300)
    return r, contig & (r != 0.0)


def causal_scale(r, valid, halflife=288.0):
    a = 1.0 - np.exp(-LN2 / halflife)
    absr = np.abs(r)
    s = np.empty(len(r))
    cur = np.nan
    for i in range(len(r)):
        s[i] = cur
        if valid[i]:
            cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
    return s


def mi_bits(xi, y, S):
    n = len(y)
    cnt = np.bincount(xi * 2 + y, minlength=S * 2).astype(np.float64).reshape(S, 2)
    px = cnt.sum(1) / n
    py = cnt.sum(0) / n
    p = cnt / n
    with np.errstate(divide="ignore", invalid="ignore"):
        lg = np.log(p / (px[:, None] * py[None, :])) / LN2
    lg[~np.isfinite(lg)] = 0.0
    return float((p * lg).sum())


def clus_se(v, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


P("# c79b — c79 の自己反証: 地平を伸ばす（攻撃 A）／Z_C 暦 の class 分解（攻撃 B）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 791")
P("")

ts, close = load_npz("XAU_m5_close.npz")
r, valid = prep(ts, close)
scale = causal_scale(r, valid)
zr = np.where(valid & np.isfinite(scale) & (scale > 0), r / np.where(scale > 0, scale, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64)
bin3[valid] = np.digitize(zr[valid], CUT)
med = {"in": float(np.median(close[valid & IS])), "out": float(np.median(close[valid & OS])),
       "recent": float(np.median(close[valid & RE]))}
cost_bp = {k: COST_USD / v * 1e4 for k, v in med.items()}

# Z_V : GVZ
g = pd.read_csv(os.path.join(MAC, "GVZCLS.csv"))
g["d"] = pd.to_datetime(g["observation_date"])
g = g[np.isfinite(pd.to_numeric(g["GVZCLS"], errors="coerce"))]
gd = np.asarray((g["d"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1), dtype=np.int64)
gv = np.asarray(pd.to_numeric(g["GVZCLS"]), dtype=np.float64)
pos = np.searchsorted(gd, ts // 86400 - 1, side="right") - 1
gvz_bar = np.where(pos >= 0, gv[np.clip(pos, 0, len(gv) - 1)], np.nan)
qv = np.nanquantile(gvz_bar[valid & IS], [1 / 3, 2 / 3])
zV = np.where(np.isfinite(gvz_bar), np.digitize(gvz_bar, qv), -1).astype(np.int64)

# Z_C : calendar
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)

cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
fom = pd.read_csv(os.path.join(MAC, "FOMC_dates.csv"))
fom = pd.DatetimeIndex(fom.loc[fom["scheduled"] == 1, "date"].map(pd.Timestamp))
nfp = nfp_dates_v2()
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp.normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
isfom = np.isin(et_day.values.astype("datetime64[D]"), fom.normalize().values.astype("datetime64[D]"))
zC = np.zeros(len(r), np.int64)
zC[is830 & (et_min >= 480) & (et_min < 510)] = 1
zC[is830 & (et_min >= 510) & (et_min < 750)] = 2
zC[isfom & (et_min >= 840) & (et_min < 1080)] = 3

csum = np.concatenate([[0.0], np.cumsum(r)])
K = 3
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])


def build(h, mask):
    t = np.arange(K - 1, len(valid) - h, dtype=np.int64)
    ok = (cv[t + h + 1] - cv[t - K + 1]) == (h + K)
    t = t[ok & mask[t]]
    yr = csum[t + h + 1] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], yr[keep]


ARMS = [("Z_V ボラ(GVZ)", zV, 3), ("Z_C 暦", zC, 4)]

P("## A. 攻撃 A — 地平 h を伸ばす（h=1 は c79 本体・ここは h=12 / 48）")
P("")
P("| 腕 | h | 外 n | ΔG [bp] | se | t | 95% 上限 | G_self(h) 外 | ΔG_req = c−G_self | per-bet θ=3: f | G | se | 95% 下限 | 95% 上限÷c |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
broken = False
for h in [12, 48]:
    t_in, yr_in = build(h, IS)
    t_out, yr_out = build(h, OS)
    x0_in = bin3[t_in] + 3 * bin3[t_in - 1] + 9 * bin3[t_in - 2]
    x0_out = bin3[t_out] + 3 * bin3[t_out - 1] + 9 * bin3[t_out - 2]
    day_in, day_out = ts[t_in] // 86400, ts[t_out] // 86400
    sg0 = np.sign(np.bincount(x0_in, weights=yr_in, minlength=27))
    g_self = yr_out * sg0[x0_out] * 1e4
    for (name, zarr, L) in ARMS:
        zi, zo = zarr[t_in], zarr[t_out]
        ki, ko = zi >= 0, zo >= 0
        S1 = 27 * L
        x1i = x0_in[ki] + 27 * zi[ki]
        x1o = x0_out[ko] + 27 * zo[ko]
        sg1 = np.sign(np.bincount(x1i, weights=yr_in[ki], minlength=S1))
        g1 = yr_out[ko] * sg1[x1o] * 1e4
        g0 = g_self[ko]
        d = g1 - g0
        se_d = clus_se(d, day_out[ko])
        gs = g0.mean()
        # per-bet θ=3（在の状態別 日クラスタ t）
        cnt = np.bincount(x1i, minlength=S1)
        tv = np.zeros(S1)
        mu = np.zeros(S1)
        for x in np.where(cnt >= 200)[0]:
            sel = x1i == x
            v = yr_in[ki][sel] * 1e4
            se = clus_se(v, day_in[ki][sel])
            mu[x] = v.mean()
            tv[x] = v.mean() / se if se > 0 else 0.0
        pick = (np.abs(tv) >= 3.0)[x1o]
        if pick.sum() >= 200:
            v = yr_out[ko][pick] * np.sign(mu[x1o[pick]]) * 1e4
            sev = clus_se(v, day_out[ko][pick])
            lo, hi = v.mean() - 1.96 * sev, v.mean() + 1.96 * sev
            if lo > cost_bp["out"]:
                broken = True
            pb = (f"{100*pick.mean():.2f}% | {v.mean():+.4f} | {sev:.4f} | {lo:+.4f} | {hi/cost_bp['out']:.3f}")
        else:
            pb = "n<200 | | | | "
        P(f"| {name} | {h} | {len(g0)} | {d.mean():+.4f} | {se_d:.4f} | {d.mean()/se_d:+.2f} | "
          f"{d.mean()+1.96*se_d:+.4f} | {gs:+.4f} | {cost_bp['out']-gs:.3f} | {pb} |")
P("")
P(f"- 攻撃 A の判定: **{'broken（どれかの h で per-bet 95% 下限 > c）' if broken else 'c79 の閉鎖は地平 1h/4h にも頑健（全腕 95% 上限 < c）'}**")
P(f"- 参考: コスト門 c（外）= {cost_bp['out']:.3f} bp は h に依らず一定（1 往復 1 回払い）。")
P("")

P("## B. 攻撃 B — Z_C 暦 の class 分解（c79 §3 で唯一 機械対照 +2.76 sd を上回った腕）")
P("")
t_in, yr_in = build(1, IS)
t_out, yr_out = build(1, OS)
t_re, yr_re = build(1, RE)
for tag, (tt, yy) in [("out", (t_out, yr_out)), ("recent", (t_re, yr_re))]:
    pass
x0_in = bin3[t_in] + 3 * bin3[t_in - 1] + 9 * bin3[t_in - 2]
sg0 = np.sign(np.bincount(x0_in, weights=yr_in, minlength=27))
x1i = x0_in + 27 * zC[t_in]
sg1 = np.sign(np.bincount(x1i, weights=yr_in, minlength=108))
P("| 窓 | class | 意味 | n | ΔG 寄与（class 内平均）[bp] | se | t | 全体への寄与 = 平均×比率 [bp] |")
P("|---|---|---|---|---|---|---|---|")
for tag, tt, yy in [("out", t_out, yr_out), ("recent", t_re, yr_re)]:
    x0 = bin3[tt] + 3 * bin3[tt - 1] + 9 * bin3[tt - 2]
    x1 = x0 + 27 * zC[tt]
    d_all = (yy * sg1[x1] - yy * sg0[x0]) * 1e4
    day = ts[tt] // 86400
    for cl, lab in [(0, "該当なし"), (1, "08:30 発表日 pre"), (2, "08:30 発表日 post"), (3, "FOMC post")]:
        sel = zC[tt] == cl
        if sel.sum() < 50:
            continue
        v = d_all[sel]
        se = clus_se(v, day[sel]) if sel.sum() > 20 else np.nan
        P(f"| {tag} | {cl} | {lab} | {int(sel.sum())} | {v.mean():+.4f} | {se:.4f} | {v.mean()/se:+.2f} | "
          f"{v.mean()*sel.mean():+.5f} |")
P("")
# 年別（持続）
P("### B2. Z_C の ΔG 年別（持続するか・補遺 D2）")
P("")
P("| 年 | n | ΔG [bp] | se | t |")
P("|---|---|---|---|---|")
for yy_ in range(2021, 2027):
    m = (year == yy_)
    tt, yv = build(1, m)
    if len(tt) < 2000:
        continue
    x0 = bin3[tt] + 3 * bin3[tt - 1] + 9 * bin3[tt - 2]
    x1 = x0 + 27 * zC[tt]
    d = (yv * sg1[x1] - yv * sg0[x0]) * 1e4
    se = clus_se(d, ts[tt] // 86400)
    P(f"| {yy_} | {len(tt)} | {d.mean():+.4f} | {se:.4f} | {d.mean()/se:+.2f} |")
P("")
# 既知の c44/c46 との重複: class2 を落としたときの ΔG
x0o = bin3[t_out] + 3 * bin3[t_out - 1] + 9 * bin3[t_out - 2]
x1o = x0o + 27 * zC[t_out]
d_all = (yr_out * sg1[x1o] - yr_out * sg0[x0o]) * 1e4
day_o = ts[t_out] // 86400
for drop, lab in [(2, "post(08:30)"), (3, "FOMC post"), (1, "pre")]:
    sel = zC[t_out] != drop
    v = d_all[sel]
    se = clus_se(v, day_o[sel])
    P(f"- class {drop}（{lab}）を落とすと 外 ΔG {v.mean():+.4f} ± {se:.4f} bp (t {v.mean()/se:+.2f})")
P("")
P(f"所要 {time.time()-t_start:.1f} s")

with open(os.path.join(OUT, "c79b_horizon_and_calendar_attack.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c79b_horizon_and_calendar_attack.md")
