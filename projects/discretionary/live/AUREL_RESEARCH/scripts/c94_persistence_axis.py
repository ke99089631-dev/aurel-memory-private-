# -*- coding: utf-8 -*-
u"""
[研究 cycle94] H93-A「粘り軸（ρ）を *設計変数* に昇格できるか」
================================================================================================
動機（backlog cycle93 実験 1 を逐語採択・high・次サイクル第一候補・既存キャッシュのみ）
  「同じ経済的条件付けを**持続時間だけ**変えて並べる（VIX 高位を『当日』『5 日連続』『20 日連続』
   = P(A) をほぼ保ったまま ρ を 0.3 → 0.03 に落とす）。**走る前に ρ・thr_exact・MDE・セル数を印字**。
   破壊条件 = ρ を 10 倍下げても 外 |t| < 2 ∧ 中心化 FW p > 0.05。既存キャッシュのみ。」

cycle93 が確定させた算術（本サイクルの出発点・標本に依らない）
  A = 過去可測な部分集合、s = −1 on A / +1 otherwise、建玉変化に比例する定額コストのとき
      **d = −2·P(A)·E[y|A] − E[gf·1{flip}]**,  gf = S/(σ₁·√h)
      **d > 0 ⟺ E[y|A] < −thr(A)**,  **thr(A) = E[gf·1{flip}] / (2·P(A))**,  ρ ≡ thr/E[gf] ∈ (0, 1]
  cycle93 の実測 ρ レンジ = 0.014〜1.054（75 倍）。**しかし ρ は「条件付けの種類」でも
  「持続 ÷ 地平」でも予測できなかった**（c93 §5-2 で 2 回自分の破壊条件に引っかかった）。
  ⇒ 残った唯一の道: **ρ を観測量でなく設計量として直接操作する**。それが本サイクル。

★本サイクルが c93 から変える 1 点
  c93 は 27 本の条件付けを「与えられた形」で並べ、ρ を**事後に観測**した。
  本サイクルは同じ経済条件に**持続要求 K（暦日）**を掛け、**閾値を在窓で再校正して P(A) をほぼ一定に保つ**。
  これで (P(A), E[y|A]) をできるだけ動かさずに ρ だけを下げる「対照実験」になる。
  ρ が設計変数なら、thr が下がった分だけ d が上がるはずで、d > 0 の必要条件 |E[y|A]| > thr が緩む。

族の定義（事前固定・c92/c93 と逐語同一の賭け構成）
  固定地平・非重複・常時建玉。b_j = NROLL + j·h、決着 b_j + h。
  y_j = (CL[b_j+h] − CL[b_j]) / (σ₁(b_j)·√h)、σ₁ = ローリング 2000 本 1.2533·mean|Δclose|（厳密に過去）。
  銘柄 = XAU / US500 / US100（既存 npz のみ）。母数 2014-01-01..2026-06-09。在 < 2021-01-01 ／ 外 >= 2021-01-01。
  地平 h ∈ {64, 288, 1152}。往復スプレッド S: XAU 0.16 USD／米株 1.634 bp（在/外それぞれの中位価格で USD 化）。
  carry（保有比例門）は d では受動ロングと相殺する という c92/c93 の規約を逐語継承（§7 に継承仮定）。

条件付け（**すべて建玉足で既知＝先読みゼロ**・既存 npz + 既存 FRED CSV のみ・新規 M5 scan ゼロ）
  基底条件 7 本:
    SIG:hi / SIG:lo   σ₁(b) / 過去 20000 本の σ₁ 中位（厳密に過去）
    VIX:hi / VIX:lo   VIXCLS 前営業日終値（obs+1日 <= ts を要求）
    GVZ:hi / GVZ:lo   GVZCLS 同
    TR60:down         建玉時点の過去 60 暦日リターン <= 0（二値・閾なし）
  持続要求 K ∈ {0, 5, 20} 暦日: **A_K[j] = 1 ⟺ 基底条件が [ts_j − K 日, ts_j] の全賭けで真**
    （K=0 は c93 のセルと同一＝対照）。実装 = (~base) の累積和が窓内で 0。NaN は偽（保守的）。
  **閾値の再校正（P(A) 固定の仕掛け）**: 連続軸は在窓の分位 q ∈ {0.05,...,0.95 step 0.01} を走査し、
    **在窓の P(A_K) が 1/3 に最も近い q** を選ぶ。選んだ閾は**そのまま外窓に適用**（外に対し先読みゼロ）。
    TR60 は二値なので校正なし（P(A) は K で落ちる＝それも印字する）。
  ⇒ **主判定の族 = 7 基底 × 3 K × 3 地平 = 63 セル / 銘柄。多重性 = 63 × 3 = 189 セル（窓ごと）。**
  機構対照（主判定に入れない・宣言）: **閾固定版** fixedthr（K=0 の閾のまま K=5/20 を取る入れ子集合）
    = 6 連続基底 × 2 K × 3 地平。入れ子なので P(A) は単調減少し、ρ の下がり方が校正の産物でないことを見る。

事前固定した統計量（P0〜P7）
  P0【恒等式・標本誤差ゼロ】全セルで d == −2·P(A)·E[y|A] − mean(cost) を 1e-9 で検算。
     ＋陽性対照: A = 全体（常時ショート）で P(flip)=0 ∧ d == −2·E[y]。
  P1【走る前に印字する格子】セルごと: n・P(A)・P(flip)・**ρ**・**thr_exact**・E[y]・E[y|A]・
     必要量 (−E[y|A]) − thr・gf・d・SE(日クラスタ)・MDE = 2.80·SE・d/MDE・t_d・arm_dm・t_dm。
  P2【★中心の対照表】基底条件ごとに K=0 / 5 / 20 を 1 行に並べ、**Δd を 2 項に厳密分解**:
       Δd(K→K') = [−2(P·E[y|A])_{K'} + 2(P·E[y|A])_K]  +  [cost_K − cost_{K'}]
                   ＝        信号項 Δsig                 +        コスト項 Δcost
     **Δcost は定義上 ≤ cost_K ≤ gf** なので、粘り軸で稼げる上限は cost_K。これを **MDE 単位**で出す。
  P3【主判定・1 自由度・先読みゼロ】銘柄ごとに **在 で d/MDE 最大のセル（63 候補から 1 つ）→ 外** の
     d・t_d・d/MDE。
  P4【族帰無・置換（候補 274/279）】1_A を**賭け列の上で巡回シフト**（P(A) と P(flip) を保存し y との
     整合だけを壊す）・1000 draw。**中心は解析値 E[arm_null] = −2·P(A)·E[y]**（MC 平均で中心化しない）。
     z_exact = arm_dm / sd_null、銘柄ごとに 63 セルの **max|z_exact| の帰無分布** → FW p → 3 銘柄 Holm。
     コスト項は観測値に固定（帰無は収益側の整合のみ壊す＝保守的）。
  P5【ρ の操作が効いたかの機構判定】matched triple ごとに ρ(K=20)/ρ(K=0) を出し、
     **ρ が 10 倍以上下がった triple の個数**と、その中で外 |t_d| >= 2 になったものの個数。
  P6【ドリフト中立（候補 268 = 258）】arm_dm とその t を全セルに併記。
  P7【検出力の天井（候補 273/280）】ε_escape = (0.5·MDE − d) を **外窓のみ**・1 自由度セルと族中位で、
     refute_c92e の訂正床（XAU 0.0256 / US500 0.0384 / US100 0.0290 R）の倍数で印字。

判定規則（**走る前に固定**・実測を見て変えない・c93 と逐語同一）
  R1（登記＝候補・昇格ではない）: 外 d > 0 ∧ t_d >= 2.0 ∧ 外格子 max(d/MDE) >= 1.0
      ∧ 銘柄内 FW p <= 0.05（P4 の 63 セル族 max 置換）∧ 3 銘柄 Holm 調整後も <= 0.05。
  R2（CLOSED）: ある銘柄で max_cells(d/MDE) < 0.5 が **在・外の両方**で成立。
  R3（UNDECIDED）: 上記以外。
  **H93-A の破壊条件（backlog 逐語）**: 「ρ を 10 倍下げても 外 |t| < 2 ∧ 中心化 FW p > 0.05」なら
      **粘り軸は設計変数に昇格しない（null）**。逆に ρ 10 倍低下 triple のどれかで 外 t_d >= 2
      ∧ FW p <= 0.05 なら H93-A 成立（登記候補）。
  いずれでも PROMOTED.md は触らない（憲章 9 条）。

走る前の予想（候補 150・外したら外したと書く）
  ① 機構: ρ(K=20) < ρ(K=0) が matched triple の **2/3 以上**で成立（h=64 で最も強く、h=1152 で弱い
     ＝ 1 本が 6 暦日なので 5/20 日の持続要求がほとんど効かない）。
  ② 校正は効く: 在 P(A) の |P − 1/3| が連続軸の全セルで <= 0.05。
  ③ **★本サイクルの本命の予想（これが当たると「粘り軸は原理的に決着に使えない」が確定する）**:
     **cost(K=0) の MDE 比の中位 <= 0.5**。すなわち ρ → 0 を完全に達成しても d は MDE の半分未満しか
     動かない ⇒ 粘り軸は**この族の判定を反転させる力を持たない**（c93 の 75 倍レンジは
     「分母が小さい量の 75 倍」だった）。
  ④ 判定: 外で d > 0 ∧ t_d >= 2 ∧ FW p <= 0.05 のセルは **0 個**（3 銘柄すべて R2 か R3）。
     理由 = 束縛条件は thr ではなく E[y|A] < 0 を満たす時間部分集合の不在（c92 §5 / c93 ④）。
  ⑤ 分解: |Δsig| / |Δcost| の中位 >= 2（持続要求は「コストを下げる」より「別の標本を見る」操作）。

安全: 読取り・分析のみ。既存 npz + 既存 CSV のみ・**新規 M5 scan ゼロ**・発注/デモ発注なし・
      執行機/ライブサーバ/schtask 不触・本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）と
      プロップ（g4_/FundingPips）不読・秘密非参照・MT5 非接続・外部通信なし。
      書込は AUREL_RESEARCH/ 配下のみ。
実装注（候補 270）: 実行機が稼働中で空きメモリが細い。**銘柄ごとに別プロセス**へ切り scalar JSON で受け渡す。
"""
import os, gc, sys, json, time, csv, subprocess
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
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "c94_persistence_axis_result.md")
RNG = np.random.default_rng(9401)
NDRAW = 1000
HS = [64, 288, 1152]
KS = [0, 5, 20]
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SIGWIN = 20000
PA_TARGET = 1.0 / 3.0
QGRID = np.round(np.arange(0.05, 0.9501, 0.01), 4)
# refute_c92e の訂正床（近年窓・年 3%・β 補正後 ＝ c92 ① の床 × 1.235）
FLOOR = {"XAU": 0.0207 * 1.235, "US500": 0.0311 * 1.235, "US100": 0.0235 * 1.235}
BASES = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo", "TR60:down")
CONT = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def load_lean(name):
    u"""c92/c93 load_lean と逐語同一。"""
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


def load_fred(fn, col):
    ds = []; vs = []
    with open(os.path.join(MAC, fn), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = row[col].strip()
            if not v or v == ".":
                continue
            d = row["observation_date"].strip()
            y, m, dd = int(d[:4]), int(d[5:7]), int(d[8:10])
            ds.append(int(datetime(y, m, dd, tzinfo=timezone.utc).timestamp()))
            vs.append(float(v))
    o = np.argsort(np.asarray(ds, dtype=np.int64))
    return np.asarray(ds, dtype=np.int64)[o], np.asarray(vs, dtype=np.float64)[o]


def asof_lag1(ds, vs, ts):
    u"""obs_date + 1 日 <= ts を要求（先読みゼロ・保守的）。"""
    k = np.searchsorted(ds, ts - 86400, side="right") - 1
    out = np.full(len(ts), np.nan)
    ok = k >= 0
    out[ok] = vs[k[ok]]
    return out


def persist(base, ts_e, K, i0cache):
    u"""A_K[j] = base が [ts_j − K 日, ts_j] の全賭けで真。K=0 は base そのもの。"""
    if K == 0:
        return base.copy()
    nb = (~base).astype(np.int64)
    cum = np.concatenate(([0], np.cumsum(nb)))
    i0 = i0cache[K]
    return base & ((cum[1:] - cum[i0]) == 0)


def cellstat(y, A, rr, S, ts, prevA):
    u"""d = mean(−2·y·1_A) − mean(cost) を本ごとの系列で作る（恒等式は 1e-9 で検算）。
       cost_j = (S/2)·|s_j − s_{j−1}| / rr_j   ＝ 建玉変化に比例する定額コスト（厳密形）。"""
    n = len(y)
    if int(A.sum()) < 5:
        return None
    pa = float(A.mean())
    s = np.where(A, -1.0, 1.0)
    sp = np.where(prevA, -1.0, 1.0)
    gf = S / rr
    cost = (S * 0.5) * np.abs(s - sp) / rr
    arm = -2.0 * y * A
    dd = arm - cost
    _, inv = np.unique(ts // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    ey = float(y.mean()); eya = float(y[A].mean())
    cm = float(cost.mean()); gfm = float(gf.mean())
    thr = cm / (2.0 * pa)
    o = dict(n=n, na=int(A.sum()), pa=pa,
             pflip=float((np.abs(s - sp) > 1e-12).mean()),
             ey=ey, eya=eya, gf=gfm, cost=cm, thr=thr,
             rho=thr / gfm if gfm > 0 else float("nan"),
             need=(-eya) - thr,
             d=float(dd.mean()), se_d=se_day(dd, inv, nu),
             arm=float(arm.mean()), se_arm=se_day(arm, inv, nu),
             arm_dm=-2.0 * pa * (eya - ey))
    o["ident"] = abs(o["d"] - (-2.0 * pa * eya - cm))
    o["t_d"] = o["d"] / o["se_d"] if o["se_d"] > 0 else 0.0
    o["t_dm"] = o["arm_dm"] / o["se_arm"] if o["se_arm"] > 0 else 0.0
    o["mde"] = MDE_K * o["se_d"]
    o["dmde"] = o["d"] / o["mde"] if o["mde"] > 0 else 0.0
    o["cost_mde"] = cm / o["mde"] if o["mde"] > 0 else float("nan")
    return o


def worker(nm):
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    n = len(CL)
    vd, vv = load_fred("VIXCLS.csv", "VIXCLS")
    gd, gv = load_fred("GVZCLS.csv", "GVZCLS")
    mo = TS >= T_OOS
    pxf = float(np.median(CL[~mo])); pxo = float(np.median(CL[mo]))
    del mo
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    meta = (pxf, pxo, Sf, So, n)
    out = {}
    for h in HS:
        nb = (n - NROLL - 1) // h
        b = NROLL + np.arange(nb, dtype=np.int64) * h
        sg_all = SG[b]
        ok = np.isfinite(sg_all) & (sg_all > 0)
        y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
        k = np.flatnonzero(ok)
        b = b[k]; y = y_all[k]; sg = sg_all[k]; ts_e = TS[b]; px = CL[b]
        del sg_all, ok, y_all, k
        # σ₁ 比（過去 20000 本の中位・厳密に過去・ストライド 500 の粗格子＝c93 と逐語同一）
        lo = np.maximum(b - SIGWIN, NROLL)
        med = np.empty(len(b))
        for i in range(len(b)):
            seg = SG[lo[i]:b[i]:500]
            seg = seg[np.isfinite(seg)]
            med[i] = np.median(seg) if len(seg) else np.nan
        sigrat = sg / med
        vix = asof_lag1(vd, vv, ts_e)
        gvz = asof_lag1(gd, gv, ts_e)
        j60 = np.clip(np.searchsorted(TS, ts_e - 60 * 86400), 0, n - 1)
        down = (px - CL[j60]) <= 0.0
        rr = sg * np.sqrt(h)
        ins = ts_e < T_OOS
        X = {"SIG": sigrat, "VIX": vix, "GVZ": gvz}
        i0cache = {K: np.searchsorted(ts_e, ts_e - K * 86400, side="left") for K in KS if K > 0}

        # ---- 閾の在窓校正（P(A_K) ≈ 1/3）
        cells = []      # (name, A)  主判定の族
        mech = []       # (name, A)  機構対照（閾固定・入れ子）
        calinfo = {}
        for bs in BASES:
            ax, side = bs.split(":")
            thr0 = None
            for K in KS:
                if bs == "TR60:down":
                    A = persist(down, ts_e, K, i0cache)
                    calinfo["%s|K%d" % (bs, K)] = dict(q=float("nan"), thr=float("nan"),
                                                       pa_ins=float(A[ins].mean()))
                else:
                    x = X[ax]
                    fin = np.isfinite(x)
                    bz = x[fin & ins]
                    bestq = None; bestgap = 9e9; bestA = None; bestthr = None
                    for q in QGRID:
                        tq = float(np.quantile(bz, q))
                        base = fin & ((x > tq) if side == "hi" else (x < tq))
                        A = persist(base, ts_e, K, i0cache)
                        pa = float(A[ins].mean())
                        g = abs(pa - PA_TARGET)
                        if g < bestgap:
                            bestgap = g; bestq = float(q); bestA = A; bestthr = tq
                    A = bestA
                    calinfo["%s|K%d" % (bs, K)] = dict(q=bestq, thr=bestthr,
                                                       pa_ins=float(A[ins].mean()))
                    if K == 0:
                        thr0 = bestthr
                    else:
                        base0 = fin & ((x > thr0) if side == "hi" else (x < thr0))
                        Am = persist(base0, ts_e, K, i0cache)
                        mech.append(("%s|fx%d" % (bs, K), Am))
                cells.append(("%s|K%d" % (bs, K), A))

        rec = {}
        for cnm, A in cells + mech:
            prevA = np.concatenate(([False], A[:-1]))
            for tag, m, S in (("ins", ins, Sf), ("oos", ~ins, So)):
                o = cellstat(y[m], A[m], rr[m], S, ts_e[m], prevA[m])
                rec["%s|%s" % (cnm, tag)] = o

        # ---- P4 族帰無: 1_A を賭け列の上で巡回シフト（P(A)・P(flip) を保存）／中心は解析値
        NU = {}
        for tag, m in (("ins", ins), ("oos", ~ins)):
            idx = np.flatnonzero(m)
            yv = y[idx]
            M = np.ascontiguousarray(np.vstack([A[idx].astype(np.float64) for _, A in cells]).T)
            nn = len(yv)
            nulls = np.empty((NDRAW, M.shape[1]))
            ph = RNG.uniform(0.02, 0.98, NDRAW)
            for q in range(NDRAW):
                Lg = int(ph[q] * nn) % nn
                if Lg == 0:
                    Lg = 1
                v = np.dot(yv[Lg:], M[:nn - Lg]) + np.dot(yv[:Lg], M[nn - Lg:])
                nulls[q] = -2.0 * v / nn
            pa_v = M.mean(axis=0)
            ctr = -2.0 * pa_v * float(yv.mean())            # 解析中心（候補 279）
            sd = nulls.std(axis=0, ddof=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                zn = (nulls - ctr[None, :]) / sd[None, :]
            NU[tag] = dict(sd=[float(x) for x in sd], ctr=[float(x) for x in ctr],
                           zmax=[round(float(x), 5) for x in np.nanmax(np.abs(zn), axis=1)])
            del M, nulls, zn

        out[h] = dict(rec=rec, cellnames=[c[0] for c in cells],
                      mechnames=[c[0] for c in mech], cal=calinfo, nu=NU)
        del y, sg, ts_e, px, rr, ins, cells, mech, b, sigrat, vix, gvz, down, med, X, NU
        gc.collect()

    # ---- P0 陽性対照（常時ショート）
    pc = {}
    h = 288
    nb = (n - NROLL - 1) // h
    b = NROLL + np.arange(nb, dtype=np.int64) * h
    sg_all = SG[b]; ok = np.isfinite(sg_all) & (sg_all > 0)
    y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
    k = np.flatnonzero(ok); b = b[k]; y = y_all[k]; sg = sg_all[k]; ts_e = TS[b]
    rr = sg * np.sqrt(h); m = ts_e >= T_OOS
    A2 = np.ones(len(y), dtype=bool)
    o2 = cellstat(y[m], A2[m], rr[m], So, ts_e[m], A2[m])
    pc["allshort_got"] = o2["d"]; pc["allshort_want"] = -2.0 * float(y[m].mean())
    pc["allshort_pflip"] = o2["pflip"]
    del TS, CL, SG
    gc.collect()
    with open(os.path.join(DAT, "c94_cells_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(dict(meta=list(meta), pc=pc, st={str(k): v for k, v in out.items()}), f)
    print("[worker %s] OK n=%d %.1f s" % (nm, n, time.time() - T0), flush=True)


# ================================================================ dispatch
if len(sys.argv) > 2 and sys.argv[1] == "worker":
    worker(sys.argv[2])
    raise SystemExit(0)

if "--report" not in sys.argv:
    for nm in NAMES:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "worker", nm])
        if r.returncode != 0:
            raise SystemExit("worker %s failed rc=%d" % (nm, r.returncode))

ST = {}; META = {}; PC = {}
for nm in NAMES:
    with open(os.path.join(DAT, "c94_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"]); PC[nm] = o["pc"]
    ST[nm] = {int(k): v for k, v in o["st"].items()}

CN = ST[NAMES[0]][HS[0]]["cellnames"]
MN = ST[NAMES[0]][HS[0]]["mechnames"]
NC = len(CN) * len(HS)

def g(nm, h, c, tag):
    return ST[nm][h]["rec"].get("%s|%s" % (c, tag))

say(u"# [研究 cycle94] H93-A — 粘り軸（ρ）を *設計変数* に昇格できるか")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring（走る前に固定・1 行も書き換えていない）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say(u"族 = 7 基底 × 3 K × 3 地平 = **%d セル / 銘柄**・3 銘柄で **%d セル**（窓ごと）／"
    u"機構対照（主判定外）= %d セル / 銘柄" % (NC, NC * 3, len(MN) * len(HS)))
say("")

# ---------------------------------------------------------------- P0
say(u"## P0. 恒等式と陽性対照（標本誤差ゼロの検算）")
say("")
mx = 0.0; cnt = 0
for nm in NAMES:
    for h in HS:
        for c in CN + MN:
            for tag in ("ins", "oos"):
                o = g(nm, h, c, tag)
                if o:
                    mx = max(mx, o["ident"]); cnt += 1
say(u"- `d == −2·P(A)·E[y|A] − mean(cost)` の最大絶対残差 = **%.2e**（%d セル・判定閾 1e-9 ⇒ **%s**）"
    % (mx, cnt, "OK" if mx < 1e-9 else "NG"))
for nm in NAMES:
    p = PC[nm]
    say(u"- %s 常時ショート: d 実測 %+.5f ／ −2·E[y] = %+.5f ／ P(flip) = %.3f ⇒ **%s**"
        % (nm, p["allshort_got"], p["allshort_want"], p["allshort_pflip"],
           "OK" if abs(p["allshort_got"] - p["allshort_want"]) < 1e-9 and p["allshort_pflip"] < 1e-12 else "NG"))
say("")

# ---------------------------------------------------------------- P1 校正
say(u"## P1-a. 閾の在窓校正は効いたか（予想② |P(A)−1/3| <= 0.05）")
say("")
say(u"| 銘柄 | h | 連続軸 18 セルの 在 P(A) 中位 | 最大 \\|P−1/3\\| | TR60 の 在 P(A) K=0/5/20 |")
say(u"|---|---|---|---|---|")
worst = 0.0
for nm in NAMES:
    for h in HS:
        cal = ST[nm][h]["cal"]
        pas = [cal["%s|K%d" % (bs, K)]["pa_ins"] for bs in CONT for K in KS]
        w = max(abs(x - PA_TARGET) for x in pas); worst = max(worst, w)
        tr = [cal["TR60:down|K%d" % K]["pa_ins"] for K in KS]
        say(u"| %s | %d | %.3f | %.3f | %.3f / %.3f / %.3f" % (nm, h, float(np.median(pas)), w, tr[0], tr[1], tr[2]))
say("")
say(u"- 連続軸の最大 |P(A) − 1/3| = **%.3f** ⇒ 予想② **%s**" % (worst, "的中" if worst <= 0.05 else "外れ"))
say("")

# ---------------------------------------------------------------- P5 機構: rho
say(u"## P1-b / P5. 機構: 持続要求 K は ρ を下げたか（予想① 2/3 以上の triple で単調低下）")
say("")
say(u"| 銘柄 | h | 基底 | ρ(K=0) | ρ(K=5) | ρ(K=20) | ρ20/ρ0 | thr(K=0) [R] | thr(K=20) [R] | 外 P(A) K=20 |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
TRIP = []
for nm in NAMES:
    for h in HS:
        for bs in BASES:
            r = [g(nm, h, "%s|K%d" % (bs, K), "oos") for K in KS]
            if any(x is None for x in r):
                continue
            rat = r[2]["rho"] / r[0]["rho"] if r[0]["rho"] > 0 else float("nan")
            TRIP.append(dict(nm=nm, h=h, bs=bs, r0=r[0], r5=r[1], r20=r[2], rat=rat))
            say(u"| %s | %d | %s | %.3f | %.3f | %.3f | **%.3f** | %.4f | %.4f | %.3f |"
                % (nm, h, bs, r[0]["rho"], r[1]["rho"], r[2]["rho"], rat,
                   r[0]["thr"], r[2]["thr"], r[2]["pa"]))
say("")
mono = sum(1 for t in TRIP if t["r20"]["rho"] < t["r0"]["rho"])
say(u"- ρ(K=20) < ρ(K=0) の triple = **%d / %d (%.0f%%)** ⇒ 予想① **%s**"
    % (mono, len(TRIP), 100.0 * mono / len(TRIP), "的中" if mono >= (2.0 / 3.0) * len(TRIP) else "外れ"))
r10 = [t for t in TRIP if t["rat"] <= 0.1]
say(u"- **ρ が 10 倍以上下がった triple = %d 本**（backlog の破壊条件の対象）" % len(r10))
med_rat = float(np.median([t["rat"] for t in TRIP]))
say(u"- ρ20/ρ0 の中位 = **%.3f**（thr(K=20)/thr(K=0) 中位 = %.3f）⇒ 予想② (thr 比 <= 0.5) **%s**"
    % (med_rat, float(np.median([t["r20"]["thr"] / t["r0"]["thr"] for t in TRIP if t["r0"]["thr"] > 0])),
       "的中" if float(np.median([t["r20"]["thr"] / t["r0"]["thr"] for t in TRIP if t["r0"]["thr"] > 0])) <= 0.5 else "外れ"))
for h in HS:
    sub = [t for t in TRIP if t["h"] == h]
    say(u"  - h=%d: ρ20/ρ0 中位 %.3f（単調 %d/%d）"
        % (h, float(np.median([t["rat"] for t in sub])), sum(1 for t in sub if t["r20"]["rho"] < t["r0"]["rho"]), len(sub)))
say("")

# ---------------------------------------------------------------- P2 本命: cost/MDE と分解
say(u"## P2. ★本命 — 粘り軸で動かせる d の上限は MDE に対してどれだけか（予想③）")
say("")
say(u"Δd(0→20) = Δsig + Δcost、Δsig = −2[(P·E[y\\|A])_{20} − (P·E[y\\|A])_0]、Δcost = cost_0 − cost_20。")
say(u"**Δcost <= cost_0 <= gf** は定義。だから「ρ → 0 を完全達成しても d は cost_0 しか動かない」。")
say("")
say(u"| 銘柄 | h | cost_0 中位 [R] | MDE 中位 [R] | **cost_0/MDE 中位** | gf/MDE 中位 | Δcost 中位 | Δsig 中位 | \\|Δsig/Δcost\\| 中位 |")
say(u"|---|---|---|---|---|---|---|---|---|")
ALLCM = []; ALLRATIO = []
for nm in NAMES:
    for h in HS:
        sub = [t for t in TRIP if t["nm"] == nm and t["h"] == h]
        if not sub:
            continue
        cm = [t["r0"]["cost_mde"] for t in sub]
        gm = [t["r0"]["gf"] / t["r0"]["mde"] for t in sub]
        dc = [t["r0"]["cost"] - t["r20"]["cost"] for t in sub]
        ds = [-2.0 * (t["r20"]["pa"] * t["r20"]["eya"] - t["r0"]["pa"] * t["r0"]["eya"]) for t in sub]
        rt = [abs(a / b) if abs(b) > 1e-12 else float("nan") for a, b in zip(ds, dc)]
        ALLCM += cm; ALLRATIO += [x for x in rt if np.isfinite(x)]
        say(u"| %s | %d | %.4f | %.4f | **%.3f** | %.3f | %+.4f | %+.4f | %.2f |"
            % (nm, h, float(np.median([t["r0"]["cost"] for t in sub])),
               float(np.median([t["r0"]["mde"] for t in sub])), float(np.median(cm)),
               float(np.median(gm)), float(np.median(dc)), float(np.median(ds)),
               float(np.nanmedian(rt))))
say("")
mcm = float(np.median(ALLCM))
say(u"- **cost_0/MDE の全体中位 = %.3f**（最大 %.3f）⇒ 予想③（<= 0.5）**%s**"
    % (mcm, float(np.max(ALLCM)), "的中" if mcm <= 0.5 else "外れ"))
say(u"- |Δsig/Δcost| の全体中位 = **%.2f** ⇒ 予想⑤（>= 2）**%s**"
    % (float(np.median(ALLRATIO)), "的中" if float(np.median(ALLRATIO)) >= 2.0 else "外れ"))
say("")

# ---------------------------------------------------------------- 機構対照（閾固定・入れ子）
say(u"## P1-c. 機構対照（主判定外）: 閾固定の入れ子集合でも ρ は下がるか（校正の産物でないか）")
say("")
say(u"| 銘柄 | h | 基底 | ρ(K=0) | ρ(fx5) | ρ(fx20) | P(A) 0→fx20 | 単調 |")
say(u"|---|---|---|---|---|---|---|---|")
mn_ok = 0; mn_tot = 0
for nm in NAMES:
    for h in HS:
        for bs in CONT:
            a = g(nm, h, "%s|K0" % bs, "oos")
            b5 = g(nm, h, "%s|fx5" % bs, "oos")
            b20 = g(nm, h, "%s|fx20" % bs, "oos")
            if not (a and b5 and b20):
                continue
            mn_tot += 1
            ok = b20["rho"] < a["rho"]
            mn_ok += int(ok)
            say(u"| %s | %d | %s | %.3f | %.3f | %.3f | %.3f→%.3f | %s |"
                % (nm, h, bs, a["rho"], b5["rho"], b20["rho"], a["pa"], b20["pa"], "Y" if ok else "n"))
say("")
say(u"- 閾固定でも ρ 低下 = **%d / %d**" % (mn_ok, mn_tot))
say("")

# ---------------------------------------------------------------- P3 主判定
say(u"## P3. 主判定（1 自由度・在 argmax(d/MDE) → 外）と P4 族帰無")
say("")
say(u"| 銘柄 | 在 argmax セル | 在 d | 在 d/MDE | **外 d** | **外 t_d** | 外 d/MDE | 外 thr | 外 E[y\\|A] | 外 max(d/MDE) | 在 max(d/MDE) |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|")
DEC = {}
for nm in NAMES:
    cands = []
    for h in HS:
        for c in CN:
            o = g(nm, h, c, "ins")
            if o and o["na"] >= 30:
                cands.append((o["dmde"], h, c))
    cands.sort(reverse=True)
    _, hb, cb = cands[0]
    oi = g(nm, hb, cb, "ins"); oo = g(nm, hb, cb, "oos")
    mx_o = max(g(nm, h, c, "oos")["dmde"] for h in HS for c in CN if g(nm, h, c, "oos"))
    mx_i = cands[0][0]
    DEC[nm] = dict(h=hb, c=cb, ins=oi, oos=oo, mx_o=mx_o, mx_i=mx_i)
    say(u"| %s | h=%d %s | %+.5f | %+.3f | **%+.5f** | **%+.2f** | %+.3f | %.4f | %+.5f | %+.3f | %+.3f |"
        % (nm, hb, cb, oi["d"], oi["dmde"], oo["d"], oo["t_d"], oo["dmde"], oo["thr"], oo["eya"], mx_o, mx_i))
say("")
say(u"| 銘柄 | 外 d>0 のセル数 | 外 t_d>=2 ∧ d>0 | 族 max\\|z_exact\\|（外） | FW p | Holm p | 判定 |")
say(u"|---|---|---|---|---|---|---|")
RAW = {}
for nm in NAMES:
    pos = sum(1 for h in HS for c in CN if g(nm, h, c, "oos") and g(nm, h, c, "oos")["d"] > 0)
    sig = sum(1 for h in HS for c in CN
              if g(nm, h, c, "oos") and g(nm, h, c, "oos")["d"] > 0 and g(nm, h, c, "oos")["t_d"] >= 2.0)
    zs = []; zn = []
    for h in HS:
        nu = ST[nm][h]["nu"]["oos"]
        names = ST[nm][h]["cellnames"]
        for i, c in enumerate(names):
            o = g(nm, h, c, "oos")
            if o and nu["sd"][i] > 0:
                zs.append(abs(o["arm_dm"] - 0.0) / nu["sd"][i])
        zn.append(np.asarray(nu["zmax"]))
    zobs = max(zs)
    ZN = np.max(np.vstack(zn), axis=0)
    fw = float((ZN >= zobs).mean())
    RAW[nm] = dict(pos=pos, sig=sig, zobs=zobs, fw=fw)
order = sorted(NAMES, key=lambda x: RAW[x]["fw"])
holm = {}
for i, nm in enumerate(order):
    holm[nm] = min(1.0, max([RAW[order[j]]["fw"] * (3 - j) for j in range(i + 1)]))
for nm in NAMES:
    r = RAW[nm]
    v = "R1 登記" if (DEC[nm]["oos"]["d"] > 0 and DEC[nm]["oos"]["t_d"] >= 2.0
                     and DEC[nm]["mx_o"] >= 1.0 and r["fw"] <= 0.05 and holm[nm] <= 0.05) else (
        "**R2 CLOSED**" if (DEC[nm]["mx_o"] < 0.5 and DEC[nm]["mx_i"] < 0.5) else "R3 UNDECIDED")
    say(u"| %s | %d / %d | %d | %.3f | %.3f | %.3f | %s |"
        % (nm, r["pos"], NC, r["sig"], r["zobs"], r["fw"], holm[nm], v))
say("")
say(u"- 外 d>0 の合計 = **%d / %d セル**（巡回シフト帰無の期待上限 = %d の 0.5 倍 = %.0f）"
    % (sum(RAW[nm]["pos"] for nm in NAMES), NC * 3, NC * 3, NC * 1.5))
say("")

# ---------------------------------------------------------------- 破壊条件
say(u"## H93-A の破壊条件の採点（backlog 逐語: 「ρ を 10 倍下げても 外 \\|t\\| < 2 ∧ 中心化 FW p > 0.05」）")
say("")
if r10:
    say(u"| 銘柄 | h | 基底 | ρ20/ρ0 | 外 d(K=20) | 外 t_d(K=20) | 外 d/MDE | FW p(銘柄) |")
    say(u"|---|---|---|---|---|---|---|---|")
    for t in sorted(r10, key=lambda z: -abs(z["r20"]["t_d"]))[:12]:
        say(u"| %s | %d | %s | %.3f | %+.5f | %+.2f | %+.3f | %.3f |"
            % (t["nm"], t["h"], t["bs"], t["rat"], t["r20"]["d"], t["r20"]["t_d"],
               t["r20"]["dmde"], RAW[t["nm"]]["fw"]))
    hit = [t for t in r10 if t["r20"]["t_d"] >= 2.0 and RAW[t["nm"]]["fw"] <= 0.05]
    say("")
    say(u"- ρ 10 倍低下 triple で 外 t_d >= 2 ∧ FW p <= 0.05 = **%d / %d** ⇒ **H93-A は %s**"
        % (len(hit), len(r10), "成立（登記候補）" if hit else "破壊（null・粘り軸は設計変数に昇格しない）"))
else:
    say(u"- **ρ を 10 倍下げられた triple が 0 本**（最小 ρ20/ρ0 = %.3f）⇒ "
        u"破壊条件は**前件不成立**。これ自体が H93-A への答え: "
        u"**持続要求では ρ を 1 桁動かせない**（設計変数としての可動域が足りない）。"
        % min(t["rat"] for t in TRIP))
say("")

# ---------------------------------------------------------------- P6 / P7
say(u"## P6. ドリフト中立（候補 268 = 258）／ P7. 検出力の天井（候補 273/280・外窓のみ）")
say("")
say(u"| 銘柄 | 外 arm_dm>cost のセル数 | 外 argmax arm_dm | arm_dm | t_dm | 外 max\\|t_dm\\| | ε_escape(1dof) | 床 | 倍数 | ε_escape 族中位 | 族中位倍数 |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    cnt2 = 0; best = None; mxt = 0.0; eps = []
    for h in HS:
        for c in CN:
            o = g(nm, h, c, "oos")
            if not o:
                continue
            if o["arm_dm"] > o["cost"]:
                cnt2 += 1
            if best is None or o["arm_dm"] > best[0]["arm_dm"]:
                best = (o, h, c)
            mxt = max(mxt, abs(o["t_dm"]))
            eps.append(0.5 * o["mde"] - o["d"])
    d1 = DEC[nm]["oos"]
    e1 = 0.5 * d1["mde"] - d1["d"]
    fl = FLOOR[nm]
    say(u"| %s | %d / %d | h=%d %s | %+.5f | %+.2f | %.2f | %+.4f | %.4f | %.1f× | %+.4f | %.1f× |"
        % (nm, cnt2, NC, best[1], best[2], best[0]["arm_dm"], best[0]["t_dm"], mxt,
           e1, fl, e1 / fl, float(np.median(eps)), float(np.median(eps)) / fl))
say("")

# ---------------------------------------------------------------- 予想の採点
say(u"## 走る前の予想の採点")
say("")
say(u"| # | 予想 | 結果 | 的中 |")
say(u"|---|---|---|---|")
p1 = mono >= (2.0 / 3.0) * len(TRIP)
p2 = worst <= 0.05
p3 = mcm <= 0.5
p4 = sum(RAW[nm]["sig"] for nm in NAMES) == 0 and all(RAW[nm]["fw"] > 0.05 for nm in NAMES)
p5 = float(np.median(ALLRATIO)) >= 2.0
say(u"| ① | ρ(K=20)<ρ(K=0) が 2/3 以上 | %d/%d | %s |" % (mono, len(TRIP), "○" if p1 else "×"))
say(u"| ② | 校正で \\|P(A)−1/3\\| <= 0.05 | max %.3f | %s |" % (worst, "○" if p2 else "×"))
say(u"| ③ | **cost_0/MDE 中位 <= 0.5** | %.3f | %s |" % (mcm, "○" if p3 else "×"))
say(u"| ④ | 外 d>0 ∧ t>=2 ∧ FW p<=0.05 が 0 個 | sig %d・FW p %s | %s |"
    % (sum(RAW[nm]["sig"] for nm in NAMES), "/".join("%.3f" % RAW[nm]["fw"] for nm in NAMES), "○" if p4 else "×"))
say(u"| ⑤ | \\|Δsig/Δcost\\| 中位 >= 2 | %.2f | %s |" % (float(np.median(ALLRATIO)), "○" if p5 else "×"))
say("")
say(u"的中 **%d / 5**" % sum([p1, p2, p3, p4, p5]))
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE " + OUT)
