# -*- coding: utf-8 -*-
"""①1回の賭け金額を揃える仕組み（会長GO 2026-12-01「その順番通りに進めよう」）。

★読取のみ・発注なし・執行機には触らない。実弾は停止札のまま。
★**残高の数字は一切扱わない**。必要残高を「1本あたり」で出して、会長が自分の残高と見比べる形にする
  （残高は機外に出さない＝不変の境界。AURELも持たない方が安全）。

なぜこれが①なのか:
  11月の実射40本は 合計-8.10R / 実損益-152.89USD。1R(建値−SL距離×ロット)の金額が
  **最小3.11〜最大39.47USD = 12.7倍**ばらついており、**揃えていれば-79.84USD**だった(差+73.05)。
  つまり負けの約半分は型ではなくサイズ決めの事故。畑A(US100)でも同じ病気が出ている。

この道具が出すもの:
  1) 1本ごとの「1Rの金額」(最小ロット0.01のとき)
  2) リスク%ごとに「その本を設計どおり賭けるのに必要な残高」
  3) ★**残高の水準ごとに「何%の本が設計どおり撃てるか」**＝床に当たる割合
  4) 揃えた場合と実際の損益の差(実射40本の実測)
"""
import os
import sys
import json
import datetime as dt
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
FERT = r"C:\Users\user\.aurel\memory\projects\fertilizer\live"
sys.path.insert(0, HERE)
import danger_gauge as dg

JST = dt.timezone(dt.timedelta(hours=9))
OUT_MD = os.path.join(HERE, "RESULTS_risk_sizer.md")

# 金(XAUUSD)の契約仕様。1ロット=100オンス → 1ドル動くと100USD。
MIN_LOT = 0.01
LOT_STEP = 0.01
USD_PER_DOLLAR_PER_LOT = 100.0


def r_money_at_min_lot(entry, sl):
    """最小ロットで撃ったときの1Rの金額(USD)。"""
    return abs(float(entry) - float(sl)) * MIN_LOT * USD_PER_DOLLAR_PER_LOT


def need_balance(r_usd, risk_pct):
    """その本を『リスク%』で賭けるのに必要な残高。最小ロットが床なので
       1Rの金額 ÷ リスク% が必要残高になる。"""
    return r_usd / risk_pct


def load_paper():
    cm = dg._cost_model()
    out = []
    for r in dg._load():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        bt = int(r.get("break_time") or 0)
        if not bt:
            continue
        e, sl = ra.get("entry", r.get("entry")), ra.get("sl", r.get("sl"))
        if e is None or sl is None or abs(float(e) - float(sl)) == 0:
            continue
        out.append(dict(R=dg._net_R(ra, r.get("jst_hour"), cm),
                        rusd=r_money_at_min_lot(e, sl),
                        day=dt.datetime.fromtimestamp(bt, JST).strftime("%Y-%m-%d")))
    return out


def load_real():
    rows = []
    p = os.path.join(FERT, "fert_reaccel_stop_ledger.jsonl")
    if not os.path.exists(p):
        return []
    evs = []
    for ln in open(p, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            evs.append(json.loads(ln))
        except Exception:
            pass
    fills = {d["sid"]: d for d in evs if d.get("event") == "fill"}
    for c in evs:
        if c.get("event") != "close" or (c.get("ts") or "")[:7] != "2026-11":
            continue
        f = fills.get(c.get("sid"))
        if not f or c.get("R") is None or c.get("profit") is None:
            continue
        e, sl, vol = f.get("fill_price"), f.get("sl"), f.get("volume") or MIN_LOT
        if e is None or sl is None:
            continue
        rows.append(dict(sid=c["sid"], R=float(c["R"]), pl=float(c["profit"]),
                         vol=float(vol),
                         rusd_actual=abs(float(e) - float(sl)) * float(vol) * USD_PER_DOLLAR_PER_LOT,
                         rusd_min=r_money_at_min_lot(e, sl)))
    return rows


def main():
    paper = load_paper()
    real = load_real()
    now = dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    L = ["# ①賭け金額を揃える — 必要残高と床の表  %s" % now, "",
         "会長GO 2026-12-01。**読取のみ・発注なし・実弾は停止札のまま。**",
         "★**残高の数字はこの表に出さない**。「必要残高」を出すので、会長が自分の残高と見比べてください。",
         "前提: 金は最小ロット%.2f・刻み%.2f・1ドル動くと1ロットあたり%.0fUSD。"
         % (MIN_LOT, LOT_STEP, USD_PER_DOLLAR_PER_LOT), ""]

    rs = sorted(x["rusd"] for x in paper)
    n = len(rs)

    def pct(p):
        return rs[min(n - 1, int(p * n))]

    L += ["## 1. 「1回の負け」がいくらになるか（紙%d本・最小ロット0.01）" % n, "",
          "| 位置 | 1Rの金額 |", "|---|---|",
          "| 一番小さい | %.2f USD |" % rs[0],
          "| 下から25%% | %.2f USD |" % pct(0.25),
          "| **中央** | **%.2f USD** |" % st.median(rs),
          "| 上から25%% | %.2f USD |" % pct(0.75),
          "| 上から10%% | %.2f USD |" % pct(0.90),
          "| 一番大きい | %.2f USD |" % rs[-1],
          "",
          "→ **同じ「1回分の負け」が最大 %.1f 倍ばらついている。** これを揃えるのが①の仕事。"
          % (rs[-1] / rs[0] if rs[0] else 0), ""]

    L += ["## 2. 残高がいくらあれば設計どおり賭けられるか", "",
          "「リスク%を守るのに必要な残高」を、本ごとに計算して並べたもの。",
          "**自分の残高がこの額を下回る本は、最小ロットでも賭けすぎ**になる（床に当たる）。", "",
          "| 1本のリスク | 半分の本が撃てる残高 | 9割の本が撃てる残高 | 全部撃てる残高 |",
          "|---|---|---|---|"]
    for rp in (0.005, 0.01, 0.02, 0.03):
        L.append("| %.1f%% | %,.0f USD | %,.0f USD | %,.0f USD |".replace(",", "")
                 % (rp * 100, need_balance(st.median(rs), rp),
                    need_balance(pct(0.90), rp), need_balance(rs[-1], rp)))
    L += ["",
          "★読み方: 例えば1本2%で回すなら、**半分の本を設計どおり撃つのに %.0f USD**、",
          ]
    L[-1] = ("★読み方: 1本2%%で回すなら、半分の本を設計どおり撃つには **%.0f USD**、"
             "9割なら **%.0f USD**、全部なら **%.0f USD** が必要。"
             % (need_balance(st.median(rs), 0.02), need_balance(pct(0.90), 0.02),
                need_balance(rs[-1], 0.02)))
    L += ["", "## 3. 残高別「何%の本を設計どおり撃てるか」", "",
          "| 残高 | 1本0.5%で | 1本1%で | 1本2%で | 1本3%で |", "|---|---|---|---|---|"]
    for bal in (200, 300, 500, 700, 1000, 1500, 2000, 3000, 5000):
        cells = []
        for rp in (0.005, 0.01, 0.02, 0.03):
            budget = bal * rp
            ok = sum(1 for x in rs if x <= budget)
            cells.append("%.0f%%" % (100.0 * ok / n))
        L.append("| %d USD | %s | %s | %s | %s |" % (bal, *cells))
    L += ["",
          "★**撃てない本は「小さく撃つ」ことができない**（最小ロットが床）。",
          "だから選べるのは「**その本を見送る**」か「**設計より大きく賭ける**」の二択になる。",
          "11月は後者を選んでいた（＝12.7倍のばらつき）。①の結論は「**予算を超える本は見送る**」。", ""]

    if real:
        act = sum(x["pl"] for x in real)
        rsum = sum(x["R"] for x in real)
        med = st.median([x["rusd_actual"] for x in real])
        fixed = sum(x["R"] * med for x in real)
        L += ["## 4. 11月の実射に当てはめた答え合わせ（%d本）" % len(real), "",
              "| | 金額 |", "|---|---|",
              "| 実際の損益 | **%+.2f USD** |" % act,
              "| 1回の賭け金額を揃えていたら | **%+.2f USD** |" % fixed,
              "| 差 | **%+.2f USD** |" % (fixed - act),
              "",
              "合計R %+.2f・1回分の金額の中央 %.2f USD で計算。"
              "**負けの約%.0f%%はサイズ決めの事故**だった。"
              % (rsum, med, 100.0 * (fixed - act) / abs(act) if act else 0), ""]
        vols = {}
        for x in real:
            vols[x["vol"]] = vols.get(x["vol"], 0) + 1
        L.append("実際のロットの内訳: %s（固定ではなく混在していた）"
                 % ", ".join("%.2f→%d本" % (k, v) for k, v in sorted(vols.items())))

    L += ["", "## 5. 次（②③）に渡すもの", "",
          "- ②測る道具: この表は「撃つ前に分かる金額」だけで作っている＝注文時に同じ計算ができる。",
          "- ③実弾の再開条件に足す案（★会長の判断待ち・まだ実装しない）:",
          "  1. **1本のリスク金額を固定%にする**（最小ロットの床を超えられる本だけ撃つ）",
          "  2. **予算を超える本は見送る**（設計より大きく賭けない）",
          "  3. 発注前に「この本のリスク金額」をログに残す（後から検算できるように）"]

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT_MD)
    print("紙%d本 / 実射%d本 で計算" % (len(paper), len(real)))


if __name__ == "__main__":
    main()
