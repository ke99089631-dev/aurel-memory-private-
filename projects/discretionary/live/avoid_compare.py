# -*- coding: utf-8 -*-
"""
「2つ避け」と、その内訳（トレンド避けだけ／悪い賭け避けだけ／全部撃ち）の成績を並べる。
2026-12-24 会長の質問「現時点での2つ避けと、トレンド避けだけだった場合などの成績」への回答を
再実行できる形で残すためのもの（憲法: 会長に出す数字は検算を保存する）。

定義は画面(serve_chart.py)の「2つ避け」と同じ:
  - トレンド避け: ブレイク時の ER >= 0.12 は撃たない。**ERが無い本は撃つ**（執行機の実装どおり）。
  - 悪い賭け避け(R-08): 予定の利幅 ÷ 損切り幅 < 1.0 は撃たない。
コスト・正味Rは gate_status.build() をそのまま借りる（実弾版: その時刻の実測スプレッド+手数料0.06）。
自分で作り直さない＝正本は1つ。

読取のみ・発注なし・台帳は書かない。
出力: RESULTS_avoid_compare.md
"""
import io, os
import numpy as np
import pandas as pd
import gate_status as gs

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "RESULTS_avoid_compare.md")

ER_TREND, TP_MIN = gs.ER_TREND, gs.TP_MIN
ADOPT = gs.ADOPT        # R-01 採用 2026-11-16 17:00
R08_START = gs.R08_START  # R-08 前向き窓 2026-12-01


def variants(df):
    keep_trend = ~((df["er"].notna()) & (df["er"] >= ER_TREND))   # ERが無い本は撃つ
    keep_plan = df["plan"] >= TP_MIN
    return {
        "全部撃つ（今のやり方）": df,
        "トレンド避けだけ": df[keep_trend],
        "悪い賭け避けだけ(R-08)": df[keep_plan],
        "2つ避け（両方）": df[keep_trend & keep_plan],
    }


def row(name, g, base_n):
    if len(g) == 0:
        return "| %s | 0 | — | — | — | — | — |" % name
    r = g["real"]
    return "| %s | %d | %+.3f | %+.1f | %.0f%% | %.2f | %d本 |" % (
        name, len(g), r.mean(), r.sum(), 100 * (r > 0).mean(), gs.t_of(r), base_n - len(g))


def block(P, title, df, note=""):
    P("## %s" % title)
    P("")
    if note:
        P(note)
        P("")
    P("| やり方 | 撃った本数 | 平均R | 合計R | 勝率 | t | 見送った本数 |")
    P("|---|---|---|---|---|---|---|")
    v = variants(df)
    for k, g in v.items():
        P(row(k, g, len(df)))
    P("")
    base = v["全部撃つ（今のやり方）"]["real"]
    for k in ("トレンド避けだけ", "悪い賭け避けだけ(R-08)", "2つ避け（両方）"):
        g = v[k]["real"]
        if len(g) and len(base):
            P("- %s: 平均R %+.3f（全部撃ちとの差 %+.3f）／ 合計R %+.1f（差 %+.1f）"
              % (k, g.mean(), g.mean() - base.mean(), g.sum(), g.sum() - base.sum()))
    P("")


def dd_of(s):
    """山からの最大の落ち幅(正味Rの累積)。"""
    c = np.cumsum(np.asarray(s, float))
    return float(np.min(c - np.maximum.accumulate(np.maximum(c, 0)))) if len(c) else 0.0


def totals(P, df):
    """トレンド避けだけの『合計成績』(2026-12-24 会長の質問)。"""
    P("## トレンド避けだけ — 合計成績（今の記録のまま）")
    P("")
    P("| 窓 | 撃った本数 | 合計R | 1本あたり | 勝率 | 山からの最大の落ち幅 | 全部撃ちの合計R | 差 |")
    P("|---|---|---|---|---|---|---|---|")
    wins = [("全期間（発見窓を含む）", df),
            ("採用後だけ（2026-11-16 17時〜）", df[df["ts"] >= ADOPT]),
            ("12-01〜（R-08と同じ前向き窓）", df[df["ts"] >= R08_START])]
    for name, d in wins:
        if len(d) == 0:
            continue
        v = variants(d)
        g = v["トレンド避けだけ"]["real"]
        b = v["全部撃つ（今のやり方）"]["real"]
        P("| %s | %d | **%+.1f** | %+.3f | %.0f%% | %+.1fR | %+.1f | %+.1f |"
          % (name, len(g), g.sum(), g.mean(), 100 * (g > 0).mean(), dd_of(g), b.sum(), g.sum() - b.sum()))
    P("")
    cut = " / ".join("%s %d本" % (n, len(d) - len(variants(d)["トレンド避けだけ"])) for n, d in wins if len(d))
    P("※ 外した本数: %s。**直近の窓の差はごく少数の本で出来ている＝本数としては未証明**。" % cut)
    P("")


def main():
    df = gs.build()
    L = []
    P = L.append
    P("# 2つ避けの内訳くらべ（読取のみ・判定ではない）")
    P("")
    P("生成 %s ／ 再加速の確定 %d本（うちERラベル %d本）／ コストは実弾版（その時刻の実測スプレッド+手数料0.06）"
      % (pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(df), int(df["er"].notna().sum())))
    P("")
    P("★先に断り3つ（これを外すと数字が独り歩きする）:")
    P("")
    P("1. **R-08（悪い賭け避け）は 2026-12-20 に不合格が確定して無効の棚に移した。**")
    P("   よって「2つ避け」は、反証済みの条件を1つ含んだ表示。全期間の良さは発見に使った窓の分。")
    P("2. **全期間の数字は条件を見つけた窓を含む＝優位の証拠にならない。** 前向きだけを見る。")
    P("3. ここは点数(R)。**採用の最終判定は金額**（2026-12-18 会長⭕️）。点数が良くても金額で勝つとは限らない。")
    P("")
    totals(P, df)
    block(P, "全期間（発見窓を含む・証拠にはならない）", df)
    block(P, "トレンド避けの採用後だけ（2026-11-16 17時〜）", df[df["ts"] >= ADOPT],
          "※ R-08 はこの窓では前向きではない（12-01に事前固定）＝混ざっている。")
    block(P, "両方そろって前向きの窓だけ（2026-12-01〜）", df[df["ts"] >= R08_START],
          "※ 2つ避けを「後出しなしで」語れるのはここだけ。本数が少ないので**サンプル不足**。")
    io.open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
