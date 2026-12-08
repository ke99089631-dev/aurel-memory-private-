# -*- coding: utf-8 -*-
u"""
[研究 cycle93] H92-C「負の平均を持つ時間部分集合は、我々が持つ *他の* 条件付けのどこかに在るか」
================================================================================================
動機（2 本の推奨が同じ場所を指している・どちらも逐語）
  (a) c92 §8 実験 1（high・安い・既存キャッシュのみ・**次サイクル第一候補**）:
      「②の下界により、方向規則の探索は『E[y|部分集合] ≤ −門/2 の部分集合探索』1 問に還元された。
       前本符号以外の条件付け（曜日・ET 時刻帯・σ₁ 三分位・VIX/GVZ 水準・c45 のジャンプ後）を 1 枚の表で並べる。
       **走る前に印字 = 各セルの MDE と多重性（セル数）**」
  (b) refute_c92e §6 実験 2（high・安い）: 「③ 破壊（前本符号という条件付けは位相平均で 0/42 ＝ **完全に死んだ**）
       により H92-C は **さらに重要**。**走る前にセル数と Holm の閾を宣言**（B15 / E1-C の同型ミスの再発防止）」

★本サイクルが c92 から変える 1 点（これが本サイクルの研究内容そのもの）
  c92 は「継続賭け（s = sign(y_prev)）」に **定額門 gf を毎本課した**（`d_j = y_j·(s_j−1) − gf_j`）。
  しかし **受動ロングとの差** d で課すべきコストは**建玉の変化量**に比例する: pos ∈ {+1,−1} が
  変わらない本では取引が発生しない。向き規則の回転率を P(flip) とすると、正しい定額コストは
      cost_j = (S/2)·|s_j − s_{j−1}| / (σ₁_j·√h)      ⇒  平均 = gf · P(flip)
  （建玉変化 2 単位 = 往復 S。受動ロングは |Δpos| = 0 ＝ 本あたり 0 ＝ c92 の候補 265 と同じ benchmark）。
  c92 の規則は毎本ほぼ 50% 反転するので誤差は ~2 倍だったが、**条件付け由来の部分集合は「粘る」**
  （曜日・レジーム・ボラ三分位は連続する本で同じ値を取る）ので P(flip) は 0.5 とは桁が違い得る。
  ⇒ **恒等式（標本に依らない）**: A を過去可測な部分集合、s = −1 on A / +1 otherwise とすると
      **d = −2·P(A)·E[y|A] − gf·P(flip)**
      **d > 0 ⟺ E[y|A] < − gf·P(flip) / (2·P(A))**           …（本サイクルの中心の式）
  これは c92 ② の門つき下界の**回転率つき一般形**。c92 ③ は逐語「E[y|short] < −門/2」と書いたが
  これは **P(A) 因子を落とした略記**で、正しい閾は −門/(2P(A))（c92 の P(short)≈0.45〜0.5 でだけ一致する）。
  本サイクルはこの 2 つの訂正（P(A) 因子・P(flip) 因子）を入れた**正しい閾**で 243 セルを走る。
  方向: P(A) 因子は**狭い部分集合に不利**、P(flip) 因子は**粘る部分集合に有利**。どちらが勝つかは実測。

族の定義（事前固定・c92 と逐語同一の賭け構成）
  固定地平・非重複・常時建玉。b_j = NROLL + j·h、決着 b_j + h。
  y_j = (CL[b_j+h] − CL[b_j]) / (σ₁(b_j)·√h)、σ₁ = c89 のローリング 2000 本 1.2533·mean|Δclose|（厳密に過去）。
  銘柄 = XAU / US500 / US100（既存 npz のみ）。母数 2014-01-01..2026-06-09。在 < 2021-01-01 ／ 外 >= 2021-01-01。
  地平 h ∈ {64, 288, 1152}（≈0.33 / 1.5 / 6 暦日 ＝ c92 の T\* 0.98〜1.99 日を挟む 3 点。多重性を抑えるため 3 点のみ）。
  往復スプレッド S: XAU 0.16 USD（口座実測）／米株 1.634 bp（Dukascopy 実測・c89 と同一）。
  **carry（保有比例門）は d では受動ロングと相殺する** という c92 の規約を逐語継承（§7 に継承仮定として明記）。

条件付け（**すべて建玉足で既知＝先読みゼロ**・既存キャッシュのみ・新規 M5 scan ゼロ）
  DOW  : 建玉足の UTC 曜日 Mon..Fri                                      5 セル
  HOUR : 建玉足の UTC 時刻帯 [0,7) / [7,12) / [12,17) / [17,24)           4 セル
  SIG  : σ₁(b) / （直近 20000 本の σ₁ 中位）の三分位                       3 セル
  VIX  : VIXCLS 前営業日終値の三分位                                      3 セル
  GVZ  : GVZCLS 前営業日終値の三分位                                      3 セル
  DGS10: DGS10 の 5 営業日変化の三分位                                     3 セル
  TR60 : 建玉時点の過去 60 暦日リターン ≤ 0 / > 0                          2 セル
  JUMP : c45 の declustered 5σ ジャンプの 2 暦日以内 / 以外                2 セル
  TOM  : UTC 日 ∈ {1,2,3} ∪ {28..31}（turn-of-month）/ 以外                2 セル
  ⇒ **K = 27 セル / (銘柄 × 地平)**。**多重性 = 27 × 3 地平 × 3 銘柄 = 243 セル（窓ごと）**。
  三分位の閾は**在窓の分布から決め、外窓にはそのまま適用**（外に対して先読みゼロ。在は探索なので可）。
  最小標本: in 在 n >= 30 のセルのみ主判定の候補にする（走る前に宣言）。

事前固定した統計量（P0〜P7）
  P0【恒等式・標本誤差ゼロ】d == −2·P(A)·E[y|A] − gf·P(flip) を 5 桁で検算（全セル）。
     併せて **必要閾 thr(A) = gf·P(flip)/(2·P(A))** と **c92 の略記閾 gf/2** を並べ、どれだけ違うかを印字（候補 269 の精神）。
  P1【格子】セルごと: P(A)・P(flip)・E[y]・E[y|A]・**thr(A)**・gf・平均コスト・d・SE(日クラスタ)・MDE=2.80·SE・d/MDE・t_d。
  P2【c92 比較】同じ標本で c92 の全額課金 d_full = −2P(A)E[y|A] − gf と、本サイクルの d を並べ、
     **コスト削減倍率 gf/(gf·P(flip)) = 1/P(flip)** をセルごとに印字（c92 の「コスト床」は回転率では動かないのか）。
  P3【主判定・1 自由度・先読みゼロ】銘柄ごとに **在 で d/MDE 最大のセル（81 候補から 1 つ）→ 外** の d・t_d・d/MDE。
  P4【族帰無・置換（候補 274: 符号と多重性を明記）】1_A を**賭け列の上で巡回シフト**（P(A) と粘り＝P(flip) を保存し
     y との整合だけを壊す）・1000 draw・銘柄ごとに 81 セル（27×3h）の **max |t_arm| の帰無分布** → FW p。
     コスト項は観測値に固定（帰無は収益側の整合のみ壊す＝保守的）。t の分母は観測 se に固定（近似・走る前に宣言）。
  P5【陽性対照】A = {y_j < 0}（完全予知・過去可測でない）で d == 2·E|y|·P(y<0) − gf·P(flip) が 5 桁一致するか
     ＋ A = 全体（常時ショート）で d == −2·E[y] − 0（回転ゼロ）が一致するか（コストの記帳の符号）。
  P6【ドリフト中立（候補 268）】arm_dm = −2·P(A)·(E[y|A] − E[y]) とその t を併記。
     「どの部分集合も受動を超えない」と書くときにドリフト中立版と検出力を必ず並べる。
  P7【検出力の天井（候補 273）】ε_escape = min over {窓, セル}(0.5·MDE − d) を
     refute_c92e の**訂正床**（単一位相 ε の 2.6〜2.8× の根拠となった床）の倍数で印字。
     「優位なし」ではなく「床の N 倍未満は検出不能」が正しい語。

判定規則（**走る前に固定**・実測を見て変えない）
  R1（登記＝候補・昇格ではない）: 外 d > 0 ∧ t_d >= 2.0 ∧ 外格子 max(d/MDE) >= 1.0
      ∧ **銘柄内 FW p <= 0.05（P4 の 81 セル族 max 置換）** ∧ **3 銘柄の Holm 調整後も <= 0.05**。
  R2（CLOSED）: ある銘柄で **max_cells (d/MDE) < 0.5 が 在・外 の両方**で成立（閾 0.5 を走る前に宣言＝候補 259）。
  R3（UNDECIDED）: 上記以外。
  破壊条件（候補 274 に従い符号と多重性を明記）: 「c92 の CLOSED は回転率の過大課金の産物だった」と言うには
      **外で d > 0 のセルが 243 セル族の帰無期待（= 243 × 0.5 を上限とする）を超え、かつ FW p <= 0.05 のセルが 1 つ以上**。
      「1 セルでも d > 0」は帰無でも大量に発火するので破壊に使わない（E1-C の反省）。
  いずれでも PROMOTED.md は触らない（憲章 9 条）。

走る前の予想（候補 150・外したら外したと書く）
  ① P(flip) の中位は 0.10〜0.35（粘る条件付けが多いので c92 の ~0.5 より小さい）＝ コストは 3〜10 倍薄まる。
  ② それでも **外で d > 0 ∧ t_d >= 2 ∧ FW p <= 0.05 のセルは 0 個**（3 銘柄すべて R2 か R3）。
     理由: c92 §5 / refute_c92e D1 の「d はドリフトの決定論的通過」（R² 0.593）＝ 分子 E[y|A] が負になる
     部分集合そのものが 2014-2026H1 には乏しい。
  ③ 在で最良になるのはボラ系（SIG / VIX の高位三分位）で、暦系（DOW/TOM）ではない。外では残らない。

安全: 読取り・分析のみ。既存 npz + 既存 CSV のみ・**新規 M5 scan ゼロ**・発注/デモ発注なし・
      執行機/ライブサーバ/schtask 不触・本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）と
      プロップ（g4_/FundingPips）不読・秘密非参照・MT5 非接続・外部通信なし。
      書込は AUREL_RESEARCH/ 配下のみ。
実装注（候補 270）: 本機は実行機が稼働中で空きメモリが細い。**銘柄ごとに別プロセス**へ切り、scalar JSON で受け渡す。
"""
import os, gc, sys, json, time, csv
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
OUT = os.path.join(DAT, "c93_subset_hunt_result.md")
RNG = np.random.default_rng(9301)
NDRAW = 1000
HS = [64, 288, 1152]
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SIGWIN = 20000
# refute_c92e の訂正床（近年窓・年 3%・β 183〜193 補正後 ＝ c92 ① の床 × 1.22〜1.25）
FLOOR = {"XAU": 0.0207 * 1.235, "US500": 0.0311 * 1.235, "US100": 0.0235 * 1.235}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def load_lean(name):
    u"""c92 load_lean と逐語同一（c89 load_sym の採択規則 + 母数窓）。high/low は読まない。"""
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
    u"""FRED 日次 CSV → (date_epoch[ソート済], value)。'.' は欠損として落とす。"""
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
    u"""ts（建玉足）時点で**確実に公表済**の最新値: obs_date + 1 日 <= ts を要求（先読みゼロ・保守的）。"""
    k = np.searchsorted(ds, ts - 86400, side="right") - 1
    out = np.full(len(ts), np.nan)
    ok = k >= 0
    out[ok] = vs[k[ok]]
    return out


def jump_ts():
    a = []
    with open(os.path.join(DAT, "c45_jumps_5sigma_declustered.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            a.append(int(row["ts"]))
    return np.asarray(sorted(a), dtype=np.int64)


# ---------------------------------------------------------------- 条件付けの構築
def build_cells(ts_e, sg_e, sigrat, vix, gvz, dgs, down, pj, ins_mask):
    u"""(名前, 1_A[bool]) のリストを返す。閾は **在窓 (ins_mask) の分布から** 決める（外は先読みゼロ）。"""
    cells = []
    dt = ((ts_e // 86400) + 3) % 7          # 1970-01-01 = Thursday ⇒ +3 で 0=Mon（検算: 1970-01-02=Fri=4）
    for i, nm in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
        cells.append(("DOW:" + nm, dt == i))
    hr = (ts_e % 86400) // 3600
    for lo, hi, nm in ((0, 7, "00-07"), (7, 12, "07-12"), (12, 17, "12-17"), (17, 24, "17-24")):
        cells.append(("HOUR:" + nm, (hr >= lo) & (hr < hi)))

    def terc(x, tag):
        fin = np.isfinite(x)
        base = x[fin & ins_mask]
        if len(base) < 30:
            return
        q1, q2 = np.quantile(base, [1.0 / 3.0, 2.0 / 3.0])
        cells.append(("%s:lo" % tag, fin & (x <= q1)))
        cells.append(("%s:mid" % tag, fin & (x > q1) & (x <= q2)))
        cells.append(("%s:hi" % tag, fin & (x > q2)))

    terc(sigrat, "SIG")
    terc(vix, "VIX")
    terc(gvz, "GVZ")
    terc(dgs, "DGS10d5")
    cells.append(("TR60:down", down))
    cells.append(("TR60:up", ~down))
    cells.append(("JUMP:post2d", pj))
    cells.append(("JUMP:none", ~pj))
    dom = np.asarray([datetime.fromtimestamp(int(t), timezone.utc).day for t in ts_e], dtype=np.int64)
    tom = (dom <= 3) | (dom >= 28)
    cells.append(("TOM:in", tom))
    cells.append(("TOM:out", ~tom))
    return cells


def cellstat(y, A, rr, S, ts, prevA):
    u"""d = −2·P(A)·E[y|A] − gf·P(flip) を**本ごとの系列**で作る（恒等式は平均で検算）。
       prevA = 1 本前の A（賭け列の先頭は A の 1 本前が無いので False 扱い＝宣言）。"""
    n = len(y)
    pa = float(A.mean())
    if A.sum() < 5:
        return None
    s = np.where(A, -1.0, 1.0)
    sp = np.where(prevA, -1.0, 1.0)
    gf = S / rr                                  # 定額門（往復・R 単位）
    cost = (S * 0.5) * np.abs(s - sp) / rr       # ★回転率つき定額コスト
    arm = -2.0 * y * A
    dd = arm - cost
    _, inv = np.unique(ts // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    ey = float(y.mean()); eya = float(y[A].mean())
    pflip = float((np.abs(s - sp) > 1e-12).mean())
    gfm = float(gf.mean())
    o = dict(n=n, na=int(A.sum()), pa=pa, pflip=pflip, ey=ey, eya=eya,
             gf=gfm, cost=float(cost.mean()),
             thr=(gfm * pflip) / (2.0 * pa) if pa > 0 else float("nan"),
             thr_c92=gfm / 2.0,
             d=float(dd.mean()), se_d=se_day(dd, inv, nu),
             arm=float(arm.mean()), se_arm=se_day(arm, inv, nu),
             d_full=float((arm - gf).mean()),
             arm_dm=-2.0 * pa * (eya - ey))
    o["t_d"] = o["d"] / o["se_d"] if o["se_d"] > 0 else 0.0
    o["t_arm"] = o["arm"] / o["se_arm"] if o["se_arm"] > 0 else 0.0
    o["t_dm"] = o["arm_dm"] / o["se_arm"] if o["se_arm"] > 0 else 0.0
    o["mde"] = MDE_K * o["se_d"]
    o["dmde"] = o["d"] / o["mde"] if o["mde"] > 0 else 0.0
    return o


def worker(nm):
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    n = len(CL)
    vd, vv = load_fred("VIXCLS.csv", "VIXCLS")
    gd, gv = load_fred("GVZCLS.csv", "GVZCLS")
    dd_, dv = load_fred("DGS10.csv", "DGS10")
    dchg = np.full(len(dv), np.nan); dchg[5:] = dv[5:] - dv[:-5]
    JT = jump_ts()
    mo = TS >= T_OOS
    pxf = float(np.median(CL)); pxo = float(np.median(CL[mo]))
    sgf = float(np.nanmedian(SG)); sgo = float(np.nanmedian(SG[mo]))
    del mo
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    meta = (pxf, sgf, pxo, sgo, Sf, So, n)
    # σ₁ の過去 20000 本中位（厳密に過去・ストライド 500 の粗格子で中位を近似＝走る前に宣言）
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
        # σ₁ 比（過去 20000 本の中位・厳密に過去）
        lo = np.maximum(b - SIGWIN, NROLL)
        med = np.empty(len(b))
        for i in range(len(b)):
            seg = SG[lo[i]:b[i]:500]
            seg = seg[np.isfinite(seg)]
            med[i] = np.median(seg) if len(seg) else np.nan
        sigrat = sg / med
        vix = asof_lag1(vd, vv, ts_e); gvz = asof_lag1(gd, gv, ts_e)
        dgs = asof_lag1(dd_, dchg, ts_e)
        j60 = np.clip(np.searchsorted(TS, ts_e - 60 * 86400), 0, n - 1)
        down = (px - CL[j60]) <= 0.0
        kj = np.searchsorted(JT, ts_e, side="right") - 1
        pj = (kj >= 0) & (ts_e - JT[np.maximum(kj, 0)] <= 2 * 86400)
        rr = sg * np.sqrt(h)
        cal = (TS[b + h] - ts_e) / 86400.0
        ins = ts_e < T_OOS
        cells = build_cells(ts_e, sg, sigrat, vix, gvz, dgs, down, pj, ins)
        rec = {}
        for cnm, A in cells:
            prevA = np.concatenate(([False], A[:-1]))
            for tag, m, S in (("ins", ins, Sf), ("oos", ~ins, So)):
                o = cellstat(y[m], A[m], rr[m], S, ts_e[m], prevA[m])
                if o is not None:
                    o["cal"] = float(cal[m].mean())
                rec["%s|%s" % (cnm, tag)] = o
        # ---- P4 族帰無: 1_A を賭け列の上で巡回シフト（P(A)・粘りを保存）
        AM = {}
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
            AM[tag] = nulls
            del M, nulls
        out[h] = dict(rec=rec, null_ins=[[round(float(x), 6) for x in r] for r in AM["ins"][:0]],
                      cellnames=[c[0] for c in cells])
        # 帰無は se で t 化してから max を取る（分母は観測 se に固定＝事前宣言）
        for tag in ("ins", "oos"):
            se = np.array([rec["%s|%s" % (c[0], tag)]["se_arm"] if rec["%s|%s" % (c[0], tag)] else np.nan
                           for c in cells])
            with np.errstate(invalid="ignore", divide="ignore"):
                tn = AM[tag] / se[None, :]
            out[h]["tnull_" + tag] = [round(float(x), 5) for x in np.nanmax(np.abs(tn), axis=1)]
            del tn
        del AM, y, sg, ts_e, px, rr, cal, ins, cells, b, sigrat, vix, gvz, dgs, down, pj, med
        gc.collect()
    # ---- P5 陽性対照
    pc = {}
    h = 288
    nb = (n - NROLL - 1) // h
    b = NROLL + np.arange(nb, dtype=np.int64) * h
    sg_all = SG[b]; ok = np.isfinite(sg_all) & (sg_all > 0)
    y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
    k = np.flatnonzero(ok); b = b[k]; y = y_all[k]; sg = sg_all[k]; ts_e = TS[b]
    rr = sg * np.sqrt(h); m = ts_e >= T_OOS
    A = y < 0
    prevA = np.concatenate(([False], A[:-1]))
    o1 = cellstat(y[m], A[m], rr[m], So, ts_e[m], prevA[m])
    pc["oracle_got"] = o1["d"]
    pc["oracle_want"] = 2.0 * float(np.abs(y[m][A[m]]).mean()) * float(A[m].mean()) - o1["gf"] * o1["pflip"]
    A2 = np.ones(len(y), dtype=bool); prevA2 = np.ones(len(y), dtype=bool)
    o2 = cellstat(y[m], A2[m], rr[m], So, ts_e[m], prevA2[m])
    pc["allshort_got"] = o2["d"] if o2 else float("nan")
    pc["allshort_want"] = -2.0 * float(y[m].mean())
    pc["allshort_pflip"] = o2["pflip"] if o2 else float("nan")
    del TS, CL, SG
    gc.collect()
    with open(os.path.join(DAT, "c93_cells_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(dict(meta=list(meta), pc=pc, st={str(k): v for k, v in out.items()}), f)
    print("[worker %s] OK n=%d h=%d %.1f s" % (nm, n, len(out), time.time() - T0))


# ================================================================ dispatch
if len(sys.argv) > 2 and sys.argv[1] == "worker":
    worker(sys.argv[2])
    raise SystemExit(0)

ST = {}; META = {}; PC = {}
for nm in NAMES:
    with open(os.path.join(DAT, "c93_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"]); PC[nm] = o["pc"]
    ST[nm] = {int(k): v for k, v in o["st"].items()}

CN = ST[NAMES[0]][HS[0]]["cellnames"]
say(u"# [研究 cycle93] H92-C — 負の平均を持つ時間部分集合の探索（回転率つき正しい門で 243 セル）")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring（走る前に固定・1 行も書き換えていない）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say(u"**多重性（走る前に宣言した通り）**: K = %d セル / (銘柄 × 地平) × %d 地平 × 3 銘柄 = **%d セル（窓ごと）**"
    % (len(CN), len(HS), len(CN) * len(HS) * 3))
say("")

# ---------------------------------------------------------------- P0
say(u"## P0. 恒等式（標本誤差ゼロ）と「正しい閾」")
say("")
say(u"**d = −2·P(A)·E[y|A] − gf·P(flip)** ⇒ **d > 0 ⟺ E[y|A] < −thr(A)、thr(A) = gf·P(flip)/(2·P(A))**")
say("")
IOK = 0; IN = 0
for nm in NAMES:
    for h in HS:
        for cn in CN:
            for tag in ("ins", "oos"):
                o = ST[nm][h]["rec"].get("%s|%s" % (cn, tag))
                if not o:
                    continue
                IN += 1
                pred = -2.0 * o["pa"] * o["eya"] - o["gf"] * o["pflip"]
                IOK += int(abs(pred - o["d"]) < 1e-5)
say(u"- 恒等式一致 **%d/%d セル**（|差| < 1e-5）。" % (IOK, IN))
say("")
say(u"### P0b. c92 の略記閾 gf/2 と、正しい閾 thr(A) の比（外窓・h=288・代表セル）")
say("")
say(u"| 銘柄 | セル | P(A) | P(flip) | gf | **thr(A)** | c92 略記 gf/2 | **thr/(gf/2)** |")
say("|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for cn in ("DOW:Mon", "HOUR:12-17", "SIG:hi", "VIX:hi", "TR60:down", "TOM:in"):
        o = ST[nm][288]["rec"].get(cn + "|oos")
        if not o:
            continue
        say("| %s | %s | %.3f | %.3f | %.4f | **%.5f** | %.5f | **%.2f×** |"
            % (nm, cn, o["pa"], o["pflip"], o["gf"], o["thr"], o["thr_c92"], o["thr"] / o["thr_c92"]))
say("")

# ---------------------------------------------------------------- P1/P2 格子
say(u"## P1/P2. 格子（外窓・銘柄 × 地平 × 27 セル）— d 上位 8 セルと d 下位 3 セル")
say("")
ALL = []
for nm in NAMES:
    for h in HS:
        for cn in CN:
            a = ST[nm][h]["rec"].get(cn + "|ins"); b = ST[nm][h]["rec"].get(cn + "|oos")
            if a and b and a["n"] >= 30:
                ALL.append((nm, h, cn, a, b))
say(u"主判定の候補になったセル = **%d**（在 n >= 30 ＆ 両腕 >= 5 本の事前条件を通過）" % len(ALL))
say("")
for nm in NAMES:
    sub = [r for r in ALL if r[0] == nm]
    sub.sort(key=lambda r: -r[4]["d"])
    say("**%s**（往復 S 在 %.4f / 外 %.4f 価格単位）" % (nm, META[nm][4], META[nm][5]))
    say("")
    say(u"| # | h | セル | n(外) | P(A) | P(flip) | E[y](外) | **E[y\\|A]**(外) | **thr(A)** | **外 d** | **t_d** | MDE | **d/MDE** | c92 全額 d_full | 1/P(flip) | 在 d/MDE |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, (_, h, cn, a, b) in enumerate(sub[:8] + sub[-3:]):
        say("| %d | %d | %s | %d | %.3f | %.3f | %+.5f | **%+.5f** | %.5f | **%+.5f** | **%+.2f** | %.5f | **%+.2f×** | %+.5f | %.1f× | %+.2f× |"
            % (i + 1 if i < 8 else len(sub) - (10 - i), h, cn, b["n"], b["pa"], b["pflip"], b["ey"],
               b["eya"], b["thr"], b["d"], b["t_d"], b["mde"], b["dmde"], b["d_full"],
               1.0 / b["pflip"] if b["pflip"] > 0 else float("inf"), a["dmde"]))
    say("")
pf = np.array([b["pflip"] for _, _, _, _, b in ALL])
say(u"- **P(flip) の分布（外・%d セル）**: 中位 **%.3f**・四分位 %.3f / %.3f・最小 %.3f・最大 %.3f "
    u"⇒ c92 の全額課金に対するコスト削減は中位 **%.1f 倍**。"
    % (len(pf), float(np.median(pf)), float(np.quantile(pf, .25)), float(np.quantile(pf, .75)),
       float(pf.min()), float(pf.max()), 1.0 / float(np.median(pf))))
npos = sum(1 for r in ALL if r[4]["d"] > 0)
npos_f = sum(1 for r in ALL if r[4]["d_full"] > 0)
say(u"- **外で d > 0 のセル数 = %d / %d**（c92 の全額課金なら %d / %d）。帰無期待の上限 = %.0f（族の半分）。"
    % (npos, len(ALL), npos_f, len(ALL), len(ALL) * 0.5))
nthr = sum(1 for r in ALL if r[4]["eya"] < -r[4]["thr"])
say(u"- **E[y|A] < −thr(A) を満たすセル数（外）= %d / %d**（c92 の略記閾 gf/2 で数えると %d）。"
    % (nthr, len(ALL), sum(1 for r in ALL if r[4]["eya"] < -r[4]["thr_c92"])))
say("")

# ---------------------------------------------------------------- P4 族帰無 → P3 主判定
say(u"## P3/P4. 主判定（1 自由度・先読みゼロ: 在 argmax d/MDE → 外）＋ 族帰無（置換 %d draw）" % NDRAW)
say("")
say(u"| 銘柄 | 在 argmax セル | 在 d/MDE | 在 t_d | **外 d** | **外 t_d** | 外 MDE | **外 d/MDE** | 外格子 max d/MDE | 在格子 max d/MDE | 族床(帰無95%) \\|t\\| | **FW p** | 判定 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
VERD = {}; PV = {}
for nm in NAMES:
    sub = [r for r in ALL if r[0] == nm]
    best = max(sub, key=lambda r: r[3]["dmde"])
    _, hb, cnb, a, b = best
    mo = max(r[4]["dmde"] for r in sub); mi = max(r[3]["dmde"] for r in sub)
    nul = np.concatenate([np.asarray(ST[nm][h]["tnull_oos"]) for h in HS])
    fw = float((nul >= abs(b["t_arm"])).mean())
    PV[nm] = fw
    if b["d"] > 0 and b["t_d"] >= 2.0 and mo >= 1.0 and fw <= 0.05:
        v = u"**R1 登記（候補）**"
    elif mo < 0.5 and mi < 0.5:
        v = "**R2 CLOSED**"
    else:
        v = "R3 UNDECIDED"
    VERD[nm] = (hb, cnb, v, mo, mi)
    say("| %s | h=%d %s | %+.2f× | %+.2f | **%+.5f** | **%+.2f** | %.5f | **%+.2f×** | %+.2f× | %+.2f× | %.2f | **%.3f** | %s |"
        % (nm, hb, cnb, a["dmde"], a["t_d"], b["d"], b["t_d"], b["mde"], b["dmde"], mo, mi,
           float(np.quantile(nul, 0.95)), fw, v))
say("")
ordp = sorted(PV.items(), key=lambda kv: kv[1])
say(u"**Holm（3 銘柄・走る前に宣言した通り）**: " + " ／ ".join(
    "%s p=%.3f → 調整 %.3f" % (k, p, min(1.0, p * (3 - i))) for i, (k, p) in enumerate(ordp)))
say("")
nfw = 0
for nm in NAMES:
    nul = np.concatenate([np.asarray(ST[nm][h]["tnull_oos"]) for h in HS])
    for r in [x for x in ALL if x[0] == nm]:
        if r[4]["d"] > 0 and float((nul >= abs(r[4]["t_arm"])).mean()) <= 0.05:
            nfw += 1
say(u"**破壊条件の判定（候補 274・符号と多重性つき）**: 外 d>0 セル = %d（帰無期待上限 %.0f）"
    u"かつ FW p<=0.05 ∧ d>0 のセル = **%d** ⇒ 破壊条件は **%s**。"
    % (npos, len(ALL) * 0.5, nfw, u"成立" if (npos > len(ALL) * 0.5 and nfw >= 1) else u"**不成立**"))
say("")

# ---------------------------------------------------------------- P6 ドリフト中立
say(u"## P6. ドリフト中立版（候補 268: 「どの部分集合も超えない」と書くときに必ず併記）")
say("")
say(u"arm_dm = −2·P(A)·(E[y\\|A] − E[y]) ＝ 受動ドリフトを抜いた「偏差の符号」の取り分")
say("")
say(u"| 銘柄 | arm_dm > コスト のセル数（外） | 外 argmax arm_dm セル | arm_dm | **t_dm** | 同セル d | 外 max \\|t_dm\\| |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    sub = [r for r in ALL if r[0] == nm]
    k = sum(1 for r in sub if r[4]["arm_dm"] > r[4]["cost"])
    bb = max(sub, key=lambda r: r[4]["arm_dm"])
    say("| %s | **%d / %d** | h=%d %s | %+.5f | **%+.2f** | %+.5f | %.2f |"
        % (nm, k, len(sub), bb[1], bb[2], bb[4]["arm_dm"], bb[4]["t_dm"], bb[4]["d"],
           max(abs(r[4]["t_dm"]) for r in sub)))
say("")

# ---------------------------------------------------------------- P7 検出力の天井
say(u"## P7. 検出力の天井（候補 273: CLOSED と名乗る前に ε_escape を床の倍数で）")
say("")
say(u"ε_escape = min over {窓, セル}(0.5·MDE − d) ＝ これ以上の一定優位が実在しても R2 が発火してしまう量")
say("")
say(u"| 銘柄 | **ε_escape [R]** | refute_c92e 訂正床 | **床の倍数** | 外 MDE 中位 | 在 MDE 中位 |")
say("|---|---|---|---|---|---|")
for nm in NAMES:
    sub = [r for r in ALL if r[0] == nm]
    eps = min(min(0.5 * r[3]["mde"] - r[3]["d"], 0.5 * r[4]["mde"] - r[4]["d"]) for r in sub)
    say("| %s | **%+.4f** | %.4f | **%.1f×** | %.4f | %.4f |"
        % (nm, eps, FLOOR[nm], eps / FLOOR[nm],
           float(np.median([r[4]["mde"] for r in sub])), float(np.median([r[3]["mde"] for r in sub]))))
say("")

# ---------------------------------------------------------------- P5 陽性対照
say(u"## P5. 陽性対照（コストの記帳の符号）")
say("")
say(u"| 銘柄 | 予知 A={y<0} d（実測） | 2·E\\|y\\|·P(y<0) − gf·P(flip) | 一致 | 常時ショート d（実測） | −2·E[y] | P(flip) | 一致 |")
say("|---|---|---|---|---|---|---|---|")
POK = 0; PN = 0
for nm in NAMES:
    p = PC[nm]
    o1 = abs(p["oracle_got"] - p["oracle_want"]) < 1e-5
    o2 = abs(p["allshort_got"] - p["allshort_want"]) < 1e-5
    POK += int(o1) + int(o2); PN += 2
    say("| %s | %+.5f | %+.5f | %s | %+.5f | %+.5f | %.3f | %s |"
        % (nm, p["oracle_got"], p["oracle_want"], "OK" if o1 else "**NG**",
           p["allshort_got"], p["allshort_want"], p["allshort_pflip"], "OK" if o2 else "**NG**"))
say("")
say(u"- 陽性対照 **%d/%d** 一致。" % (POK, PN))
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
