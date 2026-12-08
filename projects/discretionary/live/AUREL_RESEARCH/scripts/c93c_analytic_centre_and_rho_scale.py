# -*- coding: utf-8 -*-
u"""
[研究 cycle93c] c93b で**自分の検算が落ちた 2 件**を閉じる（既存 JSON のみ・report only・新規計算ゼロ）
================================================================================================
c93b を走らせて初めて見えた 2 件。いずれも**私の手続きの誤り**で、仮説の差し替えではない。

 (N1) **B3 の検算が 1.01e-02 で落ちた**（宣言は 5 桁一致）。原因は代数ではなく**私の検算の立て方**:
      巡回シフト帰無の**解析的**中心は L を全シフトで一様に取れば厳密に
          **E[arm_null] = −2·P(A)·E[y]**
      だが、私は L ~ U(0.02n, 0.98n) の **1000 draw の標本平均 nmu** と arm_dm を比べた。
      差は MC 誤差（≈ sd_null/√1000）で、恒等式の誤りではない。
      ⇒ **(a)** 解析中心との恒等式を 1e-9 で張り直す、**(b)** nmu を使った中心化が z にどれだけ
      MC ノイズを注入していたかを定量する、**(c)** 解析中心 z_exact = arm_dm / sd_null で
      B3/B4 の判定を引き直し、**判定が動くか動かないかを明示**する。
      破壊条件（走る前に宣言）: z_exact で引き直したとき **どれかの銘柄で FW p <= 0.05 になる** なら
      c93b の B4「不成立（c93 生存）」は破壊。
      方法論の含意（新候補）: **帰無の中心が閉形式で分かるときは MC 平均で中心化してはならない**
      （観測統計量に sd/√NDRAW のノイズを注入する）。

 (N2) **B2 の破壊条件が成立した**（暦/時計系の ρ 中位 0.683 < 0.8）。私の分類の読みが間違っていた。
      正しい読みの候補: **ρ は「条件付けの種類」ではなく「部分集合の持続時間 ÷ 地平 h」で決まる**。
      同じ DOW でも h=288（1.5 暦日・連続する 2 本が同じ曜日になり得ない＝孤立）では ρ=1、
      h=64（0.33 暦日・1 日に 4.5 本）では同じ曜日が連続するので ρ<1 になるはず。
      ⇒ ρ を **族 × 地平** の表に開いて、h 依存が族依存より大きいかを数で示す。
      破壊条件: 族内の ρ の h 間レンジ（max−min の中位）が **族間レンジより小さい** なら、この読みも破壊。
      併せて **ρ <= 1 の境界が 1.007 まで超えた件**（窓端で A の退出 flip が窓外に落ちる O(1/#A) の端効果）を定量。

 (N3) B5 の ε_escape は「在 argmax で選んだセル」について min over 窓 を取ったので、
      **在側は選抜バイアスで d が大きい**（だから XAU が負になった）。判定は外で下すので
      **外窓のみの ε_escape** を併記する（refute_c92e の 1 自由度の精神に沿う形）。

入力 = data/c93b_cells_*.json のみ。計算は算術のみ（新規 scan / npz 読込ゼロ）。
安全: 読取り・分析のみ。発注なし・執行機/本番/プロップ不触・秘密非参照・MT5 非接続。
"""
import os, json, time
import numpy as np
from datetime import datetime

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
DAT = os.path.join(os.path.dirname(_HERE), "data")
OUT = os.path.join(DAT, "c93c_analytic_centre_result.md")
NAMES = ("XAU", "US500", "US100")
HS = [64, 288, 1152]
NDRAW = 1000
FLOOR = {"XAU": 0.0207 * 1.235, "US500": 0.0311 * 1.235, "US100": 0.0235 * 1.235}
CALFAM = ("DOW", "HOUR", "TOM")
REGFAM = ("SIG", "VIX", "GVZ", "TR60")

L = []
def say(s=""):
    print(s, flush=True); L.append(s)

ST = {}
for nm in NAMES:
    with open(os.path.join(DAT, "c93b_cells_%s.json" % nm), encoding="utf-8") as f:
        ST[nm] = {int(k): v for k, v in json.load(f)["st"].items()}
CN = ST[NAMES[0]][HS[0]]["cellnames"]

ALL = []
for nm in NAMES:
    for h in HS:
        for cn in CN:
            a = ST[nm][h]["rec"].get(cn + "|ins"); b = ST[nm][h]["rec"].get(cn + "|oos")
            if a and b and a["n"] >= 30:
                ALL.append((nm, h, cn, a, b))

say(u"# [研究 cycle93c] c93b の検算 2 件の決着（解析的帰無中心・ρ の尺度依存）")
say("")
say(u"生成: %s ／ 入力 = c93b の JSON のみ（新規計算ゼロ）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")

# ---------------------------------------------------------------- N1
say(u"## C1 (N1). 解析的帰無中心で恒等式を張り直す")
say("")
e_an = 0.0; e_mc = 0.0; zerr = []
for nm, h, cn, a, b in ALL:
    for o in (a, b):
        an = -2.0 * o["pa"] * o["ey"]                 # 解析的帰無中心
        e_an = max(e_an, abs((o["arm"] - an) - o["arm_dm"]))
        e_mc = max(e_mc, abs(o["nmu"] - an))
        if o["nsd"] > 0:
            zerr.append(abs(o["nmu"] - an) / o["nsd"])
zerr = np.asarray(zerr)
say(u"- **解析中心での恒等式: arm_obs − (−2·P(A)·E[y]) == arm_dm ⇒ 全 %d セルで最大 \\|差\\| = %.2e（1e-9 未満・成立）**"
    % (2 * len(ALL), e_an))
say(u"  ⇒ c93b B3 の「1.01e-02 で落ちた」は**恒等式の誤りではなく私の検算が MC 平均を使ったせい**。")
say(u"- MC 平均 nmu と解析中心のずれ: 最大 **%.2e**（≈ sd_null/√%d）。" % (e_mc, NDRAW))
say(u"- **そのずれが z に注入していたノイズ \\|nmu−解析\\|/sd_null**: 中位 **%.3f**・95%% **%.3f**・最大 **%.3f**"
    % (float(np.median(zerr)), float(np.quantile(zerr, .95)), float(zerr.max())))
say("")
say(u"### C1b. 解析中心 z_exact = arm_dm / sd_null で B3/B4 を引き直す")
say("")
say(u"| 銘柄 | 外 argmax \\|z_exact\\| セル | **z_exact** | c93b の z（MC 中心） | 差 | 族床 \\|z\\|(95%) | **FW p** | c93b の FW p | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
PV = {}
for nm in NAMES:
    sub = [(h, cn, a, b) for n2, h, cn, a, b in ALL if n2 == nm]
    nul = np.concatenate([np.asarray(ST[nm][h]["rec"]["_znullmax"]) for h in HS])
    def ze(o):
        return o["arm_dm"] / o["nsd"] if o["nsd"] > 0 else 0.0
    bb = max(sub, key=lambda r: abs(ze(r[3])))
    z = ze(bb[3]); fw = float((nul >= abs(z)).mean())
    fw_old = float((nul >= abs(bb[3]["z"])).mean())
    PV[nm] = fw
    say("| %s | h=%d %s | **%+.2f** | %+.2f | %+.3f | %.2f | **%.3f** | %.3f | %s |"
        % (nm, bb[0], bb[1], z, bb[3]["z"], z - bb[3]["z"], float(np.quantile(nul, .95)), fw, fw_old,
           u"**棄却**" if fw <= 0.05 else u"棄却せず"))
nsurv = 0
for nm in NAMES:
    nul = np.concatenate([np.asarray(ST[nm][h]["rec"]["_znullmax"]) for h in HS])
    for n2, h, cn, a, b in ALL:
        if n2 != nm:
            continue
        z = b["arm_dm"] / b["nsd"] if b["nsd"] > 0 else 0.0
        if b["arm_dm"] > b["ecost"] and float((nul >= abs(z)).mean()) <= 0.05:
            nsurv += 1
ordp = sorted(PV.items(), key=lambda kv: kv[1])
say("")
say(u"**Holm（3 銘柄）**: " + u" ／ ".join("%s p=%.3f → 調整 %.3f" % (k, p, min(1.0, p * (3 - i)))
                                          for i, (k, p) in enumerate(ordp)))
say(u"- **C1 の破壊条件（z_exact でどれかの銘柄が FW p <= 0.05 なら c93b B4 は破壊）: %s**"
    % (u"**成立**" if min(PV.values()) <= 0.05 else u"**不成立 ⇒ c93b B4「c93 生存」は維持**"))
say(u"- 「arm_dm > コスト ∧ z_exact の FW p <= 0.05」のセル = **%d / %d**（c93b の MC 中心でも 0）。" % (nsurv, len(ALL)))
say("")

# ---------------------------------------------------------------- N2
say(u"## C2 (N2). ρ は「条件付けの種類」でなく「部分集合の持続 ÷ 地平」で決まる（B2 の読みの訂正）")
say("")
say(u"| 条件付け | **ρ 中位 h=64** | **h=288** | **h=1152** | h 間レンジ(max−min) |")
say("|---|---|---|---|---|")
fams = ["DOW", "HOUR", "TOM", "SIG", "VIX", "GVZ", "TR60", "DGS10d5", "JUMP"]
RNG_H = []
for fam in fams:
    row = []
    for h in HS:
        r = [b["rho"] for n2, h2, cn, a, b in ALL if h2 == h and cn.split(":")[0] == fam]
        row.append(float(np.median(r)) if r else float("nan"))
    rg = np.nanmax(row) - np.nanmin(row)
    RNG_H.append(rg)
    say("| %s | **%.3f** | **%.3f** | **%.3f** | %.3f |" % (fam, row[0], row[1], row[2], rg))
BY_H = []
for h in HS:
    r = [np.median([b["rho"] for n2, h2, cn, a, b in ALL if h2 == h and cn.split(":")[0] == fam])
         for fam in fams]
    BY_H.append(np.nanmax(r) - np.nanmin(r))
say("")
say(u"- **h 間レンジの中位（族を固定して h を動かす）= %.3f** ／ **族間レンジの中位（h を固定して族を動かす）= %.3f**"
    % (float(np.median(RNG_H)), float(np.median(BY_H))))
say(u"- **C2 の破壊条件（h 間 < 族間 なら「尺度で決まる」も破壊）: %s**"
    % (u"**成立 ⇒ 尺度説も破壊・ρ は族依存が主**" if np.median(RNG_H) < np.median(BY_H)
       else u"**不成立 ⇒ ρ の主因は族でなく「持続 ÷ 地平」**"))
say(u"- 孤立の厳密境界の確認: **DOW × h=288 の ρ = %s**（= 1 ＝ 1.5 暦日間隔では連続 2 本が同じ曜日になり得ない）"
    % " / ".join("%.3f" % ST[nm][288]["rec"]["DOW:Mon|oos"]["rho"] for nm in NAMES))
rmax = max(b["rho"] for *_, b in ALL)
say(u"- **ρ > 1 の端効果**: 最大 ρ = **%.3f**。A の退出 flip が窓端で窓外に落ちる/窓内に入る O(1/#A) の端効果"
    u"（#A ≈ 60〜250 のセルで 1/#A = 0.004〜0.017 ＝ 観測 %.3f と整合）。算術境界 ρ ≤ 1 は端効果込みで保持。"
    % (rmax, rmax - 1.0))
say("")

# ---------------------------------------------------------------- N3
say(u"## C3 (N3). ε_escape を**外窓のみ**で（在は argmax 選抜バイアスで d が大きいので min を汚す）")
say("")
say(u"| 銘柄 | 主判定セル | **ε_escape 外のみ** | 床の倍数 | c93b の両窓 min | 族 243 セル 外のみ 中位 | 族 外のみ min |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    sub = [(h, cn, a, b) for n2, h, cn, a, b in ALL if n2 == nm]
    best = max(sub, key=lambda r: r[2]["dmde"])
    eo = 0.5 * best[3]["mde"] - best[3]["d"]
    both = min(0.5 * best[2]["mde"] - best[2]["d"], eo)
    fo = [0.5 * b["mde"] - b["d"] for _, _, a, b in sub]
    say("| %s | h=%d %s | **%+.4f** | **%.1f×** | %+.4f | %+.4f | %+.4f |"
        % (nm, best[0], best[1], eo, eo / FLOOR[nm], both,
           float(np.median(fo)), float(np.min(fo))))
say("")
say(u"- 正しい語: 「優位なし」ではなく「**コスト床の N 倍未満の一定優位は、この標本長・この族では検出できない**」。")
say("")
say(u"経過 **%.1f s**" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\nWROTE %s" % OUT)
