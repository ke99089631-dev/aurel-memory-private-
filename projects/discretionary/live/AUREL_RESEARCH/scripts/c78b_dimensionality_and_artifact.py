"""
c78b — c78 の同サイクル内 自己反証（補遺 C）
3 つ: (a) 次元の利得曲線（k=1..8 の真 OOS G） (b) 線形 AR(1) との比較
      (c) ★配信人工物の検定（再開/欠落直後の足に局在していないか・§1 衛生 ② の適用）
事前宣言: (c) で「再開後 3 本を落としたら OOS G が半分以下」なら c78 の +0.037 bp は
          bid 正常化の人工物として記述に格下げする。
"""
import os, time
import numpy as np

t0 = time.time()
np.random.seed(78)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
LINES = []
def P(s=""):
    print(s); LINES.append(s)

z = np.load(os.path.join(OUT, "macro", "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64); close = z["close"].astype(np.float64)
lc = np.log(close)
r = np.zeros(len(lc)); r[1:] = np.diff(lc)
contig = np.zeros(len(ts), bool); contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)

a = 1.0 - np.exp(-LN2 / 288.0)
s = np.empty(len(r)); cur = np.nan
for i in range(len(r)):
    s[i] = cur
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(s) & (s > 0), r / np.where(s > 0, s, 1.0), np.nan)
valid = valid & np.isfinite(zr)

year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020); OS = (year >= 2021)
CUT = np.quantile(zr[valid & IS], [1/3, 2/3])
b3 = np.full(len(r), -1, np.int64); b3[valid] = np.digitize(zr[valid], CUT)
b2 = np.full(len(r), -1, np.int64); b2[valid] = (r[valid] > 0).astype(np.int64)
csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
cost_out = 0.16 / float(np.median(close[valid & OS])) * 1e4

# 「有効連鎖の開始からの位置」= 再開/欠落直後か
age = np.zeros(len(r), np.int64)
cnt = 0
for i in range(len(r)):
    cnt = cnt + 1 if valid[i] else 0
    age[i] = cnt

def samples(k, B, mask, h=1):
    t = np.arange(k - 1, len(valid) - h, dtype=np.int64)
    ok = (cv[t + h + 1] - cv[t - k + 1]) == (k + h)
    t = t[ok & mask[t]]
    bins = b3 if B == 3 else b2
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += bins[t - j] * (B ** j)
    yr = csum[t + h + 1] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep], B ** k

def cluster(pnl, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return pnl.mean(), np.sqrt((ds ** 2).sum()) / len(pnl)

P("# c78b — 次元の利得・線形との比較・配信人工物（c78 の自己反証）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  コスト門（外）c = {cost_out:.3f} bp")
P("")
P("## (a) 次元の利得曲線（真 OOS: 在 2010-20 の符号表 → 外 2021-26H1）")
P("")
P("| k | B | S | 最小状態 n(在) | 外 n | 外 G [bp] | se | t | G/c |")
P("|---|---|---|---|---|---|---|---|---|")
for k, B in [(1, 3), (2, 3), (3, 3), (4, 3), (5, 2), (8, 2), (10, 2)]:
    ti, xi, yri, S = samples(k, B, IS)
    ss = np.bincount(xi, weights=yri, minlength=S)
    cc = np.bincount(xi, minlength=S)
    sgn = np.sign(ss)
    to, xo, yro, _ = samples(k, B, OS)
    pnl = yro * sgn[xo] * 1e4
    g, se = cluster(pnl, ts[to] // 86400)
    P(f"| {k} | {B} | {S} | {int(cc.min())} | {len(pnl)} | {g:+.4f} | {se:.4f} | {g/se:+.2f} | {g/cost_out:.3f} |")
P("")
P("## (b) 線形 AR(1)（在で β 推定 → 外で符号に使う）との比較")
ti, xi, yri, S = samples(1, 3, IS)
xprev_i = zr[ti]
beta = np.polyfit(xprev_i, yri, 1)
to, xo, yro, _ = samples(1, 3, OS)
pred = beta[0] * zr[to] + beta[1]
pnl = yro * np.sign(pred) * 1e4
g, se = cluster(pnl, ts[to] // 86400)
rho1_i = float(np.corrcoef(zr[ti], yri)[0, 1])
P(f"- 在 ρ(z_t, r_t+1) = {rho1_i:+.5f}（c19 の 5 分 lag1 負の再現）・β = {beta[0]:+.3e}")
P(f"- 線形符号 → 外 G {g:+.4f} bp (se {se:.4f}・t {g/se:+.2f}・G/c {g/cost_out:.3f})")
P("  → 27/256 状態の表が線形 1 ラグをどれだけ上回るかが「次元の価値」。")
P("")
P("## (c) ★配信人工物の検定（再開/欠落直後の足を落とす）")
P("")
P("| 除外 | 外 n | 外 G [bp] | se | t | 主表比 |")
P("|---|---|---|---|---|---|")
ti, xi, yri, S = samples(3, 3, IS)
sgn = np.sign(np.bincount(xi, weights=yri, minlength=S))
to, xo, yro, _ = samples(3, 3, OS)
base = None
for drop in [0, 3, 6, 14, 30]:
    keep = age[to] > (3 + drop)   # X の先頭足も連鎖内に要る
    pnl = yro[keep] * sgn[xo[keep]] * 1e4
    g, se = cluster(pnl, ts[to[keep]] // 86400)
    if base is None:
        base = g
    P(f"| 連鎖開始後 {drop} 本 | {len(pnl)} | {g:+.4f} | {se:.4f} | {g/se:+.2f} | {g/base:.2f} |")
P("")
# 逆: 再開直後の足だけ
for lo, hi in [(4, 6), (4, 14)]:
    keep = (age[to] >= lo) & (age[to] <= hi)
    pnl = yro[keep] * sgn[xo[keep]] * 1e4
    g, se = cluster(pnl, ts[to[keep]] // 86400)
    P(f"- 連鎖開始直後のみ（age {lo}..{hi}・n {len(pnl)}）: G {g:+.4f} bp (t {g/se:+.2f})")
P("")
# 時刻帯（UTC 時）で割る
P("## (d) 時刻帯別（UTC 時・外）— 薄い時間に局在していないか")
hh = ((ts[to] // 3600) % 24)
pnl_all = yro * sgn[xo] * 1e4
P("")
P("| UTC 時 | n | G [bp] | t |")
P("|---|---|---|---|")
for h in range(0, 24, 3):
    keep = (hh >= h) & (hh < h + 3)
    g, se = cluster(pnl_all[keep], ts[to[keep]] // 86400)
    P(f"| {h:02d}-{h+3:02d} | {int(keep.sum())} | {g:+.4f} | {g/se:+.2f} |")
P("")
P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "c78b_dimensionality_and_artifact.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/c78b_dimensionality_and_artifact.md")
