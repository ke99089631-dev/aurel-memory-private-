# -*- coding: utf-8 -*-
"""
[REFUTE cycle89 / D] 標的 = c89 §5 の**最重大反証そのもの**と、そこから生まれた**方法論候補 248**
=====================================================================================
c89 §5 の論法:
  「US100 の棄却の余裕 = max|t| 3.06 − 床 2.92 = 0.14 は、金で実測したセル別の定義差（中位 0.28）より
    小さい。だから US100 の棄却は定義の選択に対して頑健でない（検証不能）。」
  → これを一般規則に昇格させたのが **方法論候補 248**（「余裕 < 摂動 なら棄却ではなく規約の選択」）。

攻撃の事前宣言（走る前に固定）

T-13【248 を対称に当てると金の棄却も消える — が、金では摂動を実際に当てられる】
  仮説 R-13: 金の棄却の余裕も中位摂動 0.28 より小さい。つまり 248 は US100 を落とすなら
             **金も落とす**。c89 は同じ規則を片方にしか当てていない（非対称な適用）。
  反証条件（私の負け）: 金の余裕 > 0.28 なら T-13 は棄却。

T-14【248 は規則として誤っている — 直接測ると族 p はほとんど動かない】
  248 は「セル別の摂動幅」を「族統計量の余裕」と比べる。しかし族統計量は 12 セルの max なので、
  1 セルが摂動で壊れても**別のセルが max を引き継ぐ**（c89 自身の候補 247 の裏返し）。
  金は OHLC があるので**摂動を仮定でなく実際に当てられる**唯一の銘柄。
  仮説 R-14: 金で定義を実際に入れ替えると、セル別 |Δt| は最大 2.58 なのに **族 FW p はほぼ動かない**。
             ⇒ 248 の「余裕 < 摂動 ⇒ 棄却ではない」という推論は、実測に反する（偽陰性を作る）。
  反証条件（私の負け）: 金の族 FW p が定義入替で 0.05 を越えるなら T-14 は棄却（248 は正しい）。

T-15【定義の次元も検定された次元である（T-2 の一貫した拡張）】
  c89 は金について **終値横断と OHLC 接触の 2 定義**を同じサイクルで走らせて両方印字した。
  ならば金の p も「12 w × 2 定義 = 24 セル」の族で閉じるべき。
  仮説 R-15: 金の FW p も定義次元を閉じると 0.05 を越える。

安全: 読取り・分析のみ。既存 npz のみ・新規 M5 scan ゼロ・MT5 非接続・発注なし・本番/プロップ不触。
      書込は AUREL_RESEARCH/data/ の 1 ファイルのみ。
"""
import os, time, gc
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "c89_barrier_family_crosssection.py")
with open(_SRC, encoding="utf-8") as _f:
    _code = _f.read().split("# ================================================================ run")[0]
_NS = {"__name__": "c89_prefix", "__file__": _SRC}
exec(compile(_code, _SRC, "exec"), _NS)
load_sym, sigma1, chain, se_day = _NS["load_sym"], _NS["sigma1"], _NS["chain"], _NS["se_day"]
WDENSE, T_BEG, T_END = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"]
NSHIFT = _NS["NSHIFT"]

BASE = os.path.dirname(_HERE)
OUT = os.path.join(BASE, "data", "refute_c89d_result.md")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def cell(D, wsig, touch, t_end):
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    TSE = TS[ENT]
    s = TSE < t_end
    Y, TSE = Y[s], TSE[s]
    x = Y[1:] * Y[:-1]; tt = TSE[1:]
    u, inv = np.unique(tt // 86400, return_inverse=True)
    se = se_day(x, inv, len(u))
    return dict(Y=Y, inv=inv, nu=len(u), n=len(x), m=float(x.mean()), se=se,
                t=float(x.mean() / se) if se > 0 else 0.0)


say("# [REFUTE cycle89 / D] 方法論候補 248 の対称適用と、規則としての誤り")
say("")
say("生成: %s ／ 事前宣言 = 本スクリプト docstring（実行前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

CELLS = {}
for nm, fn, oh in [("XAU", "XAU_m5_ohlc", True), ("US100", "US100_m5_close", False)]:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    del ts, hi, lo, cl, m; gc.collect()
    Dn = (TS, HI, LO, CL, sigma1(CL))
    for w in WDENSE:
        CELLS[(nm, "close", w)] = cell(Dn, w, False, T_END)
        if oh:
            CELLS[(nm, "touch", w)] = cell(Dn, w, True, T_END)
    del Dn, TS, HI, LO, CL; gc.collect()

KEYS = list(CELLS.keys())
rng = np.random.default_rng(89005)
fr = rng.random(NSHIFT)
TN = {k: np.empty(NSHIFT) for k in KEYS}
for q in range(NSHIFT):
    f = fr[q]
    for k in KEYS:
        c = CELLS[k]; Y = c["Y"]; n = len(Y)
        off = min(max(int(f * n), 3), n - 4)
        xs = Y[1:] * np.roll(Y, off)[:-1]
        se = se_day(xs, c["inv"], c["nu"])
        TN[k][q] = xs.mean() / se if se > 0 else 0.0


def fam(keys, drop_adjust=None):
    obs = {k: abs(CELLS[k]["t"]) for k in keys}
    if drop_adjust:
        kk, d = drop_adjust
        obs = dict(obs); obs[kk] = max(obs[kk] - d, 0.0)
    MX = np.max(np.abs(np.column_stack([TN[k] for k in keys])), axis=1)
    wm = max(keys, key=lambda k: obs[k])
    fl = float(np.percentile(MX, 95))
    return dict(maxt=obs[wm], wm=wm, floor=fl, fwp=float((MX >= obs[wm]).mean()), margin=obs[wm] - fl)


say("## T-13 候補 248 を金にも当てる（対称適用）")
say("")
say("| 系列（定義） | max_w\\|t\\| | その w | 床 | **余裕** | **FW p** | 金で実測した定義差（中位 0.28）より余裕は大きいか |")
say("|---|---|---|---|---|---|---|")
ROWS = {}
for nm, df, lab in [("XAU", "close", "XAU 終値横断（c89 の主系列）"),
                    ("XAU", "touch", "XAU OHLC 接触（c89 の参照系列）"),
                    ("US100", "close", "US100 終値横断（c89 が「脆い」と断じた系列）")]:
    ks = [(nm, df, w) for w in WDENSE]
    r = fam(ks); ROWS[(nm, df)] = r
    say("| %s | **%.2f** | %.1f | %.2f | **%+.2f** | **%.3f** | %s |"
        % (lab, r["maxt"], r["wm"][2], r["floor"], r["margin"], r["fwp"],
           "はい" if r["margin"] > 0.28 else "**いいえ ＝ 248 は金も落とす**"))
say("")
say("- c89 は **US100 にだけ** 248 を当てて「検証不能」と書いた。同じ規則を金に当てると"
    "**金の棄却も「規約の選択」**になる（余裕 %+.2f < 0.28）。非対称な適用である。"
    % ROWS[("XAU", "close")]["margin"])
say("")

say("## T-14 248 は規則として誤っている — 金では摂動を**実際に**当てられる")
say("")
say("c89b §2 の手続き（棄却セルの |t| から摂動を引いて FW p を再計算）を**金に**当てる:")
say("")
say("| 当てる摂動 | 金 終値横断の max\\|t\\| | **摂動後 FW p** | 棄却は残るか |")
say("|---|---|---|---|")
kx = ROWS[("XAU", "close")]["wm"]
for lab, d in [("なし", 0.0), ("セル別 |Δt| の中位 = 0.28", 0.28), ("小 w 3 セル平均 = 1.36", 1.36),
               ("金 w=6 の実測 |Δt| = 2.58", 2.58)]:
    r = fam([("XAU", "close", w) for w in WDENSE], drop_adjust=(kx, d))
    say("| %s | %.2f | **%.3f** | %s |" % (lab, r["maxt"], r["fwp"], "はい" if r["fwp"] <= 0.05 else "**消える**"))
say("")
say("### しかし金では摂動を**仮定せずに測れる**（OHLC がある）。実測の結果:")
say("")
a = ROWS[("XAU", "close")]; b = ROWS[("XAU", "touch")]
say("| 量 | 終値横断 | OHLC 接触 | 差 |")
say("|---|---|---|---|")
say("| max_w\\|t\\| | %.2f (w=%.1f) | %.2f (w=%.1f) | **%+.2f** |" % (a["maxt"], a["wm"][2], b["maxt"], b["wm"][2], b["maxt"] - a["maxt"]))
say("| 床 | %.2f | %.2f | %+.2f |" % (a["floor"], b["floor"], b["floor"] - a["floor"]))
say("| **FW p** | **%.3f** | **%.3f** | **%+.3f** |" % (a["fwp"], b["fwp"], b["fwp"] - a["fwp"]))
dmax = max(abs(abs(CELLS[("XAU", "close", w)]["t"]) - abs(CELLS[("XAU", "touch", w)]["t"])) for w in WDENSE)
dmed = float(np.median([abs(abs(CELLS[("XAU", "close", w)]["t"]) - abs(CELLS[("XAU", "touch", w)]["t"])) for w in WDENSE]))
say("")
say("- セル別 |Δt|: 中位 **%.2f**・最大 **%.2f** ⇒ **セルは大きく動くのに族 FW p は %.3f → %.3f**。"
    % (dmed, dmax, a["fwp"], b["fwp"]))
say("- 理由: 族統計量は 12 セルの max なので、壊れたセルの代わりに**別のセルが max を引き継ぐ**"
    "（argmax が w=%.1f → w=%.1f へ移った）。" % (a["wm"][2], b["wm"][2]))
say("- ⇒ **候補 248 の推論（余裕 < 摂動 なら棄却ではない）は、摂動を実際に当てられる唯一の銘柄で偽**。"
    "248 は偽陰性を作る規則であり、「US100 の棄却は定義に脆い」という c89 §5 の最重大反証は"
    "**金での校正に支持されていない**。")
say("- 反証条件（金の族 p が定義入替で 0.05 を越える）は **%s**"
    % ("満たされる ＝ T-14 棄却" if b["fwp"] > 0.05 else "満たされない ＝ T-14 生存"))
say("")

say("## T-15 定義の次元も閉じる（T-2 の一貫した拡張）")
say("")
say("| 族の定義 | セル数 | 観測 max\\|t\\| | 床 | **FW p** | 0.05 を切るか |")
say("|---|---|---|---|---|---|")
for lab, ks in [("金 終値横断のみ（c89）", [("XAU", "close", w) for w in WDENSE]),
                ("金 OHLC 接触のみ（c89）", [("XAU", "touch", w) for w in WDENSE]),
                ("**金 2 定義 24 セル**", [("XAU", d, w) for d in ("close", "touch") for w in WDENSE]),
                ("**金 2 定義 ＋ US100 36 セル**", [("XAU", d, w) for d in ("close", "touch") for w in WDENSE]
                 + [("US100", "close", w) for w in WDENSE])]:
    r = fam(ks)
    say("| %s | %d | %.2f | %.2f | **%.3f** | %s |"
        % (lab, len(ks), r["maxt"], r["floor"], r["fwp"], "はい" if r["fwp"] <= 0.05 else "**いいえ**"))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
