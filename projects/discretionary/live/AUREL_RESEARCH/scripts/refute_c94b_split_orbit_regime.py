# -*- coding: utf-8 -*-
u"""
[反証レーン] refute_c94b — cycle94 の「3 銘柄すべて R2 CLOSED」をコードで壊しに行く
================================================================================================
標的（c94 findings 2026-12-09 §1-⑥ / §9）
  「主判定（1 自由度・在 argmax d/MDE → 外）= 3 銘柄すべて R2 CLOSED」
  「固定地平・粘る条件付けの方向規則族は受動ロングを超えるか = R2 CLOSED・3 銘柄」
  判定規則 R2（c94 が走る前に固定）= ある銘柄で max_cells(d/MDE) < 0.5 が **在・外の両方**で成立。

  refute_c94a で判明した knife-edge: **US500 の 外 max(d/MDE) = +0.437 ＝ 閾 0.5 の 87%**。
  ⇒ R2 は余裕のある結論ではない。以下 4 本で殴る。

B1 ★主攻【別の在外分割】c94 の分割は 2021-01-01 の **1 本だけ**。
   在窓で閾を再校正 → 外へ、を分割 {2018,2019,2020,2021(=c94),2022,2023}-01-01 で引き直す。
   **事前固定の破壊条件**: いずれかの分割・いずれかの銘柄で R2 が落ちる（在 or 外の
   max(d/MDE) >= 0.5）なら、「3 銘柄すべて R2 CLOSED」は **分割依存** ＝ 部分破壊。
   さらに **R1（外 d>0 ∧ t_d>=2 ∧ 外格子 max>=1.0）が立つ分割があれば完全破壊**。

B2 ★【置換検定が盲目でないかの全数展開】refute_c93a の私の第一推奨を c94 は採っていない。
   1_A の巡回シフト軌道を **FFT で全数展開**（標本誤差ゼロ）し、セルごとの
   **到達可能 max|z|** を出す。族床（63 セル・暦整合シフト）に届かないセルは
   「検定したが棄却しなかった」ではなく「**検定が存在しなかった**」。
   **事前固定の破壊条件**: 主判定 3 セルのうち 1 つ以上が到達不能（到達可能 max|z| < 族床）、
   または族の 30% 以上が到達不能なら、c94 ⑥ の「FW p = 0.714/0.252/0.985」は
   null の根拠として使えない ＝ 部分破壊。

B3 ★【レジーム部分集合・憲章 D2】c94 の外窓は 2021-01..2026-06 の **5.5 年を 1 枚**。
   D2 条項（優位はレジーム依存・近年窓で測れ）に従い外窓を {2021-22, 2023-24, 2025-26H1} に割る。
   d/MDE は n に依存して機械的に縮む（短窓ほど R2 が通りやすい）ので **R2 は使わず t_d で見る**。
   **事前固定の破壊条件**: いずれかの近年部分窓で d>0 ∧ t_d>=2 のセルがあり、かつ
   Bonferroni（63 セル × 3 部分窓 × 3 銘柄 = 567）を通るなら、5.5 年平均が優位を薄めていた ＝ 破壊。

B4【コスト倍・プラセボ】(a) 門を ×2 / ×4 にして max(d/MDE) の変化を印字（憲章 C の定石）。
   (b) **プラセボ条件付け** = 経済的内容ゼロの AR(1) 潜在系列を 在窓で P(A)≈1/3 に校正し
   同じ K を掛けた 24 本 × 3 K × 3 h。実 7 基底の在 argmax が **プラセボの在 argmax 分布の
   どこに来るか**（順位）。実がプラセボに勝てないなら、c94 の「在 argmax セル」は
   そもそも情報を含まない ＝ c94 の null を**強める**破壊。

走る前の予想（外したら外したと書く）
  P1: B1 の 6 分割で、少なくとも 1 銘柄 1 分割で 外 max(d/MDE) >= 0.5（R2 落ち）。確信度 中。
  P2: B1 で R1（外 d>0 ∧ t>=2 ∧ 格子 max>=1）が立つ分割は **0 本**。確信度 高。
  P3: B2 で族の 20% 以上が到達不能（c93 族は h=1152 で 69% だった。本族も h が上がるほど盲目）。
  P4: B3 でどの部分窓も Bonferroni を通らない。確信度 高。
  P5: B4(b) で実 7 基底の在 argmax は プラセボ 24 本の在 argmax 分布の上位 50% 以内に入らない
      （＝ 実の条件付けはプラセボと区別できない）。確信度 中。

安全: 読取り・分析のみ。既存 npz + 既存 FRED CSV のみ・**新規 M5 scan ゼロ**・発注/デモ発注なし・
      執行機/ライブサーバ/schtask 不触・本番ファイル（setup_engine*/fert*/*ledger*/chart_live/wallbox）と
      プロップ（g4_/FundingPips）不読・秘密非参照・MT5 非接続・外部通信なし。
      書込は AUREL_RESEARCH/{scripts,data} のみ。
"""
import os, gc, json, time, csv
import numpy as np
from datetime import datetime, timezone
from math import erfc, sqrt

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("\n# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
sigma1, se_day = _NS["sigma1"], _NS["se_day"]
T_BEG, T_END, NROLL = _NS["T_BEG"], _NS["T_END"], _NS["NROLL"]

BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "refute_c94b_result.md")
RNG = np.random.default_rng(940201)

HS = [64, 288, 1152]
KS = [0, 5, 20]
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80
NAMES = ("XAU", "US500", "US100")
FILES = {"XAU": "XAU_m5_ohlc", "US500": "US500_m5_close", "US100": "US100_m5_close"}
SIGWIN = 20000
PA_TARGET = 1.0 / 3.0
QGRID = np.round(np.arange(0.05, 0.9501, 0.01), 4)
BASES = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo", "TR60:down")
CONT = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo")


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


SPLITS = [("2018-01-01", epoch(2018, 1, 1)), ("2019-01-01", epoch(2019, 1, 1)),
          ("2020-01-01", epoch(2020, 1, 1)), ("2021-01-01(c94)", epoch(2021, 1, 1)),
          ("2022-01-01", epoch(2022, 1, 1)), ("2023-01-01", epoch(2023, 1, 1))]
REGIMES = [("2021-22", epoch(2021, 1, 1), epoch(2023, 1, 1)),
           ("2023-24", epoch(2023, 1, 1), epoch(2025, 1, 1)),
           ("2025-26H1", epoch(2025, 1, 1), T_END)]
NPLAC = 24
ORBGRID = 2000

L = []
def say(s=""):
    L.append(s)
    print(s)


# ---------------------------------------------------------------- c94 と逐語同一のユーティリティ
def load_lean(name):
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
            ds.append(epoch(int(d[:4]), int(d[5:7]), int(d[8:10])))
            vs.append(float(v))
    o = np.argsort(np.asarray(ds, dtype=np.int64))
    return np.asarray(ds, dtype=np.int64)[o], np.asarray(vs, dtype=np.float64)[o]


def asof_lag1(ds, vs, ts):
    k = np.searchsorted(ds, ts - 86400, side="right") - 1
    out = np.full(len(ts), np.nan)
    ok = k >= 0
    out[ok] = vs[k[ok]]
    return out


def persist(base, K, i0cache):
    if K == 0:
        return base.copy()
    nb = (~base).astype(np.int64)
    cum = np.concatenate(([0], np.cumsum(nb)))
    i0 = i0cache[K]
    return base & ((cum[1:] - cum[i0]) == 0)


def cellstat(y, A, rr, S, ts, prevA, costmul=1.0):
    n = len(y)
    if n < 10 or int(A.sum()) < 5:
        return None
    pa = float(A.mean())
    s = np.where(A, -1.0, 1.0)
    sp = np.where(prevA, -1.0, 1.0)
    gf = S / rr
    cost = costmul * (S * 0.5) * np.abs(s - sp) / rr
    arm = -2.0 * y * A
    dd = arm - cost
    _, inv = np.unique(ts // 86400, return_inverse=True)
    inv = inv.astype(np.int64); nu = int(inv.max()) + 1
    ey = float(y.mean()); eya = float(y[A].mean())
    cm = float(cost.mean()); gfm = float(gf.mean())
    o = dict(n=n, pa=pa, ey=ey, eya=eya, gf=gfm, cost=cm,
             thr=cm / (2.0 * pa), rho=(cm / (2.0 * pa)) / gfm if gfm > 0 else np.nan,
             d=float(dd.mean()), se_d=se_day(dd, inv, nu),
             arm=float(arm.mean()), se_arm=se_day(arm, inv, nu),
             arm_dm=-2.0 * pa * (eya - ey))
    o["t_d"] = o["d"] / o["se_d"] if o["se_d"] > 0 else 0.0
    o["t_dm"] = o["arm_dm"] / o["se_arm"] if o["se_arm"] > 0 else 0.0
    o["mde"] = MDE_K * o["se_d"]
    o["dmde"] = o["d"] / o["mde"] if o["mde"] > 0 else 0.0
    return o


# ---------------------------------------------------------------- 銘柄ごとの素材を 1 回だけ作る
def build(nm):
    TS, CL = load_lean(FILES[nm])
    SG = sigma1(CL)
    n = len(CL)
    vd, vv = load_fred("VIXCLS.csv", "VIXCLS")
    gd, gv = load_fred("GVZCLS.csv", "GVZCLS")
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
        out[h] = dict(y=y, rr=sg * np.sqrt(h), ts=ts_e, px=px,
                      X={"SIG": sigrat, "VIX": vix, "GVZ": gvz}, down=down,
                      i0={K: np.searchsorted(ts_e, ts_e - K * 86400, side="left") for K in KS if K > 0})
    allpx = CL.copy()
    del TS, CL, SG
    gc.collect()
    return out, allpx


def make_cells(D, h, ins, placebo=None):
    u"""ins マスク上で P(A)≈1/3 に校正 → 全期間の A を返す。placebo=潜在系列 list のとき
       経済的内容ゼロの条件付けを同じ手続きで作る。"""
    d = D[h]
    res = []
    src = [(bs, None) for bs in BASES] if placebo is None else [("PLAC%02d" % i, z) for i, z in enumerate(placebo)]
    for bs, z in src:
        if placebo is None and bs == "TR60:down":
            for K in KS:
                res.append(("%s|K%d" % (bs, K), persist(d["down"], K, d["i0"])))
            continue
        if placebo is None:
            ax, side = bs.split(":")
            x = d["X"][ax]
        else:
            x = z; side = "hi"
        fin = np.isfinite(x)
        bz = x[fin & ins]
        if len(bz) < 50:
            continue
        for K in KS:
            bestgap = 9e9; bestA = None
            for q in QGRID:
                tq = float(np.quantile(bz, q))
                base = fin & ((x > tq) if side == "hi" else (x < tq))
                A = persist(base, K, d["i0"])
                g = abs(float(A[ins].mean()) - PA_TARGET)
                if g < bestgap:
                    bestgap = g; bestA = A
            res.append(("%s|K%d" % (bs, K), bestA))
    return res


def grid(D, cells, masks, costmul=1.0):
    u"""masks = [(tag, boolmask, S)] → {tag: {cellkey: stat}}"""
    out = {t: {} for t, _, _ in masks}
    for h in HS:
        d = D[h]
        for cn, A in cells[h]:
            prevA = np.concatenate(([False], A[:-1]))
            for tag, m, S in masks:
                mm = m[h]
                o = cellstat(d["y"][mm], A[mm], d["rr"][mm], S, d["ts"][mm], prevA[mm], costmul)
                if o is not None:
                    out[tag]["h%d|%s" % (h, cn)] = o
    return out


say(u"# refute_c94b — cycle94「3 銘柄すべて R2 CLOSED」を殴る")
say(u"")
say(u"生成 %s / 既存 npz + 既存 FRED CSV のみ・新規 M5 scan ゼロ" % time.strftime("%Y-%m-%d %H:%M:%S"))
say(u"")

MAT = {}
for nm in NAMES:
    MAT[nm], _px = build(nm)
    MAT[nm]["_pxmed_all"] = float(np.median(_px))
    del _px
    gc.collect()

# ================================================================ B1 別の在外分割
say(u"## B1 ★ 別の在外分割 6 本（在窓で閾を再校正 → 外）")
say(u"")
say(u"| 銘柄 | 分割 | 在 n本 | 外 n本 | 在 argmax セル | 在 d/MDE | **外 d** | **外 t_d** | 外 d/MDE | **在 max** | **外 max** | R2? | R1? |")
say(u"|---|---|---|---|---|---|---|---|---|---|---|---|---|")
B1 = []
for nm in NAMES:
    D = MAT[nm]
    for lab, TO in SPLITS:
        ins = {h: D[h]["ts"] < TO for h in HS}
        oos = {h: D[h]["ts"] >= TO for h in HS}
        nin = sum(int(ins[h].sum()) for h in HS)
        non = sum(int(oos[h].sum()) for h in HS)
        if min(sum(int(ins[h].sum()) for h in [64]), sum(int(oos[h].sum()) for h in [64])) < 200:
            continue
        # スプレッドの USD 化は各窓の中位価格（c94 と同手続き）
        pxf = float(np.median(np.concatenate([D[h]["px"][ins[h]] for h in HS])))
        pxo = float(np.median(np.concatenate([D[h]["px"][oos[h]] for h in HS])))
        Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
        So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
        cells = {h: make_cells(D, h, ins[h]) for h in HS}
        G = grid(D, cells, [("ins", ins, Sf), ("oos", oos, So)])
        gi = G["ins"]; go = G["oos"]
        ck = [k for k in gi if k in go]
        bk = max(ck, key=lambda k: gi[k]["dmde"])
        mi = max(gi[k]["dmde"] for k in ck)
        mo = max(go[k]["dmde"] for k in ck)
        oo = go[bk]
        r2 = (mi < 0.5) and (mo < 0.5)
        r1 = (oo["d"] > 0) and (oo["t_d"] >= 2.0) and (mo >= 1.0)
        B1.append((nm, lab, mi, mo, r2, r1, oo, bk))
        say(u"| %s | %s | %d | %d | %s | %+.3f | %+.5f | %+.2f | %+.3f | %+.3f | %+.3f | %s | %s |"
            % (nm, lab, nin, non, bk, gi[bk]["dmde"], oo["d"], oo["t_d"], oo["dmde"], mi, mo,
               u"**○**" if r2 else u"**×落ち**", u"**○立つ**" if r1 else u"×"))
        del cells, G
        gc.collect()
say(u"")
nfail = sum(1 for r in B1 if not r[4])
nr1 = sum(1 for r in B1 if r[5])
say(u"- R2 が落ちた (銘柄,分割) = **%d / %d**" % (nfail, len(B1)))
say(u"- R1 が立った (銘柄,分割) = **%d / %d**" % (nr1, len(B1)))
say(u"- 外 max(d/MDE) の分割レンジ: " + " / ".join(
    u"%s %+.3f〜%+.3f" % (nm, min(r[3] for r in B1 if r[0] == nm), max(r[3] for r in B1 if r[0] == nm)) for nm in NAMES))
say(u"- 事前固定 P1（1 つ以上で R2 落ち）⇒ **%s**" % (u"的中（B1 部分破壊）" if nfail > 0 else u"外した（R2 は分割に頑健）"))
say(u"- 事前固定 P2（R1 は 0 本）⇒ **%s**" % (u"的中" if nr1 == 0 else u"**外した＝完全破壊**"))
say(u"")

# ================================================================ B2 軌道全数展開（FFT）
say(u"## B2 ★ 巡回シフト帰無の **全数展開**（FFT）— 検定は存在したか")
say(u"")
TO94 = epoch(2021, 1, 1)


def orbit_z(y, A):
    u"""arm_orbit[k] = mean(-2 y_j A_{j-k}) を FFT で全数。中心は解析値 -2 P(A) E[y]。"""
    n = len(y)
    Y = np.fft.rfft(y); AA = np.fft.rfft(A.astype(np.float64))
    c = np.fft.irfft(np.conj(AA) * Y, n)
    arm = -2.0 * c / n
    centre = -2.0 * float(A.mean()) * float(y.mean())
    sd = float(arm.std(ddof=1))
    return arm, centre, sd


say(u"健全性: orbit[0] == 観測 arm / orbit 平均 == 解析中心")
say(u"")
B2 = {}
chk = []
for nm in NAMES:
    D = MAT[nm]
    ins = {h: D[h]["ts"] < TO94 for h in HS}
    oos = {h: D[h]["ts"] >= TO94 for h in HS}
    pxo = float(np.median(np.concatenate([D[h]["px"][oos[h]] for h in HS])))
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    cells = {h: make_cells(D, h, ins[h]) for h in HS}
    Z = {}        # cellkey -> (zobs, reach_max, zgrid[ORBGRID])
    for h in HS:
        d = D[h]; mm = oos[h]
        yo = d["y"][mm]
        for cn, A in cells[h]:
            Ao = A[mm]
            if Ao.sum() < 5 or len(yo) < 50:
                continue
            arm, centre, sd = orbit_z(yo, Ao)
            if not (sd > 0):
                continue
            z = (arm - centre) / sd
            chk.append((abs(arm[0] - float((-2.0 * yo * Ao).mean())),
                        abs(float(arm.mean()) - centre)))
            idx = np.clip((np.arange(ORBGRID) / float(ORBGRID) * len(yo)).astype(np.int64), 0, len(yo) - 1)
            Z["h%d|%s" % (h, cn)] = (float(z[0]), float(np.abs(z).max()), z[idx])
    B2[nm] = Z
    del cells
    gc.collect()
say(u"- orbit[0] vs 観測 arm: 最大残差 **%.2e**（%d 検査）" % (max(a for a, _ in chk), len(chk)))
say(u"- orbit 平均 vs 解析中心 −2P(A)E[y]: 最大残差 **%.2e**" % max(b for _, b in chk))
say(u"")
say(u"| 銘柄 | セル数 | **族床（暦整合シフト・全数グリッド 95%）** | 到達不能セル | **割合** | 主判定セル | 主判定の到達可能 max\\|z\\| | 到達可能？ | 観測 \\|z\\| | 厳密 FW p |")
say(u"|---|---|---|---|---|---|---|---|---|---|")
MAINCELL = {}
for nm in NAMES:
    D = MAT[nm]
    ins = {h: D[h]["ts"] < TO94 for h in HS}
    oos = {h: D[h]["ts"] >= TO94 for h in HS}
    pxf = float(np.median(np.concatenate([D[h]["px"][ins[h]] for h in HS])))
    pxo = float(np.median(np.concatenate([D[h]["px"][oos[h]] for h in HS])))
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    cells = {h: make_cells(D, h, ins[h]) for h in HS}
    G = grid(D, cells, [("ins", ins, Sf), ("oos", oos, So)])
    ck = [k for k in G["ins"] if k in G["oos"] and k in B2[nm]]
    bk = max(ck, key=lambda k: G["ins"][k]["dmde"])
    MAINCELL[nm] = bk
    Zg = np.vstack([np.abs(B2[nm][k][2]) for k in ck])        # (ncell, ORBGRID) 同一シフト割合
    fam = Zg.max(axis=0)
    floor = float(np.quantile(fam, 0.95))
    reach = np.asarray([B2[nm][k][1] for k in ck])
    blind = int((reach < floor).sum())
    zobs = np.asarray([abs(B2[nm][k][0]) for k in ck])
    fwp = float((fam >= zobs.max()).mean())
    say(u"| %s | %d | **%.2f** | %d | **%.0f%%** | %s | %.2f | %s | %.2f | **%.4f** |"
        % (nm, len(ck), floor, blind, 100.0 * blind / len(ck), bk, B2[nm][bk][1],
           u"**はい**" if B2[nm][bk][1] >= floor else u"**いいえ＝盲目**", abs(B2[nm][bk][0]), fwp))
    B2[nm + "_sum"] = (floor, blind, len(ck), fwp, reach, ck, Zg)
    del cells, G
    gc.collect()
say(u"")
say(u"**地平別の盲目率**")
say(u"")
say(u"| 銘柄 | h=64 | h=288 | h=1152 |")
say(u"|---|---|---|---|")
for nm in NAMES:
    floor, blind, ncl, fwp, reach, ck, _ = B2[nm + "_sum"]
    row = []
    for h in HS:
        sel = [i for i, k in enumerate(ck) if k.startswith("h%d|" % h)]
        row.append(u"%d/%d (%.0f%%)" % (sum(1 for i in sel if reach[i] < floor), len(sel),
                                        100.0 * sum(1 for i in sel if reach[i] < floor) / max(1, len(sel))))
    say(u"| %s | %s |" % (nm, " | ".join(row)))
say(u"")
tb = sum(B2[nm + "_sum"][1] for nm in NAMES); tn = sum(B2[nm + "_sum"][2] for nm in NAMES)
nblindmain = sum(1 for nm in NAMES if B2[nm][MAINCELL[nm]][1] < B2[nm + "_sum"][0])
say(u"- 族全体の到達不能 = **%d / %d (%.0f%%)**" % (tb, tn, 100.0 * tb / tn))
say(u"- 主判定セルが盲目だった銘柄 = **%d / 3**" % nblindmain)
say(u"- 事前固定 P3（族の 20%% 以上が到達不能）⇒ **%s**" % (u"的中" if tb / tn >= 0.20 else u"外した"))
say(u"")

# ================================================================ B3 レジーム部分集合（D2）
say(u"## B3 ★ レジーム部分集合（憲章 D2・外窓 5.5 年を 3 枚に割る）")
say(u"")
say(u"d/MDE は n 依存で機械的に縮むため **R2 は使わず t_d で判定**。閾は 在窓（<2021）校正のまま。")
say(u"")
say(u"| 銘柄 | 部分窓 | セル数 | d>0 セル | **max t_d（d>0 側）** | argmax セル | その d | 片側 p | **Bonferroni 567** |")
say(u"|---|---|---|---|---|---|---|---|---|")
B3MIN = 1.0
for nm in NAMES:
    D = MAT[nm]
    ins = {h: D[h]["ts"] < TO94 for h in HS}
    pxf = float(np.median(np.concatenate([D[h]["px"][ins[h]] for h in HS])))
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    cells = {h: make_cells(D, h, ins[h]) for h in HS}
    for rlab, ra, rb in REGIMES:
        msk = {h: (D[h]["ts"] >= ra) & (D[h]["ts"] < rb) for h in HS}
        pxr = float(np.median(np.concatenate([D[h]["px"][msk[h]] for h in HS])))
        Sr = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxr
        G = grid(D, cells, [("r", msk, Sr)])["r"]
        if not G:
            continue
        pos = [k for k in G if G[k]["d"] > 0]
        if pos:
            bk = max(pos, key=lambda k: G[k]["t_d"])
            tt = G[bk]["t_d"]; dd = G[bk]["d"]
        else:
            bk = "-"; tt = float("nan"); dd = float("nan")
        p1 = 0.5 * erfc(tt / sqrt(2.0)) if np.isfinite(tt) else 1.0
        pb = min(1.0, p1 * 567)
        B3MIN = min(B3MIN, pb)
        say(u"| %s | %s | %d | %d | %s | %s | %s | %s | %s |"
            % (nm, rlab, len(G), len(pos),
               ("**%+.2f**" % tt) if np.isfinite(tt) else "-", bk,
               ("%+.5f" % dd) if np.isfinite(dd) else "-",
               "%.4f" % p1, ("**%.3f**" % pb)))
        del G
    del cells
    gc.collect()
say(u"")
say(u"- Bonferroni(567) 後の最小 p = **%.3f** ⇒ 事前固定 P4（どの部分窓も通らない）**%s**"
    % (B3MIN, u"的中" if B3MIN > 0.05 else u"**外した＝B3 破壊**"))
say(u"")

# ================================================================ B4 コスト倍 + プラセボ
say(u"## B4 コスト ×1/×2/×4 と プラセボ条件付け")
say(u"")
say(u"| 銘柄 | 窓 | 外 max(d/MDE) ×1 | ×2 | ×4 | ×1→×4 の差 |")
say(u"|---|---|---|---|---|---|")
for nm in NAMES:
    D = MAT[nm]
    ins = {h: D[h]["ts"] < TO94 for h in HS}
    oos = {h: D[h]["ts"] >= TO94 for h in HS}
    pxo = float(np.median(np.concatenate([D[h]["px"][oos[h]] for h in HS])))
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    cells = {h: make_cells(D, h, ins[h]) for h in HS}
    v = []
    for cm in (1.0, 2.0, 4.0):
        G = grid(D, cells, [("oos", oos, So)], costmul=cm)["oos"]
        v.append(max(G[k]["dmde"] for k in G))
    say(u"| %s | oos | %+.3f | %+.3f | %+.3f | %+.4f |" % (nm, v[0], v[1], v[2], v[2] - v[0]))
    del cells
    gc.collect()
say(u"")
say(u"| 銘柄 | 実 7 基底 在 max(d/MDE) | プラセボ 24 本 在 max(d/MDE) 中位 | プラセボ 95% | プラセボ最大 | **実の順位** | 実 > プラセボ中位？ |")
say(u"|---|---|---|---|---|---|---|")
P5 = []
for nm in NAMES:
    D = MAT[nm]
    ins = {h: D[h]["ts"] < TO94 for h in HS}
    oos = {h: D[h]["ts"] >= TO94 for h in HS}
    pxf = float(np.median(np.concatenate([D[h]["px"][ins[h]] for h in HS])))
    pxo = float(np.median(np.concatenate([D[h]["px"][oos[h]] for h in HS])))
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    cells = {h: make_cells(D, h, ins[h]) for h in HS}
    G = grid(D, cells, [("ins", ins, Sf)])["ins"]
    real = max(G[k]["dmde"] for k in G)
    # プラセボ: AR(1) 潜在（経済的内容ゼロ・φ を VIX 並の持続に合わせる）
    pm = []
    for pi in range(NPLAC):
        pl = {}
        for h in HS:
            nnb = len(D[h]["y"])
            phi = 0.90 + 0.09 * RNG.random()
            e = RNG.standard_normal(nnb)
            z = np.empty(nnb); z[0] = e[0]
            for t in range(1, nnb):
                z[t] = phi * z[t - 1] + e[t]
            pl[h] = [z]
        pc = {h: make_cells(D, h, ins[h], placebo=pl[h]) for h in HS}
        GP = grid(D, pc, [("ins", ins, Sf)])["ins"]
        if GP:
            pm.append(max(GP[k]["dmde"] for k in GP))
        del pc, GP
    pm = np.asarray(pm)
    rk = int((pm >= real).sum()) + 1
    say(u"| %s | **%+.3f** | %+.3f | %+.3f | %+.3f | **%d / %d** | %s |"
        % (nm, real, np.median(pm), np.quantile(pm, 0.95), pm.max(), rk, len(pm) + 1,
           u"**はい**" if real > np.median(pm) else u"いいえ"))
    P5.append(real > float(np.median(pm)))
    del cells, G
    gc.collect()
say(u"")
say(u"- 実 > プラセボ中位 の銘柄 = **%d / 3** ⇒ 事前固定 P5（上位 50%% に入らない）**%s**"
    % (sum(P5), u"外した（実の条件付けはプラセボより良い）" if sum(P5) >= 2 else u"的中（実はプラセボと区別できない）"))
say(u"")

say(u"---")
say(u"")
say(u"所要 **%.1f s** / 新規 M5 scan ゼロ・既存 npz + CSV のみ・読取りと分析のみ。" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n[written] %s" % OUT)
