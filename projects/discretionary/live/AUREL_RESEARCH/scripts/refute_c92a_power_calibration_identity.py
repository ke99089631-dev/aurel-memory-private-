# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / A] 判定規則そのものの校正・恒等式の単位・門の片側性
=====================================================================================
攻撃対象 = findings/2026-12-08.md `[研究 cycle92]`（固定地平継続族・判定 R2 = CLOSED 3 銘柄）

■ 走る前に固定（破壊条件・実測を見てから書き換えない）
  B1【★本命・判定規則の校正】c92 の事前固定した閉鎖規則は `max_h (d/MDE) < 0.5 が 在・外 の両方`。
     MDE = 2.80·SE なので、**SE が大きいセルほど d/MDE は自動的に 0 に寄る**＝「検出力が無い」ことが
     「閉鎖」に変換される可能性がある。これを定量化する:
       ε_escape ≡ 「全ての賭けに一定の優位 ε [R/本] を注入したとき、c92 の R2 規則が**発火しなくなる**
                   最小の ε」 = min over {窓, h} (0.5·MDE_h − d_h)。
       （定数注入は平均を ε 動かし SE を変えないので、キャッシュの scalar で厳密に計算できる。）
     **破壊条件**: 3 銘柄すべてで ε_escape > 3·g_min（門の床）ならば、
       「R2 = CLOSED」は検出力ゼロの自動合格であり、格子の max を取る領域のラベルは UNDECIDED が正しい。
     同時に R1（登記）側の ε_R1 も出す（d>0 ∧ t_d≥2 ∧ max_h d/MDE ≥ 1）。
  B2【恒等式の単位 = business time vs calendar time】c92 ① は g_min = 2√(S·c)/(σ₁·√288) と
     **暦日 1 日 = 288 本**を仮定している。実データの 1 本あたり暦日は cal/h で直接測れる。
     **破壊条件**: 実測 β（暦日あたり有効 M5 本数）が 288 から 10% 以上ずれるなら、
       ① の印字した床 g_min と ⑦ の「床の 4.57 倍」は √(288/β) 倍だけ誤り（T* = S/c は不変であることも示す）。
  B3【門の片側性 = 保有比例門は相殺しない】② の d は「保有比例門は受動ロングと継続で同額＝相殺」を仮定。
     だが継続規則がショートの間は**ロングの金利を払わない**（対称金融なら受け取る）。
     正しい差は d_carry = d + 2·P(short)·保有門。
     **破壊条件**: 外 36 セルの 1/3 以上で d_carry の符号が d と変わる（＝ + になる）なら ② は実質的に誤り。
  B4【会場無料の独立再計算】c92 A1（arm = −2P(short)E[y|short] が門を越えるのは 0/36）を
     私のコードで独立に再計算し、さらに「d>0 に必要なスプレッド倍率 λ = arm/gf」を全セルで印字。
     **破壊条件**: λ > 1 のセルが 外 で 1 つでもある（＝現行コストでも d>0）。
  B5【多重検定】外 36 セル・在 36 セルの t_d に Holm を当て、c92 の「在の唯一の候補 XAU h=1152」が
     多重性の後に残るかを出す。**破壊条件**: 無し（これは c92 を守る方向の検定・私の負けになる想定）。
  B6【コスト 2 倍 / 半分】憲章補遺 C の「コスト倍」。λ = 2（往復 2 倍）と λ = 0.5（メイカー想定）で
     d を引き直し、判定が動くかを見る。

■ 走る前に私が既に見ていた数字（正直に明示）
  3 銘柄 × h∈{288,576,1152,2304} の n/cal/gf/gc/d/se_d/t_d と meta（価格・σ₁・S・n）。
  **見ていないもの** = ε_escape・β 補正後の床・arm/gf・carry 補正後の d・Holm 後の p（本スクリプトの出力全部）。

安全: 読取り・分析のみ。既存キャッシュ JSON のみ（**npz 読込ゼロ・新規 M5 scan ゼロ**）。
      発注なし・本番/プロップ不触・MT5 非接続・外部通信なし。書込は AUREL_RESEARCH/data のみ。
"""
import os, json, math
import numpy as np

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

ST, META = {}, {}
for nm in NAMES:
    with open(os.path.join(BASE, "data", "c92_cells_%s.json" % nm), encoding="utf-8") as f:
        o = json.load(f)
    META[nm] = tuple(o["meta"])
    ST[nm] = {int(k): v for k, v in o["st"].items()}

say("# [REFUTE cycle92 / A] 判定規則の校正・恒等式の単位・門の片側性")
say("")
say("事前固定 = 本スクリプト docstring。入力 = c92 キャッシュ JSON のみ（npz 読込ゼロ）。")
say("")

def cells(nm, tag):
    out = []
    for h in HS:
        r = ST[nm].get(h)
        if r is None:
            continue
        o = r.get(tag)
        if o is None:
            continue
        out.append((h, o))
    return out

# ================================================================ B2 単位
say("## B2. 恒等式の単位 — 「暦日 1 日 = 288 本」は実データで偽（β の実測）")
say("")
say("g(T) = (S + c·T)/(σ₁·√(β·T))。c92 は β = 288（暦日 = 連続取引）を使った。実測 β = h / (cal_h)。")
say("")
say("| 銘柄 | cal/h [日/本] | **実測 β [本/暦日]** | β/288 | T\\* = S/c [暦日] (β 不変) | c92 床 g_min(β=288) | **訂正 床 g_min(β実測)** | 訂正倍率 √(288/β) |")
say("|---|---|---|---|---|---|---|---|")
BETA = {}
FLOOR = {}
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    rs = [(h, o) for h, o in cells(nm, "oos") if h >= 288]
    bph = float(np.mean([o["cal"] / h for h, o in rs]))
    beta = 1.0 / bph
    BETA[nm] = beta
    c = 0.03 / 365.0 * pxo
    Tst = So / c
    g288 = 2.0 * math.sqrt(So * c) / (sgo * math.sqrt(BPD_C92))
    gbet = 2.0 * math.sqrt(So * c) / (sgo * math.sqrt(beta))
    FLOOR[nm] = (Tst, g288, gbet)
    say("| %s | %.6f | **%.1f** | %.3f | %.2f | %.4f | **%.4f** | %.3f× |"
        % (nm, bph, beta, beta / 288.0, Tst, g288, gbet, math.sqrt(288.0 / beta)))
say("")
# 数値最小化で T*=S/c と g_min を独立確認
say("独立確認（閉形式を使わず T を格子探索・β 実測）:")
say("")
say("| 銘柄 | 格子 argmin T [日] | S/c [日] | 格子 min g | 2√(Sc)/(σ₁√β) | 一致 |")
say("|---|---|---|---|---|---|")
for nm in NAMES:
    _, _, pxo, sgo, _, So, _ = META[nm]
    c = 0.03 / 365.0 * pxo
    beta = BETA[nm]
    T = np.exp(np.linspace(math.log(1e-4), math.log(400.0), 400001))
    g = (So + c * T) / (sgo * np.sqrt(beta * T))
    i = int(g.argmin())
    cf = 2.0 * math.sqrt(So * c) / (sgo * math.sqrt(beta))
    say("| %s | %.4f | %.4f | %.6f | %.6f | %s |"
        % (nm, T[i], So / c, g[i], cf, "OK" if abs(g[i] - cf) < 1e-6 else "**NG**"))
say("")
say("⇒ **閉形式 T\\* = S/c は β に不変で正しい**（c92 ① の構造は生存）。**床の高さは β 律速で c92 は過小**。")
say("")

# ================================================================ B4 + B6 会場
say("## B4/B6. 会場無料の反事実の独立再計算 ＋ コスト倍率 λ")
say("")
say("arm ≡ −2·P(short)·E[y|short]（＝門ゼロのときの受動ロング超過）／ d = arm − 定額門。")
say("d > 0 に必要なスプレッド倍率 λ\\* = arm / 定額門（λ\\* > 1 なら現行コストでも超過）。")
say("")
ARMPOS = {"ins": 0, "oos": 0}
ARMGT = {"ins": 0, "oos": 0}
NCELL = {"ins": 0, "oos": 0}
LAM = []
for tag in ("ins", "oos"):
    for nm in NAMES:
        for h, o in cells(nm, tag):
            arm = -2.0 * o["pshort"] * o["eyshort"]
            NCELL[tag] += 1
            ARMPOS[tag] += int(arm > 0)
            ARMGT[tag] += int(arm > o["gf"])
            if tag == "oos":
                LAM.append((nm, h, arm, o["gf"], arm / o["gf"] if o["gf"] > 0 else float("nan"), o["d"]))
say("| 窓 | セル数 | arm > 0 | **arm > 定額門（= 会場無料でも超過）** |")
say("|---|---|---|---|")
for tag in ("ins", "oos"):
    say("| %s | %d | %d | **%d** |" % ("在" if tag == "ins" else "外", NCELL[tag], ARMPOS[tag], ARMGT[tag]))
say("")
say("外 36 セルの λ\\*（降順 上位 8）:")
say("")
say("| 銘柄 | h | arm | 定額門 | **λ\\* = arm/門** | d | d(λ=2) | d(λ=0.5) |")
say("|---|---|---|---|---|---|---|---|")
for nm, h, arm, gf, lam, d in sorted(LAM, key=lambda r: -r[4])[:8]:
    say("| %s | %d | %+.5f | %.5f | **%+.3f** | %+.5f | %+.5f | %+.5f |"
        % (nm, h, arm, gf, lam, d, arm - 2.0 * gf, arm - 0.5 * gf))
say("")
say("- **B4 破壊条件（外に λ\\* > 1 のセルが 1 つでも）= %s**（最大 λ\\* = %+.3f）"
    % ("成立＝破壊" if max(r[4] for r in LAM) > 1.0 else "不成立＝c92 A1 を独立再現", max(r[4] for r in LAM)))
say("- **B6 コスト 2 倍**: 外で d(λ=2) > 0 は %d/36 ／ **メイカー λ=0.5** でも %d/36。"
    % (sum(1 for r in LAM if r[2] - 2.0 * r[3] > 0), sum(1 for r in LAM if r[2] - 0.5 * r[3] > 0)))
say("")

# ================================================================ B3 carry 片側
say("## B3. 保有比例門は相殺しない（継続がショートの間はロング金利を払わない）")
say("")
say("対称金融（ロングは κ 払う・ショートは κ 受け取る）なら d_carry = d + 2·P(short)·保有門。")
say("これは**規則に最も有利な記帳**（実際の小売 CFD は両側払いもある）＝上界として読む。")
say("")
say("| 窓 | セル数 | d < 0 | **d_carry < 0** | 符号反転 | 反転率 | 2P·保有門 の中位 [R] | 定額門 の中位 [R] |")
say("|---|---|---|---|---|---|---|---|")
FLIP = {}
for tag in ("ins", "oos"):
    n0 = n1 = fl = 0
    adds, gfs = [], []
    for nm in NAMES:
        for h, o in cells(nm, tag):
            add = 2.0 * o["pshort"] * o["gc"]
            dc = o["d"] + add
            n0 += int(o["d"] < 0); n1 += int(dc < 0); fl += int(o["d"] < 0 <= dc)
            adds.append(add); gfs.append(o["gf"])
    FLIP[tag] = fl
    say("| %s | %d | %d | **%d** | %d | %.3f | %.5f | %.5f |"
        % ("在" if tag == "ins" else "外", NCELL[tag], n0, n1, fl, fl / NCELL[tag],
           float(np.median(adds)), float(np.median(gfs))))
say("")
say("- **B3 破壊条件（外の反転 ≥ 12/36）= %s**（実測 %d/36）。"
    % ("成立＝破壊" if FLIP["oos"] >= 12 else "不成立", FLIP["oos"]))
say("- ただし **2P(short)·保有門 は定額門と同じ桁**＝「保有門は相殺」という ② の一文は**近似であり無害ではない**。")
say("  carry 年 10%% なら add は 3.33 倍。参考: 外で d + 3.33·2P·保有門 > 0 は %d/36。"
    % sum(1 for nm in NAMES for h, o in cells(nm, "oos") if o["d"] + 3.3333 * 2.0 * o["pshort"] * o["gc"] > 0))
say("")

# ================================================================ B1 本命
say("## B1. ★本命 — c92 の閉鎖規則 `max_h (d/MDE) < 0.5` の校正（何 R の優位なら発火しないか）")
say("")
say("ε_escape = min over {窓, h} (0.5·MDE_h − d_h)。これ以上の一定優位 [R/本] が実在すれば R2 は発火しない。")
say("ε_R1 = h\\* セルで R1（d>0 ∧ t_d≥2 ∧ max_h d/MDE ≥ 1）が成立するのに必要な一定優位。")
say("")
say("| 銘柄 | 外 max(d/MDE) | 在 max(d/MDE) | **ε_escape [R/本]** | 達成 h / 窓 | 床 g_min(β実測) | **ε_escape / 床** | ε_R1 [R/本] | ε_R1 / 床 |")
say("|---|---|---|---|---|---|---|---|---|")
EPS = {}
for nm in NAMES:
    rows = []
    for tag in ("ins", "oos"):
        for h, o in cells(nm, tag):
            mde = MDE_K * o["se_d"]
            rows.append((0.5 * mde - o["d"], h, tag, mde, o["d"]))
    eps, hh, tg, mde_h, d_h = min(rows, key=lambda r: r[0])
    mo = max(MDE_K and o["d"] / (MDE_K * o["se_d"]) for h, o in cells(nm, "oos"))
    mi = max(o["d"] / (MDE_K * o["se_d"]) for h, o in cells(nm, "ins"))
    hs = [(h, o) for h, o in cells(nm, "ins")]
    hst = max(hs, key=lambda r: r[1]["t_d"])[0]
    b = ST[nm][hst]["oos"]
    # R1: d>0 かつ t>=2 かつ max_h d/MDE>=1。h* セルで t>=2 になる ε と、格子 max が 1 になる ε の大
    e1 = 2.0 * b["se_d"] - b["d"]
    e2 = min(1.0 * MDE_K * o["se_d"] - o["d"] for h, o in cells(nm, "oos"))
    eR1 = max(e1, e2)
    gm = FLOOR[nm][2]
    EPS[nm] = (eps, eR1, gm)
    say("| %s | %+.2f× | %+.2f× | **%+.4f** | h=%d / %s | %.4f | **%.1f×** | %+.4f | %.1f× |"
        % (nm, mo, mi, eps, hh, "在" if tg == "ins" else "外", gm, eps / gm, eR1, eR1 / gm))
say("")
say("### B1b. 注入テスト（c92 の規則をそのまま再実行・d に一定 ε を足すだけ・SE 不変）")
say("")
say("| 注入 ε [R/本] | ε/床(XAU) | XAU 判定 | US500 判定 | US100 判定 |")
say("|---|---|---|---|---|")
def verdict(nm, eps):
    mo = max((o["d"] + eps) / (MDE_K * o["se_d"]) for h, o in cells(nm, "oos"))
    mi = max((o["d"] + eps) / (MDE_K * o["se_d"]) for h, o in cells(nm, "ins"))
    hs = [(h, o) for h, o in cells(nm, "ins")]
    hst = max(hs, key=lambda r: (r[1]["d"] + eps) / r[1]["se_d"])[0]
    b = ST[nm][hst]["oos"]
    d = b["d"] + eps; t = d / b["se_d"]
    if d > 0 and t >= 2.0 and mo >= 1.0:
        return "R1 候補（族 p 要）"
    if mo < 0.5 and mi < 0.5:
        return "**R2 CLOSED**"
    return "R3 UNDECIDED"
for eps in (0.0, 0.01, 0.025, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
    say("| %+.3f | %.1f× | %s | %s | %s |"
        % (eps, eps / FLOOR["XAU"][2], verdict("XAU", eps), verdict("US500", eps), verdict("US100", eps)))
say("")
say("### B1c. 「床ぶんの優位」は棄却できるか（各セルの MDE が床の何倍か）")
say("")
say("帰無 d=0 の片側検定でなく、**対立 d = +g_min（床ぶん受動を超える）を棄却できるセル数**を数える。")
say("棄却できる ⟺ d + MDE < g_min（＝ MDE が十分小さい）。")
say("")
say("| 銘柄 | 窓 | セル | **MDE/床 の中位** | MDE/床 の最小 | 対立 d=+床 を棄却できるセル | 対立 d=+3床 を棄却 |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    gm = FLOOR[nm][2]
    for tag in ("ins", "oos"):
        rs = cells(nm, tag)
        rat = [MDE_K * o["se_d"] / gm for h, o in rs]
        k1 = sum(1 for h, o in rs if o["d"] + MDE_K * o["se_d"] < gm)
        k3 = sum(1 for h, o in rs if o["d"] + MDE_K * o["se_d"] < 3.0 * gm)
        say("| %s | %s | %d | **%.1f×** | %.1f× | %d/%d | %d/%d |"
            % (nm, "在" if tag == "ins" else "外", len(rs), float(np.median(rat)), min(rat), k1, len(rs), k3, len(rs)))
say("")

# ================================================================ B5 多重検定
say("## B5. 多重検定（Holm・t_d の両側 正規近似）")
say("")
def holm(ps):
    idx = np.argsort(ps); adj = np.empty(len(ps)); run = 0.0
    for r, i in enumerate(idx):
        v = (len(ps) - r) * ps[i]
        run = max(run, v); adj[i] = min(1.0, run)
    return adj
from math import erfc
def p2(t):
    return erfc(abs(t) / math.sqrt(2.0))
for tag in ("ins", "oos"):
    rs = [(nm, h, o) for nm in NAMES for h, o in cells(nm, tag)]
    ps = np.array([p2(o["t_d"]) for _, _, o in rs])
    adj = holm(ps)
    pos = [(nm, h, o, adj[i]) for i, (nm, h, o) in enumerate(rs) if o["d"] > 0]
    say("**%s（%d セル）**: d > 0 のセル = %d 個。" % ("在" if tag == "ins" else "外", len(rs), len(pos)))
    for nm, h, o, a in pos:
        say("  - %s h=%d: d %+.5f t %+.2f 生 p %.4f **Holm p %.4f**" % (nm, h, o["d"], o["t_d"], p2(o["t_d"]), a))
    if not pos:
        say("  - なし。")
    say("")
say("- **B5 = 私の負け（c92 を守る方向）**: 在の唯一の正セルは多重性の後も当然残らない。")
say("")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
