# -*- coding: utf-8 -*-
"""会長の問い(2026-12-18)「この型を変えるか、ゼロベースか」の判断材料。
問い＝「利益が上位ひと握りの本に集中する」形は、4か月(562本)だけの話か、16年でも同じか。
やること＝既存の16年ランをそのまま再実行し、1本ごとの正味Rを吐き出して、
  上位1/3/5/10/1%の本が合計Rに占める割合（尾への依存度）を車線ごとに出す。
事前固定（計算前に書いた）:
  - 判定ロジック・コスト・パラメータは1文字も変えない（既存 backtest_reaccel をそのまま呼ぶ）。
  - 尾の依存度の定義 = 合計Rに対する「上位k本のRの和」の割合。kは 1/3/5/10本 と 上位1%。
  - 比較の相手 = 前向き562本の 上位10本=101%（tmp/RESULTS_win_loss_anatomy.md）。
  - 出力先は tmp（live の既存の結果ファイルは上書きしない）。
読取のみ・金ゼロ・発注なし。
"""
import io, json, os, sys
import numpy as np

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
TMP = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp"
sys.path.insert(0, LIVE)
import backtest_reaccel as B

# live の結果ファイルを上書きしない
B.OUT_JSON = os.path.join(TMP, "tail_16y_result.json")
B.OUT_MD = os.path.join(TMP, "tail_16y_result.md")

DUMP = {}
_orig_gate = B.gate_lane


def gate_lane(name, rows, cm):
    out = _orig_gate(name, rows, cm)
    if rows:
        rs = sorted(rows, key=lambda x: x["entry_time"])
        r = [B.net_R(x["R"], x["entry"], x["sl"], x["jh"], cm, 1.0) for x in rs]
        DUMP[name] = {"t": [int(x["entry_time"]) for x in rs],
                      "y": [int(x["year"]) for x in rs],
                      "r": [round(float(q), 6) for q in r]}
    return out


B.gate_lane = gate_lane


def tails(r):
    r = np.asarray(r, float)
    tot = float(r.sum())
    w = np.sort(r[r > 0])[::-1]
    out = {}
    for k in (1, 3, 5, 10):
        out[str(k)] = (float(w[:k].sum()) / tot * 100.0) if tot != 0 and len(w) else float("nan")
    k1 = max(1, int(round(len(r) * 0.01)))
    out["1pct"] = (float(w[:k1].sum()) / tot * 100.0) if tot != 0 and len(w) else float("nan")
    out["1pct_n"] = k1
    return out


def main():
    B.run(2010, 2026, verify=False)
    json.dump(DUMP, io.open(os.path.join(TMP, "tail_16y_trades.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    L = []
    P = L.append
    P("# 尾への依存度 16年（会長の問い 2026-12-18「型を変えるかゼロベースか」の材料）")
    P("")
    P("1本ごとの正味R（typicalコスト）から、合計Rに対する上位k本の寄与。再実行＝`tmp/tail_16y.py`")
    P("比較の相手＝前向き562本の 上位10本=**101%**（4か月・`tmp/RESULTS_win_loss_anatomy.md`）")
    P("")
    P("| 車線 | 本数 | 合計R | 勝率 | 平均の勝ち/負け | ペイオフ比 | 上位1本 | 上位3本 | 上位5本 | 上位10本 | 上位1% |")
    P("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, d in DUMP.items():
        r = np.asarray(d["r"], float)
        if not len(r):
            continue
        t = tails(r)
        w, l = r > 0, r <= 0
        pay = (r[w].mean() / abs(r[l].mean())) if w.any() and l.any() else float("nan")
        P("| %s | %d | %+.1f | %.1f%% | %+.2f / %+.2f | %.2f | %.0f%% | %.0f%% | %.0f%% | %.0f%% | %.0f%% (%d本) |"
          % (name, len(r), r.sum(), w.mean() * 100,
             r[w].mean() if w.any() else float("nan"),
             r[l].mean() if l.any() else float("nan"), pay,
             t["1"], t["3"], t["5"], t["10"], t["1pct"], t["1pct_n"]))
    P("")
    P("## 読み方（事前に書いた）")
    P("- 16年でも上位ひと握りに集中するなら＝**尾に賭ける型として正常**。4か月だけの現象ではない。")
    P("- 16年では集中しないのに前向き4か月だけ集中しているなら＝**今の黒字はひと握りの偶然**で、型の性質ではない。")
    P("- 合計Rが負の車線では割合の符号が反転するので、合計Rの符号を必ず併記して読む。")
    txt = "\n".join(L) + "\n"
    io.open(os.path.join(TMP, "RESULTS_tail_16y.md"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
