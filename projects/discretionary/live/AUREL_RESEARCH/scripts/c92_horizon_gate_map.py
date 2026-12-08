# -*- coding: utf-8 -*-
"""
[研究 cycle92] 探索（探索の債務返済・§8 に行が無い次元 = 「保有地平（horizon）軸」を開く）
==========================================================================================
動機（2 本の推奨が同じ場所を指している）
  (a) refute_c91 §6 実験 1（high・次サイクル第一候補・逐語）: 「ショート腕の条件付き平均は 0 より小さいか」。
      恒等式 d = −2·P(short)·E[y|short] より、**方向エクスポージャ族の換金可能性はこの 1 問に還元される**。
  (b) c91 §9 / refute_c91: 探索の債務 1 サイクル分（探索:深化 = 28:27）。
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
                        m_day = 年 3%/365（感度 0% / 3% / 10% 併記・c91 §7-1 の未実測を明示）。
  往復スプレッド: XAU 0.16 USD（口座実測・DATA_MAP §4）／米株 1.634 bp（Dukascopy 実測・c89 と同一）。

事前固定した統計量
  P0【恒等式・標本誤差ゼロ（c90）】総門 g(T) = (S + c·T)/(σ₁·√(T/τ)) は T* = **S/c 日**で最小、
     最小値 = **2√(S·c)/(σ₁·√288)**。⇒ 「地平を伸ばして定額門を薄める」逃げ道には**床がある**。
     走る前に 3 銘柄 × 3 carry で印字（判定より先＝候補 200/238/257）。P0b は近年窓で引き直す（補遺 D2）。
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
  P6【床との突合】近年窓の床 g_min と 外 m1 の比。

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
実装注（本機は実行機が稼働中で空き物理メモリ 0.55 GB・commit 空き 0.35 GB）: 銘柄 × 地平を 1 セルずつ
  ストリーミング処理し、セル配列は要約統計を取った直後に破棄する（同時保持は 1 セル分のみ）。
"""
import os, gc, sys, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
sigma1, se_day = _NS["sigma1"], _NS["se_day"]
T_BEG, T_END, T_OOS, NROLL = _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"], _NS["NROLL"]

BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data", "c92_horizon_gate_map_result.md")
RNG = np.random.default_rng(9201)
NDRAW = 2000
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]
M_DAY = 0.03 / 365.0
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
BARS_PER_DAY = 288.0
MDE_K = 2.80
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def load_lean(name):
    """c89 load_sym と同一の採択規則（diff(ts)==300 かつ diff(close)!=0）。high/low は読まない（メモリ）。"""
    with np.load(os.path.join(MAC, "%s.npz" % name)) as z:
        ts = z["ts"].astype(np.int64)
        cl = z["close"].astype(np.float64)
    keep = np.zeros(len(ts), dtype=bool)
    keep[1:] = (np.diff(ts) == 300) & (np.diff(cl) != 0.0)
    keep &= (ts >= T_BEG) & (ts < T_END)
    i = np.flatnonzero(keep)
    TS = ts[i].copy(); CL = cl[i].copy()
    del ts, cl, keep, i
    gc.collect()
    return TS, CL


def se_of(x, inv, nu):
    return se_day(x, inv, nu)


def cellstat(y, s, px, cal, sg, ts, h, S, m_day=M_DAY):
    n = len(y)
    if n < 3:
        return None
    rr = sg * np.sqrt(h)
    gf = S / rr
    gc_ = m_day * px * cal / rr
    sr = y * s
    net = sr - gf - gc_
    dd = y * (s - 1.0) - gf
    _, inv = np.unique(ts // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    sh = s < 0
    o = dict(n=n, h=h, m1=float(sr.mean()), ey=float(y.mean()), pshort=float(sh.mean()),
             eylong=float(y[~sh].mean()) if (~sh).any() else float("nan"),
             eyshort=float(y[sh].mean()) if sh.any() else float("nan"),
             gf=float(gf.mean()), gc=float(gc_.mean()), cal=float(cal.mean()),
             net=float(net.mean()), se_net=se_of(net, inv, nu),
             d=float(dd.mean()), se_d=se_of(dd, inv, nu), se_m1=se_of(sr, inv, nu),
             eabs=float(np.abs(y).mean()), pc_want=float(np.abs(y).mean() - (gf + gc_).mean()))
    sp = np.sign(y); sp[sp == 0] = 1.0
    o["pc_got"] = float((y * sp - gf - gc_).mean())
    o["t_net"] = o["net"] / o["se_net"] if o["se_net"] > 0 else 0.0
    o["t_d"] = o["d"] / o["se_d"] if o["se_d"] > 0 else 0.0
    o["t_m1"] = o["m1"] / o["se_m1"] if o["se_m1"] > 0 else 0.0
    o["mde_d"] = MDE_K * o["se_d"]
    o["dmde"] = o["d"] / o["mde_d"] if o["mde_d"] > 0 else 0.0
    return o


PHI = RNG.uniform(0.05, 0.95, NDRAW)


def shift_null(y, s):
    """s の巡回シフト（共通回転率 PHI）→ U_null = mean(y·s_shift) − mean(y) の分布（割当なしの dot 2 本）"""
    n = len(y); yb = y.mean()
    un = np.empty(NDRAW)
    for q in range(NDRAW):
        Lg = int(PHI[q] * n) % n
        if Lg == 0:
            Lg = 1
        un[q] = (np.dot(y[:n - Lg], s[Lg:]) + np.dot(y[n - Lg:], s[:Lg])) / n - yb
    return un


def worker(nm):
    """1 銘柄だけ処理して小さな JSON に落とす（空きメモリ 0.35 GB のため銘柄ごとに別プロセス）"""
    ST = {}
    TIE = {}
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    n = len(CL)
    mo = TS >= T_OOS
    pxf = float(np.median(CL)); sgf = float(np.nanmedian(SG))
    pxo = float(np.median(CL[mo])); sgo = float(np.nanmedian(SG[mo]))
    del mo
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    meta = (pxf, sgf, pxo, sgo, Sf, So, n)
    for h in HS:
        nb = (n - NROLL - 1) // h
        if nb < 5:
            continue
        b = NROLL + np.arange(nb, dtype=np.int64) * h
        sg_all = SG[b]
        ok = np.isfinite(sg_all) & (sg_all > 0)
        y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
        TIE[h] = int(np.sum(np.sign(y_all[:-1]) == 0))
        sp_all = np.sign(y_all[:-1]); sp_all[sp_all == 0] = 1.0
        k = np.flatnonzero(ok[1:] & ok[:-1]) + 1
        ts_e = TS[b[k]]
        y = y_all[k]; s = sp_all[k - 1]; sg = sg_all[k]; px = CL[b[k]]
        cal = (TS[b[k] + h] - ts_e) / 86400.0
        j60 = np.clip(np.searchsorted(TS, ts_e - 60 * 86400), 0, n - 1)
        down = (px - CL[j60]) <= 0.0
        del b, sg_all, ok, y_all, sp_all, k, j60
        gc.collect()

        ins = ts_e < T_OOS; oos = ~ins
        rec = {}
        for tag, m, S in (("ins", ins, Sf), ("oos", oos, So)):
            rec[tag] = cellstat(y[m], s[m], px[m], cal[m], sg[m], ts_e[m], h, S)
            dm = m & down
            rec["down_" + tag] = cellstat(y[dm], s[dm], px[dm], cal[dm], sg[dm], ts_e[dm], h, S) if dm.sum() >= 20 else None
            rec["downfrac_" + tag] = float(dm.sum()) / max(1, int(m.sum()))
        if rec["oos"] is not None and rec["oos"]["n"] >= 20:
            un = shift_null(y[oos], s[oos])
            sd = float(un.std(ddof=1))
            uobs = rec["oos"]["d"] + rec["oos"]["gf"]
            rec["z"] = (uobs - un.mean()) / sd if sd > 0 else 0.0
            rec["unull_mean"] = float(un.mean())
            rec["zn"] = [round(float(v), 5) for v in ((un - un.mean()) / sd if sd > 0 else np.zeros(NDRAW))]
            del un
        ST[h] = rec
        del y, s, sg, px, cal, ts_e, down, ins, oos
        gc.collect()
    del TS, CL, SG
    gc.collect()
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(dict(meta=list(meta), tie={str(k): v for k, v in TIE.items()},
                       st={str(k): v for k, v in ST.items()}), f)
    print("[worker %s] OK  n=%d  cells=%d  %.1f s" % (nm, meta[6], len(ST), time.time() - T0))


# ================================================================ dispatch
if len(sys.argv) > 2 and sys.argv[1] == "worker":
    worker(sys.argv[2])
    raise SystemExit(0)

# -------- report: 3 銘柄の JSON を読む
ST = {}; META = {}; TIE = {}; ZN = {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"])
    TIE[nm] = {int(k): v for k, v in o["tie"].items()}
    ST[nm] = {int(k): v for k, v in o["st"].items()}
    ZN[nm] = {h: np.asarray(r["zn"], dtype=np.float64) for h, r in ST[nm].items() if "zn" in r}

say("# [研究 cycle92] 固定地平継続族の「門 × 地平」地図 — 受動ロング超過はどこかの地平で正になるか")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（走る前に固定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- P0
say("## P0. 門の床（恒等式・標本誤差ゼロ＝c90 の「コスト側は会計量」）")
say("")
say("総門 g(T) = (S + c·T) / (σ₁·√(T/τ))・τ = 5 分 = 1/288 日 ⇒ **T\\* = S/c 日**で最小・最小値 = **2√(S·c)/(σ₁·√288)**")
say("")
say("| 銘柄 | 中位価格 | σ₁ [価格] | 往復 S [価格] | S/σ₁ | carry 年率 | c [価格/日] | **T\\* [暦日]** | **床 g_min [R]** |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    pxf, sgf, _, _, Sf, _, _ = META[nm]
    say("| %s | %.1f | %.4f | %.4f | %.3f | 0%% | 0 | ∞（床なし・∝1/√T） | 0 |" % (nm, pxf, sgf, Sf, Sf / sgf))
    for tag, mr in (("3%", 0.03 / 365.0), ("10%", 0.10 / 365.0)):
        c = mr * pxf
        say("| %s | %.1f | %.4f | %.4f | %.3f | %s | %.5f | **%.2f** | **%.4f** |"
            % (nm, pxf, sgf, Sf, Sf / sgf, tag, c, Sf / c, 2.0 * np.sqrt(Sf * c) / (sgf * np.sqrt(BARS_PER_DAY))))
say("")
say("- **読み**: 定額門は √T で薄まるが保有比例門が √T で増えるので、**無次元の門には最小値がある**。")
say("  標本に依存しない恒等式で、`max_w(m1/門)` 型の上限主張（c89c）の**地平版の床**。")
say("")
say("### P0b. 近年窓（外 2021-2026H1）の価格・σ₁ で引き直した床（補遺 D2: 水準は近年で測る）")
say("")
say("| 銘柄 | 外 中位価格 | 外 σ₁ | S/σ₁ | **T\\* [暦日] (3%)** | **床 g_min [R] (3%)** | T\\* (10%) | 床 (10%) |")
say("|---|---|---|---|---|---|---|---|")
P0R = {}
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    r = []
    for mr in (0.03 / 365.0, 0.10 / 365.0):
        c = mr * pxo
        r += [So / c, 2.0 * np.sqrt(So * c) / (sgo * np.sqrt(BARS_PER_DAY))]
    P0R[nm] = (r[0], r[1])
    say("| %s | %.1f | %.4f | %.3f | **%.2f** | **%.4f** | %.2f | %.4f |" % (nm, pxo, sgo, So / sgo, r[0], r[1], r[2], r[3]))
say("")

# ---------------------------------------------------------------- P1
say("## P1. 格子（在 2014-2020 / 外 2021-2026H1・R 単位・carry 年 3%）")
say("")
for nm in NAMES:
    say("**%s**（往復 S = %.4f 価格単位・外窓 %.4f）" % (nm, META[nm][4], META[nm][5]))
    say("")
    say("| h [足] | 暦保有[日] | tie | n(在) | n(外) | m1(在) | m1(外) | t_m1(外) | E[y](外) | P(short)(外) "
        "| E[y\\|long](外) | **E[y\\|short](外)** | 定額門(外) | 保有門(外) | net(外) | t_net(外) |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for h in HS:
        if h not in ST[nm]:
            continue
        a, b = ST[nm][h]["ins"], ST[nm][h]["oos"]
        if a is None or b is None:
            continue
        say("| %d | %.2f | %d | %d | %d | %+.5f | %+.5f | %+.2f | %+.5f | %.3f | %+.5f | **%+.5f** | %.4f | %.4f | %+.5f | %+.2f |"
            % (h, b["cal"], TIE[nm][h], a["n"], b["n"], a["m1"], b["m1"], b["t_m1"], b["ey"], b["pshort"],
               b["eylong"], b["eyshort"], b["gf"], b["gc"], b["net"], b["t_net"]))
    say("")

# ---------------------------------------------------------------- P3
say("## P3. H92-B（主問）受動ロング超過 d = y·(s−1) − 定額門（候補 261/265）")
say("")
say("恒等式検算: d + 平均定額門 == −2·P(short)·E[y\\|short]")
say("")
IDOK = 0; IDN = 0
for nm in NAMES:
    say("**%s**" % nm)
    say("")
    say("| h | 在 d | 在 t_d | 在 d/MDE | 外 d | **外 t_d** | 外 MDE | **外 d/MDE** | 外 −2P·E[y\\|short]−門 | 恒等式 |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for h in HS:
        if h not in ST[nm]:
            continue
        a, b = ST[nm][h]["ins"], ST[nm][h]["oos"]
        if a is None or b is None:
            continue
        idv = -2.0 * b["pshort"] * b["eyshort"] - b["gf"]
        ok = abs(idv - b["d"]) < 1e-5
        IDN += 1; IDOK += int(ok)
        say("| %d | %+.5f | %+.2f | %+.2f× | %+.5f | **%+.2f** | %.5f | **%+.2f×** | %+.5f | %s |"
            % (h, a["d"], a["t_d"], a["dmde"], b["d"], b["t_d"], b["mde_d"], b["dmde"], idv, "OK" if ok else "**NG**"))
    say("")
say("- 恒等式一致 **%d/%d セル**（|差| < 1e-5）→ d = −2·P(short)·E[y|short] − 定額門 は地平族でも厳密。" % (IDOK, IDN))
say("")

# ---------------------------------------------------------------- P2
say("## P2. H92-A（情報軸）ピボット族検定 — u = y·(s−1) の巡回シフト帰無（%d draw・共通回転率・中心化）" % NDRAW)
say("")
JN = []
say("| 銘柄 | 族 argmax \\|z\\| | その h | 族床（帰無 95%） | **FW p** | 帰無平均 U_null の幅（決定論オフセット） | 読み |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    hs = sorted(ZN[nm].keys())
    M = np.vstack([np.abs(ZN[nm][h]).astype(np.float64) for h in hs])
    JN.append(M)
    nul = M.max(axis=0)
    obs = np.array([abs(ST[nm][h]["z"]) for h in hs])
    mx = obs.max(); hmx = hs[int(obs.argmax())]
    fw = float((nul >= mx).mean())
    offs = [ST[nm][h]["unull_mean"] for h in hs]
    say("| %s | %.2f | %d | %.2f | **%.3f** | %+.5f 〜 %+.5f | %s |"
        % (nm, mx, hmx, float(np.quantile(nul, 0.95)), fw, min(offs), max(offs),
           "外に継続情報あり（族調整後）" if fw <= 0.05 else "外に継続情報なし（検出せず）"))
NUL = np.vstack(JN).max(axis=0)
OBSALL = max(abs(ST[nm][h]["z"]) for nm in NAMES for h in ZN[nm])
NC = sum(len(ZN[nm]) for nm in NAMES)
say("| **3 銘柄結合 %d セル** | %.2f | — | %.2f | **%.3f** | — | — |"
    % (NC, OBSALL, float(np.quantile(NUL, 0.95)), float((NUL >= OBSALL).mean())))
say("")
say("- 帰無中心は 0 ではない（候補 213/258）: 帰無平均 U_null ≈ −2·P(short)·E[y] の決定論オフセット。**中心化してから族 max**。")
say("")

# ---------------------------------------------------------------- 主判定
say("## 主判定（1 自由度・先読みゼロ）: 在で t_d 最大の h\\* → 外 の d(h\\*)")
say("")
say("| 銘柄 | 在 argmax h\\* | 在 t_d | **外 d(h\\*)** | **外 t_d** | 外 MDE | **外 d/MDE** | 外 格子 max(d/MDE) | 在 格子 max(d/MDE) | 結合族 p(h\\*) | 判定 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
VERD = {}
for nm in NAMES:
    hs = [h for h in HS if h in ST[nm] and ST[nm][h]["ins"] and ST[nm][h]["oos"]]
    hst = max(hs, key=lambda h: ST[nm][h]["ins"]["t_d"])
    a, b = ST[nm][hst]["ins"], ST[nm][hst]["oos"]
    mo = max(ST[nm][h]["oos"]["dmde"] for h in hs)
    mi = max(ST[nm][h]["ins"]["dmde"] for h in hs)
    fw = float((NUL >= abs(ST[nm][hst].get("z", 0.0))).mean())
    if b["d"] > 0 and b["t_d"] >= 2.0 and mo >= 1.0 and fw <= 0.05:
        v = "**R1 登記（候補）**"
    elif mo < 0.5 and mi < 0.5:
        v = "**R2 CLOSED**"
    else:
        v = "R3 UNDECIDED"
    VERD[nm] = (hst, v, mo, mi)
    say("| %s | %d | %+.2f | **%+.5f** | **%+.2f** | %.5f | **%+.2f×** | %+.2f× | %+.2f× | %.3f | %s |"
        % (nm, hst, a["t_d"], b["d"], b["t_d"], b["mde_d"], b["dmde"], mo, mi, fw, v))
say("")

# ---------------------------------------------------------------- P4
say("## P4. 下降トレンド スライス（refute_c91 §6 実験 1・建玉時点の過去 60 暦日リターン ≤ 0）")
say("")
say("| 銘柄 | h | 窓 | n | 下降比率 | P(short) | **E[y\\|short]** | E[y\\|long] | d | t_d | d/MDE |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for h in sorted({VERD[nm][0], 288, 1152}):
        if h not in ST[nm]:
            continue
        for tag in ("ins", "oos"):
            o = ST[nm][h].get("down_" + tag)
            if o is None:
                continue
            say("| %s | %d | %s | %d | %.3f | %.3f | **%+.5f** | %+.5f | %+.5f | %+.2f | %+.2f× |"
                % (nm, h, "在" if tag == "ins" else "外", o["n"], ST[nm][h]["downfrac_" + tag],
                   o["pshort"], o["eyshort"], o["eylong"], o["d"], o["t_d"], o["dmde"]))
say("")

# ---------------------------------------------------------------- P5
say("## P5. 陽性対照（完全予知 s = sign(y) → net == E\\|y\\| − 平均総門）")
say("")
say("| 銘柄 | h | 外 net(予知) | E\\|y\\| − 平均総門 | 一致 |")
say("|---|---|---|---|---|")
PC = 0; PCN = 0
for nm in NAMES:
    for h in sorted({VERD[nm][0], 288}):
        if h not in ST[nm] or ST[nm][h]["oos"] is None:
            continue
        b = ST[nm][h]["oos"]
        ok = abs(b["pc_got"] - b["pc_want"]) < 1e-5
        PCN += 1; PC += int(ok)
        say("| %s | %d | %+.5f | %+.5f | %s |" % (nm, h, b["pc_got"], b["pc_want"], "OK" if ok else "**NG**"))
say("")
say("- 陽性対照 **%d/%d** 一致 → 門は正しい符号で引かれている。" % (PC, PCN))
say("")

# ---------------------------------------------------------------- P6
say("## P6. 近年窓の床（P0b）と 外 m1 の突合 — 「情報は門の床を越えるか」")
say("")
say("| 銘柄 | T\\* [日] | 床 g_min [R] | T\\* 最近傍 h | その h の 外 m1 | **m1/g_min** | 格子 max m1（外） | その h | **max m1/g_min** | 格子 max net（外） | その h |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    Tst, gmin = P0R[nm]
    hs = [h for h in HS if h in ST[nm] and ST[nm][h]["oos"]]
    hn = min(hs, key=lambda h: abs(ST[nm][h]["oos"]["cal"] - Tst))
    mb = max(hs, key=lambda h: ST[nm][h]["oos"]["m1"])
    nb2 = max(hs, key=lambda h: ST[nm][h]["oos"]["net"])
    say("| %s | %.2f | %.4f | %d (%.2f 日) | %+.5f | **%+.2f×** | %+.5f | %d | **%+.2f×** | %+.5f | %d |"
        % (nm, Tst, gmin, hn, ST[nm][hn]["oos"]["cal"], ST[nm][hn]["oos"]["m1"], ST[nm][hn]["oos"]["m1"] / gmin,
           ST[nm][mb]["oos"]["m1"], mb, ST[nm][mb]["oos"]["m1"] / gmin, ST[nm][nb2]["oos"]["net"], nb2))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
