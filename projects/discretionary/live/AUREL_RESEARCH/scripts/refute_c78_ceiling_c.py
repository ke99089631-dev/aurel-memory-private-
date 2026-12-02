"""
refute_c78c — 第 3 波（1 点だけ）。

第 2 波で c78 の「天井 = 門の 4.6%（上限 7.1%）」は **per-bar（毎足張る）前提の数字**であり、
選択的に張る版（|t_IS| 閾値）の **per-bet 平均は 0.121 bp = 門の 15.0%**、S=243 の上位 1 細胞は
**95% 上限が門の 1.005 倍**まで届くことが分かった（= c78 §5「濃縮経路も閉じている」は broken）。

残る問い（これで c78 の閉鎖論証を**壊すだけでなく直す**）:
  per-bet が上がるのは (A) 方向予測が良くなったからか、(B) ただのボラ選別（高ボラ足だけ張る＝
  門が USD 固定なので bp 表示の優位が機械的に上がる）か。
  → 無次元の方向偏り δ = per-bet 平均 / (2·E|r| of the same subset) を印字して分離する。
  → δ が閾値に対して平らなら (B)。そのとき族が門を超える条件は
     **E|r| ≥ c / (2·δ) という「ボラの閾値」**に帰着し、それが達成可能かを直接数えられる
     （c78 の f ≤ Ḡ/c より強く・構成的な閉鎖条件）。

安全: 読取り専用・既存 npz のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。
"""
import os, time
import numpy as np

t0 = time.time()
np.random.seed(7804)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
COST_USD = 0.16
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def cluster(pnl, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(pnl.mean()), float(np.sqrt((ds ** 2).sum()) / len(pnl))


z = np.load(os.path.join(OUT, "macro", "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64)
close = z["close"].astype(np.float64)
n_all = len(ts)
r = np.zeros(n_all)
r[1:] = np.diff(np.log(close))
contig = np.zeros(n_all, bool)
contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)
a = 1.0 - np.exp(-LN2 / 288.0)
s = np.empty(n_all)
cur = np.nan
for i in range(n_all):
    s[i] = cur
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(s) & (s > 0), r / np.where(s > 0, s, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020)
OS = (year >= 2021)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
b3 = np.full(n_all, -1, np.int64)
b3[valid] = np.digitize(zr[valid], CUT)
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
csum = np.concatenate([[0.0], np.cumsum(r)])
cost_out = COST_USD / float(np.median(close[valid & OS])) * 1e4

P("# refute_c78 第 3 波 — per-bet の利得は「方向」か「ボラ選別」か（閉鎖条件の作り直し）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  外のコスト門 c = {cost_out:.3f} bp")
P("")


def samples(k, mask):
    t = np.arange(k - 1, n_all - 1, dtype=np.int64)
    ok = (cv[t + 2] - cv[t - k + 1]) == (k + 1)
    t = t[ok & mask[t]]
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += b3[t - j] * (3 ** j)
    yr = csum[t + 2] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep]


P("## (1) 無次元分解: per-bet 平均 = 2 · δ · E|r|（δ = 方向偏り pp）")
P("")
P("| k | 閾値 | 外 張った足 | 張率 | per-bet [bp] | 部分集合 E|r| [bp] | **δ [pp]** | per-bet/c | E|r| 比 |")
P("|---|---|---|---|---|---|---|---|---|")
rows = []
for k in [1, 3, 5]:
    S = 3 ** k
    ti, xi, yri = samples(k, IS)
    cnt = np.bincount(xi, minlength=S).astype(float)
    ssum = np.bincount(xi, weights=yri, minlength=S)
    mu = np.where(cnt > 0, ssum / np.maximum(cnt, 1), 0.0)
    dayi = ts[ti] // 86400
    se_s = np.full(S, np.inf)
    for x in range(S):
        sel = xi == x
        if sel.sum() < 50:
            continue
        v = yri[sel]
        ud, dc = np.unique(dayi[sel], return_inverse=True)
        ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
        se_s[x] = np.sqrt((ds ** 2).sum()) / len(v)
    t_is = np.where(np.isfinite(se_s), mu / np.where(np.isfinite(se_s), se_s, 1.0), 0.0)
    to, xo, yro = samples(k, OS)
    dayo = ts[to] // 86400
    eabs_all = float(np.mean(np.abs(yro)) * 1e4)
    for thr in [0.0, 2.0, 3.0]:
        sg = np.where(np.abs(t_is) >= thr, np.sign(mu), 0.0)
        bet = sg[xo] != 0
        if bet.sum() < 5000:
            continue
        v = yro[bet] * sg[xo[bet]] * 1e4
        g_, se_ = cluster(v, dayo[bet])
        ea = float(np.mean(np.abs(yro[bet])) * 1e4)
        delta = g_ / (2 * ea) * 100
        rows.append((k, thr, g_, ea, delta))
        P(f"| {k} | {thr:.0f} | {int(bet.sum())} | {100*bet.mean():.1f}% | {g_:+.4f} | {ea:.3f} | "
          f"**{delta:+.3f}** | {g_/cost_out:.3f} | {ea/eabs_all:.2f}× |")
P("")
dl = [x[4] for x in rows]
P(f"- δ のレンジ {min(dl):+.3f} .. {max(dl):+.3f} pp（平均 {np.mean(dl):+.3f}）")
P("")

P("## (2) ボラ選別だけで門に届くか（構成的な閉鎖条件）")
P("")
delta_bar = float(np.mean(dl)) / 100.0
need_eabs = cost_out / (2 * delta_bar)
P(f"- δ ≈ {100*delta_bar:.3f} pp を一定とすると、門を超えるのに必要な部分集合の "
  f"**E|r| ≥ c/(2δ) = {need_eabs:.1f} bp**（外の全体平均 E|r| は "
  f"{float(np.mean(np.abs(samples(3, OS)[2]))*1e4):.2f} bp ＝ **{need_eabs/float(np.mean(np.abs(samples(3,OS)[2]))*1e4):.1f} 倍**）")
to, xo, yro = samples(3, OS)
ab = np.abs(yro) * 1e4
for q in [0.99, 0.999, 0.9999]:
    thr_v = float(np.quantile(ab, q))
    P(f"  - |r_1| の {100*q:.2f}% 分位 = {thr_v:.1f} bp（{100*(1-q):.4f}% の足）")
P(f"- 事前に選べる量（= 既知のスケール s[t]）で条件づけた場合の最大: "
  f"s の 99.99% 分位 = {float(np.quantile(s[valid&OS], 0.9999))*1e4:.1f} bp")
P("")
P("### 事前既知のボラ分位で層化（★これは事前に選べる＝実装可能な唯一の濃縮軸）")
P("")
P("| s[t] 分位帯 | 外 n | per-bet [bp] | se | t | E|r| [bp] | δ [pp] | per-bet/c |")
P("|---|---|---|---|---|---|---|---|")
ti3, xi3, yri3 = samples(3, IS)
sg3 = np.sign(np.bincount(xi3, weights=yri3, minlength=27))
sv = s[to] * 1e4
qs = np.quantile(s[valid & IS], [0.5, 0.9, 0.99, 0.999]) * 1e4
bands = [("0-50%", -np.inf, qs[0]), ("50-90%", qs[0], qs[1]), ("90-99%", qs[1], qs[2]),
         ("99-99.9%", qs[2], qs[3]), ("99.9%+", qs[3], np.inf)]
for nm, a_, b_ in bands:
    m = (sv >= a_) & (sv < b_)
    if m.sum() < 500:
        continue
    v = yro[m] * sg3[xo[m]] * 1e4
    g_, se_ = cluster(v, ts[to[m]] // 86400)
    ea = float(np.mean(np.abs(yro[m])) * 1e4)
    P(f"| {nm} | {int(m.sum())} | {g_:+.4f} | {se_:.4f} | {g_/se_:+.2f} | {ea:.2f} | "
      f"{g_/(2*ea)*100:+.3f} | {g_/cost_out:.3f} |")
P("")
P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c78_ceiling_c.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c78_ceiling_c.md")
