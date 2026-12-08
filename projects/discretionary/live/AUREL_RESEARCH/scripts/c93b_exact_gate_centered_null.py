# -*- coding: utf-8 -*-
u"""
[研究 cycle93b] c93 の**私自身の事前固定ミス 3 件**をコードで直す ＋ 最も重大な反証を走らせる
================================================================================================
c93 を走らせた直後に自分の出力が壊れていた 3 点（いずれも私の宣言の不備・実測を見て仮説を変えたのではなく
**算術/検定手続きの誤りの訂正**。憲章 5 条「結果を見て仮説を変えたら新仮説」に当たらない範囲に限定する）:

  (M1) **P0 の恒等式が 49/486 セルしか一致しなかった。** 私は d = −2P(A)E[y|A] − **E[gf]·P(flip)** と宣言したが、
       gf_j = S/(σ₁_j·√h) は**本ごとに違う**ので、正しい恒等式は
            **d = −2·P(A)·E[y|A] − E[gf·1{flip}]**
       で、差は **Cov(gf, 1{flip})**。σ₁ が低い本では gf が高いので、**ボラ条件付けのセルでは系統的な符号を持つ**。
       ⇒ c93 P0b の「正しい閾 thr(A)」は近似だった。**厳密形 thr_exact(A) = E[gf·1{flip}]/(2·P(A))** で引き直す。
       破壊条件（走る前に宣言）: |thr_exact/thr_approx − 1| の**中位が 0.10 を超えたら** c93 P0b の表と
       「閾は条件付けで 250 倍ばらつく」という読みは **thr_exact で書き直さねばならない**（＝ c93 の P0b は破壊）。
  (M2) **P4 の族帰無を中心化せずに宣言した（候補 258/213 が既に在ったのに適用しなかった）。** 巡回シフト帰無の
       平均は 0 でなく **−2·P(A)·E[y]** の決定論オフセットで、強ドリフト標本ではこれが |t| を支配する。
       結果 FW p は 3 銘柄すべて 1.000 ＝ **検定が何も言っていない**。
       ⇒ 中心化 **z = (arm_obs − mean(arm_null)) / sd(arm_null)** で族 max を取り直す。
  (M3) **P7 の ε_escape を 243 セル族の min で計算した。** refute_c92e の定義は **1 自由度で選ばれた 1 構成**に
       ついての min over 窓 で、族の min は「最も運の良いセル」に支配されて負になる（XAU −0.0203 がそれ）。
       ⇒ 主判定セルについて引き直し、族側は中位として別欄に出す。

★ついでに、本サイクル最大の収穫を**標本に依らない算術**として確定する（B2）
  thr(A) = E[gf·1{flip}]/(2·P(A))。粘り ρ(A) ≡ P(flip)/(2·P(A)) ∈ (0, 1] を定義すると（gf 一定の極限で）
     **thr = ρ·gf**、かつ
     ・**孤立部分集合**（A に連続する 2 本が無い）: flip は A の各本で 2 回 ⇒ P(flip) = 2P(A) ⇒ **ρ = 1 ⇒ thr = gf**
       （**狭さの罰 1/P(A) と回転率の割引 P(flip) が厳密に打ち消す** ＝ 幅では門は安くならない）
     ・**単一連結ブロック**: flip = 2 回 ⇒ P(flip) = 2/n ⇒ **thr = gf/#A → 0**（持続でだけ門は安くなる）
  ⇒ 検証可能な予測: **暦/時計系の条件付け（曜日・時刻帯・TOM）は ρ ≈ 1、レジーム系（σ₁/VIX/GVZ 三分位・TR60）は ρ ≪ 1**。
  B2 の破壊条件: 暦系の ρ の中位が 0.8 未満、またはレジーム系の ρ の中位が 0.5 超なら、この読みは破壊。

★最も重大な反証を**コードで**（憲章 4 条・補遺 C）
  (B4) c93 P6 は「ドリフト中立版 arm_dm = −2P(A)(E[y|A] − E[y]) が **外 34〜39 / 81 セルでコストを超える**・
       max |t_dm| = 2.30〜2.94」と出た。これは c93 の「どの部分集合も受動ロングを超えない」に対する
       最強の反証候補＝**多重性を通せば生き残るのか**。
       **★先に気付いた算術**: 巡回シフト帰無は P(A) と E[y] を保存するので
            arm_obs − E[arm_null] = −2P(A)E[y|A] + 2P(A)E[y] = **arm_dm**
       ⇒ **(M2) の中心化は、候補 268 のドリフト中立化と代数的に同一の操作**。B3 の z 検定が
       そのまま B4 の反証検定になる（5 桁で検算して示す）。
       破壊条件（候補 274 に従い符号と多重性つき）: **外で arm_dm > コスト ∧ 中心化 FW p <= 0.05** のセルが
       **1 つ以上**、かつ 3 銘柄 Holm 後も <= 0.05。これを満たせば「c93 の結論はドリフトの会計の産物」＝ c93 破壊。

族・賭け構成・条件付け・地平・銘柄・窓・スプレッド・σ₁・se_day は **c93 と逐語同一**（import して再利用）。
新規 M5 scan ゼロ。安全: 読取り・分析のみ。発注なし・執行機/本番/プロップ不触・秘密非参照・MT5 非接続。
"""
import os, gc, sys, json, time
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import importlib.util as _iu
_sp = _iu.spec_from_file_location("c93mod", os.path.join(_HERE, "c93_subset_hunt_turnover.py"))
_m = _iu.module_from_spec(_sp)
_sv = sys.argv
sys.argv = ["c93mod_import_only"]          # dispatch を走らせない
try:
    _sp.loader.exec_module(_m)
except SystemExit:
    pass
sys.argv = _sv

load_lean, build_cells, sigma1, se_day = _m.load_lean, _m.build_cells, _m.sigma1, _m.se_day
load_fred, asof_lag1, jump_ts = _m.load_fred, _m.asof_lag1, _m.jump_ts
T_OOS, NROLL, HS, NAMES, FILES = _m.T_OOS, _m.NROLL, _m.HS, _m.NAMES, _m.FILES
SPREAD_BP, SIGWIN, MDE_K, FLOOR = _m.SPREAD_BP, _m.SIGWIN, _m.MDE_K, _m.FLOOR
BASE, DAT, T_END = _m.BASE, _m.DAT, _m.T_END
OUT = os.path.join(DAT, "c93b_exact_gate_centered_null_result.md")
RNG = np.random.default_rng(9302)
NDRAW = 1000

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

CALFAM = ("DOW", "HOUR", "TOM")
REGFAM = ("SIG", "VIX", "GVZ", "TR60")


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
    pxf = float(np.median(CL)); pxo = float(np.median(CL[mo])); del mo
    Sf = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxf
    So = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * pxo
    out = {}
    for h in HS:
        nb = (n - NROLL - 1) // h
        b = NROLL + np.arange(nb, dtype=np.int64) * h
        sg_all = SG[b]; ok = np.isfinite(sg_all) & (sg_all > 0)
        y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
        k = np.flatnonzero(ok)
        b = b[k]; y = y_all[k]; sg = sg_all[k]; ts_e = TS[b]; px = CL[b]
        del sg_all, ok, y_all, k
        lo = np.maximum(b - SIGWIN, NROLL)
        med = np.empty(len(b))
        for i in range(len(b)):
            seg = SG[lo[i]:b[i]:500]; seg = seg[np.isfinite(seg)]
            med[i] = np.median(seg) if len(seg) else np.nan
        sigrat = sg / med
        vix = asof_lag1(vd, vv, ts_e); gvz = asof_lag1(gd, gv, ts_e)
        dgs = asof_lag1(dd_, dchg, ts_e)
        j60 = np.clip(np.searchsorted(TS, ts_e - 60 * 86400), 0, n - 1)
        down = (px - CL[j60]) <= 0.0
        kj = np.searchsorted(JT, ts_e, side="right") - 1
        pj = (kj >= 0) & (ts_e - JT[np.maximum(kj, 0)] <= 2 * 86400)
        rr = sg * np.sqrt(h)
        ins = ts_e < T_OOS
        cells = build_cells(ts_e, sg, sigrat, vix, gvz, dgs, down, pj, ins)
        rec = {}
        for tag, m, S in (("ins", ins, Sf), ("oos", ~ins, So)):
            idx = np.flatnonzero(m)
            yv = y[idx]; gfv = S / rr[idx]; tsv = ts_e[idx]
            _, inv = np.unique(tsv // 86400, return_inverse=True)
            inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            nn = len(yv); ey = float(yv.mean()); egf = float(gfv.mean())
            AM = np.ascontiguousarray(
                np.vstack([A[idx].astype(np.float64) for _, A in cells]).T)
            # ---- 帰無: 1_A を賭け列の上で巡回シフト（P(A)・粘り・gf 列を保存し y 整合のみ壊す）
            nulls = np.empty((NDRAW, AM.shape[1]))
            ph = RNG.uniform(0.02, 0.98, NDRAW)
            for q in range(NDRAW):
                Lg = int(ph[q] * nn) % nn
                if Lg == 0:
                    Lg = 1
                v = np.dot(yv[Lg:], AM[:nn - Lg]) + np.dot(yv[:Lg], AM[nn - Lg:])
                nulls[q] = -2.0 * v / nn
            nmu = nulls.mean(axis=0); nsd = nulls.std(axis=0, ddof=1)
            for ci, (cnm, A) in enumerate(cells):
                Ai = A[idx]
                if Ai.sum() < 5:
                    rec["%s|%s" % (cnm, tag)] = None
                    continue
                prevA = np.concatenate(([False], A[:-1]))[idx]
                fl = (Ai != prevA)
                arm = -2.0 * yv * Ai
                cost = gfv * fl                      # = (S/2)|Δs|/rr（厳密・本ごと）
                dd = arm - cost
                pa = float(Ai.mean()); pflip = float(fl.mean())
                ecost = float(cost.mean())
                sd = se_day(dd, inv, nu); sa = se_day(arm, inv, nu)
                o = dict(n=nn, pa=pa, pflip=pflip, ey=ey, eya=float(yv[Ai].mean()),
                         egf=egf, ecost=ecost, cov=ecost - egf * pflip,
                         thr_exact=ecost / (2.0 * pa), thr_approx=egf * pflip / (2.0 * pa),
                         rho=pflip / (2.0 * pa), d=float(dd.mean()), se_d=sd,
                         arm=float(arm.mean()), se_arm=sa,
                         arm_dm=-2.0 * pa * (float(yv[Ai].mean()) - ey),
                         nmu=float(nmu[ci]), nsd=float(nsd[ci]))
                o["t_d"] = o["d"] / sd if sd > 0 else 0.0
                o["mde"] = MDE_K * sd
                o["dmde"] = o["d"] / o["mde"] if o["mde"] > 0 else 0.0
                o["z"] = (o["arm"] - o["nmu"]) / o["nsd"] if o["nsd"] > 0 else 0.0
                rec["%s|%s" % (cnm, tag)] = o
            zn = (nulls - nmu[None, :]) / np.where(nsd[None, :] > 0, nsd[None, :], np.nan)
            rec["_znullmax"] = [round(float(x), 5) for x in np.nanmax(np.abs(zn), axis=1)]
            del AM, nulls, zn
            gc.collect()
        out[h] = dict(rec=rec, cellnames=[c[0] for c in cells])
        del y, sg, ts_e, px, rr, ins, cells, b, sigrat, vix, gvz, dgs, down, pj, med
        gc.collect()
    del TS, CL, SG
    gc.collect()
    with open(os.path.join(DAT, "c93b_cells_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(dict(st={str(k): v for k, v in out.items()}), f)
    print("[c93b worker %s] OK  %.1f s" % (nm, time.time() - T0))


if len(sys.argv) > 2 and sys.argv[1] == "worker":
    worker(sys.argv[2])
    raise SystemExit(0)

ST = {}
for nm in NAMES:
    with open(os.path.join(DAT, "c93b_cells_%s.json" % nm), encoding="utf-8") as f:
        ST[nm] = {int(k): v for k, v in json.load(f)["st"].items()}
CN = ST[NAMES[0]][HS[0]]["cellnames"]


def cells_all(tag="oos", need_ins=True):
    r = []
    for nm in NAMES:
        for h in HS:
            for cn in CN:
                a = ST[nm][h]["rec"].get(cn + "|ins"); b = ST[nm][h]["rec"].get(cn + "|oos")
                if a and b and a["n"] >= 30:
                    r.append((nm, h, cn, a, b))
    return r


ALL = cells_all()
say(u"# [研究 cycle93b] c93 の私自身の事前固定ミス 3 件の訂正 ＋ 最も重大な反証（コードで）")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- B1 厳密恒等式
say(u"## B1 (M1). 厳密恒等式 d = −2·P(A)·E[y\\|A] − **E[gf·1{flip}]** と、近似 E[gf]·P(flip) の誤差")
say("")
OK1 = OK0 = NT = 0
rel = []
for nm, h, cn, a, b in ALL:
    for o in (a, b):
        NT += 1
        ex = -2.0 * o["pa"] * o["eya"] - o["ecost"]
        ap = -2.0 * o["pa"] * o["eya"] - o["egf"] * o["pflip"]
        OK1 += int(abs(ex - o["d"]) < 1e-9)
        OK0 += int(abs(ap - o["d"]) < 1e-5)
        if o["thr_approx"] > 0:
            rel.append(o["thr_exact"] / o["thr_approx"] - 1.0)
rel = np.asarray(rel)
say(u"- **厳密形 一致 %d/%d セル（|差| < 1e-9）** ／ c93 が宣言した近似形の一致は %d/%d（|差| < 1e-5・c93 の実測 49/486 を再現）。"
    % (OK1, NT, OK0, NT))
say(u"- 誤差の源 = **Cov(gf, 1{flip})**（gf ∝ 1/σ₁ なので低ボラ部分集合では gf が高い）。")
say(u"- **thr_exact / thr_approx − 1**: 中位 **%+.3f**・|·| の中位 **%.3f**・5/95%% = %+.3f / %+.3f・最大 \\|·\\| %.3f"
    % (float(np.median(rel)), float(np.median(np.abs(rel))),
       float(np.quantile(rel, .05)), float(np.quantile(rel, .95)), float(np.abs(rel).max())))
brk = float(np.median(np.abs(rel))) > 0.10
say(u"- **破壊条件（|中位| > 0.10 なら c93 P0b は thr_exact で書き直し）: %s**"
    % (u"**成立 ⇒ c93 P0b は破壊・以下の表が正本**" if brk else u"不成立 ⇒ c93 P0b の読みは維持（ただし以下を正本とする）"))
say("")
say(u"### B1b. 厳密閾（外窓・h=288・c93 P0b と同じ代表セル）")
say("")
say(u"| 銘柄 | セル | P(A) | P(flip) | **ρ=P(flip)/2P(A)** | E[gf] | E[gf·1{flip}] | Cov | **thr_exact** | c93 thr_approx | thr_exact/gf |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for nm in NAMES:
    for cn in ("DOW:Mon", "HOUR:12-17", "SIG:hi", "VIX:hi", "TR60:down", "TOM:in", "GVZ:lo"):
        o = ST[nm][288]["rec"].get(cn + "|oos")
        if not o:
            continue
        say("| %s | %s | %.3f | %.3f | **%.3f** | %.5f | %.5f | %+.5f | **%.5f** | %.5f | %.3f |"
            % (nm, cn, o["pa"], o["pflip"], o["rho"], o["egf"], o["ecost"], o["cov"],
               o["thr_exact"], o["thr_approx"], o["thr_exact"] / o["egf"]))
say("")

# ---------------------------------------------------------------- B2 粘り
say(u"## B2. 粘り ρ の構造（標本に依らない境界の実測確認）")
say("")
say(u"**算術**: 孤立部分集合 ⇒ P(flip)=2P(A) ⇒ **ρ=1 ⇒ thr=gf**（狭さの罰 1/P(A) と回転率の割引が厳密に打ち消す）／")
say(u"単一連結ブロック ⇒ P(flip)=2/n ⇒ **thr=gf/#A → 0**。**門が安くなるのは「狭い」からではなく「持続する」から。**")
say("")
say(u"| 条件付け族 | セル数 | **ρ 中位** | ρ 最小 | ρ 最大 | **thr_exact/gf 中位** | 読み |")
say("|---|---|---|---|---|---|---|")
RH = {}
for fam, labs in ((u"暦/時計 (DOW/HOUR/TOM)", CALFAM), (u"レジーム (SIG/VIX/GVZ/TR60)", REGFAM),
                  (u"マクロ (DGS10d5)", ("DGS10d5",)), (u"イベント (JUMP)", ("JUMP",))):
    r = [b for _, _, cn, _, b in ALL if cn.split(":")[0] in labs]
    if not r:
        continue
    rh = np.array([o["rho"] for o in r]); tg = np.array([o["thr_exact"] / o["egf"] for o in r])
    RH[labs[0]] = float(np.median(rh))
    say("| %s | %d | **%.3f** | %.3f | %.3f | **%.3f** | %s |"
        % (fam, len(r), float(np.median(rh)), float(rh.min()), float(rh.max()), float(np.median(tg)),
           u"ほぼ孤立＝門は満額" if np.median(rh) > 0.8 else u"粘る＝門が薄まる"))
say("")
b2brk = (RH.get("DOW", 1.0) < 0.8) or (RH.get("SIG", 0.0) > 0.5)
say(u"- **B2 の破壊条件（暦系 ρ 中位 < 0.8 または レジーム系 ρ 中位 > 0.5）: %s**"
    % (u"**成立 ⇒ B2 の読みは破壊**" if b2brk else u"不成立 ⇒ B2 の読みは生存"))
say(u"- thr_exact/gf の全族レンジ: **%.4f 〜 %.4f（%.0f 倍）**"
    % (min(b["thr_exact"] / b["egf"] for *_, b in ALL), max(b["thr_exact"] / b["egf"] for *_, b in ALL),
       max(b["thr_exact"] / b["egf"] for *_, b in ALL) / max(1e-12, min(b["thr_exact"] / b["egf"] for *_, b in ALL))))
nq = sum(1 for *_, b in ALL if b["eya"] < -b["thr_exact"])
nd = sum(1 for *_, b in ALL if b["d"] > 0)
say(u"- **厳密閾で数え直し: 外 %d/%d セルが E[y\\|A] < −thr_exact(A)・d > 0 は %d/%d**（c93 の近似閾では 18 と 17）。"
    % (nq, len(ALL), nd, len(ALL)))
say("")

# ---------------------------------------------------------------- B3/B4
say(u"## B3 (M2) / B4. 中心化族帰無 ＝ ドリフト中立化（代数的に同一）と、最も重大な反証の判定")
say("")
dmax = 0.0
for *_, b in ALL:
    dmax = max(dmax, abs((b["arm"] - b["nmu"]) - b["arm_dm"]))
say(u"- **検算: arm_obs − E[arm_null] == arm_dm = −2P(A)(E[y\\|A] − E[y])** ⇒ 全 %d セルで最大 \\|差\\| = **%.2e**"
    % (len(ALL), dmax))
say(u"  ⇒ **候補 258（帰無の中心化）と候補 268（ドリフト中立化）は、部分集合規則では同一の操作。**")
say(u"  巡回シフト帰無が P(A) と E[y] を保存するため。片方をやればもう片方は自動で済む（新しい方法論事実）。")
say("")
say(u"| 銘柄 | 外 argmax \\|z\\| セル | **z** | その d | 族床 \\|z\\|(帰無95%) | **FW p（81 セル族）** | arm_dm > コスト のセル数 | そのうち FW p<=0.05 |")
say("|---|---|---|---|---|---|---|---|")
PV = {}; NSURV = 0
for nm in NAMES:
    sub = [(h, cn, a, b) for n2, h, cn, a, b in ALL if n2 == nm]
    nul = np.concatenate([np.asarray(ST[nm][h]["rec"]["_znullmax"]) for h in HS])
    bb = max(sub, key=lambda r: abs(r[3]["z"]))
    fw = float((nul >= abs(bb[3]["z"])).mean())
    PV[nm] = fw
    kdm = [r for r in sub if r[3]["arm_dm"] > r[3]["ecost"]]
    ks = [r for r in kdm if float((nul >= abs(r[3]["z"])).mean()) <= 0.05]
    NSURV += len(ks)
    say("| %s | h=%d %s | **%+.2f** | %+.5f | %.2f | **%.3f** | %d / %d | **%d** |"
        % (nm, bb[0], bb[1], bb[3]["z"], bb[3]["d"], float(np.quantile(nul, 0.95)), fw,
           len(kdm), len(sub), len(ks)))
say("")
ordp = sorted(PV.items(), key=lambda kv: kv[1])
say(u"**Holm（3 銘柄）**: " + u" ／ ".join("%s p=%.3f → 調整 %.3f" % (k, p, min(1.0, p * (3 - i)))
                                          for i, (k, p) in enumerate(ordp)))
say("")
say(u"- **c93 P4（中心化なし）の FW p は 3 銘柄すべて 1.000 ＝ 無情報だった。中心化後は %s。**"
    % (u"／".join("%s %.3f" % (k, v) for k, v in PV.items())))
say(u"- **B4 破壊条件（arm_dm > コスト ∧ 中心化 FW p <= 0.05 のセルが 1 つ以上・Holm 後も）: %s**（該当 %d セル）"
    % (u"**成立 ⇒ c93 は破壊**" if NSURV >= 1 and min(PV.values()) <= 0.05 else u"**不成立 ⇒ c93 の結論は生存**", NSURV))
say("")

# ---------------------------------------------------------------- B5 ε_escape
say(u"## B5 (M3). ε_escape の引き直し（refute_c92e の定義 = 1 自由度で選ばれた 1 構成・min over 窓）")
say("")
say(u"| 銘柄 | 主判定セル（在 argmax d/MDE） | **ε_escape（主判定セル）** | 訂正床 | **床の倍数** | 族 243 セルの ε 中位 | 族 min（c93 P7 の値） |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    sub = [(h, cn, a, b) for n2, h, cn, a, b in ALL if n2 == nm]
    best = max(sub, key=lambda r: r[2]["dmde"])
    eps = min(0.5 * best[2]["mde"] - best[2]["d"], 0.5 * best[3]["mde"] - best[3]["d"])
    epsa = [min(0.5 * a["mde"] - a["d"], 0.5 * b["mde"] - b["d"]) for _, _, a, b in sub]
    say("| %s | h=%d %s | **%+.4f** | %.4f | **%.1f×** | %+.4f | %+.4f |"
        % (nm, best[0], best[1], eps, FLOOR[nm], eps / FLOOR[nm],
           float(np.median(epsa)), float(np.min(epsa))))
say("")
say(u"- 正しい語（候補 273）: 「優位なし」ではなく「**床の N 倍未満の一定優位は、この標本長では検出できない**」。")
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
