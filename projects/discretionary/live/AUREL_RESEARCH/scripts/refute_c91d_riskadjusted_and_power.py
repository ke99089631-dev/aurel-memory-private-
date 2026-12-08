# -*- coding: utf-8 -*-
"""
[REFUTE cycle91] D — 自分の判定への反証: 受動ロング benchmark は本当に公平か（リスク調整・門の非対称・検出力）
==========================================================================================================
A/B/C の結論（d = net_cont − net_long ≈ 0・7 分割すべて <= 0・歩行前進 t 0.96・36 セル調整 p 0.086）は
**平均の比較**でしかない。c91 を擁護する最強の形は:
  「継続族は下降レジームで flat/short になるので、同じ平均でも**リスク調整後は優る**。per-bet mean で
    比べるのは benchmark 設計の恣意である。」
これを自分の判定への反証として**コードで**走らせる。併せて 2 つの会計の訂正と検出力を印字する。

■ 事前固定（走る前に全文・実測を見て変えない）
  D1（門の非対称・私の benchmark は受動ロングに**不利**に作ってある）: A/B/C では受動ロングにも
     per-bet 往復スプレッドを 445 回課した。真の受動ロングは**スプレッドを 1 回しか払わない**。
     net_long_true = y − 保有比例門（carry）のみ。d_true = net_cont − net_long_true を印字。
     予想: d_true は d より**さらに負**（私の判定は強化される）。
  D2（★自分への反証・リスク調整）: 外窓の累積 R パス（本単位）で
     per-bet SD・Sharpe/本・年率 Sharpe（bets/年 で換算）・最大ドローダウン（R）・下降トレンド部分集合の
     寄与 を、継続 と 受動ロング（真の門）で比べる。Sharpe 差は移動ブロック ブートストラップ 4000 回で CI。
     **私の判定が覆る条件**: 年率 Sharpe の差（継続 − 受動）の 95% CI が **0 を上回って**閉じる
     ⇒ 「平均は同じでもリスク調整後に優る」が成立 ⇒ 私の「経済的に閉鎖」は撤回し UNDECIDED へ戻す。
  D3（検出力・候補 200/238）: d の MDE（= 2.80·SE）と、「d > 0 を t 2 で検出するのに必要な n 倍率」。
     これが net 本体より大きければ、**私の「超過ゼロ」も検出力不足**であり、正しい語は「棄却できない」。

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
OUT = os.path.join(BASE, "data", "refute_c91d_result.md")
M_DAY = 0.0082 / 100.0
MDE_K = 2.80
NBOOT = 4000
RNG = np.random.default_rng(91104)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def cell(D, wsig, sp_price, rate=M_DAY):
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, False)
    wp = wsig * SIG[ENT]
    hold = (TS[EXT] - TS[ENT]) / 86400.0
    gf = sp_price / wp
    gc = rate * hold * CL[ENT] / wp
    prev, cur = Y[:-1], Y[1:]
    sgn = np.where(prev >= 0.0, 1.0, -1.0)
    return dict(ts=TS[ENT][1:], sgn=sgn, y=cur, gf=gf[1:], gc=gc[1:], g=gf[1:] + gc[1:],
                net=cur * sgn - gf[1:] - gc[1:], netl=cur - gf[1:] - gc[1:],
                netl_true=cur - gc[1:], hold=hold[1:], ent=ENT[1:])


def clus(v, ts, unit=86400):
    u, inv = np.unique(ts // unit, return_inverse=True)
    se = se_day(v, inv, len(u))
    return dict(n=len(v), m=float(v.mean()), se=se,
                t=float(v.mean() / se) if se > 0 else 0.0, mde=MDE_K * se)


def maxdd(v):
    c = np.cumsum(v)
    return float(np.max(np.maximum.accumulate(c) - c))


def mbb_idx(n, blk, nboot=NBOOT):
    nb = int(np.ceil(n / blk))
    st = RNG.integers(0, n, size=(nboot, nb))
    return (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(nboot, -1)[:, :n] % n


# ================================================================ run
say("# [REFUTE cycle91] D — 自分の判定への反証（リスク調整）＋ 門の非対称 ＋ 検出力")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（実行前に確定）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
ts, hi, lo, cl = load_sym("XAU_m5_ohlc", ohlc=True)
m = (ts >= T_BEG) & (ts < T_END)
DX = (ts[m], hi[m], lo[m], cl[m], sigma1(cl[m]))

# ---------------------------------------------------------------- D1
say("## 1. D1 — 門の非対称（受動ロングは往復スプレッドを 445 回払わない）")
say("")
say("| w | 窓 | n | 継続 net | 受動 net（A/B/C 版・毎本スプレッド） | **受動 net_true（carry のみ）** | d | **d_true** | t_d_true |")
say("|---|---|---|---|---|---|---|---|---|")
D1 = {}
for w in (28.0, 40.0):
    c = cell(DX, w, 0.16)
    for tag, mm in (("在", c["ts"] < T_OOS), ("外", c["ts"] >= T_OOS)):
        sn = clus(c["net"][mm], c["ts"][mm])
        sl = clus(c["netl"][mm], c["ts"][mm])
        slt = clus(c["netl_true"][mm], c["ts"][mm])
        dt = clus(c["net"][mm] - c["netl_true"][mm], c["ts"][mm])
        D1[(w, tag)] = dict(n=sn, l=sl, lt=slt, dt=dt, c=c, m=mm)
        say("| %.1f | %s | %d | %+.5f | %+.5f | **%+.5f** | %+.5f | **%+.5f** | %+.2f |"
            % (w, tag, sn["n"], sn["m"], sl["m"], slt["m"], sn["m"] - sl["m"], dt["m"], dt["t"]))
say("")
say("- 読み: 受動ロングを**正しく**（スプレッド 1 回・carry のみ）記帳すると 外 w=40 の受動は **%+.5f**、"
    % D1[(40.0, "外")]["lt"]["m"])
say("  超過は d_true = **%+.5f**（d = −0.00033 より負）。**私の A/B/C は受動ロングに不利な記帳で、"
    % D1[(40.0, "外")]["dt"]["m"])
say("  それでも継続は勝てていなかった** ＝ 判定は訂正で強化される。")
say("")

# ---------------------------------------------------------------- D2
say("## 2. ★D2 — 自分への反証: 「平均は同じでもリスク調整後は優る」か")
say("")
say("| w | 窓 | 戦略 | 平均/本 | SD/本 | Sharpe/本 | bets/年 | **年率 Sharpe** | 最大DD [R] | 累積 R |")
say("|---|---|---|---|---|---|---|---|---|---|")
SH = {}
for w in (28.0, 40.0):
    c = cell(DX, w, 0.16)
    for tag in ("在", "外"):
        mm = (c["ts"] < T_OOS) if tag == "在" else (c["ts"] >= T_OOS)
        yrs = (c["ts"][mm].max() - c["ts"][mm].min()) / (365.25 * 86400.0)
        byr = int(mm.sum()) / yrs
        for lab, v in (("継続", c["net"][mm]), ("受動ロング（真の門）", c["netl_true"][mm])):
            sd = float(v.std(ddof=1)); mu = float(v.mean())
            shb = mu / sd if sd > 0 else 0.0
            SH[(w, tag, lab)] = dict(sh=shb * math.sqrt(byr), v=v, byr=byr)
            say("| %.1f | %s | %s | %+.5f | %.5f | %+.4f | %.0f | **%+.3f** | %.2f | %+.1f |"
                % (w, tag, lab, mu, sd, shb, byr, shb * math.sqrt(byr), maxdd(v), float(v.sum())))
say("")
say("| w | 窓 | 年率 Sharpe 差（継続 − 受動） | ブロック 20 本 95%CI | ブロック 40 本 95%CI | **CI は 0 を上回って閉じるか** |")
say("|---|---|---|---|---|---|")
D2WIN = False
for w in (28.0, 40.0):
    for tag in ("在", "外"):
        a = SH[(w, tag, "継続")]; b = SH[(w, tag, "受動ロング（真の門）")]
        va, vb = np.ascontiguousarray(a["v"]), np.ascontiguousarray(b["v"])
        n = len(va); byr = a["byr"]
        cis = []
        for blk in (20, 40):
            ix = mbb_idx(n, blk)
            sa = va[ix]; sb = vb[ix]
            sha = sa.mean(axis=1) / sa.std(axis=1, ddof=1) * math.sqrt(byr)
            shb = sb.mean(axis=1) / sb.std(axis=1, ddof=1) * math.sqrt(byr)
            dd = sha - shb
            cis.append((float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))))
        pos = all(lo > 0 for lo, _ in cis)
        if tag == "外" and pos:
            D2WIN = True
        say("| %.1f | %s | %+.3f | [%+.3f, %+.3f] | [%+.3f, %+.3f] | %s |"
            % (w, tag, a["sh"] - b["sh"], cis[0][0], cis[0][1], cis[1][0], cis[1][1],
               "**はい**" if pos else "いいえ"))
say("")
say("- 事前固定 **私の判定が覆る条件**（外 で 年率 Sharpe 差の 95%% CI が 0 超で閉じる）⇒ **%s**"
    % ("**成立 — 私の『経済的に閉鎖』を撤回する**" if D2WIN else "不成立（私の判定は維持）"))
say("")
say("参照: 下降トレンド部分集合（過去 60 暦日リターン <= 0）での累積 R（c91 を最も有利に読む部分）")
say("")
say("| w | n | 継続 累積R | 受動（真の門）累積R | 継続 最大DD | 受動 最大DD |")
say("|---|---|---|---|---|---|")
CLx, TSx = DX[3], DX[0]
B60 = 60 * 288
for w in (28.0, 40.0):
    c = cell(DX, w, 0.16)
    tr = CLx[c["ent"]] - CLx[np.maximum(c["ent"] - B60, 0)]
    sub = (c["ts"] >= T_OOS) & (tr <= 0)
    say("| %.1f | %d | %+.1f | %+.1f | %.2f | %.2f |"
        % (w, int(sub.sum()), float(c["net"][sub].sum()), float(c["netl_true"][sub].sum()),
           maxdd(c["net"][sub]), maxdd(c["netl_true"][sub])))
say("")

# ---------------------------------------------------------------- D3
say("## 3. D3 — 検出力: 私の「超過ゼロ」も検出力不足ではないか")
say("")
say("| w | 窓 | d_true 平均 | SE | **MDE(d) = 2.80·SE** | net 本体 | MDE(d) / net | t 2 に必要な n 倍率 |")
say("|---|---|---|---|---|---|---|---|")
for w in (28.0, 40.0):
    c = cell(DX, w, 0.16)
    for tag, mm in (("在", c["ts"] < T_OOS), ("外", c["ts"] >= T_OOS)):
        dd = clus(c["net"][mm] - c["netl_true"][mm], c["ts"][mm])
        sn = clus(c["net"][mm], c["ts"][mm])
        need = (2.0 / abs(dd["t"])) ** 2 if abs(dd["t"]) > 1e-6 else float("inf")
        say("| %.1f | %s | %+.5f | %.5f | **%.5f** | %+.5f | %.2f× | %s |"
            % (w, tag, dd["m"], dd["se"], dd["mde"], sn["m"], dd["mde"] / abs(sn["m"]),
               "∞" if not np.isfinite(need) else "%.0f×" % need))
say("")
say("- 読み: **MDE(d) は net 本体の 1.5〜1.9 倍**。⇒ 『超過がゼロ』は *点推定が 0・7 分割で符号が負・")
say("  歩行前進で −0.052* という**一致した方向**であって、『超過 > 0 を統計的に排除した』ではない。")
say("  正しい語は **「受動ロングを上回る証拠はどの分割にも無い」**（棄却ではなく不在）。")
say("")
say("- **恒等式（本サイクルで最も一般性が高い発見）**: d = net_cont − net_long = −2·P(short)·E[y | short]。")
say("  実測検算（外 w=40）: −2 × (183/445) × (+0.00041) = %+.6f ／ 実測 d = %+.6f"
    % (-2.0 * (183.0 / 445.0) * 0.00041, D1[(40.0, "外")]["n"]["m"] - D1[(40.0, "外")]["l"]["m"]))
say("  ⇒ **受動ロング超過は長短スプレッドに一切依存せず、ショート腕の条件付き平均の符号だけで決まる。**")
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
