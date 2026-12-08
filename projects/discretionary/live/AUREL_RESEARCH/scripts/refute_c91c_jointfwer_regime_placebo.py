# -*- coding: utf-8 -*-
"""
[REFUTE cycle91] C — 在窓での識別 / 36 セル同時多重性 / レジーム部分集合 / 整合プラセボ
=======================================================================================
A・B の後に c91 に残っているのは **net（経済量）ではなく「情報の主張」= 長短スプレッド**だけ:
  賭けロング本の次本 y 平均 − 賭けショート本の次本 y 平均 = +0.192R (t 2.33, 外 2021+)。
  A が示したとおり net +0.089 は受動ロング +0.089 と同値で、B が示したとおり 超過 d は 7 分割すべて <= 0。
  ⇒ 本スクリプトはこの**最後の主張**だけを 4 方向から壊しに行く。

■ 事前固定（走る前に全文・実測を見て変えない）
  C1（c91 §8 実験 1 への回答・在窓で識別する）: 在 = 2014-01-01〜2020-12-31（金はほぼ横ばい＝μ̂ 小）で
     net / net_long / d / 長短スプレッド / side 中立 を測る。μ̂_在 と μ̂_外 を並べて印字。
     **破壊条件 C1**: 在 の 長短スプレッド <= 0 **または** その t < 1.0
       ⇒ 「情報」はドリフトの小さい窓では観測されない ＝ 継続とドリフトは**依然識別されない**。
     生存条件: 在 スプレッド > 0 かつ t >= 2.0（ドリフトが小さい窓でも情報がある）。

  C2（36 セル同時の多重性・refute_c89 T-1 の規則を本族に機械適用）: c91 の FW p 0.037 は**金の 12 セルだけ**。
     同じサイクルで**読んだのは 3 銘柄 × 12 w = 36 セル**。巡回シフト帰無（sign を回す・回転率共通）を
     36 セル 1 族として張り、step-down（Romano–Wolf）で金 argmax の調整 p を出す。
     統計量は 2 種: (i) gross t = m1t/SE（c91b の訂正版）／(ii) **d/SE（受動ロング超過）**。
     **破壊条件 C2**: 36 セル族で金 argmax の step-down 調整 p > 0.05。

  C3（レジーム部分集合）: 建玉時点の**過去 60 暦日の金リターン符号**で 外 を 2 分割（先読みゼロ）。
     さらに σ₁ 三分位。各部分集合で net / net_long / d / スプレッド。
     **破壊条件 C3**: 上昇トレンド部分集合でのみ net > 0（下降トレンド部分集合で net <= 0）。

  C4（整合プラセボ）: sign(y₋₁) を**ロング比率を保ったランダム置換**に差し替える（＝ドリフト暴露を保存し
     継続の連結だけを壊す）。2000 draw で net・d・スプレッドの帰無分布と片側 p。
     **破壊条件 C4**: スプレッドの片側 p > 0.05。

  私の予想（走る前に宣言）: C1 は破壊成立（在のスプレッドは 0 近傍）／C2 は破壊成立（36 セルで 0.05 超）／
     C3 は破壊不成立（両レジームで同符号）／C4 は破壊不成立（スプレッドは帰無を超える）。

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
OUT = os.path.join(BASE, "data", "refute_c91c_result.md")
M_DAY = 0.0082 / 100.0
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
NSH = 800
NPL = 2000
RNG = np.random.default_rng(91103)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def cell(D, wsig, sp_price, rate=M_DAY):
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, False)
    wp = wsig * SIG[ENT]
    hold = (TS[EXT] - TS[ENT]) / 86400.0
    g = sp_price / wp + rate * hold * CL[ENT] / wp
    prev, cur = Y[:-1], Y[1:]
    sgn = np.where(prev >= 0.0, 1.0, -1.0)
    return dict(ts=TS[ENT][1:], ent=ENT[1:], sgn=sgn, y=cur, xt=cur * sgn, g=g[1:],
                net=cur * sgn - g[1:], netl=cur - g[1:], d=cur * sgn - cur, hold=hold[1:])


def clus(v, ts, unit=86400):
    u, inv = np.unique(ts // unit, return_inverse=True)
    se = se_day(v, inv, len(u))
    return dict(n=len(v), m=float(v.mean()), se=se,
                t=float(v.mean() / se) if se > 0 else 0.0)


def spread_stat(y, s, ts):
    a, b = y[s > 0], y[s < 0]
    if len(a) < 10 or len(b) < 10:
        return None
    sa, sb = clus(a, ts[s > 0]), clus(b, ts[s < 0])
    diff = sa["m"] - sb["m"]
    se = math.sqrt(sa["se"] ** 2 + sb["se"] ** 2)
    return dict(m=diff, se=se, t=diff / se if se > 0 else 0.0, na=len(a), nb=len(b),
                ma=sa["m"], mb=sb["m"])


def block(c, m, tag):
    ts = c["ts"][m]
    sn, sl, sd = clus(c["net"][m], ts), clus(c["netl"][m], ts), clus(c["d"][m], ts)
    sp = spread_stat(c["y"][m], c["sgn"][m], ts)
    lo = c["sgn"][m] > 0
    sideneutral = 0.5 * (float(c["net"][m][lo].mean()) + float(c["net"][m][~lo].mean())) \
        if (lo.sum() > 5 and (~lo).sum() > 5) else float("nan")
    return dict(tag=tag, n=sn["n"], net=sn, netl=sl, d=sd, sp=sp, sn=sideneutral,
                plong=float(lo.mean()))


# ================================================================ run
say("# [REFUTE cycle91] C — 在窓での識別 / 36 セル同時多重性 / レジーム / 整合プラセボ")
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

C = {nm: {w: cell(D[nm], w, SP[nm]) for w in WDENSE} for nm in D}
c40 = C["XAU"][40.0]; mOS = c40["ts"] >= T_OOS
say("健全性: 金 w=40 外 net = **%+.5f**（c91 +0.08906）/ n %d ⇒ %s"
    % (float(c40["net"][mOS].mean()), int(mOS.sum()),
       "一致" if abs(float(c40["net"][mOS].mean()) - 0.08906) < 5e-5 else "**不一致**"))
say("")

# ---------------------------------------------------------------- C1
say("## 1. ★C1 — c91 §8 実験 1 への回答: 在窓（2014-2020・金はほぼ横ばい）で識別する")
say("")
TSx, CLx = D["XAU"][0], D["XAU"][3]
for tag, msk in (("在 2014-2020", TSx < T_OOS), ("外 2021-2026", TSx >= T_OOS)):
    mu = (CLx[msk][-1] - CLx[msk][0]) / ((TSx[msk][-1] - TSx[msk][0]) / 86400.0)
    say("- %s の金 μ̂ = **%+.4f USD/暦日**（始値 %.1f → 終値 %.1f）" % (tag, mu, CLx[msk][0], CLx[msk][-1]))
say("")
say("| 窓 | w | n | ロング比率 | net (t) | net_long (t) | **d = 超過 (t)** | **長短スプレッド (t)** | ロング本 y | ショート本 y | side 中立 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
C1R = {}
for w in (28.0, 40.0):
    for tag, msk in (("在", c40["ts"] < T_OOS), ("外", c40["ts"] >= T_OOS)):
        c = C["XAU"][w]
        mm = (c["ts"] < T_OOS) if tag == "在" else (c["ts"] >= T_OOS)
        b = block(c, mm, tag)
        C1R[(w, tag)] = b
        say("| %s | %.1f | %d | %.3f | %+.5f (%+.2f) | %+.5f (%+.2f) | **%+.5f (%+.2f)** | **%+.5f (%+.2f)** | %+.5f | %+.5f | %+.5f |"
            % (tag, w, b["n"], b["plong"], b["net"]["m"], b["net"]["t"], b["netl"]["m"], b["netl"]["t"],
               b["d"]["m"], b["d"]["t"], b["sp"]["m"], b["sp"]["t"], b["sp"]["ma"], b["sp"]["mb"], b["sn"]))
say("")
bi = C1R[(40.0, "在")]
c1 = (bi["sp"]["m"] <= 0) or (bi["sp"]["t"] < 1.0)
say("- 事前固定 **破壊条件 C1**（在 の長短スプレッド <= 0 または t < 1.0）⇒ **%s**"
    % ("破壊成立" if c1 else "破壊不成立（c91 の情報主張は在でも生きる＝私の負け）"))
say("  在 w=40: スプレッド **%+.5f (t %+.2f)** ／ 在 d **%+.5f (t %+.2f)** ／ 在 side 中立 **%+.5f**"
    % (bi["sp"]["m"], bi["sp"]["t"], bi["d"]["m"], bi["d"]["t"], bi["sn"]))
say("")
say("12 セル全部の 在/外 スプレッド（金）:")
say("")
say("| w | 在 スプレッド (t) | 外 スプレッド (t) | 在 d (t) | 外 d (t) | 符号一致（スプレッド） |")
say("|---|---|---|---|---|---|")
for w in WDENSE:
    c = C["XAU"][w]
    bi_ = block(c, c["ts"] < T_OOS, "在"); bo_ = block(c, c["ts"] >= T_OOS, "外")
    say("| %.1f | %+.5f (%+.2f) | %+.5f (%+.2f) | %+.5f (%+.2f) | %+.5f (%+.2f) | %s |"
        % (w, bi_["sp"]["m"], bi_["sp"]["t"], bo_["sp"]["m"], bo_["sp"]["t"],
           bi_["d"]["m"], bi_["d"]["t"], bo_["d"]["m"], bo_["d"]["t"],
           "はい" if np.sign(bi_["sp"]["m"]) == np.sign(bo_["sp"]["m"]) else "**いいえ**"))
say("")

# ---------------------------------------------------------------- C2
say("## 2. ★C2 — 36 セル 1 族の同時多重性（step-down・refute_c89 T-1 の規則を機械適用）")
say("")
KEYS = [(nm, w) for nm in ("XAU", "US500", "US100") for w in WDENSE]
pre = {}
for nm, w in KEYS:
    c = C[nm][w]; m = c["ts"] >= T_OOS
    if m.sum() < 40:
        continue
    u, inv = np.unique(c["ts"][m] // 86400, return_inverse=True)
    pre[(nm, w)] = dict(y=c["y"][m], sgn=c["sgn"][m], g=c["g"][m], inv=inv, nu=len(u), n=int(m.sum()))
KS = sorted(pre.keys(), key=lambda k: (k[0], k[1]))


def tstat(v, inv, nu):
    se = se_day(v, inv, nu)
    return float(v.mean() / se) if se > 0 else 0.0


OBS = {}
for k in KS:
    p = pre[k]
    OBS[(k, "gross")] = tstat(p["y"] * p["sgn"], p["inv"], p["nu"])
    OBS[(k, "d")] = tstat(p["y"] * p["sgn"] - p["y"], p["inv"], p["nu"])

TN = {st: {k: np.empty(NSH) for k in KS} for st in ("gross", "d")}
for q in range(NSH):
    f = RNG.uniform(0.02, 0.98)
    for k in KS:
        p = pre[k]
        off = max(3, int(f * p["n"]))
        sn = np.roll(p["sgn"], off)
        TN["gross"][k][q] = tstat(p["y"] * sn, p["inv"], p["nu"])
        TN["d"][k][q] = tstat(p["y"] * sn - p["y"], p["inv"], p["nu"])


def stepdown(keys, obs, tn):
    order = sorted(keys, key=lambda k: -abs(obs[k]))
    rem = list(order); prev = 0.0; out = {}
    for k in order:
        mx = np.max(np.abs(np.column_stack([tn[j] for j in rem])), axis=1)
        padj = max(prev, float((mx >= abs(obs[k])).mean())); prev = padj
        out[k] = padj
        rem.remove(k)
    return out, order


say("| 統計量 | 族 | セル数 | 族 argmax |t| | そのセル | **FW p（族 max）** | 金 argmax の step-down 調整 p |")
say("|---|---|---|---|---|---|---|")
C2RES = {}
for st in ("gross", "d"):
    obs_all = {k: OBS[(k, st)] for k in KS}
    for famtag, fkeys in (("金 12 セルのみ（c91 の族）", [k for k in KS if k[0] == "XAU"]),
                          ("**3 銘柄 36 セル（同サイクルで読んだ全部）**", KS)):
        ob = {k: obs_all[k] for k in fkeys}
        tn = {k: TN[st][k] for k in fkeys}
        MX = np.max(np.abs(np.column_stack([tn[k] for k in fkeys])), axis=1)
        kmax = max(fkeys, key=lambda k: abs(ob[k]))
        fwp = float((MX >= abs(ob[kmax])).mean())
        adj, _ = stepdown(fkeys, ob, tn)
        gold_max = max([k for k in fkeys if k[0] == "XAU"], key=lambda k: abs(ob[k]))
        C2RES[(st, famtag)] = dict(fwp=fwp, adj=adj[gold_max], gk=gold_max, kmax=kmax, tmax=abs(ob[kmax]))
        say("| %s | %s | %d | %.2f | %s w%.1f | **%.3f** | **%.3f**（金 w%.1f・\\|t\\| %.2f） |"
            % ("gross t = m1t/SE" if st == "gross" else "**d/SE（受動ロング超過）**", famtag, len(fkeys),
               abs(ob[kmax]), kmax[0], kmax[1], fwp, adj[gold_max], gold_max[1], abs(ob[gold_max])))
say("")
g36 = C2RES[("gross", "**3 銘柄 36 セル（同サイクルで読んだ全部）**")]
c2 = g36["adj"] > 0.05
say("- 事前固定 **破壊条件 C2**（36 セル族で金 argmax の step-down 調整 p > 0.05）⇒ **%s**（調整 p = **%.3f**）"
    % ("破壊成立" if c2 else "破壊不成立", g36["adj"]))
say("- MC sd ≈ %.3f（%d draw）" % (math.sqrt(max(g36["adj"] * (1 - g36["adj"]), 1e-9) / NSH), NSH))
say("")

# ---------------------------------------------------------------- C3
say("## 3. C3 — レジーム部分集合（過去 60 暦日の金リターン符号・先読みゼロ／σ₁ 三分位）")
say("")
TSx, CLx = D["XAU"][0], D["XAU"][3]
BARS60 = 60 * 288
say("| 部分集合 | w | n | ロング比率 | net (t) | net_long (t) | **d (t)** | **スプレッド (t)** |")
say("|---|---|---|---|---|---|---|---|")
C3 = {}
for w in (28.0, 40.0):
    c = C["XAU"][w]
    ent = c["ent"]
    back = np.maximum(ent - BARS60, 0)
    trend = CLx[ent] - CLx[back]                  # 建玉時点で既知（過去のみ）
    mOS_ = c["ts"] >= T_OOS
    for tag, sub in (("上昇トレンド (過去60日 > 0)", mOS_ & (trend > 0)),
                     ("下降トレンド (過去60日 <= 0)", mOS_ & (trend <= 0))):
        if sub.sum() < 40:
            say("| %s | %.1f | %d | 標本不足 | | | | |" % (tag, w, int(sub.sum()))); continue
        b = block(c, sub, tag)
        C3[(w, tag)] = b
        say("| %s | %.1f | %d | %.3f | %+.5f (%+.2f) | %+.5f (%+.2f) | **%+.5f (%+.2f)** | **%+.5f (%+.2f)** |"
            % (tag, w, b["n"], b["plong"], b["net"]["m"], b["net"]["t"], b["netl"]["m"], b["netl"]["t"],
               b["d"]["m"], b["d"]["t"], b["sp"]["m"] if b["sp"] else float("nan"),
               b["sp"]["t"] if b["sp"] else float("nan")))
say("")
SIGx = D["XAU"][4]
for w in (40.0,):
    c = C["XAU"][w]; mOS_ = c["ts"] >= T_OOS
    sv = SIGx[c["ent"]]
    q1, q2 = np.nanpercentile(sv[mOS_], [33.3, 66.7])
    for tag, sub in (("σ₁ 低位", mOS_ & (sv <= q1)), ("σ₁ 中位", mOS_ & (sv > q1) & (sv <= q2)),
                     ("σ₁ 高位", mOS_ & (sv > q2))):
        if sub.sum() < 40:
            continue
        b = block(c, sub, tag)
        say("| %s | %.1f | %d | %.3f | %+.5f (%+.2f) | %+.5f (%+.2f) | **%+.5f (%+.2f)** | **%+.5f (%+.2f)** |"
            % (tag, w, b["n"], b["plong"], b["net"]["m"], b["net"]["t"], b["netl"]["m"], b["netl"]["t"],
               b["d"]["m"], b["d"]["t"], b["sp"]["m"] if b["sp"] else float("nan"),
               b["sp"]["t"] if b["sp"] else float("nan")))
say("")
up = C3.get((40.0, "上昇トレンド (過去60日 > 0)")); dn = C3.get((40.0, "下降トレンド (過去60日 <= 0)"))
c3 = (up is not None and dn is not None and up["net"]["m"] > 0 and dn["net"]["m"] <= 0)
say("- 事前固定 **破壊条件 C3**（上昇トレンド部分集合でのみ net > 0）⇒ **%s**" % ("破壊成立" if c3 else "破壊不成立"))
say("")

# ---------------------------------------------------------------- C4
say("## 4. C4 — 整合プラセボ（ロング比率を保った sign のランダム置換・ドリフト暴露は保存）")
say("")
say("| 銘柄 | w | 量 | 実測 | 帰無 平均 | 帰無 95 分位 | **片側 p** | MC sd |")
say("|---|---|---|---|---|---|---|---|")
C4 = {}
for nm, w in (("XAU", 40.0), ("XAU", 28.0), ("US100", 20.0)):
    c = C[nm][w]; m = c["ts"] >= T_OOS
    y, s, g, ts = c["y"][m], c["sgn"][m], c["g"][m], c["ts"][m]
    u, inv = np.unique(ts // 86400, return_inverse=True); nu = len(u)
    obs = dict(net=float((y * s - g).mean()), d=float((y * s - y).mean()))
    spo = spread_stat(y, s, ts); obs["sp"] = spo["m"]
    NL = {"net": np.empty(NPL), "d": np.empty(NPL), "sp": np.empty(NPL)}
    for q in range(NPL):
        sp_ = RNG.permutation(s)
        NL["net"][q] = float((y * sp_ - g).mean())
        NL["d"][q] = float((y * sp_ - y).mean())
        a_, b_ = y[sp_ > 0], y[sp_ < 0]
        NL["sp"][q] = (a_.mean() - b_.mean()) if (len(a_) > 5 and len(b_) > 5) else 0.0
    for key, lab in (("net", "net"), ("d", "d（超過）"), ("sp", "**長短スプレッド**")):
        p = float((NL[key] >= obs[key]).mean())
        C4[(nm, w, key)] = p
        say("| %s | %.1f | %s | %+.5f | %+.5f | %+.5f | **%.4f** | %.4f |"
            % (nm, w, lab, obs[key], float(NL[key].mean()), float(np.percentile(NL[key], 95)), p,
               math.sqrt(max(p * (1 - p), 1e-9) / NPL)))
say("")
c4 = C4[("XAU", 40.0, "sp")] > 0.05
say("- 事前固定 **破壊条件 C4**（スプレッドの片側 p > 0.05）⇒ **%s**（金 w=40 の p = **%.4f**）"
    % ("破壊成立" if c4 else "破壊不成立（**私の予想どおり＝私の負け**）", C4[("XAU", 40.0, "sp")]))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
