# -*- coding: utf-8 -*-
"""
[REFUTE cycle91] A — 受動ロング benchmark / 実装ラグ / バリアの退化 / 先読み監査
=============================================================================
標的（c91 §4 の支持根拠・逐語）:
  「金 w*=40 は 外 で net +0.089R/本 (t +2.16)・82 本/年・1 四半期では壊れない・暦年 6/6 正・
    OHLC 接触定義ではむしろ強い・訂正済み族帰無で FW p 0.037」
  判定 = R3 UNDECIDED。c91 自身の最重大反証は「ドリフトと継続が識別されない」。
  ⇒ 本スクリプトは c91 が**測っていない 1 点**を突く:
     c91 のドリフト除去は 2 つとも**模型/等重み**（side 中立・μ̂ 模型）。
     **受動ロング（同じ本・同じ門・同じ R 正規化で s_i ≡ +1）との対戦**は一度も印字されていない。
     戦略が同じ窓の同じ商品の**定数ロングに勝てない**なら、経済的主張は消える（模型ゼロ・無仮定）。

■ 事前固定（走る前に全文を書く・実測を見て変えない）
  母数・定義・門は c91 の cell()/agg() を**逐語再利用**（c89 prefix 経由）。窓/在外/格子も同じ。
  健全性ゲート: 金 w=40 外 の net = +0.08906 ／ t = +2.16 ／ n = 445 を小数 5 桁で再現すること。
                再現しなければ以降の数字は**全部捨てる**（印字して終了）。

  B1（受動ロング benchmark・本命）:
     net_cont_i = y_i·s_i − g_i   （c91 の主統計量・s_i = sign(y_{i−1})）
     net_long_i = y_i      − g_i   （**同じ本・同じ門・s_i ≡ +1**）
     差 d_i = net_cont_i − net_long_i = y_i·(s_i − 1) = −2·y_i·1{s_i = −1}
     SE は c91 と同じ建玉日クラスタ（se_day 逐語）。
     **破壊条件 B1**: 金 w*=40 外 で (a) net_long > 0 かつ (b) d の |t| < 2.0 かつ (c) |d| < 0.20·net_cont
       ⇒ 「barrier 継続」は**受動ロングに対して経済的な上積みを持たない**。c91 §4 の「net +0.089」は
          継続の値段ではなく**この窓で金を持っていた値段**。記述（条件付き平均の分離）だけが残る。
     生存条件: d の t >= 2.0（継続が受動ロングを有意に上回る）。

  B2（実装ラグ）: c91 の chain は `i = hit` ＝ **前の本の出口バーの終値で次を建てる**。
     終値横断バリアでは「その終値を見てから」でないと符号が確定しない。1 バー（5 分）/2 バー/6 バー
     （30 分）遅れて建てる chain_lag を書き、同じ門・同じ R 正規化で 外 net を測る。
     **破壊条件 B2**: lag=1 で 金 w*=40 外 net <= 0 または t < 1.0。
     （lag は信号を遅らせない。y_{i−1} の符号は出口バーの終値で既知。建玉だけを遅らせる。）

  B8（バリアの退化）: w=40 は hmax=1440 バー に対して平均保有 4.45 暦日。TIME 切れ比率を印字し、
     さらに**バリアを完全に外した固定ホライズン tiling**（H = w=40 外 の保有バー中位数・同じ σ₁ 正規化・
     同じ門）で net を測る。
     **破壊条件 B8**: TIME 切れ比率 > 0.50 かつ 固定ホライズン net が c91 の net と 0.5·SE 以内
       ⇒ バリアは装飾で、族は **固定ホライズン TSMOM**（c65 で既に null）の言い換え。外窓も c65 と共有
          ＝ 新しい在外証拠ではない。

  B7（コスト現実性）: 金の往復スプレッド 0.16 → 0.30 / 0.50 USD、carry 3%/年 → 8% / 16%。
     **破壊条件 B7**: いずれかの現実的な組で 外 net <= 0。
     （私の予想: w=40 は wp ≈ 27 USD で定額門が 0.004R しかないので**壊れない＝私の負け**。宣言しておく。）

  B10（先読み・サバイバーシップ監査）: σ₁ の因果性を独立ループで再計算して最大乖離を印字／
     ENT[i+1] == EXT[i] の chain 性質／EXT > ENT／建玉時刻 >= 信号時刻／npz の終端と再記述の有無。
     **破壊条件 B10**: 乖離 > 1e−12 または 建玉時刻 < 信号時刻 の本が 1 本でも存在。
     （私の予想: 通過＝私の負け。宣言しておく。）

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・本番/プロップ不触・外部通信なし。
      書込は AUREL_RESEARCH/data/ のみ。
"""
import os, time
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
NROLL, HMAX = _NS["NROLL"], _NS["HMAX"]

BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data", "refute_c91a_result.md")

M_DAY = 0.0082 / 100.0
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


# ---------------------------------------------------------------- c91 逐語
def cell(D, wsig, touch, sp_price, cost_mult=1.0, rate=M_DAY, lag=0):
    """c91 の cell() を逐語 ＋ lag（建玉のみ遅らせる）だけ追加"""
    TS, HI, LO, CL, SIG = D
    if lag == 0:
        ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    else:
        ENT, EXT, Y, KD = chain_lag(TS, HI, LO, CL, wsig * SIG, touch, lag)
    if len(Y) < 3:
        return None
    wp = wsig * SIG[ENT]
    hold_cal = (TS[EXT] - TS[ENT]) / 86400.0
    gf = cost_mult * sp_price / wp
    gc = cost_mult * rate * hold_cal * CL[ENT] / wp
    prev, cur = Y[:-1], Y[1:]
    sgn = np.where(prev >= 0.0, 1.0, -1.0)
    xt = cur * sgn
    g = gf[1:] + gc[1:]
    return dict(ts=TS[ENT][1:], ts_sig=TS[EXT][:-1], sgn=sgn, xt=xt, y=cur,
                gf=gf[1:], gc=gc[1:], g=g, net=xt - g, hold=hold_cal[1:],
                wp=wp[1:], px=CL[ENT][1:], kd=KD[1:], ent=ENT[1:], ext=EXT[1:],
                nties=int((prev == 0.0).sum()))


def chain_lag(TS, HI, LO, CL, wvec, touch, lag, hmax=HMAX, i0=NROLL):
    """c89 chain と同一。違いは次の建玉を出口バー + lag にすること（信号は遅らせない）"""
    n = len(CL)
    cap = n // 2 + 8
    ent = np.empty(cap, dtype=np.int64); ext = np.empty(cap, dtype=np.int64)
    yy = np.empty(cap); kd = np.empty(cap, dtype=np.int8)
    kc = 0; i = i0; chunks = (16, 64, 256, 1024)
    while i < n - 1:
        w = wvec[i]
        if not np.isfinite(w) or w <= 0:
            i += 1; continue
        P = CL[i]; up = P + w; dn = P - w; end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; kd_ = 1; ci = 0
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1; ke = min(j + step, end)
            if touch:
                bu = HI[j:ke] >= up; bl = LO[j:ke] <= dn
            else:
                bu = CL[j:ke] >= up; bl = CL[j:ke] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    yv = -1.0; kd_ = 2
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; kc += 1
        i = hit + lag
        if i >= n - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc]


def stat(v, ts):
    day = ts // 86400
    u, inv = np.unique(day, return_inverse=True)
    se = se_day(v, inv, len(u))
    return dict(n=len(v), m=float(v.mean()), se=se,
                t=float(v.mean() / se) if se > 0 else 0.0, mde=MDE_K * se, ndays=len(u))


def agg(c, mask=None):
    if c is None:
        return None
    m = slice(None) if mask is None else mask
    ts = c["ts"][m]
    if len(ts) < 40:
        return None
    o = stat(c["net"][m], ts)
    o["m1t"] = float(c["xt"][m].mean()); o["gate"] = float(c["g"][m].mean())
    o["gf"] = float(c["gf"][m].mean()); o["gc"] = float(c["gc"][m].mean())
    o["hold"] = float(c["hold"][m].mean())
    o["time_rate"] = float((c["kd"][m] == 0).mean())
    yrs = (ts.max() - ts.min()) / (365.25 * 86400.0)
    o["years"] = yrs; o["bets_yr"] = len(ts) / max(yrs, 1e-9)
    return o


# ================================================================ run
say("# [REFUTE cycle91] A — 受動ロング benchmark / 実装ラグ / バリア退化 / 先読み監査")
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

# ---------------------------------------------------------------- 健全性ゲート
say("## 0. 健全性ゲート — c91 主セル（金 w=40 外）の再現")
say("")
C40 = cell(D["XAU"], 40.0, False, SP["XAU"])
M40 = C40["ts"] >= T_OOS
A40 = agg(C40, M40)
TGT = dict(net=0.08906, t=2.16, n=445, m1t=0.11315, gate=0.0241, hold=4.45)
ok_net = abs(A40["m"] - TGT["net"]) < 5e-5
ok_n = A40["n"] == TGT["n"]
say("| 量 | c91 公表 | 本スクリプト | 一致 |")
say("|---|---|---|---|")
say("| 外 n | %d | %d | %s |" % (TGT["n"], A40["n"], ok_n))
say("| 外 net | %+.5f | **%+.5f** | %s |" % (TGT["net"], A40["m"], ok_net))
say("| 外 t | %+.2f | **%+.2f** | %s |" % (TGT["t"], A40["t"], abs(A40["t"] - TGT["t"]) < 0.01))
say("| 外 m1t | %+.5f | %+.5f | %s |" % (TGT["m1t"], A40["m1t"], abs(A40["m1t"] - TGT["m1t"]) < 5e-5))
say("| 外 総門 | %.4f | %.4f | %s |" % (TGT["gate"], A40["gate"], abs(A40["gate"] - TGT["gate"]) < 5e-4))
say("| 外 暦保有日 | %.2f | %.2f | %s |" % (TGT["hold"], A40["hold"], abs(A40["hold"] - TGT["hold"]) < 5e-3))
say("")
GATE_OK = ok_net and ok_n
say("- **健全性ゲート = %s**" % ("通過（以降の数字は c91 と同じ土台）" if GATE_OK else "**失敗 — 以降は捨てる**"))
say("")
if not GATE_OK:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    raise SystemExit("sanity gate failed")

# ---------------------------------------------------------------- B1
say("## 1. ★B1 — 受動ロング benchmark（c91 が印字していない 1 点・模型ゼロ）")
say("")
say("同じ本・同じ門・同じ R 正規化で s_i を +1 に固定しただけ。差 d_i = y_i·(s_i − 1) = −2·y_i·1{s_i=−1}。")
say("")
say("| 銘柄 | w | 外 n | 継続 net (t) | **受動ロング net (t)** | 常時ショート net | **差 d = 継続 − ロング (t)** | d の MDE | d / 継続 net |")
say("|---|---|---|---|---|---|---|---|---|")
B1 = {}
for nm, wl in (("XAU", (28.0, 40.0, 48.0)), ("US500", (32.0,)), ("US100", (20.0, 32.0))):
    for w in wl:
        c = cell(D[nm], w, False, SP[nm]); m = c["ts"] >= T_OOS
        ts = c["ts"][m]
        nc = c["net"][m]
        nl = c["y"][m] - c["g"][m]
        ns = -c["y"][m] - c["g"][m]
        d = nc - nl
        sc, sl, ss, sd = stat(nc, ts), stat(nl, ts), stat(ns, ts), stat(d, ts)
        B1[(nm, w)] = dict(c=sc, l=sl, d=sd)
        say("| %s | %.1f | %d | %+.5f (%+.2f) | **%+.5f (%+.2f)** | %+.5f | **%+.5f (%+.2f)** | %.5f | %.3f |"
            % (nm, w, sc["n"], sc["m"], sc["t"], sl["m"], sl["t"], ss["m"],
               sd["m"], sd["t"], sd["mde"], sd["m"] / sc["m"] if sc["m"] != 0 else float("nan")))
say("")
k = ("XAU", 40.0)
sc, sl, sd = B1[k]["c"], B1[k]["l"], B1[k]["d"]
b1a = sl["m"] > 0
b1b = abs(sd["t"]) < 2.0
b1c = abs(sd["m"]) < 0.20 * abs(sc["m"])
say("- 事前固定 **破壊条件 B1** = (a) 受動ロング net > 0 **%s** ／ (b) |t_d| < 2.0 **%s**（|t_d| = %.2f）"
    % (b1a, b1b, abs(sd["t"])))
say("  ／ (c) |d| < 0.20·net_cont **%s**（d/net = %.3f）⇒ **B1 = %s**"
    % (b1c, sd["m"] / sc["m"], "破壊成立" if (b1a and b1b and b1c) else "破壊不成立（c91 生存）"))
say("")
say("| 補助: 外窓の金の受動ロングそのもの（R 単位・同じ本の平均 y） | 値 |")
say("|---|---|")
cc = cell(D["XAU"], 40.0, False, SP["XAU"]); mm_ = cc["ts"] >= T_OOS
say("| 平均 y（符号を付けない素の次本リターン） | %+.5f |" % float(cc["y"][mm_].mean()))
say("| 平均 y·sign(y₋₁)（c91 の分子 m1t） | %+.5f |" % float(cc["xt"][mm_].mean()))
say("| 差（＝継続の符号選別が稼いだ分子） | **%+.5f** |" % float((cc["xt"][mm_] - cc["y"][mm_]).mean()))
say("| 賭けロング本の平均 y (n) | %+.5f (%d) |"
    % (float(cc["y"][mm_][cc["sgn"][mm_] > 0].mean()), int((cc["sgn"][mm_] > 0).sum())))
say("| 賭けショート本の平均 y (n) | %+.5f (%d) |"
    % (float(cc["y"][mm_][cc["sgn"][mm_] < 0].mean()), int((cc["sgn"][mm_] < 0).sum())))
say("")

# ---------------------------------------------------------------- B2
say("## 2. B2 — 実装ラグ（建玉だけを遅らせる・信号は遅らせない）")
say("")
say("| 銘柄 | w | lag [バー] | 外 n | m1t | 総門 | **外 net** | SE | **t** | 基準からの Δnet |")
say("|---|---|---|---|---|---|---|---|---|---|")
LAG = {}
for nm, wl in (("XAU", (28.0, 40.0)), ("US100", (20.0,))):
    for w in wl:
        base = None
        for lg in (0, 1, 2, 6):
            c = cell(D[nm], w, False, SP[nm], lag=lg)
            a = agg(c, c["ts"] >= T_OOS)
            if a is None:
                say("| %s | %.1f | %d | 標本不足 | | | | | | |" % (nm, w, lg)); continue
            if lg == 0:
                base = a["m"]
            LAG[(nm, w, lg)] = a
            say("| %s | %.1f | **%d** | %d | %+.5f | %.4f | **%+.5f** | %.5f | **%+.2f** | %+.5f |"
                % (nm, w, lg, a["n"], a["m1t"], a["gate"], a["m"], a["se"], a["t"], a["m"] - base))
say("")
l1 = LAG.get(("XAU", 40.0, 1))
b2 = (l1 is not None) and ((l1["m"] <= 0) or (l1["t"] < 1.0))
say("- 事前固定 **破壊条件 B2**（lag=1 で net <= 0 または t < 1.0）⇒ **%s**（lag1 net %+.5f・t %+.2f）"
    % ("破壊成立" if b2 else "破壊不成立（c91 生存）", l1["m"], l1["t"]))
say("")

# ---------------------------------------------------------------- B8
say("## 3. B8 — バリアの退化（TIME 切れ比率 と バリアを外した固定ホライズン tiling）")
say("")
say("| 銘柄 | w | 外 n | **TIME 切れ比率** | バリア到達比率 | 平均保有バー | 中位保有バー | hmax |")
say("|---|---|---|---|---|---|---|---|")
HB = {}
for nm, wl in (("XAU", (6.0, 20.0, 28.0, 40.0, 48.0)), ("US100", (20.0,)), ("US500", (32.0,))):
    for w in wl:
        c = cell(D[nm], w, False, SP[nm]); m = c["ts"] >= T_OOS
        nb = (c["ext"][m] - c["ent"][m])
        tr = float((c["kd"][m] == 0).mean())
        HB[(nm, w)] = int(np.median(nb))
        say("| %s | %.1f | %d | **%.3f** | %.3f | %.0f | %d | %d |"
            % (nm, w, int(m.sum()), tr, 1 - tr, nb.mean(), int(np.median(nb)), HMAX))
say("")
say("**TIME 切れ本 と バリア到達本 への net の分解（金 w=40 外）**")
say("")
c = C40; m = M40
for tag, sel in (("バリア到達 (|y| = 1)", c["kd"][m] != 0), ("TIME 切れ (|y| < 1)", c["kd"][m] == 0)):
    v = c["net"][m][sel]; tsv = c["ts"][m][sel]
    if len(v) >= 10:
        s = stat(v, tsv)
        say("- %s: n %d (%.1f%%)・net %+.5f (t %+.2f)・Σnet 寄与 %.1f%%"
            % (tag, s["n"], 100.0 * s["n"] / int(m.sum()), s["m"], s["t"],
               100.0 * v.sum() / c["net"][m].sum()))
    else:
        say("- %s: n %d（標本不足）" % (tag, len(v)))
say("")
say("**固定ホライズン tiling（バリア完全撤去・H = 金 w=40 外 の中位保有バー・同じ σ₁ 正規化と門）**")
say("")
say("| 銘柄 | w（正規化のみ） | H [バー] | 外 n | m1t | 総門 | **net** | SE | **t** | c91 net | Δ / SE |")
say("|---|---|---|---|---|---|---|---|---|---|---|")


def tiling(Dx, wsig, H, sp_price, rate=M_DAY):
    TS, HI, LO, CL, SIG = Dx
    idx = np.arange(NROLL, len(CL) - 1, H, dtype=np.int64)
    good = np.isfinite(SIG[idx]) & (SIG[idx] > 0)
    idx = idx[good]
    ent, ext = idx[:-1], idx[1:]
    wp = wsig * SIG[ent]
    y = (CL[ext] - CL[ent]) / wp
    hold = (TS[ext] - TS[ent]) / 86400.0
    g = sp_price / wp + rate * hold * CL[ent] / wp
    sgn = np.where(y[:-1] >= 0.0, 1.0, -1.0)
    return dict(ts=TS[ent][1:], y=y[1:], sgn=sgn, xt=y[1:] * sgn, g=g[1:],
                net=y[1:] * sgn - g[1:], hold=hold[1:])


for nm, w in (("XAU", 40.0), ("XAU", 28.0), ("US100", 20.0), ("US500", 32.0)):
    H = HB[(nm, w)]
    tl = tiling(D[nm], w, H, SP[nm])
    mt = tl["ts"] >= T_OOS
    s = stat(tl["net"][mt], tl["ts"][mt])
    cref = cell(D[nm], w, False, SP[nm]); aref = agg(cref, cref["ts"] >= T_OOS)
    say("| %s | %.1f | %d | %d | %+.5f | %.4f | **%+.5f** | %.5f | **%+.2f** | %+.5f | %.2f |"
        % (nm, w, H, s["n"], float(tl["xt"][mt].mean()), float(tl["g"][mt].mean()),
           s["m"], s["se"], s["t"], aref["m"], (s["m"] - aref["m"]) / max(aref["se"], 1e-12)))
    if (nm, w) == ("XAU", 40.0):
        TILE40 = (s, aref)
say("")
tr40 = float((C40["kd"][M40] == 0).mean())
s_t, a_r = TILE40
b8 = (tr40 > 0.50) and (abs(s_t["m"] - a_r["m"]) < 0.5 * a_r["se"])
say("- 事前固定 **破壊条件 B8**（TIME 比率 > 0.50 **かつ** 固定ホライズン net が c91 net の 0.5·SE 以内）")
say("  ⇒ TIME 比率 = **%.3f**・|Δ| / SE = **%.2f** ⇒ **%s**"
    % (tr40, abs(s_t["m"] - a_r["m"]) / max(a_r["se"], 1e-12), "破壊成立" if b8 else "破壊不成立"))
say("")

# ---------------------------------------------------------------- B7
say("## 4. B7 — コスト現実性（往復スプレッドと carry を同時に上げる）")
say("")
say("| 銘柄 | w | 往復スプレッド [USD] | carry [%/年] | 定額門 | 保有比例門 | 総門 | **外 net** | t |")
say("|---|---|---|---|---|---|---|---|---|")
B7NEG = False
for w in (28.0, 40.0):
    for sp in (0.16, 0.30, 0.50):
        for rt in (0.03, 0.08, 0.16):
            c = cell(D["XAU"], w, False, sp, rate=rt / 365.0)
            a = agg(c, c["ts"] >= T_OOS)
            flag = "**" if a["m"] <= 0 else ""
            if a["m"] <= 0 and sp <= 0.30 and rt <= 0.08:
                B7NEG = True
            say("| XAU | %.1f | %.2f | %.0f | %.4f | %.4f | %.4f | %s%+.5f%s | %+.2f |"
                % (w, sp, 100 * rt, a["gf"], a["gc"], a["gate"], flag, a["m"], flag, a["t"]))
say("")
say("- 事前固定 **破壊条件 B7**（スプレッド <= 0.30 かつ carry <= 8%%/年 の組で net <= 0）⇒ **%s**"
    % ("破壊成立" if B7NEG else "破壊不成立（**私の予想どおり＝私の負け**）"))
say("")

# ---------------------------------------------------------------- B10
say("## 5. B10 — 先読み・サバイバーシップ監査")
say("")
TS, HI, LO, CL, SIG = D["XAU"]
RNGa = np.random.default_rng(777)
ks = RNGa.integers(NROLL, len(CL) - 1, size=400)
dev = 0.0
for kk in ks:
    seg = CL[kk - NROLL:kk + 1]                       # 独立ループ: bar kk までの終値のみ
    man = 1.2533 * np.abs(np.diff(seg)).sum() / NROLL
    dev = max(dev, abs(man - SIG[kk]))
say("- σ₁ の因果性（400 点を独立ループで再計算・**bar k までの終値のみ**使用）: 最大乖離 **%.2e**" % dev)
ent, ext = C40["ent"], C40["ext"]
chain_ok = bool(np.all(ent[1:] == ext[:-1]))
pos_ok = bool(np.all(ext > ent))
sig_ok = bool(np.all(C40["ts"] >= C40["ts_sig"]))
same_bar = int((C40["ts"] == C40["ts_sig"]).sum())
say("- chain 性質 ENT[i+1] == EXT[i]: **%s**（lag=0 ＝ 出口バーの終値で建玉）" % chain_ok)
say("- EXT > ENT（出口は建玉より後）: **%s**" % pos_ok)
say("- 建玉時刻 >= 信号時刻（y₋₁ の確定時刻）: **%s**（**同一バー = %d / %d 本 ＝ 100%% が同一バー**）"
    % (sig_ok, same_bar, len(C40["ts"])))
say("- 窓の終端 = %s（T_END 2026-06-09 で 3 銘柄を揃え・npz は 11/06〜11/10 作成で以後未更新）"
    % datetime.fromtimestamp(int(TS[-1]), timezone.utc).strftime("%Y-%m-%d"))
say("- サバイバーシップ: 金・US500・US100 はいずれも連続指数/現物で上場廃止の選別は無い。"
    "ただし**銘柄 3 本は c89 で選ばれた集合**（選択は銘柄軸に残る＝B6 で扱う）。")
b10 = (dev > 1e-12) or (not sig_ok)
say("- 事前固定 **破壊条件 B10** ⇒ **%s**"
    % ("破壊成立" if b10 else "破壊不成立（先読みゼロ・**私の予想どおり＝私の負け**）"))
say("")
say("  ただし記述として残す: **建玉は 445/445 本すべて信号バーと同一バー**。終値横断バリアの")
say("  「その終値を見て同じ終値で建てる」は理論上の境界で、B2 がその境界の値段を測っている。")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
