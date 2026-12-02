"""
refute_c78d — ★自分の反証を反証する（憲章 4 条・補遺 C を自分の結論にも適用）

第 2/3 波で私が出した最大の break は
  「c78 の天井 0.0371 bp（門の 4.6%）は per-bar の数字で、選択的に張る per-bet は
    k=5・|t_IS|≥3 で 0.1209 bp（門の 15.0%・95% 上限 31.1%）＝ c78 は自分の天井を 4 倍過小報告」
だが、これには 2 つの穴がある:
  (H1) per-bet の上昇は「どの足を張るか（選択）」の効果か「どの方向を張るか（次元）」の効果か。
       → 同じ選択足の上で **k=1 の逆張りルール**を走らせて対応差を取れば分離できる。
       （k=1 が同じだけ稼ぐなら、次元の利得ではなく**ボラ/足の選択**の利得＝c78 の
         「次元の利得ゼロ」は per-bet でも survived になる）
  (H2) |t_IS| 閾値での細胞選択そのものが選択バイアスを生む（在の日数が少ない細胞が
       大きな |t| を拾う）。→ **符号をランダム化して同じ選択パイプラインを通す**プラセボで
       帰無の per-bet 分布を出す。

安全: 読取り専用・既存 npz のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。
"""
import os, time
import numpy as np

t0 = time.time()
np.random.seed(7805)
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

P("# refute_c78 第 4 波 — ★私自身の break（per-bet 4 倍）を壊しに行く")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  外のコスト門 c = {cost_out:.3f} bp")
P("")

KMAX = 5


def idx_for(k, mask):
    t = np.arange(KMAX - 1, n_all - 1, dtype=np.int64)   # ★全 k で同一母数（KMAX の連鎖）
    ok = (cv[t + 2] - cv[t - KMAX + 1]) == (KMAX + 1)
    t = t[ok & mask[t]]
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += b3[t - j] * (3 ** j)
    yr = csum[t + 2] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep]


def is_table(k):
    ti, xi, yri = idx_for(k, IS)
    S = 3 ** k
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
    ndays = np.array([len(np.unique(dayi[xi == x])) for x in range(S)])
    return mu, t_is, cnt, ndays


P("## (H1) per-bet の上昇は「足の選択」か「方向の次元」か（同一母数・対応差）")
P("")
P("全 k で母数を KMAX=5 の連鎖に固定し、**k=5/|t_IS|≥thr で選ばれた足の上で**")
P("k=1（直前足の三分位の在符号）を走らせて対応差を取る。")
P("")
mu1, t1, c1, _ = is_table(1)
mu5, t5, c5, nd5 = is_table(5)
sg1 = np.sign(mu1)
to, xo5, yro = idx_for(5, OS)
_, xo1, _ = idx_for(1, OS)
dayo = ts[to] // 86400
P("| 選択 | 外 n | 張率 | k=5 の符号 per-bet | k=1 の符号 per-bet | 対応差 Δ | se(Δ) | t(Δ) | k=5 の 95%上限/c |")
P("|---|---|---|---|---|---|---|---|---|")
sel_store = {}
for thr in [0.0, 2.0, 3.0, 4.0]:
    pick = np.abs(t5[xo5]) >= thr
    if pick.sum() < 3000:
        continue
    v5 = yro[pick] * np.sign(mu5[xo5[pick]]) * 1e4
    v1 = yro[pick] * sg1[xo1[pick]] * 1e4
    g5, s5_ = cluster(v5, dayo[pick])
    g1, s1_ = cluster(v1, dayo[pick])
    gd, sd_ = cluster(v5 - v1, dayo[pick])
    sel_store[thr] = (pick, g5, s5_)
    agree = float(np.mean(np.sign(mu5[xo5[pick]]) == sg1[xo1[pick]]))
    td = f"{gd/sd_:+.2f}" if sd_ and sd_ > 0 else "n/a（Δ≡0）"
    P(f"| k=5 \\|t_IS\\|≥{thr:.0f} | {int(pick.sum())} | {100*pick.mean():.1f}% | {g5:+.4f} (t {g5/s5_:+.2f}) | "
      f"{g1:+.4f} (t {g1/s1_:+.2f}) | {gd:+.4f} | {sd_:.4f} | {td} | "
      f"{(g5+1.96*s5_)/cost_out:.3f} |  符号一致 {100*agree:.1f}%")
P("")
P("→ 対応差 Δ が 0 なら、per-bet の上昇は **方向の次元ではなく足の選択**（= c78 の")
P("  『次元の利得ゼロ』は per-bet でも survived・私の break は『天井の数字』部分だけ残る）。")
P("")

P("## (H2) ★選択パイプラインのプラセボ（符号をランダム化して同じ閾値を通す）")
P("")
P("帰無: 在の符号表に情報がない。|t_IS| による細胞選択は**そのまま残し**、符号だけ iid ±1 に。")
P("解析的 sd = sqrt(Σ_{選択された x} (Σ_{外} yr_x / n_bet)²)。")
P("")
P("| 選択 | 外 n | 観測 per-bet | プラセボ sd | **z** | P(帰無 ≥ 観測) | 在の最小日数 |")
P("|---|---|---|---|---|---|---|")
S5 = 3 ** 5
nrep = 20000
for thr in [0.0, 2.0, 3.0, 4.0]:
    if thr not in sel_store:
        continue
    pick, g5, s5_ = sel_store[thr]
    xs = xo5[pick]
    ys = yro[pick] * 1e4
    nb = len(ys)
    sums = np.bincount(xs, weights=ys, minlength=S5) / nb
    act = np.unique(xs)
    sd_rand = float(np.sqrt((sums[act] ** 2).sum()))
    rs = np.random.choice([-1.0, 1.0], size=(nrep, len(act)))
    gs = rs @ sums[act]
    sel_days = nd5[act]
    P(f"| k=5 \\|t_IS\\|≥{thr:.0f} | {nb} | {g5:+.4f} | {sd_rand:.4f} | **{g5/sd_rand:+.2f}** | "
      f"{float(np.mean(gs >= g5)):.4f} | {int(sel_days.min())} |")
P("")
P("## (H3) 在の細胞選択は「日数の少ない細胞」を拾っていないか")
P("")
for thr in [2.0, 3.0, 4.0]:
    m = np.abs(t5) >= thr
    if m.sum() == 0:
        continue
    P(f"- |t_IS| ≥ {thr:.0f} の細胞 {int(m.sum())}/243: 在件数 中央値 {int(np.median(c5[m]))}・"
      f"在日数 中央値 {int(np.median(nd5[m]))}（全細胞の在日数 中央値 {int(np.median(nd5))}）")
P("")
P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c78_ceiling_d.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c78_ceiling_d.md")
