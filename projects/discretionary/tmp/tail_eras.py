# -*- coding: utf-8 -*-
"""尾の集中度（差し替え後の定義）。定義の正本 = tmp/TAIL-MEASURE-AMEND-2026-12-18.md（結果を見る前に固定）。
入力 = tmp/tail_16y_trades.json（16年ランが吐いた1本ごとの正味R・年つき）と前向き台帳（money_score.build）。
集中度 = 上位k本の正味Rの和 ÷ 勝ち本の正味Rの総和（分母は必ず正）。
判定に使うのは 2024-26（近年）。16年一括と2010-23は併記のみ。
読取のみ・金ゼロ。"""
import io, json, os, sys
import numpy as np

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
TMP = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp"
sys.path.insert(0, LIVE)
sys.path.insert(0, TMP)

DUMP = os.path.join(TMP, "tail_16y_trades.json")
OUT = os.path.join(TMP, "RESULTS_tail_eras.md")
KS = (1, 3, 5, 10)
BLOCK = 562          # 前向きと同じ本数で区間を割る（事前固定）
ALPHA = 0.05


def conc(r, k):
    """上位k本の正味Rの和 ÷ 勝ち本の正味Rの総和"""
    r = np.asarray(r, float)
    w = np.sort(r[r > 0])[::-1]
    den = float(w.sum())
    if den <= 0 or not len(w):
        return float("nan")
    return float(w[:k].sum()) / den * 100.0


def stats(r):
    r = np.asarray(r, float)
    w, l = r > 0, r <= 0
    return {
        "n": len(r), "sum": float(r.sum()), "avg": float(r.mean()),
        "win": float(w.mean() * 100),
        "aw": float(r[w].mean()) if w.any() else float("nan"),
        "al": float(r[l].mean()) if l.any() else float("nan"),
        "pay": float(r[w].mean() / abs(r[l].mean())) if (w.any() and l.any()) else float("nan"),
        "fragile": (float(np.sort(r[r > 0])[::-1][:10].sum()) / float(r.sum()) * 100.0)
                   if (r.sum() != 0 and w.any()) else float("nan"),
    }


def row(name, r):
    s = stats(r)
    return ("| %s | %d | %+.1f | %.1f%% | %+.2f / %+.2f | %.2f | "
            % (name, s["n"], s["sum"], s["win"], s["aw"], s["al"], s["pay"])
            + " | ".join("%.0f%%" % conc(r, k) for k in KS)
            + " | %.0f%% |" % s["fragile"])


def forward_netR():
    import money_score as M
    df = M.build()
    return df["real"].values, df[df["er"].notna() & (df["er"] < M.ER_TREND)]["real"].values


def perm_test(hist_r, fwd_c, k=10):
    """重ならないBLOCK本ずつの区間に割り、前向きの集中度以上の区間を数える（新しい側から）。"""
    r = np.asarray(hist_r, float)
    blocks, i = [], len(r)
    while i - BLOCK >= 0:
        blocks.append(r[i - BLOCK:i]); i -= BLOCK
    cs = [conc(b, k) for b in blocks]
    cs = [c for c in cs if c == c]
    if not cs:
        return None, 0, cs
    ge = sum(1 for c in cs if c >= fwd_c)
    return (1.0 + ge) / (1.0 + len(cs)), len(cs), cs


def main():
    if not os.path.exists(DUMP):
        print("まだ16年ランが終わっていません（%s が無い）" % DUMP); return
    d = json.load(io.open(DUMP, encoding="utf-8"))
    fwd_all, fwd_gate = forward_netR()

    L = []
    P = L.append
    P("# 尾の集中度（差し替え後の定義・近年で判定）")
    P("")
    P("定義の正本 = `tmp/TAIL-MEASURE-AMEND-2026-12-18.md`（結果を見る前に固定）。再実行 = `tmp/tail_eras.py`")
    P("**集中度 = 上位k本の正味Rの和 ÷ 勝ち本の正味Rの総和**（分母は必ず正）。一番右の「脆さ」だけが従来の分母（差し引き）＝判定には使わない。")
    P("")
    hdr = ("| 区分 | 本数 | 合計R | 勝率 | 平均の勝ち/負け | ペイオフ比 | "
           + " | ".join("上位%d本" % k for k in KS) + " | 脆さ(参考) |")
    P(hdr)
    P("|---|---|---|---|---|---|" + "---|" * (len(KS) + 1))
    P(row("**前向き 紙4か月（全部撃つ）**", fwd_all))
    P(row("**前向き 紙4か月（トレンド避け）**", fwd_gate))
    for name, v in d.items():
        r = np.asarray(v["r"], float); y = np.asarray(v["y"], int)
        if not len(r):
            continue
        m = y >= 2024
        P(row(name + "【近年2024-26】", r[m]) if m.any() else "| %s【近年】 | 0 | — | — | — | — | %s | — |" % (name, " | ".join(["—"] * len(KS))))
    P("")
    P("## 併記（判定には使わない）")
    P("")
    P(hdr)
    P("|---|---|---|---|---|---|" + "---|" * (len(KS) + 1))
    for name, v in d.items():
        r = np.asarray(v["r"], float); y = np.asarray(v["y"], int)
        if not len(r):
            continue
        P(row(name + "【16年一括】", r))
        m = y <= 2023
        if m.any():
            P(row(name + "【2010-23】", r[m]))
    P("")
    P("## 区間の順位検定（前向きの集中度は過去の通常範囲を超えているか）")
    P("")
    P("前向き562本の集中度（上位10本）= **%.0f%%**（全部撃つ）／**%.0f%%**（トレンド避け）" %
      (conc(fwd_all, 10), conc(fwd_gate, 10)))
    P("")
    P("| 車線 | 区間数 | 今回以上に集中した区間 | 片側p | 判定（水準5%） |")
    P("|---|---|---|---|---|")
    for name, v in d.items():
        r = np.asarray(v["r"], float)
        if len(r) < BLOCK:
            P("| %s | 0 | — | — | **判定保留**（区間が足りない） |" % name); continue
        p, nb, cs = perm_test(r, conc(fwd_all, 10), 10)
        if p is None or nb < 5:
            P("| %s | %d | — | — | **判定保留**（区間が足りない） |" % (name, nb)); continue
        ge = int(round(p * (1 + nb) - 1))
        P("| %s | %d | %d | %.3f | %s |" % (name, nb, ge, p,
          "今回の集中は過去と比べて異例" if p <= ALPHA else "過去と異なるとは言い切れない"))
    P("")
    P("※ この測定で言えるのは「今回の集中が過去の同じ型の通常範囲を超えているか」だけ。因果も将来の黒字も証明しない。")
    P("※ どちらの結果でも型の拡大の根拠にはしない（事前固定）。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
