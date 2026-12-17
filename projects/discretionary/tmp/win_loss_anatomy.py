# -*- coding: utf-8 -*-
"""会長の問い(2026-12-18 08:27)「取る方は申し分ない。負けを減らし取った分を残せるかが重要か」の検算。
money_score.py の金額採点をそのまま流用（基準口座10,000USD・1本0.5%）。読取のみ・再実行可。
出力 = tmp/RESULTS_win_loss_anatomy.md
"""
import io, os, sys
import numpy as np

HERE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
sys.path.insert(0, HERE)
import money_score as M

OUT = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp\RESULTS_win_loss_anatomy.md"


def tail_share(money):
    """金額の合計のうち、上位の勝ち本が占める割合"""
    w = np.sort(np.asarray([m for m in money if m > 0], float))[::-1]
    tot = float(np.asarray(money, float).sum())
    out = {}
    for k in (1, 3, 5, 10):
        out[k] = (float(w[:k].sum()) / tot * 100.0) if tot != 0 and len(w) >= 1 else float("nan")
    return out


def main():
    df = M.build()
    lab = df[df["er"].notna()]
    gate = lab[lab["er"] < M.ER_TREND]

    L = []
    P = L.append
    P("# 勝ち負けの解剖（会長の問い 2026-12-18 08:27 の検算）")
    P("")
    P("採点＝金額（`MONEY-SCORING-PREREG.md`／基準口座 10,000 USD・1本 0.5%）。紙の再加速レーン。")
    P("すべて正味（実測スプレッド+手数料0.06を控除済み）。再実行＝`tmp/win_loss_anatomy.py`")
    P("")

    for name, g in (("全部撃つ", df), ("トレンド避けで撃つ", gate)):
        r = g["real"].values
        m = g["money"].values
        win, los = r > 0, r <= 0
        P("## %s（%d本）" % (name, len(g)))
        P("")
        P("| 項目 | 値 |")
        P("|---|---|")
        P("| 勝率 | %.1f%%（%d勝 %d敗） |" % (win.mean() * 100, win.sum(), los.sum()))
        P("| 平均の勝ちR / 平均の負けR | %+.3f / %+.3f |" % (r[win].mean(), r[los].mean()))
        P("| ペイオフ比（勝ちの大きさ÷負けの大きさ） | %.2f 倍 |" % (r[win].mean() / abs(r[los].mean())))
        P("| 最大の勝ちR / 最大の負けR | %+.2f / %+.2f |" % (r.max(), r.min()))
        P("| 勝ちで得た金額 合計 | %+.0f USD |" % m[win].sum())
        P("| 負けで失った金額 合計 | %+.0f USD |" % m[los].sum())
        P("| 差し引き | **%+.0f USD** |" % m.sum())
        ts = tail_share(m)
        P("| 上位1本 / 3本 / 5本 / 10本 が差し引きに占める割合 | %.0f%% / %.0f%% / %.0f%% / %.0f%% |"
          % (ts[1], ts[3], ts[5], ts[10]))
        P("| 勝ちのうち +2R超の本 | %d本（勝ちの%.0f%%）・この本だけで %+.0f USD |"
          % ((r > 2).sum(), (r > 2).sum() / max(1, win.sum()) * 100, m[r > 2].sum()))
        P("")

    # 感度: 負けを1割削る vs 勝ちを1割伸ばす（全部撃つ）
    P("## 感度（全部撃つ 560本・金額）")
    P("")
    m = df["money"].values
    r = df["real"].values
    base = m.sum()
    cut10 = base - 0.10 * m[r <= 0].sum() * -1 * -1  # 負けの絶対値を1割減らす
    cut10 = base + 0.10 * abs(m[r <= 0].sum())
    up10 = base + 0.10 * m[r > 0].sum()
    P("| 仮に… | 差し引き |")
    P("|---|---|")
    P("| 今のまま | %+.0f USD |" % base)
    P("| 負けの金額を一律1割小さくできたら | %+.0f USD（+%.0f） |" % (cut10, cut10 - base))
    P("| 勝ちの金額を一律1割大きくできたら | %+.0f USD（+%.0f） |" % (up10, up10 - base))
    P("")

    # 賭け金のばらつき（取った分を残せない真因候補）
    P("## 1本あたりに実際に賭かった金額のばらつき（切り捨ての影響）")
    P("")
    rr = df["risk_real"].values
    P("中央 %.1f USD / 最小 %.1f / 最大 %.1f（狙いは50 USD）。1本あたり **%.1f%% 目減り**。"
      % (np.median(rr), rr.min(), rr.max(), (1 - np.median(rr) / 50.0) * 100))
    P("")
    # 勝ちの大きい本ほど賭け金が小さくなっていないか（相関）
    big = df[df["real"] > 2]
    P("+2R超の本の賭け金 中央 %.1f USD vs 負け本の賭け金 中央 %.1f USD（偏りがあれば取り分が削られる）"
      % (big["risk_real"].median() if len(big) else float("nan"),
         df[df["real"] <= 0]["risk_real"].median()))
    P("")
    P("※ スワップは紙レーンに無い＝この表に入っていない（不足）。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
