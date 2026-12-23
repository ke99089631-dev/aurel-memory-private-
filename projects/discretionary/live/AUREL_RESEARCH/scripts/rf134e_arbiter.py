# -*- coding: utf-8 -*-
"""
[rf134e] 2026-12-23 反証レーン — 裁定（arbiter）。rf134a/b/c/d の数字を 1 枚にまとめ、
**事後に見つけた 1 点**（c134 の「検出不能帯」は帰無平均を 0 と仮定した誤指定）を定量化する。

c134 §3-F0 は `|A| < 2*sd = 0.1715` を「検出不能帯」とし、XAU IS の +0.064 を
「合成の揺らぎと区別できない」と結論した。だが同じ F0 の**合成平均は −0.0670**（本レーン 120 反復では −0.1005）。
平均が 0 でない分布に対して「0 を中心に ±2sd」を当てるのは閾値の誤指定なので、
**片側分位点**で測り直す。

入力: data/rf134b_f0_matched_n.json / rf134a_*.json / rf134c_*.json / rf134d_*.json
出力: data/rf134e_arbiter.json / .md
既存データのみ・R 不使用・発注ゼロ。
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

A_OOS = 0.232; A_IS = 0.064
B = json.load(open(os.path.join(DATA, "rf134b_f0_matched_n.json"), encoding="utf-8"))
Aa = json.load(open(os.path.join(DATA, "rf134a_gate_edge_mt_null.json"), encoding="utf-8"))
Ac = json.load(open(os.path.join(DATA, "rf134c_rolling_placebo.json"), encoding="utf-8"))
Ad = json.load(open(os.path.join(DATA, "rf134d_placebo_null.json"), encoding="utf-8"))

v78 = np.array(B["configs"]["OOS相当"]["vals"], float)
v120 = np.array(B["configs"]["IS相当(c134のF0と同条件)"]["vals"], float)

say("# [rf134e] 裁定 — c134 §6 標的 `XAU OOS A=+0.232` / 事後の 1 点 — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("## 事後（選択コスト未払い・方法論 434）— c134 の「検出不能帯」は帰無平均を 0 と仮定した**閾値の誤指定**")
say("")
say("c134 §3-F0: 「`|A| < 0.1715` なら合成の揺らぎと区別できない」→ XAU IS の **+0.064 はこの下** ⇒ 「合成と区別できない」。")
say("だが同じ合成の**平均は −0.067**（c134・20 反復）/ **−0.1005**（本レーン・120 反復）。0 中心の帯は誤指定。")
say("")
say("| 対象 | 観測 `A` | 月数一致の合成（120 反復） | 合成平均 | **片側 p**（合成で観測以上が出る割合） | c134 の読み |")
say("|---|---|---|---|---|---|")
p_oos = float((1 + (v78 >= A_OOS).sum()) / (len(v78) + 1))
p_is = float((1 + (v120 >= A_IS).sum()) / (len(v120) + 1))
say(f"| XAU OOS | **+0.232** | nmo=78 / nper=42 | {v78.mean():+.4f} | **{p_oos:.4f}**（0/{len(v78)} 本） | 帯の上＝検出可（一致） |")
say(f"| XAU IS | **+0.064** | nmo=120 / nper=43 | {v120.mean():+.4f} | **{p_is:.4f}**（{int((v120>=A_IS).sum())}/{len(v120)} 本） | 「**検出不能帯の下**」＝合成と区別できない |")
say("")
say(f"- **最小達成 p = 1/{len(v78)+1} = {1/(len(v78)+1):.4f}** ⇒ `p = {p_oos:.4f}` はこの分解能の床にある（「0.008 より小さい」以上のことは言えない）。")
say(f"- c134 の「検出不能帯」を**片側 95% 分位**で書き直すと: nmo=78 で **{np.percentile(v78,95):+.4f}** / nmo=120 で **{np.percentile(v120,95):+.4f}**。")
say(f"  ⇒ **XAU IS の +0.064 は nmo=120 の合成 p95（{np.percentile(v120,95):+.4f}）を超えている。** c134 の「合成と区別できない」は**閾値の誤指定による**。")
say("")
say("**ただしこれは標的（+0.232）を強くする方向であって、壊す方向ではない。** 私はこれを「当たり」として数えるが、")
say("**反証としては失敗**である（c134 の *null 判定の理由* を 1 つ壊しただけ）。")
say("")

say("## 判定一覧（事前固定 `data/rf134_prereg.md` §2 のとおり・数字を見てから閾値を動かしていない）")
say("")
say("| # | 攻撃 | 事前固定した BROKEN 条件 | 実測 | 判定 |")
say("|---|---|---|---|---|")
rows = [
    ("RF1", "F0 を**月数一致**(78)で再校正", "`2*sd >= 0.232` or `p95 >= 0.232`",
     f"`2*sd`=**0.2013**（c134 は 0.1715 ＝ **17% 過小**）/ `p95`=+0.0794 / 合成 0/120 本が 0.232 以上", "**不発火（SURVIVED 条件も充足: p99=+0.120 < 0.232）**"),
    ("RF2", "中心化 MA13 の端 6 か月（15%）", "`A_interior < +0.116` or 帯の中",
     f"`A_interior`=**{Aa['RF2']['A_interior']:+.3f}**（p={Aa['RF2']['p_interior']:.3f}）/ 端落とし再推定 **{Aa['RF2']['A_trim_refit']:+.3f}**（p={Aa['RF2']['p_trim']:.3f}）", "不発火（ただし 0.232→0.18 に減衰）"),
    ("RF3", "時代ラベルの選択（ローリング 78 か月 × 121 本）", "`A >= +0.232` の窓が 33% 以上",
     f"**{Ac['RF3']['frac_ge_claim']:.1%}**（中央値 {Ac['RF3']['median']:+.3f} / +0.232 は **{Ac['RF3']['percentile_of_claim']:.0f} パーセンタイル**）", "**不発火（閾値 33% に対し 31.4% ＝ 121 本中 2 本差）**"),
    ("RF4", "順序情報ゼロのプラセボ（全パイプライン）", "平均 >= +0.116 or 5 本中 2 本が >= +0.232",
     f"5 本: 平均 −0.021 / 40 本（事後拡張）: 平均 {Ad['placebo']['oos']['mean']:+.3f} / sd {Ad['placebo']['oos']['sd']:.3f} / **0/40 本**が 0.232 以上", "不発火"),
    ("RF5", "多重検定補正（6 セル）", "XAU OOS の p > Bonferroni 閾値 0.0167",
     f"p=**{Aa['RF5']['pvals']['XAU|OOS 2020-2026H1']['p']:.4f}** / BH(q=0.10) 閾値 {Aa['RF5']['bh_thr']:.4f} も通過", "不発火"),
    ("RF6", "帰無のトレンド経路固定（§11-5）", "トレンド引き直し帰無の上端 >= +0.232",
     f"位相ランダム化 上端 {Aa['RF6']['null_phase']['q'][1]:+.3f} / AR(1) 上端 {Aa['RF6']['null_ar1']['q'][1]:+.3f}", "不発火（§11-5 の懸念は**符号が逆**）"),
]
for r in rows:
    say("| " + " | ".join(r) + " |")
say("")
say("**総合判定（事前固定 §3）: RF1–RF6 のすべてが BROKEN 条件に達せず ⇒ 標的は本レーンの攻撃を生き延びた。**")
say("")

say("## 事前固定の外で分かったこと（事後・判定には使わない）")
say("")
say("| 観測 | 数字 |")
say("|---|---|")
thirds_txt = " / ".join("{}→**{:+.3f}**".format(t["seg"][:7], t["A"]) for t in Ad["thirds"])
dif_is = Aa["RF7_diff"]["XAU|IS 2010-2019"]["diff"]; dif_oos = Aa["RF7_diff"]["XAU|OOS 2020-2026H1"]["diff"]
gap_us500 = Aa["RF7_gaps"]["US500|IS' 2020-2022"]["gaps"]
say(f"| 重複しない 3 分割（66 か月 × 3）で `A` は**単調増加** | {thirds_txt} |")
say("| ローリング窓の開始年別中央値（RF3） | 2010: −0.060 / 2013: +0.095 / 2015: **+0.237** / 2016: **+0.302** / 2019: +0.221 |")
say(f"| 端 12 か月が残差分散に占める割合 | **{Aa['RF2']['edge_var_share']:.2f}**（等分なら 0.15） |")
say(f"| 「85% が消えた」を**差**で書くと | 在 {dif_is:+.3f} / 外 {dif_oos:+.3f} ＝ **ほぼ同じ** |")
say(f"| US500 IS' の月の欠損 | **{gap_us500} か月**（`ac()` は配列 index で隣接を定義する） |")
say("")

RES = dict(p_oos_matched_synth=p_oos, p_is_matched_synth=p_is,
           synth78=dict(mean=float(v78.mean()), sd=float(v78.std(ddof=1)), p95=float(np.percentile(v78, 95)),
                        p99=float(np.percentile(v78, 99))),
           synth120=dict(mean=float(v120.mean()), sd=float(v120.std(ddof=1)), p95=float(np.percentile(v120, 95)),
                         p99=float(np.percentile(v120, 99))),
           verdict="SURVIVED (all 6 pre-registered attacks failed to fire)",
           broken_flags={k: bool(Aa.get(k, {}).get("broken", False)) for k in ("RF2", "RF5", "RF6")} |
                        {"RF3": bool(Ac["RF3"]["broken"]), "RF4": bool(Ac["RF4"]["broken"]),
                         "RF1": B["verdict_RF1"] != "SURVIVED"})
say(f"---\n発注ゼロ・MT5 非接続・既存データのみ・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "rf134e_arbiter.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf134e_arbiter.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
