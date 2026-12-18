# -*- coding: utf-8 -*-
"""第二の主体(2026-12-18 09:42)の2つの指摘をAURELが自分で検算する。
  指摘1: 紙562本には中壁が混ざっている→過去検証の「外壁」車線と比べたのは土俵違い。
  指摘2: 「初めて台帳に載った時点で既に発動済み/決着済み」の本が、利益の大半を占めている
          （＝注文の前に決めた証拠として扱えない本に利益が偏っている）。
やり方: 台帳を**追記順に**なめて、各セットアップで reaccel が最初に現れた行の status を記録する。
コストと正味Rの計算は money_score.py をそのまま使う（二重定義しない）。
読取のみ・金ゼロ。出力 = tmp/RESULTS_paper_split.md
"""
import io, json, os, sys
import numpy as np
import pandas as pd

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
TMP = r"C:\Users\user\.aurel\memory\projects\discretionary\tmp"
sys.path.insert(0, LIVE)
import money_score as M

LED = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(TMP, "RESULTS_paper_split.md")


def meta():
    """id -> wall_kind, 初回に reaccel が現れた時の status, その行の順番"""
    wall, first, seen = {}, {}, {}
    for i, ln in enumerate(io.open(LED, encoding="utf-8")):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        sid = r.get("id") if r.get("kind") == "setup" else r.get("target")
        if not sid:
            continue
        if r.get("kind") == "setup":
            wall[sid] = r.get("wall_kind")
        ra = r.get("reaccel")
        if isinstance(ra, dict) and sid not in first:
            first[sid] = ra.get("status")
            seen[sid] = i
    return wall, first, seen


def blk(P, name, g):
    if not len(g):
        P("| %s | 0 | — | — | — | — |" % name); return
    r = g["real"].values
    w = r > 0
    P("| %s | %d | %+.3f | %+.1f | %.1f%% | %+.3f |" %
      (name, len(r), r.mean(), r.sum(), w.mean() * 100,
       r[w].mean() if w.any() else float("nan")))


def main():
    df = M.build()
    wall, first, seen = meta()
    df["wall_kind"] = df["id"].map(wall)
    df["first_state"] = df["id"].map(first)
    df["half"] = np.where(df["month"] <= "2026-10", "9〜10月", "11〜12月")

    L = []
    P = L.append
    P("# 紙レーンの切り分け（第二の主体の指摘をAURELが検算）")
    P("")
    P("再実行 = `tmp/paper_split_audit.py`。正味R（実測スプレッド+手数料0.06控除後）。生成 %s"
      % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("## 指摘1: 紙には中壁が混ざっていたか → **%s**" %
      ("はい（混ざっていた）" if (df["wall_kind"] == "mid").any() else "いいえ"))
    P("")
    P("| 区分 | 本数 | 1本あたり | 合計R | 勝率 | 平均の勝ち |")
    P("|---|---|---|---|---|---|")
    blk(P, "紙 全部（今まで会長に出していた数字）", df)
    for wk, label in (("outer", "**紙 外壁だけ**"), ("mid", "紙 中壁だけ")):
        g = df[df["wall_kind"] == wk]
        blk(P, label, g)
        for h in ("9〜10月", "11〜12月"):
            blk(P, "　└ " + label.replace("**", "") + " " + h, g[g["half"] == h])
    P("")
    P("★ 過去検証の車線「再加速×外壁(全部)」と比べてよいのは **紙 外壁だけ** の行。")
    P("")
    P("## 指摘2: 初めて台帳に載った時、その本はもう発動していたか")
    P("")
    P("| 初回の記録状態 | 本数 | 1本あたり | 合計R | 勝率 | 平均の勝ち |")
    P("|---|---|---|---|---|---|")
    outer = df[df["wall_kind"] == "outer"]
    order = ["waiting", "open", "closed", None]
    names = {"waiting": "発動待ち（注文より前に載った＝証拠あり寄り）",
             "open": "既に発動・未決着", "closed": "既に決着済み", None: "不明"}
    for st in order:
        g = outer[outer["first_state"].isna()] if st is None else outer[outer["first_state"] == st]
        blk(P, names[st], g)
    P("")
    late = outer[outer["first_state"].isin(["open", "closed"])]
    tot = outer["real"].sum()
    P("**外壁 %d本の合計 %+.2fR のうち、初回から発動済みだった %d本が %+.2fR（%.0f%%）**" %
      (len(outer), tot, len(late), late["real"].sum(),
       (late["real"].sum() / tot * 100) if tot else float("nan")))
    P("")
    g2 = outer[outer["first_state"] == "waiting"]
    P("**その64本を除くと（＝発動待ちで載った本だけ）: %d本 1本あたり %+.3fR 合計 %+.2fR**" %
      (len(g2), g2["real"].mean() if len(g2) else float("nan"), g2["real"].sum()))
    P("")
    P("| 発動待ちだけ・期間別 | 本数 | 1本あたり | 合計R | 勝率 | 平均の勝ち |")
    P("|---|---|---|---|---|---|")
    for h in ("9〜10月", "11〜12月"):
        blk(P, h, g2[g2["half"] == h])
    P("")
    P("※ 「初回から発動済み」は**不正の証拠ではない**（エンジンの再起動や取り込みの遅れでも起きる）。")
    P("　 言えるのは「注文の前に条件を決めていた証拠としては使えない」ことだけ。")
    P("※ 注文票（時刻の証拠）が付くのは2026-12-17より先の本だけ。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    try:
        print(txt)
    except UnicodeEncodeError:
        print("wrote", OUT)      # cp932 のコンソールでも落とさない


if __name__ == "__main__":
    main()
