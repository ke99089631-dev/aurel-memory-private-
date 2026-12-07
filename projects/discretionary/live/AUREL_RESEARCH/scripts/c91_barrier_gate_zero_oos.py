# -*- coding: utf-8 -*-
"""
[研究 cycle91] 深化 — barrier 継続族の「門引き後 per-bet net」は、訂正を入れたあと 外 で正に残るか
=====================================================================================
出発点 = 2 つの §9/§6 推奨を同時に満たす（どちらも逐語）:
  (a) c90 §8 実験 1 ＝ **H90-E「門ゼロ残余 < 0」を barrier 族へ移植**（high・安い・既存キャッシュのみ）
  (b) refute_c90 §6 実験 1 ＝ 「移植の**前に** barrier 族の分子が **spread 規約に不変**かを印字せよ。
      金 cache と同じ恒等式が成り立つならコスト倍テストは無情報で、感度は定額門の定数だけに乗る」

■ 走る前に判明した 3 つの訂正（反証レーンが c89 に対して確定させたもの・本サイクルは訂正版で測る）
  C1（候補 253）: 継続に賭けた per-bet R は E[y·y₋₁]（自己相関）ではなく **E[y·sign(y₋₁)]**。
                  TIME 切れ（|y|<1）が 5% を超えると乖離（金 w=40 で +11%）。門と割ってよいのは後者だけ。
  C2（候補 252）: 保有比例門は **暦時刻 (TS[EXT]−TS[ENT])/86400** で測る。c89c は 足数×300s で
                  実装しており暦時間を 1.50 倍 下回る（金 w=40: 3.00 日 → 4.49 日）。
  C3（本サイクル）: 門の分母 w_price は **建玉時の w·σ₁(entry)（本ごと）**。c89c は窓の中位 σ₁ で割った
                  プール近似だった。門は per-bet 量なので per-bet で測る。

■ 事前固定（本 docstring が正本・実行前に findings へ同文）
  族      : WDENSE = [6,8,10,12,14,16,20,24.1,28,32,40,48]（refute_c88d 逐語・選び直さない）× 3 銘柄
  母数/定義: c89 の load_sym / sigma1 / chain / se_day を**逐語で再利用**（exec prefix）。
            バリア = 終値横断（3 銘柄で統一）／金は OHLC 接触も参照で併走。
            窓 2014-01-01 .. 2026-06-09 ／ 在 < 2021-01-01 ／ **外 >= 2021-01-01**（判定は外）
  主統計量: per-bet **net_i = y_i·sign(y_{i−1}) − 定額門_i − 保有比例門_i**（R 単位 = w 単位）
            定額門_i = 往復スプレッド / (w·σ₁_i) ／ 保有比例門_i = 0.0082%/日 × 暦保有日 × 価格_i / (w·σ₁_i)
            SE = 建玉日クラスタ（c89 の se_day を逐語）。**門も per-bet 確率変数**として net に入れる
            （c90 の「コスト側は標本誤差ゼロ」は保有が本ごとに違う族では成り立たない）
  tie 規約（候補 222）: sign(0) → +1（ロング）。prev==0 の件数を印字する。
  P0（refute_c90 §6 実験 1 への回答）: spread×2 で m1t が小数 5 桁まで**不変**かを機械的に印字。
      不変なら「この族の分子は spread 規約と独立 ＝ コスト倍テストは**有情報**（c90 の族と違う）」。
  P1（候補 200/238/257）: 全 36 セルの SE・**MDE = 2.80·SE**（α 0.05 両側・検出力 0.80）・net/MDE を
      **判定の前に**印字する。
  P2（主判定・1 自由度・先読みゼロ）: 在 で t_net 最大の w* を選び、**外 の net(w*)** を報告。
  P3（候補 251/255）: 外 の族多重性 = sign(y₋₁) の巡回シフト帰無（**回転率 f を全セル共通**）400 draw。
      max_w t_net の FW p ＋ MC sd（0.02〜0.05 は「際」と書く）。
  P4（refute_c90 §3 の一般化）: 「バリア賭けの gross は 族の質 ＋ 実現ドリフト×方向エクスポージャ」。
      side 別 net（賭けロング/賭けショート）と、**ドリフト通過分 D_i = sign(y₋₁)·μ̂·暦保有_i / w_price_i**
      （μ̂ = その窓の USD/暦日 平均ドリフト・窓内定数）を引いた **ドリフト中立 net** を印字。
  P5: コスト ×0.5 / ×1 / ×2 ／ 外 の前半・後半 2 分割。

  判定規則（走る前に固定・実測を見て変えない）:
    R1 外 net(w*) > 0 かつ t >= 2.0 かつ FW p <= 0.05 かつ ドリフト中立 net > 0
       → **記述として登記**（昇格ではない・反証レーンへ渡す）
    R2 ある銘柄で 12 点すべて 外 net <= 0 → その銘柄の本族は **外で経済的に閉鎖（CLOSED）**
    R3 外 net(w*) > 0 だが t < 2.0 または net < MDE → **UNDECIDED（検出力不足）**＋必要 n 倍率
    R4 net > 0 かつ ドリフト中立 net <= 0 → **正の正体は実現ドリフト ＝ 族として無情報**（優位の主張なし）
  私の予想（候補 150・走る前に宣言）: 金は w*≈40 で 外 net > 0 だが t < 2.0 → **R3**。
    US500 / US100 は 12 点すべて負 → **R2**。金のドリフト中立 net は正だが net の半分以下。

安全: 読取り・分析のみ。既存 npz のみ・**新規 M5 scan ゼロ**・発注なし・本番/プロップ不触・外部通信なし。
"""
import os, time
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
WDENSE, T_BEG, T_END, T_OOS = _NS["WDENSE"], _NS["T_BEG"], _NS["T_END"], _NS["T_OOS"]
NROLL = _NS["NROLL"]

BASE = os.path.dirname(_HERE)
MAC = os.path.join(BASE, "data", "macro")
OUT = os.path.join(BASE, "data", "c91_barrier_gate_zero_oos_result.md")

M_DAY = 0.0082 / 100.0          # 年 3% 相当（c88/c89 と同値のパラメータ・会長の実スワップは未参照）
SPREAD_BP = {"US500": 1.634, "US100": 1.634}
MDE_K = 2.80                     # α 0.05 両側・検出力 0.80
NSHIFT = 400
RNG = np.random.default_rng(9101)

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def cell(D, wsig, touch, sp_price, cost_mult=1.0, rate=M_DAY):
    """per-bet net の素（C1/C2/C3 訂正版）"""
    TS, HI, LO, CL, SIG = D
    ENT, EXT, Y, KD = chain(TS, HI, LO, CL, wsig * SIG, touch)
    if len(Y) < 3:
        return None
    wp = wsig * SIG[ENT]                         # C3: 本ごとの w_price
    hold_cal = (TS[EXT] - TS[ENT]) / 86400.0     # C2: 暦保有日
    gf = cost_mult * sp_price / wp
    gc = cost_mult * rate * hold_cal * CL[ENT] / wp
    prev, cur = Y[:-1], Y[1:]
    sgn = np.where(prev >= 0.0, 1.0, -1.0)       # tie 規約: 0 → +1
    xt = cur * sgn                               # C1: 約定可能な per-bet R
    xa = cur * prev                              # 参照: c89 の自己相関 m1
    g = gf[1:] + gc[1:]
    return dict(ts=TS[ENT][1:], sgn=sgn, xt=xt, xa=xa, gf=gf[1:], gc=gc[1:], g=g,
                net=xt - g, hold=hold_cal[1:], wp=wp[1:], px=CL[ENT][1:],
                nties=int((prev == 0.0).sum()),
                time_rate=float((KD[1:] == 0).mean()))


def agg(c, mask=None):
    if c is None:
        return None
    ts = c["ts"] if mask is None else c["ts"][mask]
    if len(ts) < 40:
        return None
    net = c["net"] if mask is None else c["net"][mask]
    xt = c["xt"] if mask is None else c["xt"][mask]
    g = c["g"] if mask is None else c["g"][mask]
    gf = c["gf"] if mask is None else c["gf"][mask]
    gc = c["gc"] if mask is None else c["gc"][mask]
    hold = c["hold"] if mask is None else c["hold"][mask]
    xa = c["xa"] if mask is None else c["xa"][mask]
    day = ts // 86400
    u, inv = np.unique(day, return_inverse=True)
    se = se_day(net, inv, len(u))
    se_m = se_day(xt, inv, len(u))
    years = (ts.max() - ts.min()) / (365.25 * 86400.0)
    return dict(n=len(ts), ndays=len(u), inv=inv, nu=len(u), years=years,
                m1t=float(xt.mean()), m1a=float(xa.mean()), se_m1=se_m,
                gate=float(g.mean()), gf=float(gf.mean()), gc=float(gc.mean()),
                hold=float(hold.mean()), net=float(net.mean()), se=se,
                t=float(net.mean() / se) if se > 0 else 0.0,
                t_m1=float(xt.mean() / se_m) if se_m > 0 else 0.0,
                mde=MDE_K * se, bets_yr=len(ts) / max(years, 1e-9))


def null_fw(C, wlist, masks, nshift=NSHIFT):
    """sign(y₋₁) の巡回シフト帰無・回転率 f を全セル共通（候補 251）"""
    pre = {}
    for w in wlist:
        c = C[w]; m = masks[w]
        if c is None or m is None:
            continue
        ts = c["ts"][m]
        day = ts // 86400
        u, inv = np.unique(day, return_inverse=True)
        pre[w] = (c["xt"][m] * c["sgn"][m], c["sgn"][m], c["g"][m], inv, len(u))
    ws = sorted(pre.keys())
    MAXT = np.empty(nshift)
    TN = {w: np.empty(nshift) for w in ws}
    for q in range(nshift):
        f = RNG.uniform(0.02, 0.98)
        best = 0.0
        for w in ws:
            cur_over_sgn, sgn, g, inv, nu = pre[w]
            off = max(3, int(f * len(sgn)))
            sn = np.roll(sgn, off)
            nn = cur_over_sgn * sn - g
            se = se_day(nn, inv, nu)
            tv = nn.mean() / se if se > 0 else 0.0
            TN[w][q] = tv
            if abs(tv) > best:
                best = abs(tv)
        MAXT[q] = best
    return MAXT, TN, ws


# ================================================================ run
say("# [研究 cycle91] barrier 継続族の門引き後 net は 外 で正に残るか（C1/C2/C3 訂正版）")
say("")
say("生成: %s ／ 事前固定 = 本スクリプト docstring（実行前に findings へ同文）"
    % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

SYMS = [("XAU", "XAU_m5_ohlc", True), ("US500", "US500_m5_close", False), ("US100", "US100_m5_close", False)]
D, PX, SP = {}, {}, {}
for nm, fn, oh in SYMS:
    ts, hi, lo, cl = load_sym(fn, ohlc=oh)
    m = (ts >= T_BEG) & (ts < T_END)
    TS, HI, LO, CL = ts[m], hi[m], lo[m], cl[m]
    D[nm] = (TS, HI, LO, CL, sigma1(CL))
    PX[nm] = float(np.median(CL))
    SP[nm] = 0.16 if nm == "XAU" else SPREAD_BP[nm] * 1e-4 * PX[nm]

say("| 銘柄 | 窓内 有効本 | 中位価格 | 往復スプレッド（価格単位） | スプレッド/σ₁ |")
say("|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    sg = float(np.nanmedian(D[nm][4]))
    say("| %s | %d | %.1f | %.4f | **%.3f** |" % (nm, len(D[nm][3]), PX[nm], SP[nm], (SP[nm] / sg)))
say("")

# ---------------------------------------------------------------- P0
say("## 0. P0 — refute_c90 §6 実験 1 への回答: 分子は spread 規約に不変か")
say("")
cA = cell(D["XAU"], 40.0, False, SP["XAU"], cost_mult=1.0)
cB = cell(D["XAU"], 40.0, False, SP["XAU"] * 2.0, cost_mult=1.0)
cC = cell(D["XAU"], 40.0, False, SP["XAU"], cost_mult=2.0)
say("| 規約 | m1t = E[y·sign(y₋₁)] | 平均門 | net |")
say("|---|---|---|---|")
for tag, c in (("基準", cA), ("スプレッド ×2（価格単位で倍）", cB), ("コスト係数 ×2", cC)):
    a = agg(c)
    say("| %s | **%+.5f** | %.5f | %+.5f |" % (tag, a["m1t"], a["gate"], a["net"]))
say("")
a0, a1 = agg(cA), agg(cB)
inv = abs(a0["m1t"] - a1["m1t"]) < 1e-5
say("- **分子の不変性 = %s**（|Δm1t| = %.2e）。この族のバリアは `CL ± w·σ₁` で、**スプレッド/FEED_TOL は"
    % ("成立" if inv else "**不成立**", abs(a0["m1t"] - a1["m1t"])))
say("  一切 R の記帳に入っていない**（c90 の族は ft が R に埋め込まれていた）。")
say("- ⇒ **この族ではコスト倍テストは有情報**（分母だけが動く）。refute_c90 §6 の懸念＝「無情報」は")
say("  **この族には当てはまらない**。感度は定額門と保有比例門の 2 定数に素直に乗る。")
say("")

# ---------------------------------------------------------------- P1
say("## 1. P1 — 判定の前に印字: 全 36 セル（外 2021-01-01 .. 2026-06-09）")
say("")
C, A_IS, A_OS = {}, {}, {}
for nm in ("XAU", "US500", "US100"):
    C[nm] = {w: cell(D[nm], w, False, SP[nm]) for w in WDENSE}
    A_IS[nm] = {}; A_OS[nm] = {}
    for w in WDENSE:
        c = C[nm][w]
        A_IS[nm][w] = agg(c, c["ts"] < T_OOS)
        A_OS[nm][w] = agg(c, c["ts"] >= T_OOS)

for nm in ("XAU", "US500", "US100"):
    say("**%s**（往復スプレッド %.4f 価格単位・tie 件数 w=40: %d）" % (nm, SP[nm], C[nm][40.0]["nties"]))
    say("")
    say("| w/σ₁ | 外 n | m1t | m1(c89 自己相関) | 定額門 | 暦保有日 | 保有比例門 | 総門 | **net** | SE | **MDE** | **net/MDE** | t |")
    say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for w in WDENSE:
        a = A_OS[nm][w]
        if a is None:
            say("| %.1f | — | | | | | | | | | | | 標本不足 |" % w); continue
        say("| %.1f | %d | %+.5f | %+.5f | %.4f | %.2f | %.4f | %.4f | **%+.5f** | %.5f | %.5f | **%+.2f×** | %+.2f |"
            % (w, a["n"], a["m1t"], a["m1a"], a["gf"], a["hold"], a["gc"], a["gate"],
               a["net"], a["se"], a["mde"], a["net"] / a["mde"], a["t"]))
    say("")
    pos = [w for w in WDENSE if A_OS[nm][w] and A_OS[nm][w]["net"] > 0]
    say("- 外 net > 0 のセル: **%s**（%d / %d）" % (("なし" if not pos else " / ".join("%.1f" % w for w in pos)),
                                                 len(pos), len(WDENSE)))
    say("")

# ---------------------------------------------------------------- P2
say("## 2. P2 — ★主判定（1 自由度・先読みゼロ）: 在 argmax t_net → 外 net")
say("")
say("| 銘柄 | 在 argmax w\\* | 在 net | 在 t | **外 net(w\\*)** | **外 t** | 外 MDE | **外 net/MDE** | 外 n | 外 bets/年 |")
say("|---|---|---|---|---|---|---|---|---|---|")
WSTAR = {}
for nm in ("XAU", "US500", "US100"):
    cand = [w for w in WDENSE if A_IS[nm][w] and A_OS[nm][w]]
    ws = max(cand, key=lambda w: A_IS[nm][w]["t"])
    WSTAR[nm] = ws
    i, o = A_IS[nm][ws], A_OS[nm][ws]
    say("| %s | **%.1f** | %+.5f | %+.2f | **%+.5f** | **%+.2f** | %.5f | **%+.2f×** | %d | %.0f |"
        % (nm, ws, i["net"], i["t"], o["net"], o["t"], o["mde"], o["net"] / o["mde"], o["n"], o["bets_yr"]))
say("")
say("（在 で w を選ぶのは 1 自由度・外 は一度も見ていない。c89 §1.8 の『在 argmax → 外 t』の net 版）")
say("")

# ---------------------------------------------------------------- P3
say("## 3. P3 — 外 の族多重性（巡回シフト帰無 %d draw・回転率 f を全セル共通＝候補 251）" % NSHIFT)
say("")
say("| 銘柄 | 外 max_w t_net | その w | 帰無 max の平均 | 帰無 95 分位（床） | **FW p** | MC sd | 読み（候補 255） |")
say("|---|---|---|---|---|---|---|---|")
FW = {}
for nm in ("XAU", "US500", "US100"):
    masks = {w: (C[nm][w]["ts"] >= T_OOS) if A_OS[nm][w] else None for w in WDENSE}
    MAXT, TN, ws_ = null_fw(C[nm], WDENSE, masks)
    obs = {w: A_OS[nm][w]["t"] for w in ws_}
    wmx = max(ws_, key=lambda w: abs(obs[w]))
    fwp = float((MAXT >= abs(obs[wmx])).mean())
    mcsd = float(np.sqrt(max(fwp * (1 - fwp), 1e-9) / NSHIFT))
    FW[nm] = dict(fwp=fwp, wmx=wmx, maxt=abs(obs[wmx]), floor=float(np.percentile(MAXT, 95)), mcsd=mcsd)
    rd = "際（0.02〜0.05）" if 0.02 <= fwp <= 0.05 else ("棄却" if fwp < 0.02 else "非棄却")
    say("| %s | **%.2f** | %.1f | %.2f | %.2f | **%.3f** | %.3f | %s |"
        % (nm, abs(obs[wmx]), wmx, float(MAXT.mean()), FW[nm]["floor"], fwp, mcsd, rd))
say("")

# ---------------------------------------------------------------- P4
say("## 4. P4 — ★ドリフト分解（refute_c90 §3 の一般化）: 正の正体は族の質か実現ドリフトか")
say("")
say("バリア継続への賭けは **方向エクスポージャを持つ**（sign(y₋₁) が +1 ならロング）。窓に実現ドリフトが")
say("あると、無ドリフト RW 帰無（E=0）の下では出ない正が機械的に出る。通過分 D_i = sign(y₋₁)·μ̂·暦保有_i / w_price_i。")
say("")
say("| 銘柄 | w\\* | 外 net | 賭けロング net (n) | 賭けショート net (n) | μ̂ [USD/暦日] | 平均 D | **ドリフト中立 net** | その t |")
say("|---|---|---|---|---|---|---|---|---|")
DN = {}
for nm in ("XAU", "US500", "US100"):
    ws = WSTAR[nm]; c = C[nm][ws]
    m = c["ts"] >= T_OOS
    TS, CL = D[nm][0], D[nm][3]
    k = (TS >= T_OOS)
    mu = (CL[k][-1] - CL[k][0]) / ((TS[k][-1] - TS[k][0]) / 86400.0)
    dpass = c["sgn"][m] * mu * c["hold"][m] / c["wp"][m]
    netn = c["net"][m] - dpass
    day = c["ts"][m] // 86400
    u, inv = np.unique(day, return_inverse=True)
    se = se_day(netn, inv, len(u))
    lo_ = c["sgn"][m] > 0; sh_ = ~lo_
    def mm(v):
        return float(v.mean()) if len(v) else float("nan")
    DN[nm] = dict(net=float(c["net"][m].mean()), netn=float(netn.mean()), se=se,
                  t=float(netn.mean() / se) if se > 0 else 0.0, mu=mu, d=float(dpass.mean()))
    say("| %s | %.1f | %+.5f | %+.5f (%d) | %+.5f (%d) | %+.4f | %+.5f | **%+.5f** | **%+.2f** |"
        % (nm, ws, DN[nm]["net"], mm(c["net"][m][lo_]), int(lo_.sum()), mm(c["net"][m][sh_]), int(sh_.sum()),
           mu, DN[nm]["d"], DN[nm]["netn"], DN[nm]["t"]))
say("")

# ---------------------------------------------------------------- P5
say("## 5. P5 — コスト感度と 外 の 2 分割")
say("")
say("| 銘柄 | w\\* | net（コスト ×0.5） | net（×1） | net（×2） | 外 前半 net (n) | 外 後半 net (n) | 符号一致 |")
say("|---|---|---|---|---|---|---|---|")
for nm in ("XAU", "US500", "US100"):
    ws = WSTAR[nm]
    row = []
    for cm in (0.5, 1.0, 2.0):
        cc = cell(D[nm], ws, False, SP[nm], cost_mult=cm)
        row.append(agg(cc, cc["ts"] >= T_OOS)["net"])
    c = C[nm][ws]; m = c["ts"] >= T_OOS
    tm = c["ts"][m]; mid = tm.min() + (tm.max() - tm.min()) // 2
    h1 = agg(c, m & (c["ts"] < mid)); h2 = agg(c, m & (c["ts"] >= mid))
    ok = "はい" if (h1 and h2 and np.sign(h1["net"]) == np.sign(h2["net"])) else "**いいえ**"
    say("| %s | %.1f | %+.5f | %+.5f | %+.5f | %+.5f (%d) | %+.5f (%d) | %s |"
        % (nm, ws, row[0], row[1], row[2],
           h1["net"] if h1 else float("nan"), h1["n"] if h1 else 0,
           h2["net"] if h2 else float("nan"), h2["n"] if h2 else 0, ok))
say("")
say("## 6. 参照: 金の定義の橋（OHLC 接触バリア・同じ C1/C2/C3 訂正版・外）")
say("")
say("| w/σ₁ | 終値横断 外 net | 終値横断 t | OHLC 接触 外 net | OHLC 接触 t |")
say("|---|---|---|---|---|")
for w in (24.1, 28.0, 32.0, 40.0, 48.0):
    ct = cell(D["XAU"], w, True, SP["XAU"])
    at = agg(ct, ct["ts"] >= T_OOS); ac = A_OS["XAU"][w]
    say("| %.1f | %+.5f | %+.2f | %+.5f | %+.2f |" % (w, ac["net"], ac["t"],
        at["net"] if at else float("nan"), at["t"] if at else float("nan")))
say("")

# ---------------------------------------------------------------- 判定
say("## 7. 事前固定した規則の機械的な当てはめ")
say("")
say("| 銘柄 | R2（12 点すべて net<=0） | 外 net(w\\*) | t>=2.0 | FW p<=0.05 | ドリフト中立>0 | **判定** |")
say("|---|---|---|---|---|---|---|")
VERD = {}
for nm in ("XAU", "US500", "US100"):
    ws = WSTAR[nm]; o = A_OS[nm][ws]
    allneg = all((A_OS[nm][w] is None) or (A_OS[nm][w]["net"] <= 0) for w in WDENSE)
    c1 = o["net"] > 0; c2 = o["t"] >= 2.0; c3 = FW[nm]["fwp"] <= 0.05; c4 = DN[nm]["netn"] > 0
    if allneg:
        v = "**R2 = 外で経済的に閉鎖（CLOSED）**"
    elif c1 and c2 and c3 and c4:
        v = "**R1 = 記述として登記（反証レーンへ）**"
    elif c1 and not c4:
        v = "**R4 = 正の正体は実現ドリフト（族として無情報）**"
    elif c1:
        v = "**R3 = UNDECIDED（検出力不足）**"
    else:
        v = "**R3/R2 の境界（w\\* は負だが他セルに正あり）**"
    VERD[nm] = v
    say("| %s | %s | %+.5f | %s | %s | %s | %s |"
        % (nm, "はい" if allneg else "いいえ", o["net"], c1 and c2, c3, c4, v))
say("")
for nm in ("XAU", "US500", "US100"):
    o = A_OS[nm][WSTAR[nm]]
    if o["net"] > 0 and o["t"] < 2.0:
        need = (2.0 / max(o["t"], 1e-9)) ** 2
        say("- %s 必要 n 倍率（t 2.0 に届くまで）= **%.1f×**（= 外 %.1f 年 相当 → **+%.1f 年**）"
            % (nm, need, o["years"] * need, o["years"] * (need - 1)))
say("")
say("予想の的中（候補 150）: 走る前の予想 = 「金 R3 ／ 米株 2 銘柄 R2 ／ 金のドリフト中立 net は正で net の半分以下」。")
say("実測 = 金 %s ／ US500 %s ／ US100 %s ／ 金 ドリフト中立/net = %.2f"
    % (VERD["XAU"], VERD["US500"], VERD["US100"],
       DN["XAU"]["netn"] / DN["XAU"]["net"] if DN["XAU"]["net"] != 0 else float("nan")))
say("")
say("経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
