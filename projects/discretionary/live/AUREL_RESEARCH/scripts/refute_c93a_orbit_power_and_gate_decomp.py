# -*- coding: utf-8 -*-
u"""
[反証 refute_c93a] cycle93 の中核主張を **コードで** 壊しにいく
================================================================================================
標的 = findings/2026-12-09.md の cycle93（最新・昇格候補はゼロだが「弱信号」が 1 本ある）:
  ⑤「中心化族検定を通るセルは **0/243**」＋ §5「3 銘柄すべてが族床の 75〜91% まで来て 1 つも越えなかった。
      これは『情報が無い』の形ではなく『**検出力が 1 割足りない**』の形」
  §1-② / 候補 276「**門が安くなるのは持続（ρ）でだけ**」
  §7-3 / §8「US500 の外 z=+2.74（族床の 91%）は在に痕跡が無いので**標本の揺らぎとして扱う・登記しない**」

★入口（私の異議）= c93 は族帰無を **1000 本の無作為巡回シフト MC** で引いたが、
  **巡回シフトの軌道（orbit）そのものが縮退している可能性を一度も印字していない**。
  1_A が賭け列の上で（準）周期的なら、巡回シフトで到達できる A は数個しかなく、帰無分布は
  数個の原子に縮退する。原子が S 個（等重み）なら **|z| の到達可能上限は √(S−1)**。
  ⇒ S=5 なら max|z| ≤ 2.0 < 族床 3.0 ＝ **そのセルは何が起きても絶対に棄却されない**。
  c93 の在 argmax は 3 銘柄すべて **暦/時計系**（DOW:Fri・HOUR:12-17・HOUR:00-07）＝ 周期的条件付けである。
  「0/243 が通らなかった」が **優位の不在**なのか **検定の構造的な盲目**なのかは、
  軌道を全数展開すれば MC 誤差ゼロで決着する。

★方法の改良（c93 の候補 279「閉形式が分かるなら MC で中心化するな」を徹底）:
  巡回相関を **FFT で全 n シフト 厳密に**展開する（MC 1000 draw ではなく軌道の全数）。
      orb[L] = −2/n · Σ_j 1_A(j) · y(j+L mod n)     （L=0 が観測値）
  ⇒ 中心・SD・両側 p・到達可能 max|z| はすべて**標本誤差ゼロ**で出る。

--------------------------------------------------------------------------------- 事前固定（走る前・1 行も書き換えない）
族・賭け構成・条件付け・地平・銘柄・窓・スプレッド・σ₁・se_day は **c93 と逐語同一**（import して再利用）。
新規 M5 scan ゼロ。追加するのは (i) 軌道の全数展開 (ii) 暦整合の 81 セル族床 (iii) 門の分解 (iv) 分割/コスト/プラセボ。

H-REF93-A【主】 c93 ⑤ の「族検定を通るセル 0/243」は、**検出力が構造的にゼロ**であるために出た数字で、
  「優位の不在」の証拠として使えない。
  - A-pred1: 暦/時計系セル（DOW/HOUR/TOM）の **軌道 max|z| の中位 < 3.0**（c93 の族床の水準）。
  - A-pred2: c93 の在 argmax 3 セル（XAU h=1152 DOW:Fri ／ US500 h=288 HOUR:12-17 ／ US100 h=1152 HOUR:00-07）
    のうち **2 つ以上**で 軌道 max|z| < その銘柄の族床。
  - **破壊成立の条件 = A-pred2 が成立**（⇒ c93 ⑤ と §5 の「床の 75〜91% まで来た」は、
    「検定が届かない場所で測っていた」に書き換えが必要）。
  - **破壊不成立の条件 = 3 セルすべてで 軌道 max|z| >= 族床**（⇒ c93 の読みは生存）。

H-REF93-B【従】 c93 が「81 セル族の床」と書いた量は、実際には **max over 27 セル（1 地平）を 3 地平ぶん
  連結した分布の 95%** であって 81 セル族の床ではない（c93b L163/L291 の実装）。
  - B-pred: 暦整合シフトで正しく 81 セルの max|z| を取ると、床は c93 の値より **+0.15 以上高い**。
  - **破壊成立 = 差 >= 0.15**（⇒ §5 の「床の 91%」という数字は過大評価。c93 の結論の向きは**強まる**が数字は訂正）。

H-REF93-C【従】 候補 276「門が安くなるのは持続（ρ）でだけ」は**不完全**。
  thr_exact/E[gf] = ρ · κ、**κ ≡ E[gf | flip]/E[gf]**（反転時点の局所 gf 水準）という第 2 の経路がある。
  - C-pred: |κ − 1| の **95% 点 > 0.20**。
  - **破壊成立 = その通り**（⇒ 候補 276 の「でだけ」は誤り。ρ=1 でも門は κ で動く）。

H-REF93-D【弱信号】 US500 h=288 HOUR:12-17（外 d +0.049 / z +2.74）。
  - c93 の判断（「標本の揺らぎ・登記しない」）を**破壊**するには、以下 4 つを**すべて**満たす必要がある:
      (1) 分割日 5 本（2019/2020/2021/2022/2023-01-01）すべてで 外 d > 0
      (2) コスト ×2 でも 外 d > 0
      (3) 軌道の厳密両側 p <= 0.05（単セル・MC 誤差ゼロ）
      (4) プラセボ時刻族（境界を 1〜3 h ずらした 12 セル）の中で |z| 最良
  - 1 つでも落ちれば **c93 の判断は正しい**（＝弱信号は破壊）。

H-REF93-E【従・先読み/定義】 c89 由来の bar filter `Δclose != 0` が賭けの**暦長を内生化**している
  （低ボラ期は同値足が落ちるので h 本が暦でより長い）。
  - E-pred: 同一 (銘柄, h) 内で **SIG 三分位セル間の平均経過暦日の max/min > 1.3**。
  - **破壊成立 = その通り**（⇒「σ₁ 三分位」セルは部分的に「保有暦時間」セルで、σ₁ 条件付けの解釈は混線）。

健全性（走る前に宣言）: FFT 巡回相関を直接ループと 3 シフトで照合（|差| < 1e-9 を要求）／
  軌道平均が **−2·P(A)·E[y]** に厳密一致するか（c93b B3 の恒等式の MC 誤差ゼロ版・|差| < 1e-12）／
  orb[0] が c93b の arm と一致（|差| < 1e-9）。どれか落ちたら私の実装の負けとして先に書く。

安全: 読取り・分析のみ。発注/デモ発注なし。執行機（demo_exec / fert_* / farm_*）・ライブサーバ 8793・
  schtask・プロセス不触（停止/再起動/kill/編集なし）。本番ファイル（setup_engine*/fert*/*ledger*/
  chart_live/wallbox）とプロップ（g4_/FundingPips）不読。秘密非参照。MT5 非接続・外部通信なし。
  既存 npz + 既存 CSV のみ・新規 M5 scan ゼロ。書込は AUREL_RESEARCH/{scripts,data,findings} のみ。
実装注（候補 270 踏襲）: 実行機稼働中のため **銘柄ごとに別プロセス**・scalar JSON 受け渡し。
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
sys.argv = ["c93mod_import_only"]
try:
    _sp.loader.exec_module(_m)
except SystemExit:
    pass
sys.argv = _sv

load_lean, build_cells, sigma1, se_day = _m.load_lean, _m.build_cells, _m.sigma1, _m.se_day
load_fred, asof_lag1, jump_ts = _m.load_fred, _m.asof_lag1, _m.jump_ts
T_OOS, NROLL, HS, NAMES, FILES = _m.T_OOS, _m.NROLL, _m.HS, _m.NAMES, _m.FILES
SPREAD_BP, SIGWIN, MDE_K, FLOOR = _m.SPREAD_BP, _m.SIGWIN, _m.MDE_K, _m.FLOOR
BASE, DAT, T_END, T_BEG = _m.BASE, _m.DAT, _m.T_END, _m.T_BEG
OUT = os.path.join(DAT, "refute_c93a_result.md")
RNG = np.random.default_rng(93101)

# 分割日（事前固定・H-REF93-D）
SPLITS = [int(datetime(y, 1, 1).replace(tzinfo=None).timestamp()) for y in ()]  # 置換不要・下で UTC で作る
from datetime import timezone as _tz
SPLITS = [(y, int(datetime(y, 1, 1, tzinfo=_tz.utc).timestamp())) for y in (2019, 2020, 2021, 2022, 2023)]
CALFAM = ("DOW", "HOUR", "TOM")
REGFAM = ("SIG", "VIX", "GVZ", "TR60")
# c93 の在 argmax（findings 2026-12-09 §1-④ 逐語）
C93_ARGMAX = {"XAU": (1152, "DOW:Fri"), "US500": (288, "HOUR:12-17"), "US100": (1152, "HOUR:00-07")}
# c93b が印字した族床（findings §1-⑤ 逐語）
C93_FLOOR = {"XAU": 3.07, "US500": 3.01, "US100": 2.97}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def orbit(yv, Av):
    u"""orb[Lg] = −2/n · Σ_j 1_A(j)·y(j+Lg mod n) を FFT で全数展開（L=0 が観測値）。"""
    nn = len(yv)
    c = np.fft.irfft(np.conj(np.fft.rfft(Av)) * np.fft.rfft(yv), nn)
    return -2.0 * c / nn


def orb_stats(orb, lo_frac=0.02, hi_frac=0.98):
    u"""c93 と同じ除外窓（2%〜98%）で中心化した z と、軌道上の到達可能 max|z|・厳密両側 p。"""
    nn = len(orb)
    k = np.arange(nn)
    msk = (k >= int(lo_frac * nn)) & (k <= int(hi_frac * nn))
    nul = orb[msk]
    mu = float(nul.mean()); sd = float(nul.std(ddof=1))
    if sd <= 0:
        return dict(z=0.0, zmax=0.0, p=1.0, sup=1, mu=mu, sd=sd)
    z = (float(orb[0]) - mu) / sd
    zn = (nul - mu) / sd
    # 到達可能 max|z|（軌道全体・観測点込み）= この セル が原理的に出し得る最大の z
    zfull = (orb - mu) / sd
    sc = max(1e-300, float(np.abs(orb).max()))
    sup = int(len(np.unique(np.round(orb / (sc * 1e-6)))))
    return dict(z=z, zmax=float(np.abs(zfull).max()), p=float((np.abs(zn) >= abs(z)).mean()),
                sup=sup, mu=mu, sd=sd, zn=zn)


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
    HEALTH = {"fft": [], "centre": [], "arm": []}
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
        cal = (TS[b + h] - ts_e) / 86400.0
        ins = ts_e < T_OOS
        cells = build_cells(ts_e, sg, sigrat, vix, gvz, dgs, down, pj, ins)
        # ---- プラセボ時刻族（H-REF93-D (4)）: 境界を 1/2/3 h ずらした [12,17) 相当の 4h/5h 窓
        hr = (ts_e % 86400) // 3600
        plac = []
        for sh in range(0, 12):
            a0 = (12 + sh) % 24; a1 = (17 + sh) % 24
            A = ((hr >= a0) & (hr < a1)) if a0 < a1 else ((hr >= a0) | (hr < a1))
            plac.append(("PLAC:%02d-%02d" % (a0, a1), A))
        rec = {}
        for tag, m, S in (("ins", ins, Sf), ("oos", ~ins, So)):
            idx = np.flatnonzero(m)
            yv = y[idx]; gfv = S / rr[idx]; tsv = ts_e[idx]; calv = cal[idx]
            _, inv = np.unique(tsv // 86400, return_inverse=True)
            inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            nn = len(yv); ey = float(yv.mean()); egf = float(gfv.mean())
            ZN = {}
            for cnm, A in (cells + plac):
                Ai = A[idx]
                if Ai.sum() < 5:
                    rec["%s|%s" % (cnm, tag)] = None
                    continue
                prevA = np.concatenate(([False], A[:-1]))[idx]
                fl = (Ai != prevA)
                arm = -2.0 * yv * Ai
                cost = gfv * fl
                dd = arm - cost
                pa = float(Ai.mean()); pflip = float(fl.mean())
                ecost = float(cost.mean())
                sd_ = se_day(dd, inv, nu); sa = se_day(arm, inv, nu)
                orb = orbit(yv, Ai.astype(np.float64))
                os_ = orb_stats(orb)
                HEALTH["centre"].append(abs(float(orb.mean()) - (-2.0 * pa * ey)))
                HEALTH["arm"].append(abs(float(orb[0]) - float(arm.mean())))
                kap = (float(gfv[fl].mean()) / egf) if fl.sum() > 0 else float("nan")
                o = dict(n=nn, pa=pa, pflip=pflip, ey=ey, eya=float(yv[Ai].mean()),
                         egf=egf, ecost=ecost, kappa=kap, rho=pflip / (2.0 * pa),
                         thr_exact=ecost / (2.0 * pa),
                         d=float(dd.mean()), se_d=sd_, arm=float(arm.mean()), se_arm=sa,
                         arm_dm=-2.0 * pa * (float(yv[Ai].mean()) - ey),
                         cal=float(calv.mean()),
                         z=os_["z"], zmax=os_["zmax"], p_exact=os_["p"], sup=os_["sup"],
                         nmu=os_["mu"], nsd=os_["sd"],
                         d_c2=float((arm - 2.0 * cost).mean()), d_c4=float((arm - 4.0 * cost).mean()))
                o["t_d"] = o["d"] / sd_ if sd_ > 0 else 0.0
                o["mde"] = MDE_K * sd_
                o["dmde"] = o["d"] / o["mde"] if o["mde"] > 0 else 0.0
                o["t_dm"] = o["arm_dm"] / sa if sa > 0 else 0.0
                rec["%s|%s" % (cnm, tag)] = o
                if cnm in [c[0] for c in cells]:
                    ZN[cnm] = os_.get("zn")
                del orb, os_
            # 暦整合 81 セル族床のため: 27 セルの z 軌道を (nn_excl,) で保存 → 粗格子に間引き
            if tag == "oos":
                names = [c[0] for c in cells if ZN.get(c[0]) is not None]
                M = np.vstack([ZN[c] for c in names])
                # 暦整合のため「シフト量 → 暦オフセット」の変換係数を記録
                step = float(np.median(np.diff(tsv))) if nn > 2 else 1.0
                g = np.linspace(0, M.shape[1] - 1, 2000).astype(np.int64)
                rec["_zorb27"] = [[round(float(x), 4) for x in r[g]] for r in M]
                rec["_zorb27_names"] = names
                rec["_step"] = step
                rec["_max27"] = [round(float(x), 4) for x in np.abs(M).max(axis=0)]
                del M
            del ZN
            gc.collect()
        # ---- H-REF93-D: 分割日を振る（c93 の argmax セル ＋ プラセボ族・コスト倍率つき）
        spl = {}
        for ynum, tsp in SPLITS:
            mo2 = ts_e >= tsp
            if mo2.sum() < 60:
                continue
            idx = np.flatnonzero(mo2)
            yv = y[idx]; gfv = So / rr[idx]; tsv = ts_e[idx]
            _, inv = np.unique(tsv // 86400, return_inverse=True)
            inv = inv.astype(np.int64); nu = int(inv.max()) + 1
            r2 = {}
            for cnm, A in (cells + plac):
                Ai = A[idx]
                if Ai.sum() < 5:
                    continue
                prevA = np.concatenate(([False], A[:-1]))[idx]
                fl = (Ai != prevA)
                arm = -2.0 * yv * Ai; cost = gfv * fl
                dd = arm - cost
                sd_ = se_day(dd, inv, nu)
                pa = float(Ai.mean())
                orb = orbit(yv, Ai.astype(np.float64)); os_ = orb_stats(orb)
                r2[cnm] = dict(n=len(yv), d=float(dd.mean()), t_d=float(dd.mean() / sd_) if sd_ > 0 else 0.0,
                               d_c2=float((arm - 2.0 * cost).mean()),
                               d_c4=float((arm - 4.0 * cost).mean()),
                               arm_dm=-2.0 * pa * (float(yv[Ai].mean()) - float(yv.mean())),
                               z=os_["z"], zmax=os_["zmax"], p_exact=os_["p"], sup=os_["sup"])
                del orb, os_
            spl[str(ynum)] = r2
        out[h] = dict(rec=rec, cellnames=[c[0] for c in cells],
                      placnames=[c[0] for c in plac], spl=spl)
        del y, sg, ts_e, px, rr, ins, cells, plac, b, sigrat, vix, gvz, dgs, down, pj, med, cal, hr
        gc.collect()
    # ---- 健全性: FFT を直接ループで照合（3 シフト）
    h = 288
    nb = (n - NROLL - 1) // h
    b = NROLL + np.arange(nb, dtype=np.int64) * h
    sg_all = SG[b]; ok = np.isfinite(sg_all) & (sg_all > 0)
    y_all = (CL[b + h] - CL[b]) / (sg_all * np.sqrt(h))
    k = np.flatnonzero(ok); b = b[k]; yv = y_all[k]
    Av = (np.arange(len(yv)) % 3 == 0).astype(np.float64)
    orb = orbit(yv, Av)
    for Lg in (1, 37, len(yv) // 2):
        direct = -2.0 * float(np.dot(Av, np.roll(yv, -Lg))) / len(yv)
        HEALTH["fft"].append(abs(direct - float(orb[Lg])))
    del TS, CL, SG
    gc.collect()
    with open(os.path.join(DAT, "refute_c93a_cells_%s.json" % nm), "w", encoding="utf-8") as f:
        json.dump(dict(st={str(k2): v for k2, v in out.items()},
                       health={k2: [float(x) for x in v] for k2, v in HEALTH.items()}), f)
    print("[refute_c93a worker %s] OK  %.1f s" % (nm, time.time() - T0))


if len(sys.argv) > 2 and sys.argv[1] == "worker":
    worker(sys.argv[2])
    raise SystemExit(0)

# ================================================================ report
ST = {}; HL = {}
for nm in NAMES:
    with open(os.path.join(DAT, "refute_c93a_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    ST[nm] = {int(k): v for k, v in o["st"].items()}
    HL[nm] = o["health"]
CN = ST[NAMES[0]][HS[0]]["cellnames"]
PN = ST[NAMES[0]][HS[0]]["placnames"]


def allcells(sym=None):
    r = []
    for nm in (NAMES if sym is None else (sym,)):
        for h in HS:
            for cn in CN:
                a = ST[nm][h]["rec"].get(cn + "|ins"); b = ST[nm][h]["rec"].get(cn + "|oos")
                if a and b and a["n"] >= 30:
                    r.append((nm, h, cn, a, b))
    return r


ALL = allcells()
say(u"# [反証 refute_c93a] cycle93 — 族帰無の軌道縮退・門の分解・弱信号の 4 条件")
say("")
say(u"生成: %s ／ 事前固定 = 本スクリプト docstring（走る前に固定・1 行も書き換えていない）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say(u"主判定の候補セル = **%d**（c93 / c93b と同じ事前条件: 在 n >= 30 ＆ 両腕 >= 5 本）" % len(ALL))
say("")

# ---------------------------------------------------------------- H0 健全性
say(u"## H0. 健全性（落ちたら私の実装の負け・先に出す）")
say("")
say(u"| 検査 | 要求 | XAU | US500 | US100 | 判定 |")
say("|---|---|---|---|---|---|")
for key, req, lab in (("fft", 1e-9, u"FFT 巡回相関 vs 直接ループ（3 シフト）"),
                      ("centre", 1e-12, u"軌道平均 == −2·P(A)·E[y]（全セル max\\|差\\|）"),
                      ("arm", 1e-9, u"orb[0] == 観測 arm（全セル max\\|差\\|）")):
    v = [max(HL[nm][key]) if HL[nm][key] else float("nan") for nm in NAMES]
    say("| %s | < %.0e | %.2e | %.2e | %.2e | %s |"
        % (lab, req, v[0], v[1], v[2], "OK" if max(v) < req else u"**NG**"))
say("")

# ---------------------------------------------------------------- H-REF93-B 正しい族床
say(u"## B. c93 の「81 セル族の床」は実は **max over 27 セル（1 地平）** だった")
say("")
say(u"c93b の実装は `_znullmax = max(|z|, axis=cells)` を **地平ごと（27 セル）** に取り、"
    u"それを 3 地平ぶん**連結**して 95% を読んでいた（c93b L163 / L291）。"
    u"連結は分布の混合であって max over 81 ではない。暦整合シフト（同じ暦オフセット δ を 3 地平に当てる）で引き直す。")
say("")
say(u"| 銘柄 | c93 が印字した床 | 27 セル族床（本レーン再現） | **暦整合 81 セル族床** | **差** | B-pred(>= +0.15) |")
say("|---|---|---|---|---|---|")
FL81 = {}
for nm in NAMES:
    m27 = np.concatenate([np.asarray(ST[nm][h]["rec"]["_max27"]) for h in HS])
    f27 = float(np.quantile(m27, 0.95))
    # 暦整合: 各地平の z 軌道を同じ暦オフセット δ に対応するシフトで評価
    Ms = {}; steps = {}
    for h in HS:
        Ms[h] = np.asarray(ST[nm][h]["rec"]["_zorb27"])     # (27, 2000) 粗格子
        steps[h] = ST[nm][h]["rec"]["_step"] * (ST[nm][h]["rec"]["_zorb27"] and 1.0)
    # 粗格子 2000 点は各地平の軌道全体を等間隔に覆う ⇒ 同じ「軌道の分数位置」= 同じ暦オフセット分数
    G = min(x.shape[1] for x in Ms.values())
    stack = np.vstack([np.abs(Ms[h][:, :G]) for h in HS])    # (81, G)
    f81 = float(np.quantile(stack.max(axis=0), 0.95))
    FL81[nm] = f81
    say("| %s | %.2f | %.2f | **%.2f** | **%+.2f** | %s |"
        % (nm, C93_FLOOR[nm], f27, f81, f81 - C93_FLOOR[nm],
           u"**成立**" if (f81 - C93_FLOOR[nm]) >= 0.15 else u"不成立"))
say("")

# ---------------------------------------------------------------- H-REF93-A 軌道縮退
say(u"## A【主】軌道縮退 — 「0/243 が通らなかった」は優位の不在か、検定の盲目か")
say("")
say(u"巡回シフトで到達できる A は軌道上の n 個だが、1_A が（準）周期的なら値は数個の原子に縮退する。"
    u"原子 S 個（等重み）なら **到達可能 max\\|z\\| <= √(S−1)**。"
    u"**軌道 max\\|z\\| < 族床 のセルは、どんな真の優位があっても絶対に棄却されない。**")
say("")
say(u"### A1. 条件付け族ごとの到達可能 max|z|（外窓・%d セル）" % len(ALL))
say("")
say(u"| 条件付け族 | セル数 | **軌道 max\\|z\\| 中位** | 最小 | 最大 | 軌道 support 中位 | **族床に届かないセル** |")
say("|---|---|---|---|---|---|---|")
FAMS = ((u"暦/時計 (DOW/HOUR/TOM)", CALFAM), (u"レジーム (SIG/VIX/GVZ/TR60)", REGFAM),
        (u"マクロ (DGS10d5)", ("DGS10d5",)), (u"イベント (JUMP)", ("JUMP",)))
A1MED = {}
for fam, labs in FAMS:
    r = [(nm, b) for nm, h, cn, a, b in ALL if cn.split(":")[0] in labs]
    if not r:
        continue
    zm = np.array([b["zmax"] for _, b in r]); sp = np.array([b["sup"] for _, b in r])
    blind = sum(1 for nm, b in r if b["zmax"] < FL81[nm])
    A1MED[labs[0]] = float(np.median(zm))
    say("| %s | %d | **%.2f** | %.2f | %.2f | %d | **%d / %d** |"
        % (fam, len(r), float(np.median(zm)), float(zm.min()), float(zm.max()),
           int(np.median(sp)), blind, len(r)))
say("")
blind_all = sum(1 for nm, h, cn, a, b in ALL if b["zmax"] < FL81[nm])
blind_c93 = sum(1 for nm, h, cn, a, b in ALL if b["zmax"] < C93_FLOOR[nm])
say(u"- **族全体で「原理的に棄却不能」なセル = %d / %d（%.0f%%）**（暦整合 81 セル床基準）／"
    u"c93 が使った床基準でも %d / %d。"
    % (blind_all, len(ALL), 100.0 * blind_all / len(ALL), blind_c93, len(ALL)))
say(u"- **A-pred1（暦/時計系の軌道 max\\|z\\| 中位 < 3.0）: %s**（実測 %.2f）"
    % (u"**的中**" if A1MED.get("DOW", 9) < 3.0 else u"外れ", A1MED.get("DOW", float("nan"))))
say("")
say(u"### A2【破壊条件】c93 の在 argmax 3 セル（§1-④ 逐語）は族床に届くのか")
say("")
say(u"| 銘柄 | c93 在 argmax セル | 外 z | **軌道 max\\|z\\|** | 暦整合族床 | **届く?** | 軌道 support | 厳密両側 p |")
say("|---|---|---|---|---|---|---|---|")
A2FAIL = 0
for nm in NAMES:
    h, cn = C93_ARGMAX[nm]
    b = ST[nm][h]["rec"].get(cn + "|oos")
    reach = b["zmax"] >= FL81[nm]
    A2FAIL += int(not reach)
    say("| %s | h=%d %s | %+.2f | **%.2f** | %.2f | **%s** | %d | %.3f |"
        % (nm, h, cn, b["z"], b["zmax"], FL81[nm], u"届く" if reach else u"**届かない**",
           b["sup"], b["p_exact"]))
say("")
say(u"**A2 の破壊判定（事前固定: 3 セル中 2 つ以上が「届かない」なら c93 ⑤/§5 は破壊）: %s**（届かない %d / 3）"
    % (u"**成立 ⇒ c93 破壊**" if A2FAIL >= 2 else (u"**不成立 ⇒ c93 生存**" if A2FAIL == 0 else u"**部分成立（1/3）**"),
       A2FAIL))
say("")
say(u"### A3. 「床の 75〜91% まで来た」の引き直し（c93 §5 の最も重大な反証の数字）")
say("")
say(u"| 銘柄 | c93 §5 の \\|z\\| | c93 の床 | c93 の比 | **本レーンの \\|z\\|** | **暦整合床** | **正しい比** | 厳密 p | 同セル 軌道 max\\|z\\| |")
say("|---|---|---|---|---|---|---|---|---|")
for nm, c93z in (("XAU", -2.31), ("US500", 2.74), ("US100", -2.57)):
    sub = [(h, cn, b) for n2, h, cn, a, b in ALL if n2 == nm]
    bb = max(sub, key=lambda r: abs(r[2]["z"]))
    say("| %s | %+.2f | %.2f | %.0f%% | **%+.2f** (h=%d %s) | **%.2f** | **%.0f%%** | %.3f | %.2f |"
        % (nm, c93z, C93_FLOOR[nm], 100.0 * abs(c93z) / C93_FLOOR[nm], bb[2]["z"], bb[0], bb[1],
           FL81[nm], 100.0 * abs(bb[2]["z"]) / FL81[nm], bb[2]["p_exact"], bb[2]["zmax"]))
say("")

# ---------------------------------------------------------------- H-REF93-C 門の分解
say(u"## C. 候補 276「門が安くなるのは持続（ρ）でだけ」— 第 2 の経路 κ")
say("")
say(u"**thr_exact/E[gf] = ρ · κ、κ ≡ E[gf \\| flip]/E[gf]**（検算を下表の最終列に出す）。"
    u"κ は「反転が起きる時点の局所ボラ水準」で、ρ とは独立に門を動かす。")
say("")
kap = np.array([b["kappa"] for *_, b in ALL])
chk = np.array([abs(b["thr_exact"] / b["egf"] - b["rho"] * b["kappa"]) for *_, b in ALL])
say(u"| 量 | 最小 | 5% | 中位 | 95% | 最大 |")
say("|---|---|---|---|---|---|")
for lab, v in ((u"**κ**", kap), (u"**\\|κ−1\\|**", np.abs(kap - 1.0)),
               (u"ρ", np.array([b["rho"] for *_, b in ALL])),
               (u"thr_exact/E[gf]", np.array([b["thr_exact"] / b["egf"] for *_, b in ALL]))):
    say("| %s | %.3f | %.3f | %.3f | %.3f | %.3f |"
        % (lab, float(v.min()), float(np.quantile(v, .05)), float(np.median(v)),
           float(np.quantile(v, .95)), float(v.max())))
say("")
say(u"- 恒等式検算 **thr_exact/E[gf] == ρ·κ**: 全 %d セルで max \\|差\\| = **%.2e**" % (len(ALL), float(chk.max())))
k95 = float(np.quantile(np.abs(kap - 1.0), 0.95))
say(u"- **C-pred（\\|κ−1\\| の 95%% 点 > 0.20）: %s**（実測 **%.3f**）⇒ 候補 276 の「**でだけ**」は %s。"
    % (u"**成立**" if k95 > 0.20 else u"不成立", k95,
       u"**破壊（ρ=1 でも門は κ で動く）**" if k95 > 0.20 else u"生存"))
iso = [(nm, h, cn, b) for nm, h, cn, a, b in ALL if b["rho"] > 0.95]
if iso:
    say(u"- **ρ > 0.95（c93 が「孤立 ⇒ thr = gf 厳密」と書いた領域）の %d セル**: thr_exact/E[gf] の"
        u"レンジ = **%.3f 〜 %.3f**（「厳密に gf」なら 1.000 のはず）。最も外れたセル = %s。"
        % (len(iso), min(b["thr_exact"] / b["egf"] for *_, b in iso),
           max(b["thr_exact"] / b["egf"] for *_, b in iso),
           max(iso, key=lambda r: abs(r[3]["thr_exact"] / r[3]["egf"] - 1.0))[0] + " h=" +
           str(max(iso, key=lambda r: abs(r[3]["thr_exact"] / r[3]["egf"] - 1.0))[1]) + " " +
           max(iso, key=lambda r: abs(r[3]["thr_exact"] / r[3]["egf"] - 1.0))[2]))
say("")

# ---------------------------------------------------------------- H-REF93-D 弱信号
say(u"## D【弱信号】US500 h=288 HOUR:12-17 — 4 条件すべてを要求")
say("")
sym, hh, cc = "US500", 288, "HOUR:12-17"
say(u"### D1. 分割日 5 本 × コスト倍率（c93 の外窓は 2021-01-01 のみ）")
say("")
say(u"| 分割（外 = 以降） | n | **d** | t_d | d(コスト×2) | d(コスト×4) | arm_dm | z | 厳密 p | 軌道 max\\|z\\| |")
say("|---|---|---|---|---|---|---|---|---|---|")
D1POS = 0; D1N = 0; D2OK = True
for ynum, _ in SPLITS:
    r = ST[sym][hh]["spl"].get(str(ynum), {}).get(cc)
    if not r:
        continue
    D1N += 1; D1POS += int(r["d"] > 0)
    if r["d_c2"] <= 0:
        D2OK = False
    say("| %d-01-01 | %d | **%+.5f** | %+.2f | %+.5f | %+.5f | %+.5f | %+.2f | %.3f | %.2f |"
        % (ynum, r["n"], r["d"], r["t_d"], r["d_c2"], r["d_c4"], r["arm_dm"], r["z"],
           r["p_exact"], r["zmax"]))
say("")
say(u"- **条件(1) 5 分割すべて d > 0: %s**（%d / %d）" % (u"**満たす**" if D1POS == D1N and D1N == 5 else u"**落ちる**", D1POS, D1N))
say(u"- **条件(2) コスト ×2 でも d > 0（全分割）: %s**" % (u"**満たす**" if D2OK else u"**落ちる**"))
bo = ST[sym][hh]["rec"][cc + "|oos"]
say(u"- **条件(3) 軌道の厳密両側 p <= 0.05（単セル・MC 誤差ゼロ）: %s**（p = **%.3f**・c93 の MC は 1000 draw）"
    % (u"**満たす**" if bo["p_exact"] <= 0.05 else u"**落ちる**", bo["p_exact"]))
say("")
say(u"### D2. プラセボ時刻族（境界を 1〜3 h ずらした 12 窓・外 2021-）— 本物なら 12-17 が最良のはず")
say("")
say(u"| 窓 | P(A) | ρ | **d** | t_d | z | 厳密 p | 軌道 max\\|z\\| |")
say("|---|---|---|---|---|---|---|---|")
PL = []
for pn in PN:
    o = ST[sym][hh]["rec"].get(pn + "|oos")
    if o:
        PL.append((pn, o))
PL.sort(key=lambda r: -abs(r[1]["z"]))
for pn, o in PL:
    mark = u" ★(= c93 のセルと同窓)" if pn == "PLAC:12-17" else ""
    say("| %s%s | %.3f | %.3f | **%+.5f** | %+.2f | %+.2f | %.3f | %.2f |"
        % (pn, mark, o["pa"], o["rho"], o["d"], o["t_d"], o["z"], o["p_exact"], o["zmax"]))
say("")
rank = 1 + sum(1 for pn, o in PL if abs(o["z"]) > abs(dict(PL)["PLAC:12-17"]["z"]))
say(u"- **条件(4) プラセボ 12 窓の中で \\|z\\| 最良: %s**（12-17 の順位 = **%d / %d**）"
    % (u"**満たす**" if rank == 1 else u"**落ちる**", rank, len(PL)))
say("")
DBRK = (D1POS == D1N == 5) and D2OK and (bo["p_exact"] <= 0.05) and (rank == 1)
say(u"**D の破壊判定（4 条件すべて必要）: %s**"
    % (u"**成立 ⇒ c93 の「標本の揺らぎ・登記しない」は破壊**" if DBRK
       else u"**不成立 ⇒ c93 の判断は正しい（弱信号は破壊された）**"))
say("")

# ---------------------------------------------------------------- H-REF93-E 暦長の内生化
say(u"## E. bar filter（Δclose != 0）による賭けの暦長の内生化")
say("")
say(u"| 銘柄 | h | SIG:lo の平均経過暦日 | SIG:mid | SIG:hi | **max/min** | E-pred(>1.3) |")
say("|---|---|---|---|---|---|---|")
EBRK = 0; EN = 0
for nm in NAMES:
    for h in HS:
        v = []
        for cn in ("SIG:lo", "SIG:mid", "SIG:hi"):
            o = ST[nm][h]["rec"].get(cn + "|oos")
            v.append(o["cal"] if o else float("nan"))
        if not np.all(np.isfinite(v)):
            continue
        EN += 1
        rt = max(v) / min(v)
        EBRK += int(rt > 1.3)
        say("| %s | %d | %.3f | %.3f | %.3f | **%.2f×** | %s |"
            % (nm, h, v[0], v[1], v[2], rt, u"**成立**" if rt > 1.3 else u"不成立"))
say("")
say(u"- **E-pred の成立 = %d / %d の (銘柄, h)**。⇒ %s"
    % (EBRK, EN, u"**「σ₁ 三分位」セルは部分的に「保有暦時間」セル（c93 の σ₁ 条件付けの解釈は混線）**"
       if EBRK >= EN / 2 else u"暦長の内生化は小さく、σ₁ 条件付けの解釈は保たれる"))
say("")

# ---------------------------------------------------------------- まとめ
say(u"## 総括（事前固定した破壊条件に対する判定のみ）")
say("")
say(u"| 仮説 | 破壊条件（事前固定） | 実測 | **判定** |")
say("|---|---|---|---|")
say(u"| **H-REF93-A（主）** | 在 argmax 3 セル中 2 つ以上が軌道 max\\|z\\| < 族床 | 届かない **%d / 3** | **%s** |"
    % (A2FAIL, u"**c93 ⑤/§5 破壊**" if A2FAIL >= 2 else (u"c93 生存" if A2FAIL == 0 else u"部分成立")))
say(u"| H-REF93-B | 暦整合 81 セル床 − c93 の床 >= +0.15 | %s | **%s** |"
    % (" / ".join("%s %+.2f" % (nm, FL81[nm] - C93_FLOOR[nm]) for nm in NAMES),
       u"**c93 の床は過小（数字は訂正要）**" if min(FL81[nm] - C93_FLOOR[nm] for nm in NAMES) >= 0.15
       else u"床のラベル誤りは数値的に小さい"))
say(u"| H-REF93-C | \\|κ−1\\| の 95%% 点 > 0.20 | **%.3f** | **%s** |"
    % (k95, u"**候補 276 の「でだけ」は破壊**" if k95 > 0.20 else u"候補 276 生存"))
say(u"| H-REF93-D | 弱信号が 4 条件すべてを満たす | (1)%s (2)%s (3)p=%.3f (4)順位%d | **%s** |"
    % (u"○" if D1POS == D1N == 5 else u"×", u"○" if D2OK else u"×", bo["p_exact"], rank,
       u"**c93 の判断を破壊**" if DBRK else u"**弱信号は破壊・c93 の判断は正しい**"))
say(u"| H-REF93-E | SIG セル間の暦長 max/min > 1.3 | %d / %d | **%s** |"
    % (EBRK, EN, u"**成立**" if EBRK >= EN / 2 else u"不成立"))
say("")
say(u"**PROMOTED.md は無変更**（憲章 9 条）。どの破壊も実運用に上げる方向には動かない。")
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
