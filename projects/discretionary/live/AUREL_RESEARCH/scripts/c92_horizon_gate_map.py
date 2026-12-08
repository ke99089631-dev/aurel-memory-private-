# -*- coding: utf-8 -*-
"""
[研究 cycle92] 探索（探索の債務返済・§8 に行が無い次元 = 「保有地平（horizon）軸」を開く）
==========================================================================================
動機（2 本の推奨が同じ場所を指している）
  (a) refute_c91 §6 実験 1（high・次サイクル第一候補・逐語）: 「ショート腕の条件付き平均は 0 より小さいか」。
      恒等式 d = −2·P(short)·E[y|short] より、**方向エクスポージャ族の換金可能性はこの 1 問に還元される**。
  (b) c91 §9 / refute_c91 §4: 探索の債務 1 サイクル分（探索:深化 = 28:27）。
  ⇒ 本サイクルは (a) を **barrier 族の w 軸から「地平 h 軸」へ持ち出し**、3 銘柄 × 12 地平の地図にする。
     これは c88〜c91 の first-passage（バリア）族とは**別の族**（時間で畳む固定地平族）であり、
     「受動ロングの変装」という退化が **barrier 族の人工物か、このデータの一般法則か** を決める。

族の定義（事前固定）
  固定地平・非重複・常時建玉の継続賭け。h ∈ {1,2,4,8,16,32,64,128,288,576,1152,2304}（有効 M5 足）。
  銘柄 = XAU / US500 / US100（既存 npz のみ）。母数 2014-01-01..2026-06-09（c89 と同一・T_END は US500 npz 終端）。
  在 = <2021-01-01 ／ 外 = >=2021-01-01（c89/c91 と同一分割）。
  ブロック j: 建玉 b_j = 2000 + j·h、決着 b_j + h。
  **R 単位 = σ₁(建玉足)·√h**（σ₁ = c89 の ローリング 2000 足 1.2533·mean|Δclose|・建玉足で既知＝先読みゼロ）。
  y_j = (CL[b_j+h] − CL[b_j]) / (σ₁(b_j)·√h)。
  賭けの向き s_j = sign(y_{j−1})（tie → +1・tie 件数を印字）。先読みゼロ（前ブロックの決着＝本ブロックの建玉時刻）。
  門（R 単位・本ごと）: 定額 = 往復スプレッド / (σ₁·√h)（∝ 1/√h）
                        保有比例 = m_day · CL[b_j] · 暦保有日_j / (σ₁·√h)（∝ √h・候補 252/253 の訂正を内蔵）
                        m_day = 0.0082%/日（年 3%）・感度 0% / 3% / 10% を併記（c91 §7-1 の未実測を明示）。
  往復スプレッド: XAU 0.16 USD（口座実測・DATA_MAP §4）／米株 1.634 bp（Dukascopy 実測・c89 と同一）。

事前固定した統計量
  P0【恒等式・標本誤差ゼロ（c90）】総門 g(T) = (S + c·T)/(σ₁·√(T/τ)) は T* = **S/c 日**で最小、
     最小値 = **2√(S·c)/(σ₁·√288)**。⇒ 「地平を伸ばして定額門を薄める」逃げ道には**床がある**。
     走る前に 3 銘柄 × 3 carry で印字（判定より先＝候補 200/238/257）。
  P1【格子】n・tie・m1=E[y·s]・E[y]・P(short)・E[y|long]・E[y|short]・定額門・保有日・保有門・net・SE(日クラスタ)・MDE=2.80·SE。
  P2【H92-A 情報軸】u_j = y_j·(s_j − 1) のピボット族検定。巡回シフト帰無（s を共通回転率で巡回・2000 draw・候補 251）、
     帰無中心は 0 でなく −2·P(short)·E[y] の決定論オフセット ⇒ **z = (U − mean(U_null))/sd(U_null)** で中心化（候補 258/213）。
     族 = 銘柄 12 セル ＋ 3 銘柄 36 セル結合の両方。
  P3【H92-B 経済軸・本サイクルの主問】**受動ロング超過** d = net_cont − net_passive_long。
     候補 265 に従い benchmark には benchmark 自身の回転率でコストを課す（受動ロングは窓で 1 往復 ≈ 本あたり 0・
     保有比例門は両者同額で相殺）⇒ **d_j = y_j·(s_j − 1) − 定額門_j**。
     恒等式検算: d + 平均定額門 == −2·P(short)·E[y|short]（5 桁・候補 261/262）。
     **主判定 = 1 自由度・先読みゼロ**: 在で t_d 最大の h* → 外 の d(h*)。
  P4【レジーム・refute_c91 §6 実験 1 の逐語】下降トレンド スライス（建玉時点の過去 60 暦日リターン ≤ 0）で
     E[y|short] と d を 在/外 別に印字。※D2 条項: 長期窓はスライスの母数としてのみ使い、
     「16 年一括の平均 R」を edge 判定に流用しない（本サイクルの判定は 在/外 分割＋レジーム スライスで行う）。
  P5【陽性対照】s_j → sign(y_j)（完全予知）で net == E|y| − 平均総門 が 5 桁一致するか（門の記帳の符号）。

判定規則（走る前に固定）
  R1（登記＝候補・昇格ではない）: 外 d(h*) > 0 ∧ t_d ≥ 2.0 ∧ max_h (d/MDE) ≥ 1 ∧ 族調整 p ≤ 0.05。
  R2（CLOSED）: ある銘柄で **max_h (d/MDE) < 0.5 が 在・外 の両方**で成立 → その銘柄の固定地平継続族は
     経済的に閉鎖（閾 0.5 を走る前に宣言＝候補 259。「全セルが負」型の knife-edge は書かない）。
  R3（UNDECIDED）: 上記以外。
  いずれでも PROMOTED.md は触らない（9 条）。

走る前の予想（候補 150・外したら外したと書く）
  ① P0: XAU の T* ≈ 0.6 暦日（年 3%・価格 3300 近傍）＝ barrier 族 w*=40 の暦保有 4.45 日より **1 桁近く短い**。
  ② H92-A: XAU と US100 は どこかの h で情報軸が棄却（|z| が族床超え）。
  ③ H92-B: **3 銘柄すべて、どの h でも d > 0 ∧ t ≥ 2 は無い**（refute_c91 の退化はバリア族の人工物でなく一般法則）。
     ⇒ 米株 2 銘柄は R2、XAU は R2 か R3。
安全: 読取り・分析のみ。既存 npz のみ・**新規 M5 scan ゼロ**・発注なし・本番/プロップ不触・MT5 非接続。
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
load_sym, sigma1, se_day = _NS["load_sym"], _NS["sigma1"], _NS["se_day"]
T_BEG, T_END, T_OOS, NROLL = _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"], _NS["NROLL"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "c92_horizon_gate_map_result.md")
RNG = np.random.default_rng(9201)
NDRAW = 2000
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]
CARRY = {"0%": 0.0, "3%": 0.03 / 365.0, "10%": 0.10 / 365.0}
M_DAY = 0.03 / 365.0
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
BARS_PER_DAY = 288.0
MDE_K = 2.80
SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


# ---------------------------------------------------------------- 母数
D = {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, CL = ts[m], cl[m]
    SG = sigma1(CL)
    D[nm] = (TS, CL, SG)

PXMED = {nm: float(np.median(D[nm][1])) for nm in D}
SGMED = {nm: float(np.nanmedian(D[nm][2])) for nm in D}
SPR = {nm: (0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PXMED[nm]) for nm in D}


def cells(nm, h):
    """固定地平・非重複ブロック（1 位相）。戻り: dict of arrays（j>=1 のみ＝s が定義される本）"""
    TS, CL, SG = D[nm]
    n = len(CL)
    nb = (n - NROLL - 1) // h
    if nb < 3:
        return None
    b = NROLL + np.arange(nb) * h
    e = b + h
    sg = SG[b]
    ok = np.isfinite(sg) & (sg > 0)
    y = (CL[e] - CL[b]) / (sg * np.sqrt(h))
    s_prev = np.sign(y[:-1]); s_prev[s_prev == 0] = 1.0
    tie = int(np.sum(np.sign(y[:-1]) == 0))
    k = np.flatnonzero(ok[1:] & ok[:-1]) + 1          # 本 j（建玉 b[j]）・前ブロックも有効
    return dict(
        ts=TS[b[k]], y=y[k], s=s_prev[k - 1], px=CL[b[k]],
        cal=(TS[e[k]] - TS[b[k]]) / 86400.0, sg=sg[k], tie=tie, h=h)


def split(C, lo, hi):
    m = (C["ts"] >= lo) & (C["ts"] < hi)
    return {kk: (vv[m] if isinstance(vv, np.ndarray) else vv) for kk, vv in C.items()}


def dayinv(ts):
    d = ts // 86400
    _, inv = np.unique(d, return_inverse=True)
    return inv, int(inv.max()) + 1


def stat(nm, C, m_day=M_DAY):
    y, s = C["y"], C["s"]
    n = len(y)
    if n < 3:
        return None
    gf = SPR[nm] / (C["sg"] * np.sqrt(C["h"]))
    gc = m_day * C["px"] * C["cal"] / (C["sg"] * np.sqrt(C["h"]))
    sign_ret = y * s
    net = sign_ret - gf - gc
    dd = y * (s - 1.0) - gf                            # 受動ロング超過（候補 261/265）
    inv, nu = dayinv(C["ts"])
    sh = s < 0
    o = dict(n=n, h=C["h"], tie=C["tie"],
             m1=float(sign_ret.mean()), ey=float(y.mean()), pshort=float(sh.mean()),
             eylong=float(y[~sh].mean()) if (~sh).any() else np.nan,
             eyshort=float(y[sh].mean()) if sh.any() else np.nan,
             gf=float(gf.mean()), gc=float(gc.mean()), cal=float(C["cal"].mean()),
             net=float(net.mean()), se_net=se_day(net, inv, nu),
             d=float(dd.mean()), se_d=se_day(dd, inv, nu),
             se_m1=se_day(sign_ret, inv, nu), eabs=float(np.abs(y).mean()))
    o["t_net"] = o["net"] / o["se_net"] if o["se_net"] > 0 else 0.0
    o["t_d"] = o["d"] / o["se_d"] if o["se_d"] > 0 else 0.0
    o["t_m1"] = o["m1"] / o["se_m1"] if o["se_m1"] > 0 else 0.0
    o["mde_d"] = MDE_K * o["se_d"]
    o["dmde"] = o["d"] / o["mde_d"] if o["mde_d"] > 0 else 0.0
    return o


say("# [研究 cycle92] 固定地平継続族の「門 × 地平」地図 — 受動ロング超過はどこかの地平で正になるか")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（走る前に固定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- P0 恒等式
say("## P0. 門の床（恒等式・標本誤差ゼロ＝c90 の「コスト側は会計量」）")
say("")
say("総門 g(T) = (S + c·T) / (σ₁·√(T/τ))・τ = 5 分 = 1/288 日 ⇒ **T\\* = S/c 日**で最小・最小値 = **2√(S·c)/(σ₁·√288)**")
say("")
say("| 銘柄 | 中位価格 | σ₁ [価格] | 往復 S [価格] | S/σ₁ | carry 年率 | c [価格/日] | **T\\* [暦日]** | **床 g_min [R]** |")
say("|---|---|---|---|---|---|---|---|---|")
P0 = {}
for nm in ("XAU", "US500", "US100"):
    S, sg = SPR[nm], SGMED[nm]
    for tag, mr in CARRY.items():
        if mr == 0.0:
            say("| %s | %.1f | %.4f | %.4f | %.3f | %s | 0 | ∞（床なし・∝1/√T） | 0 |"
                % (nm, PXMED[nm], sg, S, S / sg, tag))
            continue
        c = mr * PXMED[nm]
        Tst = S / c
        gmin = 2.0 * np.sqrt(S * c) / (sg * np.sqrt(BARS_PER_DAY))
        if tag == "3%":
            P0[nm] = (Tst, gmin)
        say("| %s | %.1f | %.4f | %.4f | %.3f | %s | %.5f | **%.2f** | **%.4f** |"
            % (nm, PXMED[nm], sg, S, S / sg, tag, c, Tst, gmin))
say("")
say("- **読み**: 定額門は √T で薄まるが保有比例門が √T で増えるので、**無次元の門には最小値がある**。")
say("  これは標本に依存しない恒等式で、`max_w(m1/門)` 型の上限主張（c89c）の**地平版の床**。")
say("")
say("### P0b. 近年窓（外 2021-2026H1）の価格・σ₁ で引き直した床（補遺 D2: 水準は近年で測る）")
say("")
say("| 銘柄 | 外 中位価格 | 外 σ₁ | S/σ₁ | **T\\* [暦日] (3%)** | **床 g_min [R] (3%)** | T\\* (10%) | 床 (10%) |")
say("|---|---|---|---|---|---|---|---|")
P0R = {}
for nm in ("XAU", "US500", "US100"):
    TS, CL, SG = D[nm]
    mo = (TS >= T_OOS)
    pxr = float(np.median(CL[mo])); sgr = float(np.nanmedian(SG[mo]))
    S = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxr
    row = []
    for mr in (0.03 / 365.0, 0.10 / 365.0):
        c = mr * pxr
        row += [S / c, 2.0 * np.sqrt(S * c) / (sgr * np.sqrt(BARS_PER_DAY))]
    P0R[nm] = (row[0], row[1], pxr, sgr, S)
    say("| %s | %.1f | %.4f | %.3f | **%.2f** | **%.4f** | %.2f | %.4f |"
        % (nm, pxr, sgr, S / sgr, row[0], row[1], row[2], row[3]))
say("")

# ---------------------------------------------------------------- P1/P3 格子
ALL = {}
for nm in ("XAU", "US500", "US100"):
    ALL[nm] = {}
    for h in HS:
        C = cells(nm, h)
        if C is None:
            continue
        ALL[nm][h] = dict(
            full=stat(nm, C), ins=stat(nm, split(C, T_BEG, T_OOS)), oos=stat(nm, split(C, T_OOS, T_END)), C=C)

say("## P1. 格子（在 2014-2020 / 外 2021-2026H1・R 単位・carry 年 3%）")
say("")
for nm in ("XAU", "US500", "US100"):
    say("**%s**（往復 S = %.4f 価格単位）" % (nm, SPR[nm]))
    say("")
    say("| h [足] | 暦保有[日] | n(在) | n(外) | m1(在) | m1(外) | t_m1(外) | E[y](外) | P(short)(外) "
        "| E[y\\|long](外) | **E[y\\|short](外)** | 定額門(外) | 保有門(外) | net(外) | t_net(外) |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for h in HS:
        if h not in ALL[nm]:
            continue
        a, b = ALL[nm][h]["ins"], ALL[nm][h]["oos"]
        if a is None or b is None:
            continue
        say("| %d | %.2f | %d | %d | %+.5f | %+.5f | %+.2f | %+.5f | %.3f | %+.5f | **%+.5f** | %.4f | %.4f | %+.5f | %+.2f |"
            % (h, b["cal"], a["n"], b["n"], a["m1"], b["m1"], b["t_m1"], b["ey"], b["pshort"],
               b["eylong"], b["eyshort"], b["gf"], b["gc"], b["net"], b["t_net"]))
    say("")

# ---------------------------------------------------------------- P3 受動ロング超過
say("## P3. H92-B（主問）受動ロング超過 d = y·(s−1) − 定額門（候補 261/265）")
say("")
say("恒等式検算: d + 平均定額門 == −2·P(short)·E[y\\|short]")
say("")
IDOK = 0; IDN = 0
for nm in ("XAU", "US500", "US100"):
    say("**%s**" % nm)
    say("")
    say("| h | 在 d | 在 t_d | 在 d/MDE | 外 d | **外 t_d** | 外 MDE | **外 d/MDE** | 外 −2P·E[y\\|s] − 門 | 恒等式 |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for h in HS:
        if h not in ALL[nm]:
            continue
        a, b = ALL[nm][h]["ins"], ALL[nm][h]["oos"]
        if a is None or b is None:
            continue
        idv = -2.0 * b["pshort"] * b["eyshort"] - b["gf"]
        ok = abs(idv - b["d"]) < 1e-5
        IDN += 1; IDOK += int(ok)
        say("| %d | %+.5f | %+.2f | %+.2f× | %+.5f | **%+.2f** | %.5f | **%+.2f×** | %+.5f | %s |"
            % (h, a["d"], a["t_d"], a["d"] / a["mde_d"] if a["mde_d"] > 0 else 0.0,
               b["d"], b["t_d"], b["mde_d"], b["dmde"], idv, "OK" if ok else "**NG**"))
    say("")
say("- 恒等式一致 **%d/%d セル**（|差| < 1e-5）→ 恒等式 d = −2·P(short)·E[y|short] − 定額門 は地平族でも厳密。" % (IDOK, IDN))
say("")

# ---------------------------------------------------------------- P2 情報軸の族検定
say("## P2. H92-A（情報軸）ピボット族検定 — u = y·(s−1) の巡回シフト帰無（%d draw・共通回転率）" % NDRAW)
say("")
PHI = RNG.uniform(0.05, 0.95, NDRAW)
Z = {}; ZN = {}
for nm in ("XAU", "US500", "US100"):
    Z[nm] = {}; ZN[nm] = {}
    for h in HS:
        if h not in ALL[nm]:
            continue
        b = ALL[nm][h]["oos"]
        if b is None or b["n"] < 20:
            continue
        C = split(ALL[nm][h]["C"], T_OOS, T_END)
        y, s = C["y"], C["s"]
        nn = len(y); ybar = y.mean()
        un = np.empty(NDRAW)
        for q in range(NDRAW):
            Lg = int(PHI[q] * nn) % nn
            if Lg == 0:
                Lg = 1
            un[q] = float(np.dot(y, np.roll(s, Lg))) / nn - ybar
        sd = float(un.std(ddof=1))
        Z[nm][h] = (b["d"] + b["gf"] - un.mean()) / sd if sd > 0 else 0.0
        ZN[nm][h] = (un - un.mean()) / sd if sd > 0 else np.zeros(NDRAW)
say("| 銘柄 | 族 argmax \\|z\\| | その h | 族床（帰無 95%） | **FW p** | 読み |")
say("|---|---|---|---|---|---|")
JOBS = []; JNUL = []
for nm in ("XAU", "US500", "US100"):
    hs = sorted(Z[nm].keys())
    obs = np.array([abs(Z[nm][h]) for h in hs])
    nul = np.vstack([np.abs(ZN[nm][h]) for h in hs]).max(axis=0)
    JOBS.append(obs); JNUL.append(np.vstack([np.abs(ZN[nm][h]) for h in hs]))
    mx = obs.max(); hmx = hs[int(obs.argmax())]
    fw = float((nul >= mx).mean())
    say("| %s | %.2f | %d | %.2f | **%.3f** | %s |"
        % (nm, mx, hmx, float(np.quantile(nul, 0.95)), fw,
           "外に継続情報あり" if fw <= 0.05 else "外に継続情報なし（検出せず）"))
OBS = np.concatenate(JOBS); NUL = np.vstack(JNUL).max(axis=0)
say("| **3 銘柄結合 %d セル** | %.2f | — | %.2f | **%.3f** | — |"
    % (len(OBS), OBS.max(), float(np.quantile(NUL, 0.95)), float((NUL >= OBS.max()).mean())))
say("")
say("- 帰無中心は 0 ではない（候補 213/258）: 帰無平均 U_null は −2·P(short)·E[y] の決定論オフセットに等しく、")
say("  実測 mean(U_null) の桁は銘柄 × h で異なる ⇒ **中心化してから族 max を取った**。")
say("")

# ---------------------------------------------------------------- 主判定（1 自由度）
say("## 主判定（1 自由度・先読みゼロ）: 在で t_d 最大の h\\* → 外 の d(h\\*)")
say("")
say("| 銘柄 | 在 argmax h\\* | 在 t_d | **外 d(h\\*)** | **外 t_d** | 外 MDE | **外 d/MDE** | 外 格子 max(d/MDE) | 在 格子 max(d/MDE) | 判定 |")
say("|---|---|---|---|---|---|---|---|---|---|")
VERD = {}
for nm in ("XAU", "US500", "US100"):
    hs = [h for h in HS if h in ALL[nm] and ALL[nm][h]["ins"] and ALL[nm][h]["oos"]]
    hst = max(hs, key=lambda h: ALL[nm][h]["ins"]["t_d"])
    a, b = ALL[nm][hst]["ins"], ALL[nm][hst]["oos"]
    mo = max(ALL[nm][h]["oos"]["dmde"] for h in hs)
    mi = max(ALL[nm][h]["ins"]["d"] / ALL[nm][h]["ins"]["mde_d"] for h in hs)
    fw = float((NUL >= abs(Z[nm].get(hst, 0.0))).mean())
    if b["d"] > 0 and b["t_d"] >= 2.0 and mo >= 1.0 and fw <= 0.05:
        v = "**R1 登記（候補）**"
    elif mo < 0.5 and mi < 0.5:
        v = "**R2 CLOSED**"
    else:
        v = "R3 UNDECIDED"
    VERD[nm] = (hst, v, b, mo, mi)
    say("| %s | %d | %+.2f | **%+.5f** | **%+.2f** | %.5f | **%+.2f×** | %+.2f× | %+.2f× | %s |"
        % (nm, hst, a["t_d"], b["d"], b["t_d"], b["mde_d"], b["dmde"], mo, mi, v))
say("")

# ---------------------------------------------------------------- P4 レジーム
say("## P4. 下降トレンド スライス（refute_c91 §6 実験 1・建玉時点の過去 60 暦日リターン ≤ 0）")
say("")
say("| 銘柄 | h | 窓 | n | P(short) | E[y\\|short] | E[y\\|long] | d | t_d |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    TS, CL, _ = D[nm]
    hst = VERD[nm][0]
    for h in sorted({hst, 288, 1152}):
        if h not in ALL[nm]:
            continue
        C = ALL[nm][h]["C"]
        j = np.searchsorted(TS, C["ts"] - 60 * 86400)
        j = np.clip(j, 0, len(TS) - 1)
        down = (C["px"] - CL[j]) <= 0.0
        for tag, lo, hi in (("在", T_BEG, T_OOS), ("外", T_OOS, T_END)):
            m = down & (C["ts"] >= lo) & (C["ts"] < hi)
            if m.sum() < 20:
                continue
            Cs = {kk: (vv[m] if isinstance(vv, np.ndarray) else vv) for kk, vv in C.items()}
            o = stat(nm, Cs)
            say("| %s | %d | %s | %d | %.3f | %+.5f | %+.5f | %+.5f | %+.2f |"
                % (nm, h, tag, o["n"], o["pshort"], o["eyshort"], o["eylong"], o["d"], o["t_d"]))
say("")

# ---------------------------------------------------------------- P5 陽性対照
say("## P5. 陽性対照（完全予知 s = sign(y) → net == E\\|y\\| − 平均総門）")
say("")
say("| 銘柄 | h | 外 net(予知) | E\\|y\\| − 平均総門 | 一致 |")
say("|---|---|---|---|---|")
PC = 0; PCN = 0
for nm in ("XAU", "US500", "US100"):
    for h in (ALL[nm] and VERD[nm][0], 288):
        if h not in ALL[nm]:
            continue
        C = split(ALL[nm][h]["C"], T_OOS, T_END)
        y = C["y"]
        sp = np.sign(y); sp[sp == 0] = 1.0
        gf = SPR[nm] / (C["sg"] * np.sqrt(h)); gc = M_DAY * C["px"] * C["cal"] / (C["sg"] * np.sqrt(h))
        got = float((y * sp - gf - gc).mean()); want = float(np.abs(y).mean() - (gf + gc).mean())
        ok = abs(got - want) < 1e-5
        PCN += 1; PC += int(ok)
        say("| %s | %d | %+.5f | %+.5f | %s |" % (nm, h, got, want, "OK" if ok else "**NG**"))
say("")
say("- 陽性対照 **%d/%d** 一致 → 門は正しい符号で引かれている。" % (PC, PCN))
say("")

# ---------------------------------------------------------------- 門の床 vs 実測の到達性
say("## P6. 床（P0）と実測 m1 の突合 — 「情報は門の床を越えるか」")
say("")
say("| 銘柄 | T\\* [日] | 床 g_min [R] | その T\\* に最も近い h | その h の 外 m1 | **m1 / g_min** | 格子 max m1（外） | その h | **max m1 / g_min** |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    Tst, gmin = P0R[nm][0], P0R[nm][1]
    hs = [h for h in HS if h in ALL[nm] and ALL[nm][h]["oos"]]
    hnear = min(hs, key=lambda h: abs(ALL[nm][h]["oos"]["cal"] - Tst))
    mb = max(hs, key=lambda h: ALL[nm][h]["oos"]["m1"])
    say("| %s | %.2f | %.4f | %d (%.2f 日) | %+.5f | **%+.2f×** | %+.5f | %d | **%+.2f×** |"
        % (nm, Tst, gmin, hnear, ALL[nm][hnear]["oos"]["cal"], ALL[nm][hnear]["oos"]["m1"],
           ALL[nm][hnear]["oos"]["m1"] / gmin, ALL[nm][mb]["oos"]["m1"], mb, ALL[nm][mb]["oos"]["m1"] / gmin))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nW