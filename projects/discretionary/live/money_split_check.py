# -*- coding: utf-8 -*-
"""金額の採点に、事前固定 §7（記帳が遅れた本は本線から外す）が効いているかの検算。

2026-12-26 の週次点検で、第二の目（子エージェント・弱気役）が指摘:
  MONEY-SCORING-PREREG.md §7 は「初回から発動済みの本は本線から外す」と書いてあるのに、
  money_score.py には切り分けが1行も無い（status=="closed" で絞るだけ）。
  → 会長が見る金額の見出し（+1734 USD / 613本）に、除外すべき本が入ったままではないか。

ここは**読取のみ・発注なし・台帳も既存レポートも書き換えない**。
出力: RESULTS_money_split_check.md（この1枚だけ）。

定義は作り直さない:
  - 金額の計算は money_score.build() をそのまま借りる（正本は1つ）。
  - 初回の記録状態は tmp/paper_split_audit.py と同じ手順（台帳を追記順になめて reaccel が
    初めて現れた行の status）を、この中で同じように作る。
"""
import io, os, json, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import money_score as ms

LED = os.path.join(HERE, "setup_ledger.jsonl")
OUT = os.path.join(HERE, "RESULTS_money_split_check.md")


def first_state():
    """id -> reaccel が初めて台帳に現れた行の status（waiting / open / closed）。"""
    first = {}
    for ln in io.open(LED, encoding="utf-8"):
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
        ra = r.get("reaccel")
        if isinstance(ra, dict) and sid not in first:
            first[sid] = ra.get("status")
    return first


def row(name, g, months_all):
    if len(g) == 0:
        return "| %s | 0 | — | — | — | — |" % name
    return "| %s | %d | %+.3f | **%+.0f USD** | %+.1f USD | %+.0f USD |" % (
        name, len(g), g["real"].mean(), g["money"].sum(),
        g["money"].sum() / max(1, len(g)), ms.dd_curve(g["money"].values))


def main():
    df = ms.build()
    df["first_state"] = df["id"].map(first_state())
    main_line = df[df["first_state"] == "waiting"]
    excluded = df[df["first_state"].isin(["open", "closed"])]
    unknown = df[df["first_state"].isna()]

    L = []
    P = L.append
    P("# 金額の見出しに §7（記帳が遅れた本を外す）が効いているかの検算")
    P("")
    P("生成 %s ／ 読取のみ。定義の正本 = `MONEY-SCORING-PREREG.md` §7。"
      % pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"))
    P("")
    P("§7 の文面: 台帳に **reaccel が初めて現れた行の status** が `waiting` なら本線、"
      "`open`/`closed`（＝その時点でもう撃っていた）なら **本線から外して別枠**。")
    P("")
    P("| 区分 | 本数 | 1本あたりR | 合計金額 | 1本あたり金額 | 最大の落ち幅 |")
    P("|---|---|---|---|---|---|")
    P(row("いま会長に出している見出し（全部）", df, None))
    P(row("§7のとおり外した後＝本線（発動待ちで載った本）", main_line, None))
    P(row("§7で外すべき本（初回から発動済み）", excluded, None))
    if len(unknown):
        P(row("不明", unknown, None))
    P("")
    P("## 本線だけを月で割る（会長の採点基準＝金額）")
    P("")
    P("| 月 | 本線 本数 | 本線 金額 | 外した本 本数 | 外した本 金額 |")
    P("|---|---|---|---|---|")
    for m in sorted(df["month"].unique()):
        a = main_line[main_line["month"] == m]
        b = excluded[excluded["month"] == m]
        P("| %s | %d | %+.0f USD | %d | %+.0f USD |" % (m, len(a), a["money"].sum(), len(b), b["money"].sum()))
    P("")
    nov = main_line[main_line["month"].isin(["2026-11", "2026-12"])]
    sep = main_line[main_line["month"].isin(["2026-09", "2026-10"])]
    P("直近2か月（11〜12月）の本線: %d本 %+.0f USD（1本あたり %+.2f USD）" %
      (len(nov), nov["money"].sum(), nov["money"].sum() / max(1, len(nov))))
    P("発見に使った窓（9〜10月）の本線: %d本 %+.0f USD（1本あたり %+.2f USD）" %
      (len(sep), sep["money"].sum(), sep["money"].sum() / max(1, len(sep))))
    P("")
    P("※ ここは §7 の切り分けだけを見る検算。壁の種類（外壁/中壁）やトレンド避けは混ぜていない。")
    P("※ スワップは紙レーンに無い＝入っていない（`MONEY-SCORING-PREREG.md` §3 のとおり）。")
    txt = "\n".join(L) + "\n"
    io.open(OUT, "w", encoding="utf-8").write(txt)
    try:
        sys.stdout.write(txt)
    except Exception:
        pass


if __name__ == "__main__":
    main()
