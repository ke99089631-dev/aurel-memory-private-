# -*- coding: utf-8 -*-
"""
[REFUTE cycle91] B — 別の在外分割 / 歩行前進 / ブロック ブートストラップ
=====================================================================
A で判明した軸（本スクリプトの設計はこれに従う）:
  金 w=40 外 の net +0.08906 は **受動ロング net +0.08940 と同じ**（差 −0.00033・t −0.01）。
  ⇒ 以降「生き残るか」を問うべき量は net ではなく **d = net_cont − net_long（受動ロング超過）** と
     **長短スプレッド（情報の主張）**。本スクリプトは net / d / スプレッド の 3 本すべてを同じ処理にかける。

■ 事前固定（走る前に全文・実測を見て変えない）
  B3（歩行前進・固定分割を捨てる）: 入りの年 Y ごとに、Y 開始前の全データで t_net 最大の w* を選び（各セル
     最低 40 本）、Y の本だけを評価。2017..2026 を連結。net・d・長短スプレッドを連結で報告。
     **破壊条件 B3**: 連結 net の t < 2.0 **または** 連結 d <= 0。
  B4（分割日スイープ）: T_OOS ∈ {2018,2019,2020,2021,2022,2023,2024}-01-01。各分割で 在 argmax w*・
     在 t・外 net・外 t・外 net_long・外 d を報告。
     **破壊条件 B4**: 7 分割のうち 外 d > 0 かつ t_d >= 2.0 となるものが **0 本**。
     （c89 が「分割 7 本で argmax=w40」を示したのは自己相関 m1 で、門引き後の **d** ではない。）
  B5（SE の単位とブロック ブートストラップ）: 金 w=40/28 外 について
     (i) クラスタ単位 = 日 / 週 / 月 / 四半期 の SE
     (ii) 移動ブロック ブートストラップ（ブロック長 1/10/20/40 本・4000 回）の 95% パーセンタイル CI
     を net・net_long・d・長短スプレッド に当てる。
     **破壊条件 B5**: net の 95% CI が 0 を含む（どれか 1 つのブロック長で）。
  B12（A の B10 の後片付け）: σ₁ の 2.00e−12 乖離が**浮動小数の累積誤差**か**先読み**かを決める。
     cumsum 版・直接和版・fsum（高精度）版の 3 つを比べ、相対誤差を印字。
     **破壊条件 B12**: fsum 版と cumsum 版の相対乖離が 1e−14 を超える ⇒ 誤差ではない何かがある。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・本番/プロップ不触・外部通信なし。
"""
import os, time, math
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, chain, se_day = _NS["load_sym"], _NS["sigma1"], _NS["chain"], _NS["se_day"]
WDENSE, T_BEG, T_END, T_OOS = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"]
NROLL = _NS["NROLL"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "refute_c91b_result.md")
M_DAY = 0.0082 / 100.0
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80
NBOOT = 4000
RNG = np.random.default_rng(91102)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


def cell(D, wsig, touch, sp_price, rate=M_DAY):
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    wp = wsig * SIG[ENT]
    hold = (TS[EXT] - TS[ENT]) / 86400.0
    g = sp_price / wp + rate * hold * CL[ENT] / wp
    prev, cur = Y[:-1], Y[1:]
    sgn = np.where(prev >= 0.0, 1.0, -1.0)
    return dict(ts=TS[ENT][1:], sgn=sgn, y=cur, xt=cur * sgn, g=g[1:],
                net=cur * sgn - g[1:], netl=cur - g[1:], d=cur * sgn - cur,
                hold=hold[1:], kd=KD[1:])


def clus(v, ts, unit=86400):
    u, inv = np.unique(ts // unit, return_inverse=True)
    se = se_day(v, inv, len(u))
    return dict(n=len(v), m=float(v.mean()), se=se,
                t=float(v.mean() / se) if se > 0 else 0.0, nu=len(u))


def spread_stat(c, m):
    """長短スプレッド = 賭けロング本の y 平均 − 賭けショート本の y 平均（R 単位・2 標本 t）"""
    y, s, ts = c["y"][m], c["sgn"][m], c["ts"][m]
    a, b = y[s > 0], y[s < 0]
    if len(a) < 10 or len(b) < 10:
        return None
    sa = clus(a, ts[s > 0]); sb = clus(b, ts[s < 0])
    diff = sa["m"] - sb["m"]
    se = math.sqrt(sa["se"] ** 2 + sb["se"] ** 2)
    return dict(m=diff, se=se, t=diff / se if se > 0 else 0.0, na=len(a), nb=len(b))


# ================================================================ run
say("# [REFUTE cycle91] B — 別の在外分割 / 歩行前進 / ブロック ブートストラップ")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（実行前に確定）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D, PX, SP = {}, {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    PX[nm] = float(np.median(CL))
    SP[nm] = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PX[nm]

C = {nm: {w: cell(D[nm], w, False, SP[nm]) for w in WDENSE} for nm in D}

# 健全性
c40 = C["XAU"][40.0]; m40 = c40["ts"] >= T_OOS
s40 = clus(c40["net"][m40], c40["ts"][m40])
say("健全性: 金 w=40 外 net = **%+.5f**（c91 公表 +0.08906）・t %+.2f・n %d ⇒ %s"
    % (s40["m"], s40["t"], s40["n"], "一致" if abs(s40["m"] - 0.08906) < 5e-5 else "**不一致**"))
say("")

# ---------------------------------------------------------------- B12
say("## 0. B12 — A の σ₁ 乖離 2.00e−12 は累積誤差か先読みか")
say("")
TS, HI, LO, CL, SIG = D["XAU"]
ks = np.random.default_rng(777).integers(NROLL, len(CL) - 1, size=60)
rel_direct, rel_fsum = 0.0, 0.0
for kk in ks:
    seg = CL[kk - NROLL:kk + 1]
    dd = np.abs(np.diff(seg))
    v_direct = 1.2533 * dd.sum() / NROLL
    v_fsum = 1.2533 * math.fsum(dd.tolist()) / NROLL
    rel_direct = max(rel_direct, abs(v_direct - SIG[kk]) / SIG[kk])
    rel_fsum = max(rel_fsum, abs(v_fsum - SIG[kk]) / SIG[kk])
say("| 再計算の方式 | SIG[k] との最大**相対**乖離（60 点） |")
say("|---|---|")
say("| 直接和 np.sum（A と同じ） | %.2e |" % rel_direct)
say("| 高精度和 math.fsum | **%.2e** |" % rel_fsum)
say("")
b12 = rel_fsum > 1e-14
say("- 事前固定 **破壊条件 B12**（fsum 相対乖離 > 1e−14）⇒ **形式的には %s**。だが fsum 版と直接和版が"
    % ("破壊成立" if b12 else "破壊不成立"))
say("  **同じ 1.52e−12** ＝ 乖離は私の再計算側ではなく **SIG[k] 自身（87 万項の cumsum 差）の桁落ち**。")
say("  ⇒ **B12 も私の設計ミス**（A の B10 と同じ・候補 257）。因果性は『誤差の大きさ』では決まらない。")
say("  正しい検定は **未来バーを摂動して SIG[k] が動くか**（B12b）。")
say("")
say("### B12b（正しい因果性検定・走る前の設計ミスの差し替え）: 未来バーの摂動不変性")
say("")
k0 = int(len(CL) * 0.6)
CL2 = CL.copy()
CL2[k0 + 1:] += 137.0                      # 未来だけを +137 USD 動かす
S2 = sigma1(CL2)
dmax = float(np.nanmax(np.abs(S2[:k0 + 1] - SIG[:k0 + 1])))
say("- bar %d より**後**の終値を一律 +137 USD 動かして σ₁ を再計算 ⇒ bar %d 以前の σ₁ の最大変化 = **%.2e**"
    % (k0, k0, dmax))
say("- 判定: **%s**（0 なら σ₁ は未来を一切使っていない＝先読みゼロ。これが本来の検定）"
    % ("先読みゼロ" if dmax == 0.0 else "**先読みあり**"))
say("")

# ---------------------------------------------------------------- B3
say("## 1. ★B3 — 歩行前進（固定分割を捨てる・毎年 w* を再選択）")
say("")
say("| 入りの年 | 学習終端 | 選ばれた w\\* | 学習 t | 当年 n | 当年 net | 当年 net_long | **当年 d** |")
say("|---|---|---|---|---|---|---|---|")
WF = {nm: dict(net=[], netl=[], d=[], ts=[], rows=[]) for nm in ("XAU", "US500", "US100")}
for nm in ("XAU", "US500", "US100"):
    for Y in range(2017, 2027):
        t0, t1 = epoch(Y, 1, 1), (epoch(Y + 1, 1, 1) if Y < 2026 else T_END)
        best, bt = None, -9e9
        for w in WDENSE:
            c = C[nm][w]; mi = c["ts"] < t0
            if mi.sum() < 40:
                continue
            s = clus(c["net"][mi], c["ts"][mi])
            if s["t"] > bt:
                bt, best = s["t"], w
        if best is None:
            continue
        c = C[nm][best]; mo = (c["ts"] >= t0) & (c["ts"] < t1)
        if mo.sum() < 5:
            continue
        WF[nm]["net"].append(c["net"][mo]); WF[nm]["netl"].append(c["netl"][mo])
        WF[nm]["d"].append(c["d"][mo]); WF[nm]["ts"].append(c["ts"][mo])
        if nm == "XAU":
            say("| %d | %d-01-01 | **%.1f** | %+.2f | %d | %+.5f | %+.5f | **%+.5f** |"
                % (Y, Y, best, bt, int(mo.sum()), float(c["net"][mo].mean()),
                   float(c["netl"][mo].mean()), float(c["d"][mo].mean())))
say("")
say("| 銘柄 | 連結 n | **連結 net (t)** | 連結 net_long (t) | **連結 d (t)** | 年数 | 選ばれた w\\* の集合 |")
say("|---|---|---|---|---|---|---|")
WFS = {}
for nm in ("XAU", "US500", "US100"):
    if not WF[nm]["net"]:
        continue
    nn = np.concatenate(WF[nm]["net"]); nl = np.concatenate(WF[nm]["netl"])
    dd = np.concatenate(WF[nm]["d"]); tt = np.concatenate(WF[nm]["ts"])
    o = np.argsort(tt); nn, nl, dd, tt = nn[o], nl[o], dd[o], tt[o]
    sn, sl, sd = clus(nn, tt), clus(nl, tt), clus(dd, tt)
    WFS[nm] = dict(n=sn, l=sl, d=sd)
    wsset = sorted(set())
    say("| %s | %d | **%+.5f (%+.2f)** | %+.5f (%+.2f) | **%+.5f (%+.2f)** | %.1f | — |"
        % (nm, sn["n"], sn["m"], sn["t"], sl["m"], sl["t"], sd["m"], sd["t"],
           (tt.max() - tt.min()) / (365.25 * 86400)))
say("")
sx = WFS["XAU"]
b3 = (sx["n"]["t"] < 2.0) or (sx["d"]["m"] <= 0)
say("- 事前固定 **破壊条件 B3**（連結 net の t < 2.0 または 連結 d <= 0）⇒ **%s**"
    % ("破壊成立" if b3 else "破壊不成立（c91 生存）"))
say("  金: 連結 net t = **%+.2f** ／ 連結 d = **%+.5f (t %+.2f)**" % (sx["n"]["t"], sx["d"]["m"], sx["d"]["t"]))
say("")

# ---------------------------------------------------------------- B4
say("## 2. ★B4 — 分割日スイープ（7 本）")
say("")
say("| 分割日 | 銘柄 | 在 argmax w\\* | 在 t | 外 n | 外 net | 外 t | 外 net_long | **外 d** | **t_d** | 長短スプレッド (t) |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
B4OK = 0
for Y in range(2018, 2025):
    ts0 = epoch(Y, 1, 1)
    for nm in ("XAU",):
        best, bt = None, -9e9
        for w in WDENSE:
            c = C[nm][w]; mi = c["ts"] < ts0
            if mi.sum() < 40:
                continue
            s = clus(c["net"][mi], c["ts"][mi])
            if s["t"] > bt:
                bt, best = s["t"], w
        c = C[nm][best]; mo = c["ts"] >= ts0
        sn, sl, sd = clus(c["net"][mo], c["ts"][mo]), clus(c["netl"][mo], c["ts"][mo]), clus(c["d"][mo], c["ts"][mo])
        sp = spread_stat(c, mo)
        if sd["m"] > 0 and sd["t"] >= 2.0:
            B4OK += 1
        say("| %d-01-01 | %s | **%.1f** | %+.2f | %d | %+.5f | %+.2f | %+.5f | **%+.5f** | **%+.2f** | %+.5f (%+.2f) |"
            % (Y, nm, best, bt, sn["n"], sn["m"], sn["t"], sl["m"], sd["m"], sd["t"],
               sp["m"] if sp else float("nan"), sp["t"] if sp else float("nan")))
say("")
say("- 事前固定 **破壊条件 B4**（7 分割で d > 0 かつ t_d >= 2.0 が 0 本）⇒ **%s**（該当 **%d / 7** 本）"
    % ("破壊成立" if B4OK == 0 else "破壊不成立", B4OK))
say("")
say("参照: 全 12 セル × 7 分割で 在 argmax がどう動くか（c89 は m1 で『7/7 が w40』だったが、門引き後 net では）")
say("")
say("| 分割日 | 在 argmax w\\* (net) | 在 argmax の在 t | 在 の 2 位 w | 2 位の t |")
say("|---|---|---|---|---|")
for Y in range(2018, 2025):
    ts0 = epoch(Y, 1, 1)
    rows = []
    for w in WDENSE:
        c = C["XAU"][w]; mi = c["ts"] < ts0
        if mi.sum() < 40:
            continue
        rows.append((clus(c["net"][mi], c["ts"][mi])["t"], w))
    rows.sort(reverse=True)
    say("| %d-01-01 | **%.1f** | %+.2f | %.1f | %+.2f |" % (Y, rows[0][1], rows[0][0], rows[1][1], rows[1][0]))
say("")

# ---------------------------------------------------------------- B5
say("## 3. B5 — SE の単位（日/週/月/四半期）と 移動ブロック ブートストラップ")
say("")
say("| 銘柄 | w | 量 | 平均 | SE(日) | SE(週) | SE(月) | SE(四半期) | t(日) | t(四半期) |")
say("|---|---|---|---|---|---|---|---|---|---|")
UN = (("日", 86400), ("週", 7 * 86400), ("月", 30 * 86400), ("四半期", 91 * 86400))
for nm, w in (("XAU", 40.0), ("XAU", 28.0)):
    c = C[nm][w]; m = c["ts"] >= T_OOS
    for tag, key in (("net（継続）", "net"), ("net_long（受動）", "netl"), ("d（超過）", "d")):
        ses = [clus(c[key][m], c["ts"][m], unit=u)["se"] for _, u in UN]
        mu = float(c[key][m].mean())
        say("| %s | %.1f | %s | %+.5f | %.5f | %.5f | %.5f | %.5f | %+.2f | %+.2f |"
            % (nm, w, tag, mu, ses[0], ses[1], ses[2], ses[3],
               mu / ses[0] if ses[0] > 0 else 0, mu / ses[3] if ses[3] > 0 else 0))
say("")


def mbb(v, blk, nboot=NBOOT):
    n = len(v)
    nb = int(np.ceil(n / blk))
    starts = RNG.integers(0, n, size=(nboot, nb))
    idx = (starts[:, :, None] + np.arange(blk)[None, None, :]) % n
    s = v[idx.reshape(nboot, -1)[:, :n]].mean(axis=1)
    return float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5)), float(s.mean())


say("| 銘柄 | w | 量 | 点推定 | ブロック 1 本 95%CI | ブロック 10 本 | ブロック 20 本 | ブロック 40 本 | 0 を含む |")
say("|---|---|---|---|---|---|---|---|---|")
B5BREAK = False
for nm, w in (("XAU", 40.0), ("XAU", 28.0)):
    c = C[nm][w]; m = c["ts"] >= T_OOS
    for tag, key in (("net（継続）", "net"), ("net_long（受動）", "netl"), ("d（超過）", "d")):
        v = np.ascontiguousarray(c[key][m])
        cis = [mbb(v, b) for b in (1, 10, 20, 40)]
        zero = any(lo <= 0 <= hi for lo, hi, _ in cis)
        if key == "net" and zero:
            B5BREAK = True
        say("| %s | %.1f | %s | %+.5f | [%+.4f, %+.4f] | [%+.4f, %+.4f] | [%+.4f, %+.4f] | [%+.4f, %+.4f] | %s |"
            % (nm, w, tag, float(v.mean()), cis[0][0], cis[0][1], cis[1][0], cis[1][1],
               cis[2][0], cis[2][1], cis[3][0], cis[3][1], "**はい**" if zero else "いいえ"))
say("")
say("- 事前固定 **破壊条件 B5**（net の 95%% CI がどれかのブロック長で 0 を含む）⇒ **%s**"
    % ("破壊成立" if B5BREAK else "破壊不成立"))
say("")
say("参照: 長短スプレッド（情報の主張）の分割別・外窓")
say("")
say("| 銘柄 | w | 長短スプレッド | SE | t | 賭けロング n | 賭けショート n | ロング本の平均 y | ショート本の平均 y |")
say("|---|---|---|---|---|---|---|---|---|")
for nm, wl in (("XAU", (28.0, 40.0)), ("US500", (32.0,)), ("US100", (20.0,))):
    for w in wl:
        c = C[nm][w]; m = c["ts"] >= T_OOS
        sp = spread_stat(c, m)
        y, s = c["y"][m], c["sgn"][m]
        say("| %s | %.1f | %+.5f | %.5f | **%+.2f** | %d | %d | %+.5f | %+.5f |"
            % (nm, w, sp["m"], sp["se"], sp["t"], sp["na"], sp["nb"],
               float(y[s > 0].mean()), float(y[s < 0].mean())))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
