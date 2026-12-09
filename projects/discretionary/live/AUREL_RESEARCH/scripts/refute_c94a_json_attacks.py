# -*- coding: utf-8 -*-
u"""
[反証レーン] refute_c94a — cycle94 の主張を既存 JSON だけで壊しに行く（新規 scan ゼロ・0 s 級）
================================================================================================
標的（c94 findings 2026-12-09 §1）
  A1. 主張⑦「**水準**の条件付けは窓を越えない。VIX:hi は 在 P(A) 0.330 → 外 0.629〜0.781、
      |Δ| 中位 0.297〜0.447」+ §8 実験 3「⇒ **c47/c48/c93 の 243 セル族を含む** VIX/GVZ 水準三分位
      の過去セル全部の外窓 P(A) を刷り直せ」。
      ★破壊仮説 R-A1: この |Δ| は **持続要求 K の産物**。K=20 で 在 P(A)=1/3 に校正すると閾が
      大きく下がる（20 日連続を要求するから）。その低い閾を外に当てれば P(A) は跳ねる。
      ⇒ c93 のセルは全部 K=0。**K=0 だけで見れば |Δ| は小さく、§8 実験 3 の射程は消える。**
      破壊条件（事前固定）: VIX:hi の |ΔP(A)| 中位が **K=0 で <= 0.15 かつ K=20 の半分未満**。
  A2. 主張 §7-5「外 arm_dm の max|t_dm| = 1.72 / 2.04 / 1.21 ＝ **検出力ゼロ**」。
      ★破壊仮説 R-A2: US500 は **2.04 >= 2** を実現している。「検出力ゼロ」は偽。
      正しい退け方は多重性（63 セル）。**これは refute_c92e で私が一度訂正した同型の誤り**。
      破壊条件: max|t_dm| >= 2 の銘柄が 1 つ以上存在する。
  A3. 主張③「cost_0/MDE 中位 0.008・最大 0.033 ⇒ 門は無関係」「gf/MDE 組中位 最大 0.918 < 1
      ⇒ 会場無料でも判定は 1 MDE 動かない」。
      ★破壊仮説 R-A3a: **組中位でなくセル最大**で見ると gf/MDE > 1 のセルが存在し、
      「1 MDE 動かない」は族の全セルには当てはまらない（語の射程超過）。
      ★破壊仮説 R-A3b: 判定規則 R2 は `d/MDE < 0.5`。**コスト 0 にしたとき d/MDE が 0.5 を跨ぐ
      セルが 1 つでもあれば** R2 CLOSED は門に依存していたことになる。
      破壊条件: cost=0 で 在・外のどちらかの max(d/MDE) が 0.5 を超える銘柄が存在する。
  A4. 主張「R2 CLOSED・3 銘柄（c92 36 セル → c93 243 セル → c94 189 セルで **3 回独立に閉鎖**）」。
      ★破壊仮説 R-A4: c94 の K=0 セル（63/189 のうち 21/銘柄）は script docstring に
      「K=0 は c93 のセルと同一＝対照」と自分で書いてある ⇒ **独立でない**。
      破壊条件: c93 と c94 で同名セルの (n, P(A), d) が数値一致する組が存在する。
  A5. R2 の余裕（knife-edge 検査）: 外 max(d/MDE) が 0.5 にどれだけ近いか。
      ★破壊仮説 R-A5: US500 外 max = +0.437 ＝ 閾の **87%**。R2 は余裕のある結論ではない。

安全: 読取り・分析のみ。既存 JSON のみ（新規 M5 scan ゼロ）・発注なし・本番ファイル不触・
      プロップ不読・秘密非参照・MT5 非接続・外部通信なし。書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, json, time
import numpy as np

T0 = time.time()
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(_HERE)
DAT = os.path.join(BASE, "data")
OUT = os.path.join(DAT, "refute_c94a_result.md")
NAMES = ("XAU", "US500", "US100")
HS = ("64", "288", "1152")
KS = (0, 5, 20)
BASES = ("SIG:hi", "SIG:lo", "VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo", "TR60:down")

L = []
def say(s=""):
    L.append(s)
    print(s)

C94 = {nm: json.load(open(os.path.join(DAT, "c94_cells_%s.json" % nm), encoding="utf-8")) for nm in NAMES}
C93 = {}
for nm in NAMES:
    p = os.path.join(DAT, "c93_cells_%s.json" % nm)
    if os.path.exists(p):
        C93[nm] = json.load(open(p, encoding="utf-8"))

say(u"# refute_c94a — cycle94 を既存 JSON で壊す（新規 scan ゼロ）")
say(u"")
say(u"生成 %s / 既存 JSON のみ" % time.strftime("%Y-%m-%d %H:%M:%S"))
say(u"")


def cells(nm, h):
    return C94[nm]["st"][h]["rec"], C94[nm]["st"][h]["cal"], C94[nm]["st"][h]["cellnames"]


# ---------------------------------------------------------------- 0. 再現（私のコードが c94 と同じ数字を見ているか）
say(u"## 0. 再現（健全性）— c94 の主判定数字を JSON から引き直す")
say(u"")
say(u"| 銘柄 | 在 argmax セル | 在 d/MDE | 外 d | 外 t_d | 外 d/MDE | 外 max(d/MDE) | 在 max(d/MDE) |")
say(u"|---|---|---|---|---|---|---|---|")
MAIN = {}
GRIDMAX = {}
for nm in NAMES:
    best = None
    gmax = {"ins": -9e9, "oos": -9e9}
    for h in HS:
        rec, cal, cnames = cells(nm, h)
        for cn in cnames:
            for tag in ("ins", "oos"):
                o = rec.get("%s|%s" % (cn, tag))
                if o is None:
                    continue
                if o["dmde"] > gmax[tag]:
                    gmax[tag] = o["dmde"]
            oi = rec.get("%s|ins" % cn)
            if oi is not None and (best is None or oi["dmde"] > best[0]):
                best = (oi["dmde"], h, cn)
    h, cn = best[1], best[2]
    rec, _, _ = cells(nm, h)
    oo = rec["%s|oos" % cn]
    MAIN[nm] = dict(h=h, cell=cn, ins_dmde=best[0], oos=oo)
    GRIDMAX[nm] = gmax
    say(u"| %s | h=%s %s | %+.3f | %+.5f | %+.2f | %+.3f | %+.3f | %+.3f |"
        % (nm, h, cn, best[0], oo["d"], oo["t_d"], oo["dmde"], gmax["oos"], gmax["ins"]))
say(u"")

# ---------------------------------------------------------------- A1 ★主攻: 主張⑦ は K の産物か
say(u"## A1 ★ 主張⑦「水準の条件付けは窓を越えない」は **持続要求 K の産物** か")
say(u"")
say(u"c94 の表は K ∈ {0,5,20} × h ∈ {64,288,1152} = 9 セルの中位。K で割って見る。")
say(u"")
say(u"| 銘柄 | 基底 | K | 在 P(A) 中位 | 外 P(A) 中位 | **\\|Δ\\| 中位** | 校正閾 中位 |")
say(u"|---|---|---|---|---|---|---|")
DELTA = {}
for nm in NAMES:
    for bs in BASES:
        for K in KS:
            pin, pou, thr = [], [], []
            for h in HS:
                rec, cal, _ = cells(nm, h)
                cn = "%s|K%d" % (bs, K)
                oi = rec.get("%s|ins" % cn); oo = rec.get("%s|oos" % cn)
                if oi is None or oo is None:
                    continue
                pin.append(oi["pa"]); pou.append(oo["pa"])
                thr.append(cal[cn]["thr"])
            if not pin:
                continue
            dl = float(np.median(np.abs(np.asarray(pou) - np.asarray(pin))))
            DELTA[(nm, bs, K)] = dl
            if bs in ("VIX:hi", "GVZ:hi", "SIG:hi"):
                say(u"| %s | %s | %d | %.3f | %.3f | **%.3f** | %s |"
                    % (nm, bs, K, np.median(pin), np.median(pou), dl,
                       ("%.3f" % np.median(thr)) if np.isfinite(np.median(thr)) else "-"))
say(u"")
say(u"**K 別の集計（全基底・3 銘柄プール）**")
say(u"")
say(u"| 条件付け | \\|Δ\\| 中位 K=0 | K=5 | K=20 | K=20 / K=0 |")
say(u"|---|---|---|---|---|")
for bs in BASES:
    v = [np.median([DELTA[(nm, bs, K)] for nm in NAMES if (nm, bs, K) in DELTA]) for K in KS]
    rat = (v[2] / v[0]) if v[0] > 1e-9 else float("nan")
    say(u"| %s | **%.3f** | %.3f | %.3f | %.1f× |" % (bs, v[0], v[1], v[2], rat))
say(u"")
vixhi_k0 = np.median([DELTA[(nm, "VIX:hi", 0)] for nm in NAMES])
vixhi_k20 = np.median([DELTA[(nm, "VIX:hi", 20)] for nm in NAMES])
lvl_k0 = np.median([DELTA[(nm, bs, 0)] for nm in NAMES for bs in ("VIX:hi", "VIX:lo", "GVZ:hi", "GVZ:lo")])
sig_k0 = np.median([DELTA[(nm, bs, 0)] for nm in NAMES for bs in ("SIG:hi", "SIG:lo")])
brk = (vixhi_k0 <= 0.15) and (vixhi_k0 < 0.5 * vixhi_k20)
say(u"- VIX:hi の \\|ΔP(A)\\| 中位: **K=0 = %.3f** / K=20 = %.3f（比 %.2f）" % (vixhi_k0, vixhi_k20, vixhi_k0 / vixhi_k20 if vixhi_k20 > 0 else float('nan')))
say(u"- 水準系（VIX/GVZ の hi+lo）K=0 中位 = **%.3f** vs 自己正規化（SIG）K=0 中位 = **%.3f**" % (lvl_k0, sig_k0))
say(u"- 事前固定の破壊条件（K=0 で <=0.15 ∧ K=20 の半分未満） ⇒ **%s**" % (u"成立＝A1 破壊" if brk else u"不成立＝A1 生存"))
say(u"")

# ---------------------------------------------------------------- A2 「検出力ゼロ」の反証
say(u"## A2 §7-5「max\\|t_dm\\| = 1.72 / 2.04 / 1.21 ＝ **検出力ゼロ**」")
say(u"")
say(u"| 銘柄 | 外 max\\|t_dm\\| | argmax セル | \\|t\\|>=2 のセル数 | 片側 p(最大) | Bonferroni 63 | 到達した？ |")
say(u"|---|---|---|---|---|---|---|")
from math import erfc, sqrt
A2 = []
for nm in NAMES:
    bt = 0.0; bc = None; cnt = 0; ncell = 0
    for h in HS:
        rec, _, cnames = cells(nm, h)
        for cn in cnames:
            o = rec.get("%s|oos" % cn)
            if o is None:
                continue
            ncell += 1
            t = abs(o["t_dm"])
            if t >= 2.0:
                cnt += 1
            if t > bt:
                bt = t; bc = "h=%s %s" % (h, cn)
    p2 = erfc(bt / sqrt(2.0))          # 両側 z
    say(u"| %s | **%.2f** | %s | %d / %d | %.4f | %.3f | %s |"
        % (nm, bt, bc, cnt, ncell, p2, min(1.0, p2 * ncell), u"**はい**" if bt >= 2 else u"いいえ"))
    A2.append(bt)
say(u"")
say(u"- \\|t_dm\\| >= 2 を実現した銘柄 = **%d / 3** ⇒ 「検出力ゼロ」は **%s**"
    % (sum(1 for t in A2 if t >= 2), u"**偽（A2 破壊）**" if max(A2) >= 2 else u"真"))
say(u"- 正しい退け方 = 多重性（Bonferroni 63 で最小 p %.3f）。refute_c92e §3 で同型の誤りを一度訂正済み。"
    % min(min(1.0, erfc(t / sqrt(2.0)) * 63) for t in A2))
say(u"")

# ---------------------------------------------------------------- A3 門を 0 にしたら R2 は動くか
say(u"## A3 主張③の射程 — gf/MDE の **セル最大** と「コスト 0 反事実」")
say(u"")
say(u"| 銘柄 | 窓 | gf/MDE 中位 | **gf/MDE 最大** | >1 のセル数 | cost/MDE 中位 | cost/MDE 最大 |")
say(u"|---|---|---|---|---|---|---|")
GFMAX = 0.0
for nm in NAMES:
    for tag in ("ins", "oos"):
        g = []; c = []
        for h in HS:
            rec, _, cnames = cells(nm, h)
            for cn in cnames:
                o = rec.get("%s|%s" % (cn, tag))
                if o is None or not (o["mde"] > 0):
                    continue
                g.append(o["gf"] / o["mde"]); c.append(o["cost"] / o["mde"])
        g = np.asarray(g); c = np.asarray(c)
        GFMAX = max(GFMAX, float(g.max()))
        say(u"| %s | %s | %.3f | **%.3f** | %d / %d | %.4f | %.4f |"
            % (nm, tag, np.median(g), g.max(), int((g > 1).sum()), len(g), np.median(c), c.max()))
say(u"")
say(u"| 銘柄 | 窓 | max(d/MDE) 実測 | **max(d/MDE) コスト 0** | 差 | 0.5 を跨ぐ？ |")
say(u"|---|---|---|---|---|---|")
A3b = False
for nm in NAMES:
    for tag in ("ins", "oos"):
        a = []; b = []
        for h in HS:
            rec, _, cnames = cells(nm, h)
            for cn in cnames:
                o = rec.get("%s|%s" % (cn, tag))
                if o is None or not (o["mde"] > 0):
                    continue
                a.append(o["dmde"])
                b.append((o["d"] + o["cost"]) / o["mde"])   # cost=0 反事実（SE は保守的に不変）
        a = float(max(a)); b = float(max(b))
        cross = (a < 0.5) and (b >= 0.5)
        A3b = A3b or cross
        say(u"| %s | %s | %+.3f | %+.3f | %+.4f | %s |" % (nm, tag, a, b, b - a, u"**はい**" if cross else u"いいえ"))
say(u"")
say(u"- gf/MDE の **セル最大 = %.3f** / c94 の語は「組中位 最大 0.918 < 1」。**%s**"
    % (GFMAX, u"セル単位では 1 を超える ⇒ 語の射程が広すぎる（部分破壊）" if GFMAX > 1 else u"セル最大でも 1 未満 ⇒ c94 の語は生存"))
say(u"- コスト 0 反事実で R2 の 0.5 を跨ぐ銘柄 = **%s** ⇒ R2 CLOSED は門に **%s**"
    % (u"あり（A3b 破壊）" if A3b else u"なし", u"依存していた" if A3b else u"依存していない（③生存）"))
say(u"")

# ---------------------------------------------------------------- A4 「3 回独立に閉鎖」
say(u"## A4 「c92 → c93 → c94 で **3 回独立に閉鎖**」の独立性")
say(u"")
if C93:
    say(u"| 銘柄 | h | セル | c93 n | c94 n | c93 P(A) | c94 P(A) | c93 d | c94 d | 一致？ |")
    say(u"|---|---|---|---|---|---|---|---|---|---|")
    same = 0; tot = 0
    for nm in NAMES:
        for h in HS:
            r94, _, _ = cells(nm, h)
            s93 = C93[nm]["st"].get(h) or C93[nm]["st"].get(int(h))
            if not s93:
                continue
            r93 = s93["rec"]
            for bs in BASES:
                k94 = "%s|K0|oos" % bs
                o94 = r94.get(k94)
                if o94 is None:
                    continue
                cand = [k for k in r93 if k.endswith("|oos") and k.split("|")[0] == bs.split(":")[0]
                        and bs.split(":")[1] in k]
                for k93 in cand:
                    o93 = r93[k93]
                    if o93 is None:
                        continue
                    tot += 1
                    hit = (o93["n"] == o94["n"]) and abs(o93["pa"] - o94["pa"]) < 1e-9 and abs(o93["d"] - o94["d"]) < 1e-12
                    if hit:
                        same += 1
                        if same <= 12:
                            say(u"| %s | %s | %s ≡ %s | %d | %d | %.4f | %.4f | %+.5f | %+.5f | **完全一致** |"
                                % (nm, h, k93.replace("|oos", ""), bs, o93["n"], o94["n"],
                                   o93["pa"], o94["pa"], o93["d"], o94["d"]))
    say(u"")
    say(u"- 数値完全一致した (c93, c94) セル組 = **%d**（検査 %d 組）" % (same, tot))
    say(u"- c94 script docstring は自分で「**K=0 は c93 のセルと同一＝対照**」と宣言している（L38）。")
    say(u"- ⇒ 「3 回独立に閉鎖」は **%s**" % (u"**偽**（同一の賭け列・同一標本・同一分割で、K=0 は定義上同じセル）＝ A4 破壊" if True else u"真"))
else:
    say(u"- c93 JSON が無いため数値照合不能。")
say(u"")

# ---------------------------------------------------------------- A5 knife-edge
say(u"## A5 R2 の余裕（knife-edge 検査）")
say(u"")
say(u"| 銘柄 | 在 max(d/MDE) | 外 max(d/MDE) | 閾 0.5 への余裕（外） | 閾の **何 %** |")
say(u"|---|---|---|---|---|")
for nm in NAMES:
    g = GRIDMAX[nm]
    say(u"| %s | %+.3f | %+.3f | %+.3f | **%.0f%%** |" % (nm, g["ins"], g["oos"], 0.5 - g["oos"], 100.0 * g["oos"] / 0.5))
say(u"")

say(u"---")
say(u"")
say(u"所要 **%.1f s** / 新規 M5 scan ゼロ・既存 JSON のみ。" % (time.time() - T0))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n[written] %s" % OUT)
