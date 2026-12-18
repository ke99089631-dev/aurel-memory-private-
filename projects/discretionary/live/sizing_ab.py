# -*- coding: utf-8 -*-
"""R-09b 賭け金の揃え A/B 比較（金デモ）。定義の正本 = fertilizer/PREREGISTERED-RULES.md の R-09b
（2026-12-18 会長GO「go」・計算を1行も走らせる前に固定）。

A = 今のやり方（実ロット 0.01 固定）  B = リスク定額（基準口座の0.5%）
同じ取引・同じ値動きで、**賭け金の決め方だけ**が違う。∴ A と B の差は型の優位とは無関係。

★公平な比べ方（12-18 自己訂正）: A と B は賭け金の絶対額が違う（B の方が大きい）ので、
  合計金額の大小を直接くらべてはいけない。くらべるのは「賭けた金額1ドルあたりの戻り」＝
  A は「損切り幅で重みを付けた平均R」、B は「単純な平均R」。これなら目盛りが揃う。
  （符号の向きだけは合計でも意味がある＝重みの付け方で符号が変わるかは情報。）

読取のみ・発注なし・執行機は1文字も変えない（影の記録）。
出力 = live/RESULTS_sizing_ab.md
"""
import io, os, sys
import numpy as np
import pandas as pd

LIVE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, LIVE)
import money_score_2 as M2

OUT = os.path.join(LIVE, "RESULTS_sizing_ab.md")
GATE_N = 30          # R-09b §3 の関門本数（事前固定）
BOOT = 20000
SEED = 20261218
LOT_A = 0.01         # demo_exec.py の固定ロット（ここを変えたら必ず書き換える）
CONTRACT = 100.0


def wmean(r, w):
    w = np.asarray(w, float)
    s = w.sum()
    return float(np.dot(np.asarray(r, float), w) / s) if s > 0 else float("nan")


def dd(series):
    c = np.cumsum(np.asarray(series, float))
    if not len(c):
        return 0.0
    peak = np.maximum.accumulate(np.concatenate([[0.0], c]))[:-1]
    return float((c - peak).min())


def build():
    byh = M2.spread_by_hour()
    dem = M2.demo(byh)
    if not len(dem):
        return pd.DataFrame()
    d = dem.dropna(subset=["risk_price"]).copy()
    d = d[d["risk_price"] > 0]
    if not len(d):
        return d
    d["risk_A"] = d["risk_price"] * LOT_A * CONTRACT      # 今のやり方で実際に賭かっていた金額
    d["risk_B"] = d["risk_real"]                          # 揃えたら賭かる金額（0.01切り捨て後）
    d["money_A"] = d["profit_usd"]                        # 実績（業者の損益）
    d["money_B"] = d["money_equal"]
    # 整合チェック: 業者の損益 ÷ 実リスク ≒ 価格R になるはず
    d["R_broker"] = d["money_A"] / d["risk_A"]
    d["R_price"] = d["priceR"]
    return d


def paper_ab():
    """紙の再加速レーン（562本）でも同じA/Bを出す。
    紙にはロットが無いので A = もし実ロット0.01で撃っていたら / B = リスク定額（基準口座0.5%）。
    区分は RESULTS_money.md と同じ（全部撃つ / トレンド避け / 外した側）。"""
    import money_score as M
    df = M.build()
    df = df[df["risk_price"] > 0].copy()
    df["risk_A"] = df["risk_price"] * LOT_A * CONTRACT
    df["risk_B"] = df["risk_real"]
    df["money_A"] = df["real"] * df["risk_A"]
    df["money_B"] = df["money"]
    lab = df[df["er"].notna()]
    return [("全部撃つ", df),
            ("トレンド避け（ER0.12未満）", lab[lab["er"] < M.ER_TREND]),
            ("外した側（ER0.12以上）", lab[lab["er"] >= M.ER_TREND])]


def ab_block(P, name, g, rng):
    if len(g) < 2:
        P("| %s | %d | — | — | — | — | — |" % (name, len(g))); return
    r = g["real"].values
    wA, wB = g["risk_A"].values, g["risk_B"].values
    mA, mB = wmean(r, wA), wmean(r, wB)
    n = len(g)
    idx = rng.integers(0, n, size=(4000, n))
    diffs = np.array([wmean(r[i], wB[i]) - wmean(r[i], wA[i]) for i in idx])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    P("| %s | %d | %+.4f R | %+.4f R | **%+.4f R** | %+.4f 〜 %+.4f | %s |"
      % (name, n, mA, mB, mB - mA, lo, hi, "0をまたがない" if (lo > 0 or hi < 0) else "0をまたぐ"))


def main():
    d = build()
    L = []
    P = L.append
    P("# R-09b 賭け金の揃え A/B（金デモ・影の記録）")
    P("")
    P("定義の正本 = `fertilizer/PREREGISTERED-RULES.md` の **R-09b**（2026-12-18 会長GO・計算前に固定）。")
    P("再計算 = `live/sizing_ab.py`。**執行機は1文字も変えていない**（A が実際に撃った結果、B は同じ取引の影）。")
    P("生成 %s" % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    if not len(d):
        P("突き合わせできた決済がまだ無い。")
        io.open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); return

    n = len(d)
    rA, wA = d["R_price"].values, d["risk_A"].values
    wB = d["risk_B"].values
    mA, mB = wmean(rA, wA), wmean(rA, wB)

    P("## 1. 公平な比べ方（賭けた金額1ドルあたりの戻り）")
    P("")
    P("| | 重みの付け方 | 1ドルあたりの戻り |")
    P("|---|---|---|")
    P("| **A 今のやり方** | 損切り幅に比例（幅が広い本ほど大きく賭けている） | **%+.4f R** |" % mA)
    P("| **B 揃えたやり方** | どの本も同じ金額 | **%+.4f R** |" % mB)
    P("| 差（B − A） | | **%+.4f R** |" % (mB - mA))
    P("")
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(BOOT, n))
    diffs = np.array([wmean(rA[i], wB[i]) - wmean(rA[i], wA[i]) for i in idx])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    P("差の95%%区間（ブートストラップ %d回・本単位）: **%+.4f 〜 %+.4f**" % (BOOT, lo, hi))
    P("")
    P("## 2. 合計金額（目盛りが違うので大小は比べない・符号だけ見る）")
    P("")
    P("| | 本数 | 合計 | 1本あたり | 最大の落ち幅 | 1本の賭け金 中央 |")
    P("|---|---|---|---|---|---|")
    P("| A 今のやり方（実ロット %.2f） | %d | **%+.0f USD** | %+.1f | %+.0f USD | %.1f USD |"
      % (LOT_A, n, d["money_A"].sum(), d["money_A"].mean(), dd(d["money_A"].values), np.median(wA)))
    P("| B 揃えたやり方（基準口座の0.5%%） | %d | **%+.0f USD** | %+.1f | %+.0f USD | %.1f USD |"
      % (n, d["money_B"].sum(), d["money_B"].mean(), dd(d["money_B"].values), np.median(wB)))
    P("")
    P("★ B の方が1本の賭け金が **%.1f倍** 大きいので、合計の大小は比べられない（§1が本体）。"
      % (np.median(wB) / max(0.01, np.median(wA))))
    P("")
    P("## 3. 関門（R-09b §3・事前固定）")
    P("")
    ok_n = n >= GATE_N
    ok_sign = (mB - mA) > 0
    ok_ci = lo > 0
    P("- 本数 %d / %d本 … %s" % (n, GATE_N, "到達" if ok_n else "**未到達**"))
    P("- 差（B − A）が 0 より大きい … %s" % ("はい" if ok_sign else "**いいえ**"))
    P("- 差の95%%区間が 0 をまたがない … %s" % ("はい" if ok_ci else "**いいえ（またいでいる）**"))
    P("")
    P("**判定: %s**" % ("3つとも満たした" if (ok_n and ok_sign and ok_ci) else "まだ満たしていない"))
    P("")
    P("★ 関門の欠陥チェック（R-08で踏んだ穴の再発防止・毎回印字する）: A と B は**同じ取引**なので、"
      "全部の本のRを同じだけ上下させても両方の重み付き平均が同じだけ動き、**差は1ミリも変わらない**。"
      "∴ この関門は「両群を同じだけ下げても通る」形にはなっていない（数式上の性質であって実測ではない）。")
    P("")
    P("★ これが通っても「型に優位がある」とは書かない（R-09b §3）。これは**賭け方**の話で、型の優位とは別の文に書く。")
    P("")
    P("## 4. 検算（業者の損益と、こちらの価格計算が合っているか）")
    P("")
    diff_chk = (d["R_broker"] - d["R_price"]).abs()
    P("業者の損益 ÷ 実リスク と 価格R のずれ: 中央 **%.4f R** / 最大 %.4f R（%d本）" %
      (diff_chk.median(), diff_chk.max(), n))
    P("※ ずれが大きい本は手数料・スワップ・丸めの差。中央が 0.05R を超えたら調べる。")
    P("")
    P("## 5. 1本ごと")
    P("")
    P("| sid | 向き | 損切り幅($) | 価格R | A 賭け金 | A 損益 | B 賭け金 | B 損益 |")
    P("|---|---|---|---|---|---|---|---|")
    for _, r in d.iterrows():
        P("| %s | %s | %.2f | %+.2f | %.1f | %+.1f | %.1f | %+.1f |" %
          (r["sid"], r["side"], r["risk_price"], r["R_price"],
           r["risk_A"], r["money_A"], r["risk_B"], r["money_B"]))
    P("")
    P("※ デモの決済は45日で消えるため、保全できた分だけ＝**古い本ほど抜けている**（勝ちだけ残る偏り）。")
    P("※ スワップは入っていない（不足として明記）。")

    # ---------- 紙の再加速レーン ----------
    P("")
    P("## 6. 紙の再加速レーン（562本）でも同じ比べ方をする")
    P("")
    P("紙にはロットが無いので A ＝ **もし実ロット0.01で撃っていたら** / B ＝ **リスク定額（基準口座の0.5%）**。")
    P("くらべるのは §1 と同じ「賭けた1ドルあたりの戻り」。")
    P("")
    P("| 区分 | 本数 | A 今のやり方 | B 揃えたやり方 | 差（B−A） | 差の95%区間 | |")
    P("|---|---|---|---|---|---|---|")
    rng2 = np.random.default_rng(SEED)
    try:
        groups = paper_ab()
    except Exception as e:
        groups = []
        P("| 紙レーンの集計に失敗 | — | — | — | — | — | %s |" % str(e)[:60])
    for name, g in groups:
        ab_block(P, name, g, rng2)
    P("")
    if groups:
        P("| 区分 | 本数 | A 合計 | B 合計 | A 落ち幅 | B 落ち幅 |")
        P("|---|---|---|---|---|---|")
        for name, g in groups:
            if not len(g):
                continue
            P("| %s | %d | %+.0f USD | %+.0f USD | %+.0f USD | %+.0f USD |"
              % (name, len(g), g["money_A"].sum(), g["money_B"].sum(),
                 dd(g["money_A"].values), dd(g["money_B"].values)))
        P("")
        P("★ A と B は1本の賭け金の大きさが違うので、**合計の大小は比べない**（上の表は符号と落ち幅の形を見るため）。")
    P("")
    P("※ 紙レーンの562本には「注文の前に決めた証拠」が無い（証拠が付くのは2026-12-17より先の本だけ）。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
