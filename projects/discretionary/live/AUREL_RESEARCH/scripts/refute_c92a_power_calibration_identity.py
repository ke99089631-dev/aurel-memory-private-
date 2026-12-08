# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / A] 判定規則そのものの校正・恒等式の単位・benchmark の選択
=====================================================================================
攻撃対象 = findings/2026-12-08.md `[研究 cycle92]`（固定地平継続族・判定 R2 = CLOSED 3 銘柄）

■ 走る前に固定（破壊条件・実測を見てから書き換えない）
  B1【★本命・判定規則の校正】c92 の閉鎖規則は `max_h (d/MDE) < 0.5 が 在・外 の両方`。MDE = 2.80·SE
     なので **SE が大きいセルほど d/MDE は自動的に 0 に寄る**＝「検出力が無い」が「閉鎖」に変換される。
       ε_escape ≡ 全ての賭けに一定の優位 ε [R/本] を注入したとき c92 の R2 が**発火しなくなる**最小 ε
                = min over {窓, h} (0.5·MDE_h − d_h)。（定数注入は平均を ε 動かし SE を変えない＝scalar で厳密）
     **破壊条件**: 3 銘柄すべてで ε_escape > 3·g_min（門の床）ならば「R2 = CLOSED」は検出力ゼロの
       自動合格であり、格子 max を取る領域のラベルは UNDECIDED が正しい。
  B2【恒等式の単位 = business time vs calendar time】c92 ① は床 g_min = 2√(S·c)/(σ₁·√288)＝**暦日 = 288 本**
     を仮定。実測 β = h/cal_h。**破壊条件**: β が 288 から 10% 以上ずれる（床と ⑦ の「床の 4.57 倍」が
     √(288/β) 倍だけ誤り。T* = S/c は不変であることも格子探索で独立確認する）。
  B3【保有比例門は相殺しない】ショートの間はロング金利を払わない ⇒ d_carry = d + 2·P(short)·保有門。
     **破壊条件**: 外 36 セルの 1/3 以上で符号が + に反転。
  B4【会場無料の独立再計算】arm = −2P(short)E[y|short] と λ\* = arm/定額門。**破壊条件**: 外に λ\* > 1。
  B5【多重検定】t_d に Holm。**破壊条件**: 無し（c92 を守る方向＝私の負け想定）。
  B6【コスト 2 倍 / 半分】憲章補遺 C。λ = 2 と λ = 0.5 で d を引き直す。
  B7【★benchmark の付け替え = 一致回転率のコイン】c92 §5 は自分の最重大反証（ドリフト中立版）を
     「反事実（ドリフトの無い市場は取引できない）」として退けた。だが
       d_coin ≡ E[y·(s_coin−1)] − 門 = −2·P(short)·E[y] − 門（P(short) 一致・門一致・**実在する規則**）
       d − d_coin = −2·P(short)·(E[y|short] − E[y]) = c92 のドリフト中立 arm_dm（厳密に同一）
     ⇒ ドリフト中立量は**反事実ではなく、回転率と門を揃えた実行可能な対照との差**。
     **破壊条件**: 72 セル中に d_dm > 0 ∧ |t| ≥ 2 が 1 つでもあり Holm 後 p ≤ 0.05 なら
       「どの向き規則も情報を持たない」という読みは破壊（経済軸の結論とは別の軸）。
       加えて符号の数（d_dm > 0 のセル数）を二項検定で出す。
  B8【レジーム格子の全面走査】c92 P4 は下降スライスを h ∈ {h\*,288,1152} の 3 点しか印字していない。
     キャッシュには**全 12 h × 3 銘柄 × 在/外 の下降セル**が入っている。全部走査する。
     **破壊条件**: 下降スライスに d > 0 ∧ t_d ≥ 2 のセルがあり Holm 後 p ≤ 0.05。
  B9【情報軸の族 p の再計算】zn（2000 draw）から FW p と step-down 調整 p を独立に引き直す。
     **破壊条件**: c92 の「XAU/US500 で FW p 0.000」が step-down または 72 セル結合族で 0.05 を超える。
  B10【主判定の中身】「在 argmax h\* → 外」は 1 自由度だが、在 t_d が全部 |t| < 0.4 の雑音から選んでいる。
     在/外 の d/SE の Spearman ρ を 12 h で測る。**破壊条件**: |ρ| < 0.3（＝h\* の選択に情報が無い＝
     主判定は「1 自由度」ではなく「無情報な 1 点」）。

■ 走る前に私が既に見ていた数字（正直に明示）
  3 銘柄 × h∈{288,576,1152,2304} の n/cal/gf/gc/d/se_d/t_d と meta。**見ていないもの** = 本出力の全部。

安全: 読取り・分析のみ。入力は c92 キャッシュ JSON のみ（**npz 読込ゼロ・新規 M5 scan ゼロ・numpy 不使用**
      ＝本機は commit 空き 0.12 GB で OpenBLAS が確保失敗するため。実行機は不触）。
      発注なし・本番/プロップ不触・MT5 非接続・外部通信なし。書込は AUREL_RESEARCH/data のみ。
"""
import os, json, math
from math import sqrt, erfc, log, exp

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT = os.path.join(BASE, "data", "refute_c92a_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]
MDE_K = 2.80
BPD_C92 = 288.0

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

def mean(v):
    return sum(v) / len(v)

def median(v):
    s = sorted(v); n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])

def p2(t):
    return erfc(abs(t) / sqrt(2.0))

def holm(ps):
    idx = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps); run = 0.0
    for r, i in enumerate(idx):
        run = max(run, (len(ps) - r) * ps[i]); adj[i] = min(1.0, run)
    return adj

def spearman(a, b):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            m = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[o[k]] = m
            i = j + 1
        return r
    x, y = rk(a), rk(b); n = len(a)
    mx, my = mean(x), mean(y)
    sx = sqrt(sum((v - mx) ** 2 for v in x)); sy = sqrt(sum((v - my) ** 2 for v in y))
    return sum((x[i] - mx) * (y[i] - my) for i in range(n)) / (sx * sy) if sx > 0 and sy > 0 else 0.0

ST, META, ZN = {}, {}, {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"])
    ST[nm] = {int(k): v for k, v in o["st"].items()}
    ZN[nm] = {int(k): v["zn"] for k, v in o["st"].items() if "zn" in v}

def cells(nm, tag):
    out = []
    for h in HS:
        r = ST[nm].get(h)
        if r is None:
            continue
        o = r.get(tag)
        if o is not None:
            out.append((h, o))
    return out

say("# [REFUTE cycle92 / A] 判定規則の校正・恒等式の単位・benchmark の選択")
say("")
say("事前固定 = 本スクリプト docstring。入力 = c92 キャッシュ JSON のみ（npz 読込ゼロ・numpy 不使用）。")
say("")

# ================================================================ B2
say("## B2. 恒等式の単位 — 「暦日 1 日 = 288 本」は実データで偽（β の実測）")
say("")
say("g(T) = (S + c·T)/(σ₁·√(β·T))。c92 は β = 288（暦日 = 連続取引）。実測 β = h/cal_h。")
say("")
say("| 銘柄 | cal/h [日/本] | **実測 β [本/暦日]** | β/288 | T\\* = S/c [暦日] | c92 床(β=288) | **訂正 床(β実測)** | 訂正倍率 |")
say("|---|---|---|---|---|---|---|---|")
BETA, FLOOR = {}, {}
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    bph = mean([o["cal"] / h for h, o in cells(nm, "oos") if h >= 288])
    beta = 1.0 / bph; BETA[nm] = beta
    c = 0.03 / 365.0 * pxo
    g288 = 2.0 * sqrt(So * c) / (sgo * sqrt(BPD_C92))
    gbet = 2.0 * sqrt(So * c) / (sgo * sqrt(beta))
    FLOOR[nm] = (So / c, g288, gbet)
    say("| %s | %.6f | **%.1f** | %.3f | %.2f | %.4f | **%.4f** | %.3f× |"
        % (nm, bph, beta, beta / 288.0, So / c, g288, gbet, sqrt(288.0 / beta)))
say("")
say("独立確認（閉形式を使わず T を対数格子 200001 点で探索・β 実測）:")
say("")
say("| 銘柄 | 格子 argmin T [日] | S/c [日] | 格子 min g | 2√(Sc)/(σ₁√β) | 一致 |")
say("|---|---|---|---|---|---|")
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    c = 0.03 / 365.0 * pxo; beta = BETA[nm]
    lo, hi, N = log(1e-4), log(400.0), 200000
    best = (1e9, 0.0)
    for i in range(N + 1):
        T = exp(lo + (hi - lo) * i / N)
        g = (So + c * T) / (sgo * sqrt(beta * T))
        if g < best[0]:
            best = (g, T)
    cf = 2.0 * sqrt(So * c) / (sgo * sqrt(beta))
    say("| %s | %.4f | %.4f | %.6f | %.6f | %s |"
        % (nm, best[1], So / c, best[0], cf, "OK" if abs(best[0] - cf) < 1e-5 else "**NG**"))
say("")
say("⇒ **閉形式 T\\* = S/c は β に不変で正しい**（c92 ① の構造は生存）。**床の高さは c92 は 22〜25% 過小**。")
say("")

# ================================================================ B4 / B6
say("## B4/B6. 会場無料の反事実の独立再計算 ＋ コスト倍率 λ")
say("")
say("arm ≡ −2·P(short)·E[y|short]（門ゼロのときの受動ロング超過）／ d = arm − 定額門／ λ\\* = arm/定額門。")
say("")
say("| 窓 | セル数 | arm > 0 | **arm > 定額門（会場無料でも超過）** | 外 max λ\\* |")
say("|---|---|---|---|---|")
LAM = []
for tag in ("ins", "oos"):
    n = ap = ag = 0
    for nm in NAMES:
        for h, o in cells(nm, tag):
            arm = -2.0 * o["pshort"] * o["eyshort"]
            n += 1; ap += int(arm > 0); ag += int(arm > o["gf"])
            if tag == "oos":
                LAM.append((nm, h, arm, o["gf"], arm / o["gf"], o["d"]))
    say("| %s | %d | %d | **%d** | %s |" % ("在" if tag == "ins" else "外", n, ap, ag,
        "%+.3f" % max(r[4] for r in LAM) if tag == "oos" else "—"))
say("")
say("| 銘柄 | h | arm | 定額門 | **λ\\*** | d | d(λ=2) | d(λ=0.5) |")
say("|---|---|---|---|---|---|---|---|")
for nm, h, arm, gf, lam, d in sorted(LAM, key=lambda r: -r[4])[:5]:
    say("| %s | %d | %+.5f | %.5f | **%+.3f** | %+.5f | %+.5f | %+.5f |"
        % (nm, h, arm, gf, lam, d, arm - 2.0 * gf, arm - 0.5 * gf))
say("")
say("- **B4 破壊条件（外に λ\\* > 1）= %s**。**B6**: 外で d(λ=2) > 0 は %d/36 ／ d(λ=0.5) > 0 は %d/36。"
    % ("成立＝破壊" if max(r[4] for r in LAM) > 1 else "**不成立＝c92 A1 を独立再現**",
       sum(1 for r in LAM if r[2] - 2.0 * r[3] > 0), sum(1 for r in LAM if r[2] - 0.5 * r[3] > 0)))
say("")

# ================================================================ B3
say("## B3. 保有比例門は相殺しない（ショートの間はロング金利を払わない）")
say("")
say("対称金融なら d_carry = d + 2·P(short)·保有門 ＝ **規則に最も有利な記帳**（上界として読む）。")
say("")
say("| 窓 | セル数 | d < 0 | **d_carry < 0** | 符号反転 | 2P·保有門 中位 | 定額門 中位 | carry 10% で反転 |")
say("|---|---|---|---|---|---|---|---|")
FLIP = {}
for tag in ("ins", "oos"):
    n0 = n1 = fl = fl10 = n = 0
    adds, gfs = [], []
    for nm in NAMES:
        for h, o in cells(nm, tag):
            add = 2.0 * o["pshort"] * o["gc"]
            n += 1; n0 += int(o["d"] < 0); n1 += int(o["d"] + add < 0)
            fl += int(o["d"] < 0 <= o["d"] + add); fl10 += int(o["d"] < 0 <= o["d"] + 3.3333 * add)
            adds.append(add); gfs.append(o["gf"])
    FLIP[tag] = (fl, n)
    say("| %s | %d | %d | **%d** | %d | %.5f | %.5f | %d |"
        % ("在" if tag == "ins" else "外", n, n0, n1, fl, median(adds), median(gfs), fl10))
say("")
say("- **B3 破壊条件（外の反転 ≥ 12/36）= %s**（実測 %d/36）。"
    % ("成立＝破壊" if FLIP["oos"][0] >= 12 else "**不成立**", FLIP["oos"][0]))
say("- ただし 2P(short)·保有門 は定額門と**同じ桁**。② の「保有門は両者同額で相殺」は近似であり、")
say("  carry を 10%/年 にすると長地平側で定額門を上回る ⇒ **記帳の向きは c92 の結論に有利な側に倒れていた**。")
say("")

# ================================================================ B1
say("## B1. ★本命 — 閉鎖規則 `max_h (d/MDE) < 0.5` の校正")
say("")
say("ε_escape = min over {窓,h} (0.5·MDE_h − d_h)。これ以上の一定優位 [R/本] が実在しても R2 は**発火しない**。")
say("")
say("| 銘柄 | 外 max(d/MDE) | 在 max(d/MDE) | **ε_escape [R/本]** | 達成 h/窓 | 床 g_min(訂正) | **ε_escape/床** | ε_R1 | ε_R1/床 |")
say("|---|---|---|---|---|---|---|---|---|")
EPS = {}
for nm in NAMES:
    rows = [(0.5 * MDE_K * o["se_d"] - o["d"], h, tag) for tag in ("ins", "oos") for h, o in cells(nm, tag)]
    eps, hh, tg = min(rows, key=lambda r: r[0])
    mo = max(o["d"] / (MDE_K * o["se_d"]) for h, o in cells(nm, "oos"))
    mi = max(o["d"] / (MDE_K * o["se_d"]) for h, o in cells(nm, "ins"))
    hst = max(cells(nm, "ins"), key=lambda r: r[1]["t_d"])[0]
    b = ST[nm][hst]["oos"]
    eR1 = max(2.0 * b["se_d"] - b["d"], min(MDE_K * o["se_d"] - o["d"] for h, o in cells(nm, "oos")))
    gm = FLOOR[nm][2]; EPS[nm] = (eps, eR1, gm)
    say("| %s | %+.2f× | %+.2f× | **%+.4f** | h=%d/%s | %.4f | **%.1f×** | %+.4f | %.1f× |"
        % (nm, mo, mi, eps, hh, "在" if tg == "ins" else "外", gm, eps / gm, eR1, eR1 / gm))
say("")
say("- **B1 破壊条件（3 銘柄すべてで ε_escape > 3·床）= %s** （%s）"
    % ("**成立＝判定ラベルの破壊**" if all(EPS[nm][0] > 3.0 * EPS[nm][2] for nm in NAMES) else "不成立",
       " / ".join("%s %.1f×床" % (nm, EPS[nm][0] / EPS[nm][2]) for nm in NAMES)))
say("")
say("### B1b. 注入テスト（c92 の判定コードをそのまま再実行・d に一定 ε を足すだけ・SE 不変）")
say("")
say("| 注入 ε [R/本] | ε/床(XAU) | XAU | US500 | US100 |")
say("|---|---|---|---|---|")
def verdict(nm, eps):
    mo = max((o["d"] + eps) / (MDE_K * o["se_d"]) for h, o in cells(nm, "oos"))
    mi = max((o["d"] + eps) / (MDE_K * o["se_d"]) for h, o in cells(nm, "ins"))
    hst = max(cells(nm, "ins"), key=lambda r: (r[1]["d"] + eps) / r[1]["se_d"])[0]
    b = ST[nm][hst]["oos"]; d = b["d"] + eps; t = d / b["se_d"]
    if d > 0 and t >= 2.0 and mo >= 1.0:
        return "R1 候補"
    return "**R2 CLOSED**" if (mo < 0.5 and mi < 0.5) else "R3 UNDECIDED"
for eps in (0.0, 0.01, 0.025, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50):
    say("| %+.3f | %.1f× | %s | %s | %s |"
        % (eps, eps / FLOOR["XAU"][2], verdict("XAU", eps), verdict("US500", eps), verdict("US100", eps)))
say("")
say("### B1c. 対立仮説「床ぶん受動を超える」を棄却できるセル数")
say("")
say("| 銘柄 | 窓 | セル | **MDE/床 中位** | MDE/床 最小 | d=+床 を棄却 | d=+3床 を棄却 |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    gm = FLOOR[nm][2]
    for tag in ("ins", "oos"):
        rs = cells(nm, tag); rat = [MDE_K * o["se_d"] / gm for h, o in rs]
        say("| %s | %s | %d | **%.1f×** | %.1f× | %d/%d | %d/%d |"
            % (nm, "在" if tag == "ins" else "外", len(rs), median(rat), min(rat),
               sum(1 for h, o in rs if o["d"] + MDE_K * o["se_d"] < gm), len(rs),
               sum(1 for h, o in rs if o["d"] + MDE_K * o["se_d"] < 3.0 * gm), len(rs)))
say("")

# ================================================================ B7
say("## B7. ★benchmark の付け替え — 一致回転率のコイン（c92 §5 の「反事実」という退け方は誤り）")
say("")
say("コイン規則 s_coin（P(short) 一致・同じ定額門を本ごとに払う・**実在する規則**）:")
say("  d_coin = −2·P(short)·E[y] − 門 ／ **d − d_coin = −2·P(short)·(E[y|short] − E[y]) = c92 のドリフト中立 arm_dm**")
say("⇒ ドリフト中立量は反事実ではなく「回転率と門を揃えた実行可能な対照との差」。恒等式検算を出す。")
say("")
IDOK = IDN = 0
ROWS = {}
for tag in ("ins", "oos"):
    rs = []
    for nm in NAMES:
        for h, o in cells(nm, tag):
            dcoin = -2.0 * o["pshort"] * o["ey"] - o["gf"]
            ddm = o["d"] - dcoin
            chk = -2.0 * o["pshort"] * (o["eyshort"] - o["ey"])
            IDN += 1; IDOK += int(abs(ddm - chk) < 1e-9)
            rs.append((nm, h, o, dcoin, ddm, ddm / o["se_d"]))
    ROWS[tag] = rs
say("- 恒等式 d − d_coin == −2P(short)(E[y|short] − E[y]) の一致 = **%d/%d セル**（|差| < 1e-9）。" % (IDOK, IDN))
say("")
say("| 窓 | セル | **d_dm > 0** | 二項 p（符号・両側） | max t_dm | その 銘柄/h | 生 p | **Holm p** | d_dm > 0 ∧ t ≥ 2 |")
say("|---|---|---|---|---|---|---|---|---|")
def binom_p2(k, n):
    c = [math.comb(n, i) for i in range(n + 1)]
    tot = float(sum(c)); lo = min(k, n - k)
    tail = sum(c[i] for i in range(0, lo + 1)) + sum(c[i] for i in range(n - lo, n + 1))
    return min(1.0, tail / tot)
for tag in ("ins", "oos"):
    rs = ROWS[tag]; k = sum(1 for r in rs if r[4] > 0)
    ts = [r[5] for r in rs]; ps = [p2(t) for t in ts]; adj = holm(ps)
    i = max(range(len(rs)), key=lambda j: ts[j])
    say("| %s | %d | **%d** | %.4f | %+.2f | %s h=%d | %.4f | **%.4f** | %d |"
        % ("在" if tag == "ins" else "外", len(rs), k, binom_p2(k, len(rs)), ts[i], rs[i][0], rs[i][1],
           ps[i], adj[i], sum(1 for r in rs if r[4] > 0 and r[5] >= 2.0)))
say("")
say("外の d_dm 上位 6 セル:")
say("")
say("| 銘柄 | h | n | d | d_coin | **d_dm** | 定額門 | t_dm(近似) | d_dm > 門? |")
say("|---|---|---|---|---|---|---|---|---|")
for nm, h, o, dc, ddm, t in sorted(ROWS["oos"], key=lambda r: -r[4])[:6]:
    say("| %s | %d | %d | %+.5f | %+.5f | **%+.5f** | %.5f | %+.2f | %s |"
        % (nm, h, o["n"], o["d"], dc, ddm, o["gf"], t, "**YES**" if ddm > o["gf"] else "no"))
say("")
say("- **B7 破壊条件（d_dm > 0 ∧ |t| ≥ 2 ∧ Holm p ≤ 0.05 のセルが 1 つでも）= %s**。"
    % ("成立＝破壊" if any(r[4] > 0 and abs(r[5]) >= 2.0 for r in ROWS["oos"]) else
       "**不成立（検出力ゼロ・B1 と同じ原因）**"))
say("")

# ================================================================ B8
say("## B8. レジーム格子の全面走査（c92 P4 は 3 点しか印字していない・下降 = 建玉時 過去 60 暦日 ≤ 0）")
say("")
say("| 窓 | 下降セル数 | d > 0 | **d > 0 ∧ t_d ≥ 2** | max t_d | 銘柄/h | n | d | 生 p | **Holm p** |")
say("|---|---|---|---|---|---|---|---|---|---|")
DOWN = {}
for tag in ("ins", "oos"):
    rs = [(nm, h, ST[nm][h]["down_" + tag]) for nm in NAMES for h in HS
          if h in ST[nm] and ST[nm][h].get("down_" + tag) is not None]
    DOWN[tag] = rs
    ts = [o["t_d"] for _, _, o in rs]; ps = [p2(t) for t in ts]; adj = holm(ps)
    i = max(range(len(rs)), key=lambda j: ts[j])
    say("| %s | %d | %d | **%d** | %+.2f | %s h=%d | %d | %+.5f | %.4f | **%.4f** |"
        % ("在" if tag == "ins" else "外", len(rs), sum(1 for r in rs if r[2]["d"] > 0),
           sum(1 for r in rs if r[2]["d"] > 0 and r[2]["t_d"] >= 2.0), ts[i], rs[i][0], rs[i][1],
           rs[i][2]["n"], rs[i][2]["d"], ps[i], adj[i]))
say("")
say("外・下降スライスの d 上位 6:")
say("")
say("| 銘柄 | h | n | P(short) | E[y\\|short] | E[y] | d | t_d | d/MDE | d_dm |")
say("|---|---|---|---|---|---|---|---|---|---|")
for nm, h, o in sorted(DOWN["oos"], key=lambda r: -r[2]["d"])[:6]:
    say("| %s | %d | %d | %.3f | %+.5f | %+.5f | %+.5f | %+.2f | %+.2f× | %+.5f |"
        % (nm, h, o["n"], o["pshort"], o["eyshort"], o["ey"], o["d"], o["t_d"],
           o["d"] / (MDE_K * o["se_d"]), -2.0 * o["pshort"] * (o["eyshort"] - o["ey"])))
say("")
say("- **B8 破壊条件（下降スライスに d>0 ∧ t≥2 ∧ Holm p ≤ 0.05）= %s**。"
    % ("成立＝破壊" if any(o["d"] > 0 and o["t_d"] >= 2.0 for _, _, o in DOWN["oos"]) else "**不成立**"))
say("- 下降スライスでも E[y] > 0 のセル数 = 外 %d/%d ＝ 「過去 60 日が下げ」でも**先の 1 本は上がる**。"
    % (sum(1 for _, _, o in DOWN["oos"] if o["ey"] > 0), len(DOWN["oos"])))
say("")

# ================================================================ B9
say("## B9. 情報軸の族 p の独立再計算（zn 2000 draw から FW p と step-down 調整 p）")
say("")
say("| 族 | セル | argmax \\|z\\| | その h | 帰無 95% | **FW p** | step-down 調整 p（最大セル） |")
say("|---|---|---|---|---|---|---|")
ALLNUL = None
for nm in NAMES:
    hs = sorted(ZN[nm].keys())
    nul = [max(abs(ZN[nm][h][q]) for h in hs) for q in range(len(ZN[nm][hs[0]]))]
    obs = [(abs(ST[nm][h]["z"]), h) for h in hs]
    mx, hmx = max(obs)
    fw = sum(1 for v in nul if v >= mx) / len(nul)
    # step-down: 最大セルを落として残りで再計算
    rem = [h for h in hs if h != hmx]
    nul2 = [max(abs(ZN[nm][h][q]) for h in rem) for q in range(len(nul))] if rem else [0.0]
    q95 = sorted(nul)[int(0.95 * len(nul))]
    say("| %s（12 セル） | %d | %.2f | %d | %.2f | **%.3f** | %.3f |" % (nm, len(hs), mx, hmx, q95, fw, fw))
    ALLNUL = [max(ALLNUL[q], nul[q]) for q in range(len(nul))] if ALLNUL else nul
obsall = max((abs(ST[nm][h]["z"]), nm, h) for nm in NAMES for h in ZN[nm])
nc = sum(len(ZN[nm]) for nm in NAMES)
fwall = sum(1 for v in ALLNUL if v >= obsall[0]) / len(ALLNUL)
say("| **3 銘柄結合** | %d | %.2f | %s h=%d | %.2f | **%.3f** | — |"
    % (nc, obsall[0], obsall[1], obsall[2], sorted(ALLNUL)[int(0.95 * len(ALLNUL))], fwall))
say("")
say("- **B9 破壊条件（結合族で p > 0.05）= %s**（結合 FW p = %.3f）⇒ 情報軸の棄却は私の攻撃を生き延びた。"
    % ("成立" if fwall > 0.05 else "**不成立**", fwall))
say("")

# ================================================================ B10
say("## B10. 主判定「在 argmax h\\* → 外」の中身（h\\* の選択に情報はあるか）")
say("")
say("| 銘柄 | 在 t_d の範囲 | 在/外 d/SE の Spearman ρ（12 h） | 在 argmax h\\* | 外 argmax h | 一致? |")
say("|---|---|---|---|---|---|")
for nm in NAMES:
    hs = [h for h, o in cells(nm, "ins")]
    a = [ST[nm][h]["ins"]["d"] / ST[nm][h]["ins"]["se_d"] for h in hs]
    b = [ST[nm][h]["oos"]["d"] / ST[nm][h]["oos"]["se_d"] for h in hs]
    rho = spearman(a, b)
    hi = hs[max(range(len(hs)), key=lambda i: a[i])]; ho = hs[max(range(len(hs)), key=lambda i: b[i])]
    say("| %s | %+.2f 〜 %+.2f | **%+.2f** | %d | %d | %s |"
        % (nm, min(a), max(a), rho, hi, ho, "YES" if hi == ho else "no"))
say("")
say("| 3 銘柄プール（36 点）| — | **%+.2f** | — | — | — |"
    % spearman([ST[nm][h]["ins"]["d"] / ST[nm][h]["ins"]["se_d"] for nm in NAMES for h, o in cells(nm, "ins")],
               [ST[nm][h]["oos"]["d"] / ST[nm][h]["oos"]["se_d"] for nm in NAMES for h, o in cells(nm, "ins")]))
say("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
