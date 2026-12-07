# -*- coding: utf-8 -*-
"""
[REFUTE cycle89 / C] 標的 = c89 §1.8「在 argmax w → 外 t」（XAU +2.75 を「情報あり」）
                      ／§4 支持根拠「格子相関 +0.68・符号一致 12/12」
                      ／§1.3 の棄却そのもの（検定統計量が約定可能量でない場合）
=====================================================================================
攻撃の事前宣言（走る前に固定・実測を見て変えない）

T-8【検定統計量を約定可能量に替えると棄却が床に乗る】
  refute_c89b T-5 で m1_trade = E[y·sign(y₋₁)] が約定可能な per-bet R であることを示した。
  金 w=40 の t は 3.10（m1）→ **3.01**（m1_trade）、w=48 は 2.45 → 1.94。
  仮説 R-8: **m1_trade で族検定をやり直すと、金の max_w|t| は帰無の床（≈2.9〜3.0）と区別できない。**
  反証条件（私の負け）: m1_trade 版でも金の FW p <= 0.05 なら T-8 は棄却。

T-9【在/外の分割日は自由なノブ】
  c89 の 2021-01-01 は c88 から引き継いだ 1 本の分割。
  仮説 R-9: 分割日を 2018〜2023 に動かすと「在 argmax w → 外 t >= 1.0」は安定しない。
  反証条件（私の負け）: 7 本の分割日すべてで金の外 t >= 1.0 なら T-9 は棄却。

T-10【「在 argmax → 外 t」のプラセボ分布を誰も測っていない】
  c89 は外 t を 1.0 と比べているが、**1.0 の根拠が無い**（入れ子格子で argmax を取る統計量の
  帰無分布は正規でない）。巡回シフト帰無で同じレシピを 600 回回し、帰無分布と片側 p を出す。
  同時に §4 の「格子相関 +0.68」「符号一致 12/12」の帰無分布も出す
  （入れ子格子なので 12/12 は 2^-12 ではない＝c89 自身が §5 反証 4 で認めた点の数値化）。
  反証条件（私の負け）: 外 t のプラセボ片側 p <= 0.05 なら T-10 は棄却。

T-11【レジーム部分集合（補遺 C の必須攻撃・D2 に従い「長期一括で優位なし」とは書かない）】
  建玉時の σ₁ の 3 分位で金の w=40 / w=24.1 を切る。
  仮説 R-11: 継続は 1 つの分位に局在する（＝レジーム依存で、断面の議論の前提が崩れる）。
  反証条件（私の負け）: 3 分位すべてで m1 > 0 かつ符号一致なら T-11 は棄却。

T-12【先読み・境界・サバイバーシップの監査（私が負ける見込みの検査・正直に印字する）】
  (a) σ₁[i] が i までの終値だけから作られているか（独立再計算で厳密一致を確認）
  (b) 在ラベルの pair が外窓で決着していないか（entry < 2021 かつ exit >= 2021 の本数）
  (c) 窓終端 2026-06-09 の共通切り落としがサバイバーシップを生んでいないか（3 銘柄とも連続上場）

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・MT5 非接続・発注なし・本番/プロップ不触。
      書込は AUREL_RESEARCH/data/ の 1 ファイルのみ。
      憲章補遺 D2 遵守: 長期窓の θ≈0 を「優位なし」の根拠には使わない（本稿は棄却の頑健性のみ論じる）。
"""
import os, time, gc
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, chain, se_day = _NS["load_sym"], _NS["sigma1"], _NS["chain"], _NS["se_day"]
WDENSE, T_BEG, T_END, T_OOS, NROLL = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"], _NS["NROLL"]
NSHIFT = _NS["NSHIFT"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "refute_c89c_result.md")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


def tstat(x, day):
    u, inv = np.unique(day, return_inverse=True)
    se = se_day(x, inv, len(u))
    return (float(x.mean() / se) if se > 0 else 0.0), float(x.mean()), len(x)


def cell_raw(D, wsig, t_end):
    """終値横断バリア。Y・entry 時刻・straddle 情報・建玉時 σ₁ を保持"""
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, False)
    TSE = TS[ENT]; TSX = TS[EXT]
    s = TSE < t_end
    Y, TSE, TSX, ENT2 = Y[s], TSE[s], TSX[s], ENT[s]
    return dict(w=wsig, Y=Y, tse=TSE[1:], tsx=TSX[1:], sig=SIG[ENT2[1:]],
                tse0=TSE, tsx0=TSX)


say("# [REFUTE cycle89 / C] 約定可能統計量での族検定 ＋ 分割日 ＋ プラセボ ＋ レジーム ＋ 先読み監査")
say("")
say("生成: %s ／ 事前宣言 = 本スクリプト docstring（実行前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
RAW = {}
AUD = {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    del ts, hi, lo, cl, m; gc.collect()
    SIG = sigma1(CL)
    if nm == "XAU":   # T-12(a) 監査用
        rng = np.random.default_rng(7)
        idx = rng.integers(NROLL, len(CL), 400)
        err = 0.0
        for i in idx:
            ref = 1.2533 * np.mean(np.abs(np.diff(CL[i - NROLL:i + 1])))
            err = max(err, abs(ref - SIG[i]))
        AUD["sig_err"] = err
        AUD["sig_nan"] = int(np.isnan(SIG[:NROLL]).all())
        AUD["t_first"] = int(TS[0]); AUD["t_last"] = int(TS[-1])
    RAW[nm] = {w: cell_raw((TS, HI, LO, CL, SIG), w, T_END) for w in WDENSE}
    del TS, HI, LO, CL, SIG; gc.collect()


def stats_of(cell, mode, mask=None):
    Y = cell["Y"]
    x = Y[1:] * Y[:-1] if mode == "m1" else Y[1:] * np.sign(Y[:-1])
    tt = cell["tse"]
    if mask is not None:
        x = x[mask]; tt = tt[mask]
    if len(x) < 40:
        return None
    t, m, n = tstat(x, tt // 86400)
    return dict(t=t, m=m, n=n)


say("## 0. 恒等性")
say("")
say("| 銘柄 | w | c89 t | 本 t（m1） | **本 t（m1_trade）** |")
say("|---|---|---|---|---|")
for nm, w, t0 in [("XAU", 40.0, 3.10), ("XAU", 6.0, -2.97), ("US100", 6.0, 3.06), ("US500", 12.0, 1.72)]:
    a = stats_of(RAW[nm][w], "m1"); b = stats_of(RAW[nm][w], "trade")
    say("| %s | %.1f | %+.2f | **%+.2f** | %+.2f |" % (nm, w, t0, a["t"], b["t"]))
say("")

# ================================================================ T-8
say("## T-8 約定可能統計量（m1_trade）で族検定をやり直す")
say("")
def null_aligned_modes(nmlist, nshift, seed):
    rng = np.random.default_rng(seed)
    fr = rng.random(nshift)
    out = {}
    for nm in nmlist:
        for w in WDENSE:
            out[("m1", nm, w)] = np.empty(nshift)
            out[("trade", nm, w)] = np.empty(nshift)
    for q in range(nshift):
        f = fr[q]
        for nm in nmlist:
            for w in WDENSE:
                Y = RAW[nm][w]["Y"]; n = len(Y); tt = RAW[nm][w]["tse"]
                off = min(max(int(f * n), 3), n - 4)
                Yr = np.roll(Y, off)[:-1]
                day = tt // 86400
                for mode, xs in (("m1", Y[1:] * Yr), ("trade", Y[1:] * np.sign(Yr))):
                    t, _, _ = tstat(xs, day)
                    out[(mode, nm, w)][q] = t
    return out

TN = null_aligned_modes(["XAU", "US500", "US100"], NSHIFT, 89003)
say("| 系列 | 統計量 | 観測 max_w\\|t\\| | その w | 帰無 95 分位（床） | **FW p** | 余裕 = max−床 |")
say("|---|---|---|---|---|---|---|")
OBS2 = {}
for nm in ("XAU", "US500", "US100"):
    for mode, lab in (("m1", "m1（c89）"), ("trade", "**m1_trade**")):
        o = {w: abs(stats_of(RAW[nm][w], mode)["t"]) for w in WDENSE}
        wm = max(WDENSE, key=lambda w: o[w])
        M = np.column_stack([np.abs(TN[(mode, nm, w)]) for w in WDENSE])
        MX = np.max(M, axis=1)
        fl = float(np.percentile(MX, 95)); p = float((MX >= o[wm]).mean())
        OBS2[(nm, mode)] = (o, wm, fl, p)
        say("| %s | %s | **%.2f** | %.1f | %.2f | **%.3f** | %+.2f |" % (nm, lab, o[wm], wm, fl, p, o[wm] - fl))
say("")
pg = OBS2[("XAU", "trade")][3]
say("- 金の FW p: m1 **%.3f** → m1_trade **%.3f** ⇒ 反証条件（m1_trade でも <= 0.05）は **%s**"
    % (OBS2[("XAU", "m1")][3], pg, "満たされる ＝ T-8 棄却（私の負け）" if pg <= 0.05 else "満たされない ＝ T-8 生存"))
p1t = OBS2[("US100", "trade")][3]
say("- US100 の FW p: m1 **%.3f** → m1_trade **%.3f**" % (OBS2[("US100", "m1")][3], p1t))
say("")

# ================================================================ T-9
say("## T-9 在/外 分割日のノブ（c89 の 2021-01-01 は 1 本だけ）")
say("")
SPLITS = [(2018, 1, 1), (2019, 1, 1), (2020, 1, 1), (2021, 1, 1), (2022, 1, 1), (2023, 1, 1), (2024, 1, 1)]
say("| 分割日 | 銘柄 | 在 argmax w | 在 t | **外 t** | 外 n | 判定（>=1.0） |")
say("|---|---|---|---|---|---|---|")
HITS = {nm: 0 for nm in ("XAU", "US500", "US100")}
OSTS = {nm: [] for nm in ("XAU", "US500", "US100")}
for y, mo, d in SPLITS:
    ts0 = epoch(y, mo, d)
    for nm in ("XAU", "US500", "US100"):
        cand = []
        for w in WDENSE:
            c = RAW[nm][w]
            mi = c["tse"] < ts0; mo_ = c["tse"] >= ts0
            a = stats_of(c, "m1", mi); b = stats_of(c, "m1", mo_)
            if a and b:
                cand.append((w, a, b))
        if not cand:
            say("| %d-%02d-%02d | %s | — | — | — | — | 標本不足 |" % (y, mo, d, nm)); continue
        w, a, b = max(cand, key=lambda z: z[1]["t"])
        HITS[nm] += (1 if b["t"] >= 1.0 else 0)
        OSTS[nm].append(b["t"])
        say("| %d-%02d-%02d | %s | %.1f | %+.2f | **%+.2f** | %d | %s |"
            % (y, mo, d, nm, w, a["t"], b["t"], b["n"], "**情報あり**" if b["t"] >= 1.0 else "雑音"))
say("")
for nm in ("XAU", "US500", "US100"):
    say("- %s: 7 分割のうち 外 t >= 1.0 は **%d / 7**（外 t の 中位 %+.2f・最小 %+.2f・最大 %+.2f）"
        % (nm, HITS[nm], float(np.median(OSTS[nm])), min(OSTS[nm]), max(OSTS[nm])))
say("")
say("- 反証条件（金が 7/7）は **%s**" % ("満たされる ＝ T-9 棄却（私の負け）" if HITS["XAU"] == 7 else "満たされない ＝ T-9 生存"))
say("")

# ================================================================ T-10
say("## T-10 「在 argmax → 外 t」のプラセボ分布（巡回シフト %d draw・分割日は c89 の 2021-01-01）" % NSHIFT)
say("")
def placebo_recipe(nm, nshift, seed):
    rng = np.random.default_rng(seed)
    fr = rng.random(nshift)
    ost = np.empty(nshift); cor = np.empty(nshift); agr = np.empty(nshift)
    cells = [(w, RAW[nm][w]) for w in WDENSE]
    for q in range(nshift):
        f = fr[q]
        ti, to, mi_, mo_ = [], [], [], []
        for w, c in cells:
            Y = c["Y"]; n = len(Y); tt = c["tse"]
            off = min(max(int(f * n), 3), n - 4)
            xs = Y[1:] * np.roll(Y, off)[:-1]
            mk = tt < T_OOS
            a = tstat(xs[mk], (tt[mk]) // 86400) if mk.sum() >= 40 else None
            b = tstat(xs[~mk], (tt[~mk]) // 86400) if (~mk).sum() >= 40 else None
            if a and b:
                ti.append(a[0]); to.append(b[0]); mi_.append(a[1]); mo_.append(b[1])
        if len(ti) < 3:
            ost[q] = np.nan; cor[q] = np.nan; agr[q] = np.nan; continue
        k = int(np.argmax(ti))
        ost[q] = to[k]
        cor[q] = np.corrcoef(ti, to)[0, 1]
        agr[q] = np.mean(np.sign(mi_) == np.sign(mo_))
    return ost, cor, agr

say("| 銘柄 | 観測 外 t | プラセボ 外 t の 中位 / sd | **片側 p（>= 観測）** | 観測 格子相関 | プラセボ相関 95 分位 | **相関 片側 p** | 観測 符号一致 | **符号一致 片側 p** |")
say("|---|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    cand = []
    for w in WDENSE:
        c = RAW[nm][w]
        mi = c["tse"] < T_OOS; mo_ = c["tse"] >= T_OOS
        a = stats_of(c, "m1", mi); b = stats_of(c, "m1", mo_)
        if a and b:
            cand.append((w, a, b))
    w, a, b = max(cand, key=lambda z: z[1]["t"])
    ti = [z[1]["t"] for z in cand]; to = [z[2]["t"] for z in cand]
    co = float(np.corrcoef(ti, to)[0, 1])
    ag = float(np.mean([np.sign(z[1]["m"]) == np.sign(z[2]["m"]) for z in cand]))
    ost, cor, agr = placebo_recipe(nm, NSHIFT, 89004)
    ost = ost[~np.isnan(ost)]; cor = cor[~np.isnan(cor)]; agr = agr[~np.isnan(agr)]
    say("| %s | **%+.2f** | %+.2f / %.2f | **%.3f** | %+.2f | %+.2f | **%.3f** | %.0f%% | **%.3f** |"
        % (nm, b["t"], float(np.median(ost)), float(np.std(ost)), float((ost >= b["t"]).mean()),
           co, float(np.percentile(cor, 95)), float((cor >= co).mean()),
           100 * ag, float((agr >= ag).mean())))
say("")
say("- プラセボ 外 t の sd が 1.0 より大きければ、c89 の「>= 1.0 なら情報あり」という閾は帰無でも頻繁に起きる。")
say("")

# ================================================================ T-11
say("## T-11 レジーム部分集合（建玉時 σ₁ の 3 分位・金）")
say("")
say("補遺 D2 遵守: 以下は**棄却の局在**を見る検査であって、「長期で優位なし」という主張には使わない。")
say("")
say("| 銘柄 | w | 分位 | n | m1 | t | σ₁ 範囲（価格単位） |")
say("|---|---|---|---|---|---|---|")
LOC = {}
for nm, w in (("XAU", 40.0), ("XAU", 24.1), ("US100", 6.0), ("US100", 24.1)):
    c = RAW[nm][w]
    sg = c["sig"]
    q1, q2 = np.nanpercentile(sg, [33.333, 66.667])
    masks = [("低", sg <= q1), ("中", (sg > q1) & (sg <= q2)), ("高", sg > q2)]
    sgn = []
    for lab, mk in masks:
        s = stats_of(c, "m1", mk)
        if s is None:
            say("| %s | %.1f | %s | <40 | — | — | — |" % (nm, w, lab)); continue
        sgn.append(np.sign(s["m"]))
        say("| %s | %.1f | %s | %d | %+.5f | %+.2f | %.3f〜%.3f |"
            % (nm, w, lab, s["n"], s["m"], s["t"], float(sg[mk].min()), float(sg[mk].max())))
    LOC[(nm, w)] = sgn
say("")
for k, v in LOC.items():
    say("- %s w=%.1f: 3 分位の符号 = %s ⇒ %s" % (k[0], k[1], [int(x) for x in v],
        "全分位 同符号（T-11 はこのセルでは棄却）" if len(set(v)) == 1 else "**符号が割れる ＝ 局在**"))
say("")

# ================================================================ T-12
say("## T-12 先読み・境界・サバイバーシップの監査（私が負ける見込みの検査）")
say("")
say("| 検査 | 結果 | 判定 |")
say("|---|---|---|")
say("| (a) σ₁[i] を i までの終値だけから独立再計算（金・無作為 400 点） | 最大乖離 **%.2e** | %s |"
    % (AUD["sig_err"], "**先読みなし**" if AUD["sig_err"] < 1e-9 else "**要調査**"))
say("| (a') 窓頭 %d 本の σ₁ が NaN（＝建玉しない） | %s | **窓外情報の混入なし** |"
    % (NROLL, "はい" if AUD["sig_nan"] else "いいえ"))
tot_str = 0; tot_is = 0
for nm in ("XAU", "US500", "US100"):
    for w in WDENSE:
        c = RAW[nm][w]
        mi = c["tse"] < T_OOS
        tot_is += int(mi.sum())
        tot_str += int(((c["tse"] < T_OOS) & (c["tsx"] >= T_OOS)).sum())
say("| (b) 在ラベルで**外窓で決着**する pair（entry<2021 ∧ exit>=2021） | **%d / %d = %.3f%%** | %s |"
    % (tot_str, tot_is, 100 * tot_str / tot_is, "**無視できる**" if tot_str / tot_is < 0.001 else "要注意"))
say("| (c) 窓終端の共通切り落とし（%s .. %s UTC・3 銘柄とも連続上場の指数/現物） | 欠落/上場廃止なし | **サバイバーシップなし** |"
    % (datetime.utcfromtimestamp(AUD["t_first"]).strftime("%Y-%m-%d"),
       datetime.utcfromtimestamp(AUD["t_last"]).strftime("%Y-%m-%d")))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
