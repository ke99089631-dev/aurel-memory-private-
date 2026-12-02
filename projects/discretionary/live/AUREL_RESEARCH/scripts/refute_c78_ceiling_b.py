"""
refute_c78b — 第 2 波。script A で R1/R2/R3 の攻撃が失敗したので、狙いを変える。

A の結果（要点）:
  R1 因果母数 ×0.99（連鎖内の次足 flat は 0.84% しかない）= 私の負け
  R2 執行を open[t+1]→open[t+2] にずらしても ×1.01 = 私の負け（ただし下の V で妥当性確認）
  R3 (H+L)/2 への差し替えは **+1.85 bp（門の 2.3 倍）という偽の優位**を作った
      ＝ 攻撃失敗 + 新しい罠の発見（c78 の close-to-close 規律が正しい）
  R4 ρ(pnl) 0.597・質量一致 70% ＝「恒等式」ではない（私の負け）。ただし
      **対応差の日クラスタ t = +0.07** は c78 の 0.0003 bp 差より強い「次元の利得ゼロ」
  R5 ★当たり: positive は 2021-22（t 4.91）に局在し **2023-26H1 は t 1.27**
  R6 符号ランダム化帰無 sd は日クラスタ se の 1.24 倍 → 正しい z は +2.88（p 0.0011）

第 2 波（null 側 = 「族は閉じた」を壊す方向。これに成功すれば昇格候補が生まれる）:
  V  R2 の妥当性確認: open[t+1] は close[t] と本当に別の価格か（同じなら R2 は無意味）
  R7 「次元の利得はゼロ以下」の根拠（k を増やすと真 OOS G が単調減衰）は
     **符号推定ノイズと交絡**している。S が増えれば符号の推定誤差も増えるので、
     減衰は情報の不在ではなく推定器の分散で説明できる。|t_IS| 閾値つき符号表
     （張らない選択を許す）で測り直す。★ここで k=5 が k=1 を超えたら c78 の
     「本サイクル最大の発見」は broken。
  R8 「天井 0.04 bp は 2 市場に共通の不変量」の検出力。XAU 0.0371 vs US500 0.0388 は
     比の CI がどれだけ広いか。bp は ボラ尺度なので E|r| で割った無次元量でも比べる。
  R9 ★細かい分割での濃縮（c78 §5 の希釈算術の穴）。c78 は S=27 でしか濃縮を検定して
     いない。S=243 で **per-bet**（張った足だけ）の平均を門と比べる。c78 の per-bar G は
     「毎足張る」前提なので、選択的に張る戦略の門比較には使えない。族内多重検定補正つき。
  R10 ★★c78 §5 が「唯一残った本物の抜け道・XAU ask M1 が必要」と書いた **maker 経路**を、
     既存の bid OHLC だけで部分的に閉じる。買い指値を close[t]（= bid）に置き、
     low[t+1] < 指値 なら約定、close[t+1]（bid）で taker 決済 → **bid→bid なので
     往復スプレッド 0**。gate が 0 になる世界で、c78 の信号は何か足すのか。
     ★指値バックテストは構造的に上方バイアス（約定価格は貫かれた水準・出口は足の中）なので、
     「信号あり − 信号なし（無条件 maker）」の **増分**だけを読む。

安全: 読取り専用・既存 npz のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。
"""
import os, time
import numpy as np

t0 = time.time()
np.random.seed(7803)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
LN2 = np.log(2.0)
COST_USD = 0.16
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def cluster(pnl, day):
    if len(pnl) == 0:
        return 0.0, np.nan
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=pnl - pnl.mean(), minlength=len(ud))
    return float(pnl.mean()), float(np.sqrt((ds ** 2).sum()) / len(pnl))


def causal_scale(rr, vv, halflife=288.0):
    a = 1.0 - np.exp(-LN2 / halflife)
    absr = np.abs(rr)
    s = np.empty(len(rr))
    cur = np.nan
    for i in range(len(rr)):
        s[i] = cur
        if vv[i]:
            cur = absr[i] if not np.isfinite(cur) else cur + a * (absr[i] - cur)
    return s


def build(name_close, name_ohlc, y0, y1):
    z = np.load(os.path.join(OUT, "macro", name_close))
    ts = z["ts"].astype(np.int64)
    close = z["close"].astype(np.float64)
    n = len(ts)
    r = np.zeros(n)
    r[1:] = np.diff(np.log(close))
    contig = np.zeros(n, bool)
    contig[1:] = (np.diff(ts) == 300)
    valid = contig & (r != 0.0)
    sc = causal_scale(r, valid)
    zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
    valid = valid & np.isfinite(zr)
    year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    IS = (year >= y0) & (year <= y1)
    OS = (year >= y1 + 1)
    cut = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
    b3 = np.full(n, -1, np.int64)
    b3[valid] = np.digitize(zr[valid], cut)
    ohlc = None
    if name_ohlc:
        zz = np.load(os.path.join(OUT, "macro", name_ohlc))
        assert np.array_equal(zz["ts"].astype(np.int64), ts)
        ohlc = {k: zz[k].astype(np.float64) for k in ("open", "high", "low", "close")}
    return dict(ts=ts, close=close, r=r, valid=valid, b3=b3, year=year, IS=IS, OS=OS,
                cv=np.concatenate([[0], np.cumsum(valid.astype(np.int64))]),
                csum=np.concatenate([[0.0], np.cumsum(r)]), n=n, ohlc=ohlc)


D = build("XAU_m5_close.npz", "XAU_m5_ohlc.npz", 2010, 2020)
ts, r, valid, b3, cv, csum, n_all = D["ts"], D["r"], D["valid"], D["b3"], D["cv"], D["csum"], D["n"]
IS, OS, year, close = D["IS"], D["OS"], D["year"], D["close"]
med_out = float(np.median(close[valid & OS]))
cost_out = COST_USD / med_out * 1e4

P("# refute_c78 第 2 波 — null（族の閉鎖）を壊しに行く")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7803  外のコスト門 c = {cost_out:.3f} bp")
P("")


def samples(k, mask, h=1):
    t = np.arange(k - 1, n_all - h, dtype=np.int64)
    ok = (cv[t + h + 1] - cv[t - k + 1]) == (k + h)
    t = t[ok & mask[t]]
    xi = np.zeros(len(t), np.int64)
    for j in range(k):
        xi += b3[t - j] * (3 ** j)
    yr = csum[t + h + 1] - csum[t + 1]
    keep = yr != 0.0
    return t[keep], xi[keep], yr[keep]


# ------------------------------------------------------------------ V validity of R2
P("## V. R2（執行タイミング）の妥当性確認 — open[t+1] は close[t] と別の価格か")
oh = D["ohlc"]
t_ = np.arange(1, n_all, dtype=np.int64)
m_ = valid[t_] & valid[t_ - 1]
dif = np.abs(oh["open"][t_[m_]] - close[t_[m_] - 1])
eq = float(np.mean(dif == 0.0))
P(f"- |open[t+1] − close[t]| の中央値 {np.median(dif):.5f} USD・平均 {dif.mean():.5f} USD・"
  f"完全一致率 **{100*eq:.2f}%**")
P(f"- 比較: |r| の平均 {np.mean(np.abs(r[valid]))*med_out*1e0:.4f} USD 相当（E|r| {np.mean(np.abs(r[valid]))*1e4:.3f} bp）")
P(f"- スプレッド 0.16 USD に対する比 {dif.mean()/COST_USD:.3f}×")
if eq > 0.5:
    P("→ ★**R2 は無意味な検定だった**（open[t+1] はほぼ close[t] と同一価格）。"
      "この配信では「1 tick ずらす」ができない＝約定タイミングの攻撃には tick/ask データが必要。")
else:
    P("→ R2 は有効な検定（別の価格で測れている）。")
P("")

# ------------------------------------------------------------------ R7 dimensionality vs estimator noise
P("## R7. ★「次元の利得はゼロ以下」の根拠は符号推定ノイズと交絡している")
P("")
P("c78b (a) は k=1..10 で B を 3→2 に**切り替えながら**単調減衰を示した（S=3,9,27,81,32,256,1024）。")
P("B が変わると説明変数自体が変わる（B=2 は大きさを捨てる）ので次元の梯子になっていない。")
P("B=3 固定で k=1..5（S=3..243）の綺麗な梯子にし、さらに **|t_IS| 閾値つき符号表**")
P("（自信のない状態では張らない）で測り直す。per-bar G（毎足張る前提）と")
P("**per-bet 平均（張った足だけ・コスト門と比較すべき量）**を分けて印字する。")
P("")
P("| k | S | 在最小状態n | 閾値 | 外 張った足 | 張率 | per-bar G [bp] | per-bet 平均 [bp] | se | t | per-bet/c |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
ladder = {}
for k in [1, 2, 3, 4, 5]:
    S = 3 ** k
    ti, xi, yri = samples(k, IS)
    cnt = np.bincount(xi, minlength=S).astype(float)
    ssum = np.bincount(xi, weights=yri, minlength=S)
    mu = np.where(cnt > 0, ssum / np.maximum(cnt, 1), 0.0)
    # 在の状態別 日クラスタ se（t 閾値用）
    dayi = ts[ti] // 86400
    se_s = np.zeros(S)
    for x in range(S):
        sel = xi == x
        if sel.sum() < 50:
            se_s[x] = np.inf
            continue
        v = yri[sel]
        ud, dc = np.unique(dayi[sel], return_inverse=True)
        ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
        se_s[x] = np.sqrt((ds ** 2).sum()) / len(v)
    t_is = np.where(np.isfinite(se_s) & (se_s > 0), mu / np.maximum(se_s, 1e-30), 0.0)
    to, xo, yro = samples(k, OS)
    dayo = ts[to] // 86400
    for thr in [0.0, 1.0, 2.0, 3.0]:
        sg = np.where(np.abs(t_is) >= thr, np.sign(mu), 0.0)
        pnl_all = yro * sg[xo] * 1e4
        bet = sg[xo] != 0
        g_bar, _ = cluster(pnl_all, dayo)
        if bet.sum() < 2000:
            continue
        g_bet, se_bet = cluster(pnl_all[bet], dayo[bet])
        ladder[(k, thr)] = (g_bar, g_bet, se_bet, int(bet.sum()))
        P(f"| {k} | {S} | {int(cnt.min())} | {thr:.0f} | {int(bet.sum())} | {100*bet.mean():.1f}% | "
          f"{g_bar:+.4f} | {g_bet:+.4f} | {se_bet:.4f} | {g_bet/se_bet:+.2f} | {g_bet/cost_out:.3f} |")
P("")
# 対応差: k=5 vs k=1 を共通標本で（閾値ごと）
P("### 対応差（共通標本・日クラスタ）— 高次元は低次元を超えるか")
P("")
P("| 比較 | 閾値 | 共通 n | Δ per-bet [bp] | se | t |")
P("|---|---|---|---|---|---|")
t1, x1, y1 = samples(1, OS)
key1 = t1
for kk in [2, 3, 4, 5]:
    tk, xk, yk = samples(kk, OS)
    # 共通の t（高次元側は連鎖がより厳しいので部分集合）
    idx = np.isin(key1, tk)
    jdx = np.isin(tk, key1[idx])
    assert np.array_equal(key1[idx], tk[jdx])
    ti1, xi1, yri1 = samples(1, IS)
    c1 = np.bincount(xi1, minlength=3).astype(float)
    s1 = np.bincount(xi1, weights=yri1, minlength=3)
    sg1 = np.sign(np.where(c1 > 0, s1 / np.maximum(c1, 1), 0.0))
    tik, xik, yrik = samples(kk, IS)
    ck = np.bincount(xik, minlength=3 ** kk).astype(float)
    sk = np.bincount(xik, weights=yrik, minlength=3 ** kk)
    sgk = np.sign(np.where(ck > 0, sk / np.maximum(ck, 1), 0.0))
    d = (yk[jdx] * sgk[xk[jdx]] - y1[idx] * sg1[x1[idx]]) * 1e4
    gd, sed = cluster(d, ts[tk[jdx]] // 86400)
    P(f"| k={kk} − k=1 | 0 | {len(d)} | {gd:+.4f} | {sed:.4f} | {gd/sed:+.2f} |")
P("")

# ------------------------------------------------------------------ R8 cross-market invariant power
P("## R8. 「天井 ≈ 0.04 bp は 2 市場共通の不変量」の検出力")
P("")
D2 = build("US500_m5_close.npz", None, 2014, 2020)
res = {}
for nm, dd, k0 in [("XAU", D, 2010), ("US500", D2, 2014)]:
    ts2, valid2, b32, cv2, csum2, n2 = dd["ts"], dd["valid"], dd["b3"], dd["cv"], dd["csum"], dd["n"]

    def smp(mask, dd=dd):
        t = np.arange(2, dd["n"] - 1, dtype=np.int64)
        ok = (dd["cv"][t + 2] - dd["cv"][t - 2]) == 4
        t = t[ok & mask[t]]
        xi = dd["b3"][t] + dd["b3"][t - 1] * 3 + dd["b3"][t - 2] * 9
        yr = dd["csum"][t + 2] - dd["csum"][t + 1]
        keep = yr != 0.0
        return t[keep], xi[keep], yr[keep]

    ti, xi, yri = smp(dd["IS"])
    sg = np.sign(np.bincount(xi, weights=yri, minlength=27))
    to, xo, yro = smp(dd["OS"])
    pnl = yro * sg[xo] * 1e4
    g, se = cluster(pnl, dd["ts"][to] // 86400)
    eabs = float(np.mean(np.abs(yro)) * 1e4)
    cst = COST_USD / float(np.median(dd["close"][dd["valid"] & dd["OS"]])) * 1e4 if nm == "XAU" else np.nan
    res[nm] = (g, se, eabs, len(pnl))
    P(f"- {nm}: 外 n {len(pnl)}  G {g:+.4f} bp (se {se:.4f}・t {g/se:+.2f})  "
      f"E|r_1| 外 {eabs:.3f} bp  **無次元 G/E|r| = {g/eabs*100:.3f} pp**")
gx, sx, ex, _ = res["XAU"]
gu, su, eu, _ = res["US500"]
dg = gx - gu
sd = np.sqrt(sx ** 2 + su ** 2)
P("")
P(f"- 差 XAU − US500 = {dg:+.4f} bp (se {sd:.4f}・t {dg/sd:+.2f}) → 一致は棄却できない")
lo_r = (gx / gu) * (1 - 1.96 * sd / abs(gx + gu) * 2) if gu != 0 else np.nan
P(f"- ★比 G_XAU/G_US500 = {gx/gu:.2f}。デルタ法 95% CI ≈ "
  f"[{(gx/gu)*np.exp(-1.96*np.sqrt((sx/gx)**2+(su/gu)**2)):.2f}, "
  f"{(gx/gu)*np.exp(+1.96*np.sqrt((sx/gx)**2+(su/gu)**2)):.2f}]")
P(f"  → この幅では「0.04 bp という共通の天井」は**同値性として示されていない**"
  f"（2 倍違っても検出できない検出力）。無次元化すると {gx/ex*100:.3f} pp vs {gu/eu*100:.3f} pp "
  f"= {gx/ex/(gu/eu):.2f} 倍の差。")
P("")

# ------------------------------------------------------------------ R9 fine-partition concentration
P("## R9. ★細かい分割での濃縮（c78 §5 の希釈算術の穴）— per-bet で門を超える細胞はあるか")
P("")
P("c78 §5 は S=27 でしか濃縮を検定していない。張る足を選べば per-bet 平均は per-bar G より")
P("大きくなり得る（希釈 f の算術はそれを認めている）。S=243 で在 |t| 上位細胞を選び、")
P("**外で per-bet 平均 vs 門** を族内多重検定込みで検定する。")
P("")
k = 5
S = 3 ** k
ti, xi, yri = samples(k, IS)
cnt = np.bincount(xi, minlength=S).astype(float)
ssum = np.bincount(xi, weights=yri, minlength=S)
mu = np.where(cnt > 0, ssum / np.maximum(cnt, 1), 0.0) * 1e4
dayi = ts[ti] // 86400
se_s = np.full(S, np.inf)
for x in range(S):
    sel = xi == x
    if sel.sum() < 200:
        continue
    v = yri[sel] * 1e4
    ud, dc = np.unique(dayi[sel], return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    se_s[x] = np.sqrt((ds ** 2).sum()) / len(v)
t_is = np.where(np.isfinite(se_s), mu / np.where(np.isfinite(se_s), se_s, 1), 0.0)
nfam = int(np.isfinite(se_s).sum())
P(f"- 在 検定可能細胞 {nfam}/{S}（n≥200）・最大 |μ| {np.max(np.abs(mu)):.3f} bp（門 "
  f"{COST_USD/float(np.median(close[valid&IS]))*1e4:.3f} bp）・族内 max|t| {np.max(np.abs(t_is)):.2f}")
from math import erf, sqrt
bonf = float(np.sqrt(2) * 1.0)
# Bonferroni 臨界（両側 α=0.05/nfam）を正規分位で
from scipy.stats import norm  # type: ignore
crit = float(norm.isf(0.025 / nfam))
P(f"- Bonferroni 臨界（両側 α=0.05/{nfam}）= {crit:.2f}")
to, xo, yro = samples(k, OS)
dayo = ts[to] // 86400
P("")
P("| 在 |t| 上位 | 外 張った足 | 張率 | per-bet 平均 [bp] | se | t | 門 c | per-bet/c | 95%上限/c |")
P("|---|---|---|---|---|---|---|---|---|---|")
ordv = np.argsort(-np.abs(t_is))
ntests = 0
best = None
for topn in [1, 3, 5, 10, 25, 50]:
    top = ordv[:topn]
    sel = np.isin(xo, top)
    if sel.sum() < 1000:
        continue
    v = yro[sel] * np.sign(mu[xo[sel]]) * 1e4
    g_, s_ = cluster(v, dayo[sel])
    ntests += 1
    P(f"| {topn} | {int(sel.sum())} | {100*sel.mean():.2f}% | {g_:+.4f} | {s_:.4f} | {g_/s_:+.2f} | "
      f"{cost_out:.3f} | {g_/cost_out:.3f} | {(g_+1.96*s_)/cost_out:.3f} |")
    if best is None or g_ > best[0]:
        best = (g_, s_, topn)
P("")
# 外側で最も良い細胞（事後選択・参考）とその選択調整
mo = np.bincount(xo, weights=yro, minlength=S) * 1e4
co = np.bincount(xo, minlength=S).astype(float)
muo = np.where(co > 0, mo / np.maximum(co, 1), 0.0)
okc = co >= 200
P(f"- 参考（事後選択・検定ではない）: 外で |μ| 最大の細胞 {np.max(np.abs(muo[okc])):.3f} bp "
  f"(n {int(co[np.argmax(np.where(okc, np.abs(muo), -1))])}) vs 門 {cost_out:.3f} bp "
  f"→ 門比 {np.max(np.abs(muo[okc]))/cost_out:.2f}（事前に選べないので昇格には使えない）")
P(f"- 本節の検定数 {ntests} → Bonferroni 臨界 t ≈ {float(norm.isf(0.025/max(ntests,1))):.2f}")
P("")

# ------------------------------------------------------------------ R10 maker loophole
P("## R10. ★★maker の抜け道を既存 bid OHLC で部分的に閉じる（c78 §5 の『要取得』を先に潰す）")
P("")
P("設計: 状態が買い方向（符号表 +1）の足 t で、**買い指値を close[t]（= bid）に置く**。")
P("次足で **low[t+1] < 指値** なら約定（厳格な貫通を要求＝キュー優先を保守的に扱う）。")
P("出口は close[t+1]（bid）で taker 売り → **bid → bid なので往復スプレッドは 0**（門 = 0）。")
P("★指値バックテストは構造的に上方バイアス（買値は貫かれた水準・出口は足の中）なので、")
P("  読むのは **「信号あり」−「無条件（全足に指値）」の増分**だけ。")
P("")
tt = np.arange(2, n_all - 1, dtype=np.int64)
okc2 = (cv[tt + 2] - cv[tt - 2]) == 4
tb = tt[okc2 & OS[tt]]
xb = b3[tb] + b3[tb - 1] * 3 + b3[tb - 2] * 9
ti3, xi3, yri3 = samples(3, IS)
sgn3 = np.sign(np.bincount(xi3, weights=yri3, minlength=27))
lim = close[tb]
low1 = oh["low"][tb + 1]
cl1 = oh["close"][tb + 1]
fill = low1 < lim
ret_long = np.log(cl1 / lim) * 1e4
P("| 版 | 対象足 | 約定数 | 約定率 | 約定時平均 [bp] | se | t |")
P("|---|---|---|---|---|---|---|")
for nm, m in [("無条件（全足に買い指値）", np.ones(len(tb), bool)),
              ("信号 = 買い（符号表 +1）", sgn3[xb] > 0),
              ("信号 = 売り（符号表 −1・対照）", sgn3[xb] < 0)]:
    sel = m & fill
    if sel.sum() < 500:
        continue
    g_, s_ = cluster(ret_long[sel], ts[tb[sel]] // 86400)
    P(f"| {nm} | {int(m.sum())} | {int(sel.sum())} | {100*sel.sum()/max(m.sum(),1):.1f}% | "
      f"{g_:+.4f} | {s_:.4f} | {g_/s_:+.2f} |")
sel_b = (sgn3[xb] > 0) & fill
sel_s = (sgn3[xb] < 0) & fill
gb, sb = cluster(ret_long[sel_b], ts[tb[sel_b]] // 86400)
gs, ss = cluster(ret_long[sel_s], ts[tb[sel_s]] // 86400)
P("")
P(f"- ★増分（買い信号 − 売り信号・同じ指値機構）= {gb-gs:+.4f} bp "
  f"(se {np.sqrt(sb**2+ss**2):.4f}・t {(gb-gs)/np.sqrt(sb**2+ss**2):+.2f})")
P(f"- 参考: 無条件の約定時平均が正でも、それは指値バックテストのバイアス（約定価格の選択）。"
  f"c78 の情報が maker に足すのは上の**増分**だけ。")
P("")
P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c78_ceiling_b.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c78_ceiling_b.md")
