"""
refute_c87c — T-6 の精密化: 床の「プラセボに対する」有意性と、推定量の正のバイアス
AUREL 反証レーン / 2026-12-07  読取り・分析のみ・書込は AUREL_RESEARCH 配下のみ

事前固定:
  refute_c87b の T-6（置換 24 本）で 2 点が出た:
    (a) US100（c87 の新しい 4 点目）の 実測 G +0.0258 は自分のプラセボ分布の **z +1.23**
        ＝ 帰無 0 に対してだけでなく **パイプライン自身のバイアスに対しても** 区別できない。
    (b) プラセボ mean G が 0 でない（US500 +0.0092・US100 +0.0094 bp ＝ 床の 23%）。
  置換 24 本では sd の推定が粗い（±15%）ので、2 つの帰無で 40 本に増やして固める。

  帰無 P1（全置換）: valid な r を無作為置換 ＝ lag-1 も ボラ クラスタも消す。
  帰無 P2（符号反転）★より適切: |r| を保ったまま各 r の符号を独立に反転。
        ＝ EWMA 因果尺度の構造と ボラ クラスタを**保ったまま** lag-1 の符号予測性だけ消す。
        → 推定量のバイアスが「ボラ構造」由来か「符号構造」由来かを分ける。
  合否（事前）:
    - P2 の mean G が 0 から 2.8 se 以上 正なら **推定量に正のバイアスがある**（床の一部は人工物）。
    - 実測 G の P2 に対する z が 2.8 未満の次元は **その次元の床は主張できない**。
"""
import os, time
import numpy as np

t_start = time.time()
np.random.seed(8703)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
NP = 40

LINES = []
def P(s=""):
    print(s); LINES.append(s)


def load_npz(name):
    z = np.load(os.path.join(OUT, "macro", name))
    return z["ts"].astype(np.int64), z["close"].astype(np.float64)


def causal_scale_fast(r, valid, halflife):
    a = 1.0 - np.exp(-LN2 / halflife)
    idx = np.flatnonzero(valid)
    s = np.full(len(r), np.nan)
    if len(idx) < 3:
        return s
    x = np.abs(r[idx])
    from scipy.signal import lfilter
    e = lfilter([a], [1.0, -(1.0 - a)], x, zi=np.array([x[0]]))[0]
    s[idx[1:]] = e[:-1]
    return s


def chain_t(valid, k, h):
    v = valid.astype(np.int64)
    c = np.concatenate([[0], np.cumsum(v)])
    t = np.arange(k - 1, len(valid) - h, dtype=np.int64)
    a, b = t - k + 1, t + h
    return t[(c[b + 1] - c[a]) == (b - a + 1)]


def cluster_se(pnl, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(pnl)), len(ud)


def pipeline(tsm, r, valid, ISm, OSm, k=3, h=1):
    sc = causal_scale_fast(r, valid, 288.0)
    zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
    v = valid & np.isfinite(zr)
    cut = np.quantile(zr[v & ISm], [1 / 3, 2 / 3])
    b3 = np.full(len(r), -1, np.int64)
    b3[v] = np.digitize(zr[v], cut)
    csum = np.concatenate([[0.0], np.cumsum(r)])
    S = 3 ** k

    def samp(mask):
        t = chain_t(v, k, h)
        t = t[mask[t]]
        xi = np.zeros(len(t), np.int64)
        for j in range(k):
            xi += b3[t - j] * (3 ** j)
        yr = csum[t + h + 1] - csum[t + 1]
        keep = yr != 0.0
        return t[keep], xi[keep], yr[keep]

    t_i, xi_i, yr_i = samp(ISm)
    t_o, xi_o, yr_o = samp(OSm)
    sgn = np.sign(np.bincount(xi_i, weights=yr_i, minlength=S))
    pnl_o = yr_o * sgn[xi_o] * 1e4
    se, _ = cluster_se(pnl_o, tsm[t_o] // 86400)
    return float(pnl_o.mean()), se, float((yr_i * sgn[xi_i] * 1e4).mean())


P("# refute_c87c — 床のプラセボ有意性（置換 40 本 × 2 つの帰無）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 8703")
P("")

SER = {}
for nm, fn in [("XAU", "XAU_m5_close.npz"), ("US500", "US500_m5_close.npz"), ("US100", "US100_m5_close.npz")]:
    ts, cl = load_npz(fn)
    lc = np.log(cl)
    r5 = np.zeros(len(lc)); r5[1:] = np.diff(lc)
    o5 = np.zeros(len(ts), bool); o5[1:] = (np.diff(ts) == 300) & (r5[1:] != 0.0)
    SER[nm] = dict(ts=ts, lc=lc, open5=o5)

tc, ia, ib = np.intersect1d(SER["US100"]["ts"], SER["US500"]["ts"], return_indices=True)
both = SER["US100"]["open5"][ia] & SER["US500"]["open5"][ib]
op = np.zeros(len(tc), bool); op[1:] = (np.diff(tc) == 300) & both[1:]
SER["PAIR"] = dict(ts=tc, lc=SER["US100"]["lc"][ia] - SER["US500"]["lc"][ib], open5=op)

WIN = {"XAU": (2010, 2020), "US500": (2014, 2020), "US100": (2014, 2020), "PAIR": (2014, 2020)}
DIMS = ["XAU", "US500", "US100", "PAIR"]

P("| 次元 | 実測 G | P1 全置換 mean | P1 sd | 実測 z(P1) | P2 符号反転 mean | P2 sd | **実測 z(P2)** | P2 mean の 0 からの t |")
P("|---|---|---|---|---|---|---|---|---|")
ROWS = {}
for nm in DIMS:
    s = SER[nm]
    ts, lc, o5 = s["ts"], s["lc"], s["open5"]
    r = np.zeros(len(lc)); r[1:] = np.diff(lc)
    adj = np.zeros(len(ts), bool); adj[1:] = (np.diff(ts) == 300)
    valid = adj & o5 & np.concatenate([[False], o5[:-1]]) & (r != 0.0)
    y = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    lo, hi = WIN[nm]
    ISm, OSm = (y >= lo) & (y <= hi), (y >= 2021)
    idx = np.flatnonzero(valid)

    g_real, se_real, _ = pipeline(ts, r, valid, ISm, OSm)
    g1, g2 = [], []
    for _ in range(NP):
        rp = r.copy(); rp[idx] = r[np.random.permutation(idx)]
        g1.append(pipeline(ts, rp, valid, ISm, OSm)[0])
        rs = r.copy(); rs[idx] = r[idx] * np.random.choice(np.array([-1.0, 1.0]), size=len(idx))
        g2.append(pipeline(ts, rs, valid, ISm, OSm)[0])
    g1 = np.array(g1); g2 = np.array(g2)
    z1 = (g_real - g1.mean()) / g1.std(ddof=1)
    z2 = (g_real - g2.mean()) / g2.std(ddof=1)
    tb = g2.mean() / (g2.std(ddof=1) / np.sqrt(NP))
    ROWS[nm] = (g_real, se_real, g1.mean(), g1.std(ddof=1), z1, g2.mean(), g2.std(ddof=1), z2, tb)
    P(f"| {nm} | **{g_real:+.4f}** | {g1.mean():+.5f} | {g1.std(ddof=1):.5f} | {z1:+.2f} | "
      f"{g2.mean():+.5f} | {g2.std(ddof=1):.5f} | **{z2:+.2f}** | {tb:+.2f} |")
P("")
P("### 判定")
P("")
P("| 次元 | 床を主張できるか（z(P2) ≥ 2.8） | バイアス（P2 mean）が床に占める割合 |")
P("|---|---|---|")
for nm in DIMS:
    r_ = ROWS[nm]
    P(f"| {nm} | {'YES' if r_[7] >= 2.8 else '**NO**'} | {100*r_[5]/r_[0]:+.1f}% |")
P("")
bad = [nm for nm in DIMS if ROWS[nm][7] < 2.8]
P(f"- 符号反転帰無に対して床を主張できない次元: **{', '.join(bad) if bad else 'なし'}**")
P("- P2（符号反転）は EWMA 因果尺度・ボラ クラスタ・валid 構造をすべて保つので、")
P("  **c87 のレシピに対する最も厳しい帰無**。P1 との差はボラ構造の寄与。")
P("")
P(f"所要 {time.time()-t_start:.1f} s")
with open(os.path.join(OUT, "refute_c87c_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c87c_result.md")
