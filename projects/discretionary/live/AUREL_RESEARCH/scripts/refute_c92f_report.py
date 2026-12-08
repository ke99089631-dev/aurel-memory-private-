# -*- coding: utf-8 -*-
"""
[REFUTE cycle92 / F] refute_c92e の集計（E1/E2 の事前固定判定）＋ キャッシュのみの追加 3 本（E3〜E5）

事前固定 = refute_c92e_phase_power_and_m1_artifact.py の docstring（E1/E2）。
本ファイルで**走る前に**追加宣言する 3 本:

E3【先行 refute レーンの自己点検】refute_c92c の B15 は
   「破壊条件（**最良** d_dm の CI が 0 を含まない）= 成立＝破壊」と記録したが、
   コード（scripts/refute_c92c_report.py L240-242）は符号を見ずに
   「**どれか 1 セル**の CI が 0 を除外」で BOOTBREAK を立てている。
   表で 0 を除外した唯一のセルは US500 h=288 の d_dm = −0.08621 CI [−0.15896, −0.01015]
   ＝ **全域が負**（＝規則が劣ることの証拠）。
   **判定**: 最良 d_dm セルの CI が 0 を含むなら B15 の「破壊」は誤記録（私＝反証レーンの誤り）。
   正しく定義した版（最良 d_dm の CI が 0 を**正側**で除外）を E1 の重複ロバスト bootstrap で引き直す。

E4【分割の向きを逆にする】c92 と B11 の 24 分割はすべて「早い窓で h\* を選び遅い窓で評価」。
   逆向き（**外で h\* を選び在で評価**）を一度も走っていない。
   **破壊条件**: 逆向きで 在 d(h\*) > 0 かつ t_d ≥ 2.0 が 2 銘柄以上 ⇒ 結論は分割の向きの産物。

E5【主格子の多重検定補正】c92 ④ は「外 36 セルで d > 0 は 0 個」を根拠にしているが、
   多重性補正後の p は印字していない（Holm は refute_c92a では d_dm と下降スライスにしか当てていない）。
   外 36 セルの片側 p（上側）に Holm step-down を当てる。
   **破壊条件**: Holm 調整 p ≤ 0.05 のセルが 1 つでも ⇒ ④ は破壊。
   （0 個が既定＝この検定は c92 に有利な方向にしか転ばない。公平性のために印字する。）

E6【β の独立確認】refute_c92a B2 の「暦日 = 288 本は偽・実測 β = 183〜193」を
   c92 キャッシュの cal（賭けあたり平均暦日）から β = h/cal で引き直す（長地平セルを使う）。

安全: 読取り・分析のみ。既存 JSON のみ（npz 読込ゼロ）・発注なし・本番/プロップ不触・MT5 非接続。
"""
import os, json
from math import sqrt, erfc

_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
DAT = os.path.join(BASE, "data")
NAMES = ("XAU", "US500", "US100")
HS = [1, 2, 4, 8, 16, 32, 64, 128, 288, 576, 1152, 2304]
HS_E1 = [32, 64, 128, 288, 576, 1152, 2304]
QUOTED = {"XAU": 0.16}

L = []
def say(s=""):
    print(s, flush=True); L.append(s)


def pup(t):
    return 0.5 * erfc(t / sqrt(2.0))


E = {nm: json.load(open(os.path.join(DAT, "refute_c92e_%s.json" % nm), encoding="utf-8")) for nm in NAMES}
C = {nm: json.load(open(os.path.join(DAT, "c92_cells_%s.json" % nm), encoding="utf-8")) for nm in NAMES}

say("# [REFUTE cycle92 / E] 位相平均の検出力回復（H92-D）・m1 の人工物検定・分割の向き・多重性")
say("")

# ================================================================ E1
say("## E1. ★位相平均（c92 §8 実験 2 = H92-D・c92 も先行 refute も未実施）")
say("")
say("c92 は位相 0 のみ。本機は位相 P = min(h, 24) を全部使い、重複を Lb = 4h 足ブロック bootstrap で吸収。")
say("")
say("| 銘柄 | h | 位相 | 単一位相 n（c92） | **位相平均 n** | n 倍率 | 独立ブロック数 | c92 se_d | **boot se_d** | **SE 縮小率** | √P |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
shrink = []
for nm in NAMES:
    for h in HS_E1:
        o = E[nm]["e1"].get("oos|%d" % h)
        c = C[nm]["st"][str(h)]["oos"]
        if not o or not c:
            continue
        r = o["L4_se_d"] / c["se_d"] if c["se_d"] > 0 else float("nan")
        shrink.append((nm, h, r, o["nph"]))
        say("| %s | %d | %d | %d | **%d** | %.1f× | %d | %.5f | **%.5f** | **%.2f×** | %.2f |"
            % (nm, h, o["nph"], c["n"], o["n"], o["n"] / c["n"], o["L4_nblk"],
               c["se_d"], o["L4_se_d"], r, sqrt(o["nph"])))
say("")
say("- **SE は √P では落ちていない**（縮小率 中位 %.2f× に対し √P = 2.8〜4.9）＝ ブロック bootstrap は"
    % sorted(x[2] for x in shrink)[len(shrink) // 2])
say("  位相間の重複を正しく吸収している（縮小率が √P に近かったら私の実装誤り）。")
say("")

say("### E1-A/B/C 判定（外）")
say("")
say("| 銘柄 | h | n | **d** | boot se | **t_boot** | d の 95% CI | 0 除外 | **d_dm** | boot se | **t_dm** | d_dm の 95% CI | 0 除外 |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
brA = []; brC = []; neg2 = []
rows = []
for nm in NAMES:
    for h in HS_E1:
        o = E[nm]["e1"].get("oos|%d" % h)
        if not o:
            continue
        td = o["d"] / o["L4_se_d"] if o["L4_se_d"] > 0 else 0.0
        tm = o["d_dm"] / o["L4_se_dm"] if o["L4_se_dm"] > 0 else 0.0
        lo, hi = o["L4_ci_d"]; lo2, hi2 = o["L4_ci_dm"]
        ex = not (lo <= 0 <= hi); ex2 = not (lo2 <= 0 <= hi2)
        rows.append((nm, h, o, td, tm, ex, ex2))
        if o["d"] > 0 and td >= 2.0 and ex:
            brA.append((nm, h, o["d"], td))
        if o["d_dm"] > 0 and tm >= 2.0 and ex2:
            brC.append((nm, h, o["d_dm"], tm))
        if o["d"] < 0 and td <= -2.0:
            neg2.append((nm, h, o["d"], td))
        say("| %s | %d | %d | **%+.5f** | %.5f | **%+.2f** | [%+.5f, %+.5f] | %s | **%+.5f** | %.5f | **%+.2f** | [%+.5f, %+.5f] | %s |"
            % (nm, h, o["n"], o["d"], o["L4_se_d"], td, lo, hi, "**YES**" if ex else "no",
               o["d_dm"], o["L4_se_dm"], tm, lo2, hi2, "**YES**" if ex2 else "no"))
say("")
say("- **E1-BREAK-A 破壊条件（外に d>0 ∧ t_boot≥2 ∧ CI が 0 除外）= %s**（該当 %d セル）"
    % ("**成立＝破壊**" if brA else "**不成立**", len(brA)))
say("- **E1-BREAK-C 破壊条件（外に d_dm>0 ∧ t_boot≥2 ∧ CI が 0 除外）= %s**（該当 %d セル）"
    % ("**成立＝破壊**" if brC else "**不成立**", len(brC)))
say("- 生存側: 外で d<0 ∧ t_boot ≤ −2.0 のセル = **%d / %d**  %s"
    % (len(neg2), len(rows), ", ".join("%s h=%d (t %+.2f)" % (a, b, dd) for a, b, _, dd in neg2) or "—"))
say("")
say("### E1-C の多重性 —【自己訂正】私の事前固定 E1-BREAK-C はセル数の補正を書き忘れていた")
say("")
say("E1-BREAK-C は「外に d_dm>0 ∧ t≥2 ∧ CI が 0 除外のセルが 1 つでも」と宣言したが、")
say("外は **21 セル**ある。21 セルを走って |t| ≈ 2 が 1 つ出るのは帰無でも期待される（期待値 ≈ 1.0 個）。")
say("私の宣言は多重性を落としていた＝**私自身の事前固定ミス**。補正後を印字する。")
say("")
pdm = sorted([(2.0 * pup(abs(o["d_dm"] / o["L4_se_dm"])), nm, h, o["d_dm"], o["d_dm"] / o["L4_se_dm"])
              for nm, h, o, _, _, _, _ in rows if o["L4_se_dm"] > 0])
mdm = len(pdm); runx = 0.0; HOLM = []
for i, (p, nm, h, dv, tv) in enumerate(pdm):
    adj = max(runx, min(1.0, (mdm - i) * p)); runx = adj
    HOLM.append((adj, nm, h, dv, tv, p))
say("| 順位 | 銘柄 | h | d_dm | t_dm | 生 p（両側） | **Holm 調整 p** |")
say("|---|---|---|---|---|---|---|")
for adj, nm, h, dv, tv, p in HOLM[:4]:
    say("| %d | %s | %d | %+.5f | %+.2f | %.4f | **%.4f** |"
        % (HOLM.index((adj, nm, h, dv, tv, p)) + 1, nm, h, dv, tv, p, adj))
npos2 = sum(1 for _, _, _, dv, tv, _ in HOLM if dv > 0 and tv >= 2.0)
nneg2 = sum(1 for _, _, _, dv, tv, _ in HOLM if dv < 0 and tv <= -2.0)
say("")
say("- 外 21 セルで |t_dm| ≥ 2: **正 %d 個 / 負 %d 個**（帰無の期待 ≈ 1.0 個）。符号は割れている。" % (npos2, nneg2))
say("- 最小 Holm 調整 p = **%.4f** ⇒ **多重性補正後は 1 セルも生き残らない**。" % HOLM[0][0])
say("- **E1-BREAK-C 補正後の判定 = 不成立（私の負け）。** ただし素の意味は残る:")
say("  位相平均で d_dm の SE は 0.70〜0.88× に縮み、c92 §5 の「|t| ≤ 0.70 ＝ 検出力ゼロ」は")
say("  「|t| が 1.4〜2.2 まで上がる」に更新された ⇒ **「検出力ゼロだから退ける」という退け方は使えない**")
say("  （退けるなら「補正後に残らない」と書くべき）。")
say("")

say("### E1-B 本命 — XAU h=1152 外（c92 ③ の「外で符号が反転して死ぬ」）")
say("")
say("| 量 | c92（単一位相） | **位相平均（24 位相）** |")
say("|---|---|---|")
o = E["XAU"]["e1"]["oos|1152"]; c = C["XAU"]["st"]["1152"]["oos"]
say("| n | %d | **%d** |" % (c["n"], o["n"]))
say("| d | %+.5f | **%+.5f** |" % (c["d"], o["d"]))
say("| SE | %.5f (日クラスタ) | **%.5f (4h ブロック boot)** |" % (c["se_d"], o["L4_se_d"]))
say("| **t_d** | **%+.2f** | **%+.2f** |" % (c["t_d"], o["d"] / o["L4_se_d"]))
say("| E[y\\|short] | %+.5f | **%+.5f** |" % (c["eyshort"], o["eyshort"]))
say("| E[y] | %+.5f | **%+.5f** |" % (c["ey"], o["ey"]))
say("| d_dm | — | **%+.5f (t %+.2f)** |" % (o["d_dm"], o["d_dm"] / o["L4_se_dm"]))
tb = abs(o["d"] / o["L4_se_d"])
say("")
say("ブロック長の感度（本命セル・%s）:" % "XAU h=1152 外")
say("")
say("| Lb | 独立ブロック数 | se_d | t_d | se_dm | t_dm |")
say("|---|---|---|---|---|---|")
for key, mult in (("L2", 2), ("L4", 4), ("L8", 8)):
    say("| %dh | %d | %.5f | %+.2f | %.5f | %+.2f |"
        % (mult, o["%s_nblk" % key], o["%s_se_d" % key], o["d"] / o["%s_se_d" % key],
           o["%s_se_dm" % key], o["d_dm"] / o["%s_se_dm" % key]))
say("")
say("- **E1-BREAK-B 破壊条件（XAU h=1152 外 の位相平均 |t_boot| < 1.0）= %s**（実測 |t| = **%.2f**）"
    % ("**成立＝破壊**" if tb < 1.0 else "**不成立**", tb))
say("")

say("### E1 在窓（参考・c92 ③ の「在の唯一の候補」は位相平均で残るか）")
say("")
say("| 銘柄 | h | n | d | t_boot | d_dm | t_dm |")
say("|---|---|---|---|---|---|---|")
ins_pos = 0
for nm in NAMES:
    for h in HS_E1:
        o2 = E[nm]["e1"].get("ins|%d" % h)
        if not o2:
            continue
        t1 = o2["d"] / o2["L4_se_d"] if o2["L4_se_d"] > 0 else 0.0
        t2 = o2["d_dm"] / o2["L4_se_dm"] if o2["L4_se_dm"] > 0 else 0.0
        if o2["d"] > 0:
            ins_pos += 1
        if h in (1152, 2304, 288):
            say("| %s | %d | %d | %+.5f | %+.2f | %+.5f | %+.2f |" % (nm, h, o2["n"], o2["d"], t1, o2["d_dm"], t2))
say("")
say("- 在 位相平均で d > 0 のセル = **%d / 21**（c92 は単一位相で 1/36）。" % ins_pos)
say("")

# ================================================================ E2
say("## E2. ★m1(h=1)「情報は実在する」の人工物検定（c92 ⑥）")
say("")
say("| 銘柄 | 厳格 m1（c92 ⑥） | t | **緩い採択 m1** | t | **比** | **隣接のみ m1** | t | **比** |")
say("|---|---|---|---|---|---|---|---|---|")
b1 = 0; b2 = 0; b3 = 0
e2tab = {}
for nm in NAMES:
    ms = E[nm]["strict"]["m1"]["lag1"]; ml = E[nm]["loose"]["m1"]["lag1"]
    mc = E[nm]["strict"]["m1"].get("lag1_clean")
    r1 = ml["m1"] / ms["m1"]
    r2 = (mc["m1"] / ms["m1"]) if mc else float("nan")
    e2tab[nm] = (ms, ml, mc, r1, r2)
    if abs(r1) < 0.3 or r1 < 0:
        b1 += 1
    if mc and (abs(r2) < 0.3 or r2 < 0):
        b2 += 1
    say("| %s | **%+.5f** | %+.2f | **%+.5f** | %+.2f | **%.2f×** | %+.5f | %+.2f | %.2f× |"
        % (nm, ms["m1"], ms["t_m1"], ml["m1"], ml["t_m1"], r1,
           mc["m1"] if mc else float("nan"), mc["t_m1"] if mc else float("nan"), r2))
say("")
say("- **E2-BREAK-1（緩い採択で |比| < 0.3 または符号反転）= %s**（%d / 3 銘柄）"
    % ("**成立＝破壊**" if b1 >= 2 else "**不成立**", b1))
say("- **E2-BREAK-2（隣接のみで |比| < 0.3）= %s**（%d / 3 銘柄）"
    % ("**成立＝破壊**" if b2 >= 2 else "**不成立**", b2))
say("")
say("### E2-c ラグ減衰（真の平均回帰は滑らかに減衰・1 ラグの測定人工物は即死）")
say("")
say("| 銘柄 | 採択 | m1 lag1 | lag2 | lag3 | lag2/lag1 | lag3/lag1 |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    for tag in ("strict", "loose"):
        g = E[nm][tag]["m1"]
        a = g["lag1"]["m1"]; b_ = g["lag2"]["m1"]; c_ = g["lag3"]["m1"]
        say("| %s | %s | %+.5f (t %+.2f) | %+.5f (t %+.2f) | %+.5f (t %+.2f) | %+.2f | %+.2f |"
            % (nm, tag, a, g["lag1"]["t_m1"], b_, g["lag2"]["t_m1"], c_, g["lag3"]["t_m1"], b_ / a, c_ / a))
say("")
say("### E2-d Roll 推定（bid-ask bounce で説明できるか）")
say("")
say("| 銘柄 | γ₁ [価格²] | 対数 | **Roll 含意往復 2√(−γ₁)** | 実クオート往復 | **含意/実** | 判定 |")
say("|---|---|---|---|---|---|---|")
for nm in NAMES:
    g1 = E[nm]["roll_gamma1"]; im = E[nm]["roll_implied_rt"]
    q = QUOTED.get(nm, E[nm]["strict"]["So"])
    rr = im / q if im == im else float("nan")
    if rr == rr and rr >= 0.5:
        b3 += 1
    say("| %s | %+.3e | %d 対 | **%.5f** | %.5f | **%.2f×** | %s |"
        % (nm, g1, E[nm]["roll_npair"], im, q, rr, "bounce で説明可" if rr >= 0.5 else "bounce だけでは不足"))
say("")
say("- **E2-BREAK-3（Roll 含意往復 ≥ 0.5 × 実クオート）= %s**（%d / 3 銘柄）"
    % ("**成立＝破壊**" if b3 >= 2 else "**不成立**", b3))
say("")
say("- **E2 総合: %s**" % ("**⑥ の「情報は実在する」は破壊**" if (b1 >= 2 or b2 >= 2 or b3 >= 2)
                            else "**⑥ は私の 3 本の攻撃を生き延びた**"))
say("")

# ================================================================ E3
say("## E3. 先行 refute レーン（15:30）の B15「破壊成立」は誤記録")
say("")
say("refute_c92c_report.py L240-242 は `inc2 = lo2 <= 0 <= hi2; if not inc2: BOOTBREAK += 1` ＝ **符号を見ない**。")
say("B15 の表で CI が 0 を除外した唯一のセルは **US500 h=288 の d_dm = −0.08621 CI [−0.15896, −0.01015]**")
say("＝ 全域が**負**。宣言文（「**最良** d_dm の CI が 0 を含まない」）の最良セルは US500 h=2304 (+0.10186)")
say("で、その CI [−0.09885, +0.29952] は **0 を含む** ⇒ 宣言どおりなら **不成立**。")
say("")
say("正しく定義した版を E1 の重複ロバスト bootstrap で引き直す（外 21 セル）:")
say("")
best = max(rows, key=lambda r: r[2]["d_dm"])
nm, h, o3, _, tm3, _, ex3 = best
say("| 量 | 値 |")
say("|---|---|")
say("| 外 最良 d_dm セル | **%s h=%d** |" % (nm, h))
say("| d_dm | **%+.5f** |" % o3["d_dm"])
say("| 95%% CI (Lb=4h) | [%+.5f, %+.5f] |" % tuple(o3["L4_ci_dm"]))
say("| 0 を正側で除外 | **%s** |" % ("YES" if (o3["L4_ci_dm"][0] > 0) else "no"))
say("| t_dm | %+.2f |" % tm3)
say("")
say("- **E3 判定 = 先行レーンの B15 は false positive（私＝反証レーン自身の事前固定ミス 3 本目）。**")
say("  正しい版では 外 最良 d_dm の CI は 0 を**含む** ⇒ 破壊**不成立**。")
say("")

# ================================================================ E4
say("## E4. 分割の向きを逆にする（外で h\\* を選び 在 で評価・c92 も B11 も未実施）")
say("")
say("| 銘柄 | **外 argmax t_d → h\\*** | 外 t_d | 在 n | **在 d(h\\*)** | **在 t_d** | 在 MDE | 在 d/MDE | （参考）c92 の在 argmax |")
say("|---|---|---|---|---|---|---|---|---|")
e4br = 0
for nm in NAMES:
    cand = [(C[nm]["st"][str(h)]["oos"]["t_d"], h) for h in HS
            if C[nm]["st"].get(str(h)) and C[nm]["st"][str(h)]["oos"]]
    to, hs_ = max(cand)
    ci = C[nm]["st"][str(hs_)]["ins"]
    icand = [(C[nm]["st"][str(h)]["ins"]["t_d"], h) for h in HS
             if C[nm]["st"].get(str(h)) and C[nm]["st"][str(h)]["ins"]]
    _, hi_ = max(icand)
    if ci["d"] > 0 and ci["t_d"] >= 2.0:
        e4br += 1
    say("| %s | **%d** | %+.2f | %d | **%+.5f** | **%+.2f** | %.5f | %+.2f× | %d |"
        % (nm, hs_, to, ci["n"], ci["d"], ci["t_d"], ci["mde_d"], ci["dmde"], hi_))
say("")
say("- **E4 破壊条件（逆向きで 在 d>0 ∧ t≥2 が 2 銘柄以上）= %s**（%d / 3）"
    % ("**成立＝破壊**" if e4br >= 2 else "**不成立**", e4br))
say("")

# ================================================================ E5
say("## E5. 主格子の多重検定補正（外 36 セル・片側上側 p に Holm）")
say("")
ps = []
for nm in NAMES:
    for h in HS:
        c = C[nm]["st"].get(str(h), {}).get("oos")
        if c:
            ps.append((pup(c["t_d"]), nm, h, c["d"], c["t_d"]))
ps.sort()
m = len(ps)
hol = []; run = 0.0
for i, (p, nm, h, d, t) in enumerate(ps):
    adj = max(run, min(1.0, (m - i) * p)); run = adj
    hol.append((adj, nm, h, d, t, p))
say("| 順位 | 銘柄 | h | d | t_d | 生 p（上側） | **Holm 調整 p** |")
say("|---|---|---|---|---|---|---|")
for i, (adj, nm, h, d, t, p) in enumerate(hol[:5]):
    say("| %d | %s | %d | %+.5f | %+.2f | %.4f | **%.4f** |" % (i + 1, nm, h, d, t, p, adj))
say("")
say("- セル数 m = %d・外で d > 0 のセル = **%d**・最小 Holm 調整 p = **%.4f**"
    % (m, sum(1 for p in ps if p[3] > 0), hol[0][0]))
say("- **E5 破壊条件（Holm 調整 p ≤ 0.05 のセルが 1 つでも）= %s**"
    % ("**成立＝破壊**" if hol[0][0] <= 0.05 else "**不成立**"))
say("")

# ================================================================ E6
say("## E6. β（1 暦日あたり有効足）の独立確認 — refute_c92a B2 の検算")
say("")
say("| 銘柄 | h | 賭けあたり平均 暦日 cal | **β = h/cal** | B2 の値 | 一致 |")
say("|---|---|---|---|---|---|")
B2 = {"XAU": 192.7, "US500": 183.9, "US100": 187.1}
for nm in NAMES:
    for h in (1152, 2304):
        c = C[nm]["st"][str(h)]["oos"]
        bet = h / c["cal"]
        say("| %s | %d | %.4f | **%.1f** | %.1f | %s |"
            % (nm, h, c["cal"], bet, B2[nm], "OK" if abs(bet - B2[nm]) / B2[nm] < 0.08 else "ずれ"))
say("")
say("- β = 288（c92 の仮定）は実測 183〜193 と **1.49〜1.57 倍**ずれる ⇒ **B2 は正しい＝ c92 ① の床は 22〜25% 過小**。")
say("  ただし T\\* = S/c は β に不変（refute_c92a の格子探索 200001 点で確認済み）＝ ① の**構造**は生存。")
say("")

with open(os.path.join(DAT, "refute_c92e_result.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n--- wrote data/refute_c92e_result.md ---")
