# -*- coding: utf-8 -*-
"""
[研究 cycle89] 深化/市場横断 — barrier 連鎖の継続は「族の性質」か「金固有」か（1 bit だけ比べる）
=====================================================================================
出発点 = refute_c88 §9 の**推奨 1 つ**（逐語）:
  「§8 実験 1・2 を捨て、『族統計量 1 つの断面複製』に差し替える。登記すべき 1 つの量は
    max_w|t| とその巡回シフト FW p。これを US500/US100 の M5 で同じ 12 点格子に走らせる。
    事前固定すべき反証条件: 2 銘柄の FW p がともに > 0.05 なら『barrier 連鎖の継続は金固有』。
    ともに < 0.05 なら『族の性質』。水準も弾性も比べない。比べるのは族の棄却/非棄却という 1 bit だけ。」

■ 走る前に判明した設計上の障害（本サイクルで最初に書くこと）
  推奨は c88 と同じ **OHLC 接触バリア**（HI>=P+w / LO<=P-w）を前提にしているが、
  US500/US100 の npz は **close のみ**（DATA_MAP §6b・【needs cache: 米株 M5 OHLC npz】）。
  ⇒ 推奨をそのまま走らせることは**できない**。
  本サイクルの選択 = 「needs cache で終える」ではなく、**定義を 3 銘柄で揃える**:
    バリア = **終値の横断**（CL[j] >= P+w / CL[j] <= P-w）。金も同じ定義で測り、
    金では **OHLC 接触版も同窓で併走**させて「定義の差」を実測する（定義の橋）。
  これで断面は apples-to-apples になり、既存キャッシュだけで閉じる。

■ 事前固定（本 docstring が正本・実行前に findings へ同文を記載）
  族     : WDENSE = [6,8,10,12,14,16,20,24.1,28,32,40,48]（refute_c88d 逐語・選び直さない）
  統計量 : max_w |t|（t = m1 / 日クラスタ se・m1 = mean(y_t * y_{t-1})）
  帰無   : Y の巡回シフト NSHIFT=600 draw → max|t| の族分布 → FW p ＋ step-down 調整 p
  母数   : keep = (Δts==300) & (Δclose != 0) ／ 窓 2014-01-01 .. **2026-06-09**（US500 の終端に全銘柄を揃える）
           2014+ は §6b ㉒（米株 npz の夜間配信は 2014 年から・2012-13 は端点 stale）
  尺度   : ローリング σ₁ = 1.2533 * mean|Δclose|（直近 NROLL=2000 本・厳密に過去）／ hmax = 1440
  在/外  : 在 < 2021-01-01 ／ 外 >= 2021-01-01
  判定規則（走る前に固定・実測を見て変えない）:
    R1 US500 と US100 の FW p がともに <= 0.05                  → 「族の性質」（H89-A 支持）
    R2 ともに > 0.05 かつ 事前検出力 >= 0.50                     → 「金固有」
    R3 ともに > 0.05 かつ 事前検出力 <  0.50                     → **UNDECIDED**（c81 区分）＋必要 n を印字
    R4 片方だけ <= 0.05                                          → 混在・主張なし
    事前検出力 = 「金（終値横断・同窓）と同じ per-bet 効果 m1(w) を持つ」対立仮説の下で
                 その銘柄の se で FW 棄却する確率（帰無 draw に shift を足して算出）
  第 2 の量（1 自由度・先読みゼロ）: 在 argmax w → 外 t。>= 1.0 なら「w の選択は情報を持つ」
  定義の橋（金のみ）: 終値横断 vs OHLC 接触 の max_w|t| が 50% 以上違えば、
                      断面比較は「定義律速」とラベルして読む
  健全性（候補 231 の精神）: 金 OHLC・全窓（2010+・T_END 2026-07-01）の w=24.1 セルが
                      c88 の印字（n 2965 / m1 +0.04036 / t +2.21）を再現するかを印字
  私の予想（候補 150/238 に従い走る前に宣言）: 米株 2 銘柄の FW p は > 0.05 で、
                      かつ検出力が足りず **R3（UNDECIDED）** になる。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・発注なし・本番/プロップ不触。
"""
import os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data", "c89_barrier_family_crosssection_result.md")

HMAX = 1440
NROLL = 2000
NSHIFT = 600
RNG = np.random.default_rng(8901)
WDENSE = [6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 20.0, 24.1, 28.0, 32.0, 40.0, 48.0]

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())

T_BEG = epoch(2014, 1, 1)
T_END = epoch(2026, 6, 9)      # US500 npz の終端に全銘柄を揃える
T_OOS = epoch(2021, 1, 1)


# ---------------------------------------------------------------- 母数
def load_sym(name, ohlc=False):
    z = np.load(os.path.join(MAC, "%s.npz" % name))
    ts = z["ts"].astype(np.int64)
    cl = z["close"].astype(np.float64)
    hi = z["high"].astype(np.float64) if ohlc else cl
    lo = z["low"].astype(np.float64) if ohlc else cl
    keep = np.zeros(len(ts), dtype=bool)
    keep[1:] = (np.diff(ts) == 300) & (np.diff(cl) != 0.0)
    i = np.flatnonzero(keep)
    return ts[i], hi[i], lo[i], cl[i]


def sigma1(cl, nroll=NROLL):
    n = len(cl)
    cum = np.concatenate(([0.0], np.cumsum(np.abs(np.diff(cl)))))
    s = np.full(n, np.nan)
    k = np.arange(nroll, n)
    s[k] = 1.2533 * (cum[k] - cum[k - nroll]) / nroll
    return s


def chain(TS, HI, LO, CL, wvec, touch, hmax=HMAX, i0=NROLL):
    """touch=True: 高安接触バリア（c88）／False: 終値横断バリア（断面で揃える定義）"""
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
                    yv = -1.0; kd_ = 2           # 同一足 両側 = 保守側（c88 逐語）
                else:
                    yv = 1.0 if bu[t] else -1.0
                break
            j = ke
        if hit < 0:
            hit = end - 1; yv = (CL[hit] - P) / w; kd_ = 0
        ent[kc] = i; ext[kc] = hit; yy[kc] = yv; kd[kc] = kd_; kc += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:kc], ext[:kc], yy[:kc], kd[:kc]


def cellof(D, wsig, touch, t_end):
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    TSE = TS[ENT]
    s = TSE < t_end
    Y, KD, TSE = Y[s], KD[s], TSE[s]
    x = Y[1:] * Y[:-1]
    tt = TSE[1:]
    day = tt // 86400
    u, inv = np.unique(day, return_inverse=True)
    nu = len(u)
    se = se_day(x, inv, nu)
    o = dict(w=wsig, Y=Y, x=x, inv=inv, nu=nu, tse=tt, n=len(x), ndays=nu,
             m=float(x.mean()), se=se, time_rate=float((KD == 0).mean()),
             hold=float(np.mean(EXT[s] - ENT[s])))
    o["t"] = o["m"] / se if se > 0 else 0.0
    for nm, mk in (("is", tt < T_OOS), ("os", tt >= T_OOS)):
        xx = x[mk]
        if len(xx) < 40:
            o[nm] = None; continue
        uu, ii = np.unique(day[mk], return_inverse=True)
        s2 = se_day(xx, ii, len(uu))
        o[nm] = dict(n=len(xx), m=float(xx.mean()), se=s2,
                     t=float(xx.mean() / s2) if s2 > 0 else 0.0)
    return o


def se_day(x, inv, nu):
    s = np.bincount(inv, weights=x - x.mean(), minlength=nu)
    return float(np.sqrt((s ** 2).sum()) / len(x))


def null_family(C, wlist, nshift=NSHIFT):
    """Y の巡回シフト → 各 w の帰無 t 分布（退化オフセット除外・候補 201）"""
    TN = {}
    for w in wlist:
        c = C[w]; Y = c["Y"]; inv = c["inv"]; nu = c["nu"]
        arr = np.empty(nshift)
        for q in range(nshift):
            off = int(RNG.integers(3, len(Y) - 3))
            xs = Y[1:] * np.roll(Y, off)[:-1]
            se = se_day(xs, inv, nu)
            arr[q] = xs.mean() / se if se > 0 else 0.0
        TN[w] = arr
    return TN


def fw_report(C, TN, wlist, tag):
    obs = {w: abs(C[w]["t"]) for w in wlist}
    M = np.column_stack([TN[w] for w in wlist])
    MAXT = np.max(np.abs(M), axis=1)
    wmax = max(wlist, key=lambda w: obs[w])
    fwp = float((MAXT >= obs[wmax]).mean())
    order = sorted(wlist, key=lambda w: -obs[w])
    rem = list(order); prev = 0.0; ADJ = {}
    for w in order:
        mx = np.max(np.abs(np.column_stack([TN[k] for k in rem])), axis=1)
        praw = float((np.abs(TN[w]) >= obs[w]).mean())
        padj = max(prev, float((mx >= obs[w]).mean())); prev = padj
        ADJ[w] = (praw, padj); rem.remove(w)
    return dict(tag=tag, obs=obs, wmax=wmax, maxt=obs[wmax], fwp=fwp,
                floor=float(np.percentile(MAXT, 95)), nullmean=float(MAXT.mean()),
                ADJ=ADJ, MAXT=MAXT, TN=TN)


def power_fw(TN, wlist, shift, floor):
    """対立仮説（各 w に shift[w] の t だけ平行移動）の下で FW 棄却する確率"""
    M = np.column_stack([TN[w] + shift[w] for w in wlist])
    return float((np.max(np.abs(M), axis=1) >= floor).mean())


# ================================================================ run
say("# [研究 cycle89] barrier 連鎖の継続は族の性質か金固有か — 1 bit の断面複製")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（実行前に findings へ同文）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 設計上の障害と選択（走る前の記録）")
say("")
say("refute_c88 §9 の推奨は c88 と同じ **OHLC 接触バリア**を前提にするが、**US500/US100 の npz は close のみ**")
say("（DATA_MAP §6b・【needs cache: 米株 M5 OHLC npz】）⇒ 推奨をそのまま走らせることは**できない**。")
say("本サイクルは **バリア定義を終値横断に揃えて 3 銘柄で統一**し、金では OHLC 接触版も同窓で併走させて")
say("「定義の差」を実測する。これで断面は apples-to-apples になり、既存キャッシュだけで閉じる。")
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D = {}
say("## 1. 母数（銘柄別・共通窓 2014-01-01 .. 2026-06-09）")
say("")
say("| 銘柄 | npz 全本 | 有効本（Δts=300 ∧ Δclose≠0） | 窓内 有効本 | 窓内/金 | 中位価格 | mean\\|Δclose\\| |")
say("|---|---|---|---|---|---|---|")
nref = None
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    ntot = len(np.load(os.path.join(MAC, "%s.npz" % fn))["ts"])
    m = (ts >= T_BEG) & (ts < T_END)
    # 窓を切ってから σ₁（窓頭 2000 本は NaN で自動的に落ちる＝先読みゼロ）
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    SIG = sigma1(CL)
    D[nm] = (TS, HI, LO, CL, SIG)
    if nref is None:
        nref = len(CL)
    say("| %s | %d | %d | **%d** | %.3f | %.1f | %.5f |"
        % (nm, ntot, len(ts), len(CL), len(CL) / nref, float(np.median(CL)),
           float(np.mean(np.abs(np.diff(CL))))))
say("")
say("- 窓の終端を **2026-06-09**（US500 npz の終端）に揃えたので、n の差は配信の穴と stale だけに由来する。")
say("- σ₁ は**窓を切った後**のローリング（窓頭 %d 本は NaN → 建玉しない）＝ 窓外情報の混入ゼロ。" % NROLL)
say("")

# --------------------------------------------------- 健全性: c88 再現
say("## 2. 健全性（候補 231）: 金 OHLC・c88 の全窓で w/σ₁=24.1 を再現するか")
say("")
tsg, hig, log_, clg = load_sym("XAU_m5_ohlc", ohlc=True)
Dfull = (tsg, hig, log_, clg, sigma1(clg))
rep = cellof(Dfull, 24.1, True, epoch(2026, 7, 1))
say("| 量 | c88 の印字 | 本サイクル | 一致 |")
say("|---|---|---|---|")
say("| n（連続ペア） | 2965 | **%d** | %s |" % (rep["n"], "はい" if rep["n"] == 2965 else "**いいえ**"))
say("| m1 | +0.04036 | **%+.5f** | %s |" % (rep["m"], "はい" if abs(rep["m"] - 0.04036) < 2e-4 else "**いいえ**"))
say("| t | +2.21 | **%+.2f** | %s |" % (rep["t"], "はい" if abs(rep["t"] - 2.21) < 0.05 else "**いいえ**"))
say("")

# --------------------------------------------------- 主表
RES = {}
say("## 3. 12 点格子（終値横断バリア・3 銘柄で同一定義・共通窓）")
say("")
say("| w/σ₁ | XAU n | XAU t | US500 n | US500 t | US100 n | US100 t |")
say("|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    RES[nm] = {w: cellof(D[nm], w, False, T_END) for w in WDENSE}
for w in WDENSE:
    say("| %.1f | %d | %+.2f | %d | %+.2f | %d | %+.2f |"
        % (w, RES["XAU"][w]["n"], RES["XAU"][w]["t"],
           RES["US500"][w]["n"], RES["US500"][w]["t"],
           RES["US100"][w]["n"], RES["US100"][w]["t"]))
say("")
say("| w/σ₁ | XAU m1 | US500 m1 | US100 m1 | XAU TIME率 | US500 TIME率 | US100 TIME率 |")
say("|---|---|---|---|---|---|---|")
for w in WDENSE:
    say("| %.1f | %+.5f | %+.5f | %+.5f | %.1f%% | %.1f%% | %.1f%% |"
        % (w, RES["XAU"][w]["m"], RES["US500"][w]["m"], RES["US100"][w]["m"],
           100 * RES["XAU"][w]["time_rate"], 100 * RES["US500"][w]["time_rate"],
           100 * RES["US100"][w]["time_rate"]))
say("")

# --------------------------------------------------- 定義の橋（金）
say("## 4. 定義の橋（金のみ・同窓で 終値横断 vs OHLC 接触）")
say("")
GT = {w: cellof(D["XAU"], w, True, T_END) for w in WDENSE}
say("| w/σ₁ | 終値横断 n | 終値横断 t | OHLC 接触 n | OHLC 接触 t | n 比 | 平均 hold 本（終値/OHLC） |")
say("|---|---|---|---|---|---|---|")
for w in WDENSE:
    a = RES["XAU"][w]; b = GT[w]
    say("| %.1f | %d | %+.2f | %d | %+.2f | %.2f | %.0f / %.0f |"
        % (w, a["n"], a["t"], b["n"], b["t"], a["n"] / max(b["n"], 1), a["hold"], b["hold"]))
say("")

# --------------------------------------------------- 帰無（族）
say("## 5. 族の多重性（巡回シフト帰無 %d draw・退化オフセット除外）" % NSHIFT)
say("")
F = {}
for nm in ("XAU", "US500", "US100"):
    F[nm] = fw_report(RES[nm], null_family(RES[nm], WDENSE), WDENSE, nm)
FG = fw_report(GT, null_family(GT, WDENSE), WDENSE, "XAU_touch")
say("| 系列 | max_w\\|t\\| | その w | 帰無 max の平均 | **帰無 95 分位（床）** | **FW p** | 調整 p<0.05 のセル |")
say("|---|---|---|---|---|---|---|")
for k, r in list(F.items()) + [("XAU（OHLC 接触・参照）", FG)]:
    ns = sum(1 for w in WDENSE if r["ADJ"][w][1] < 0.05)
    say("| %s | **%.2f** | %.1f | %.2f | **%.2f** | **%.3f** | %d / %d |"
        % (k, r["maxt"], r["wmax"], r["nullmean"], r["floor"], r["fwp"], ns, len(WDENSE)))
say("")
for nm in ("US500", "US100"):
    r = F[nm]
    say("- %s の step-down 調整 p（降順 上位 4）: %s" % (nm, " / ".join(
        "w %.1f: %.3f" % (w, r["ADJ"][w][1]) for w in sorted(WDENSE, key=lambda x: -r["obs"][x])[:4])))
say("")

# --------------------------------------------------- 事前検出力（判定の前に印字）
say("## 6. ★判定の前に: 事前検出力（候補 200/238）")
say("")
say("対立仮説 = 「この銘柄も**金（終値横断・同窓）と同じ per-bet 効果 m1(w)**を持つ」。")
say("その銘柄の se(w) で t の平行移動 shift(w) = m1_XAU(w)/se_sym(w) を作り、帰無 draw に足して FW 棄却率を見る。")
say("")
say("| 銘柄 | Σ|shift| の最大 w | 最大 shift | 期待 max\\|t\\|（中位） | 床 | **検出力** |")
say("|---|---|---|---|---|---|---|")
POW = {}
for nm in ("US500", "US100", "XAU"):
    sh = {w: RES["XAU"][w]["m"] / RES[nm][w]["se"] if RES[nm][w]["se"] > 0 else 0.0 for w in WDENSE}
    r = F[nm]
    p = power_fw(r["TN"], WDENSE, sh, r["floor"])
    POW[nm] = p
    M = np.column_stack([r["TN"][w] + sh[w] for w in WDENSE])
    wbig = max(WDENSE, key=lambda w: abs(sh[w]))
    say("| %s | %.1f | %+.2f | %.2f | %.2f | **%.3f** |"
        % (nm, wbig, sh[wbig], float(np.median(np.max(np.abs(M), axis=1))), r["floor"], p))
say("")
say("（XAU 行は「自分自身の効果で自分を検定する」ので検出力の上限 = 健全性チェック）")
say("")
say("必要 n（金と同じ効果で FW 棄却を期待値的に通すのに要る倍率・床/期待 max の 2 乗）:")
for nm in ("US500", "US100"):
    sh = {w: RES["XAU"][w]["m"] / RES[nm][w]["se"] if RES[nm][w]["se"] > 0 else 0.0 for w in WDENSE}
    r = F[nm]
    M = np.column_stack([r["TN"][w] + sh[w] for w in WDENSE])
    em = float(np.median(np.max(np.abs(M), axis=1)))
    say("- %s: 期待 max\\|t\\| %.2f vs 床 %.2f → 必要倍率 **%.2f×**（= %.1f 年相当の窓）"
        % (nm, em, r["floor"], (r["floor"] / em) ** 2, 12.4 * (r["floor"] / em) ** 2))
say("")

# --------------------------------------------------- 第 2 の量（真 OOS）
say("## 7. 第 2 の量（1 自由度・先読みゼロ）: 在 argmax w → 外 t")
say("")
say("| 銘柄 | 在 argmax w | 在 t | **外 t** | 外 m1 | 外 n | 外の argmax w | 判定（>=1.0） |")
say("|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    cand = [w for w in WDENSE if RES[nm][w]["is"] and RES[nm][w]["os"]]
    if not cand:
        say("| %s | — | — | — | — | — | — | 標本不足 |" % nm); continue
    wi = max(cand, key=lambda w: RES[nm][w]["is"]["t"])
    wo = max(cand, key=lambda w: RES[nm][w]["os"]["t"])
    b = RES[nm][wi]["os"]
    say("| %s | %.1f | %+.2f | **%+.2f** | %+.5f | %d | %.1f | %s |"
        % (nm, wi, RES[nm][wi]["is"]["t"], b["t"], b["m"], b["n"], wo,
           "**情報あり**" if b["t"] >= 1.0 else "雑音"))
say("")
say("| 銘柄 | 在 t と 外 t の格子相関 | 符号一致セル |")
say("|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    cand = [w for w in WDENSE if RES[nm][w]["is"] and RES[nm][w]["os"]]
    if len(cand) < 3:
        continue
    a = [RES[nm][w]["is"]["t"] for w in cand]; b = [RES[nm][w]["os"]["t"] for w in cand]
    agree = sum(1 for w in cand if np.sign(RES[nm][w]["is"]["m"]) == np.sign(RES[nm][w]["os"]["m"]))
    say("| %s | %+.2f | %d / %d |" % (nm, np.corrcoef(a, b)[0, 1], agree, len(cand)))
say("")
say("（格子は入れ子標本なので k/k を 2^-k で読んではならない＝候補 240 の自己適用・refute_c88 §7）")
say("")

# --------------------------------------------------- 判定
say("## 8. 事前固定した規則の機械的な当てはめ")
say("")
p5, p1 = F["US500"]["fwp"], F["US100"]["fwp"]
pw = min(POW["US500"], POW["US100"])
if p5 <= 0.05 and p1 <= 0.05:
    verd = "R1 → **族の性質**（H89-A 支持）"
elif p5 > 0.05 and p1 > 0.05 and pw >= 0.50:
    verd = "R2 → **金固有**"
elif p5 > 0.05 and p1 > 0.05:
    verd = "R3 → **UNDECIDED（判定不能・検出力不足）**"
else:
    verd = "R4 → **混在・主張なし**"
say("| 規則 | 条件 | 実測 | 当てはまる |")
say("|---|---|---|---|")
say("| R1 | 両方 FW p <= 0.05 | %.3f / %.3f | %s |" % (p5, p1, p5 <= 0.05 and p1 <= 0.05))
say("| R2 | 両方 > 0.05 かつ 検出力 >= 0.50 | 検出力 min %.3f | %s |" % (pw, p5 > 0.05 and p1 > 0.05 and pw >= 0.50))
say("| R3 | 両方 > 0.05 かつ 検出力 < 0.50 | — | %s |" % (p5 > 0.05 and p1 > 0.05 and pw < 0.50))
say("| R4 | 片方だけ <= 0.05 | — | %s |" % ((p5 <= 0.05) != (p1 <= 0.05)))
say("")
say("### 判定 = %s" % verd)
say("")
gapr = FG["maxt"] / max(F["XAU"]["maxt"], 1e-9)
say("定義の橋: 金の max_w|t| は 終値横断 **%.2f** vs OHLC 接触 **%.2f**（比 %.2f）→ %s"
    % (F["XAU"]["maxt"], FG["maxt"], gapr,
       "**定義律速（50% 超の差）＝ 断面の読みはこのラベル付きで**" if abs(gapr - 1) > 0.5 else "定義差は 50% 未満＝断面比較は定義に律速されない"))
say("")
say("予想の的中（候補 150）: 私の走る前の予想は「米株 2 銘柄 FW p > 0.05 かつ検出力不足 → R3」。")
say("実測 = FW p %.3f / %.3f・検出力 min %.3f → **%s**"
    % (p5, p1, pw, "的中" if (p5 > 0.05 and p1 > 0.05 and pw < 0.50) else "**外れ**"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
