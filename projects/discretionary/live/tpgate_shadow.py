# -*- coding: utf-8 -*-
"""R-08の影の観測「割に合わない賭け(予定利幅 < 損切り幅)を外したらどうなるか」。

会長GO 2026-12-01「始めて良い」。
★撃つのは全部のまま。このスクリプトは**読取のみ・発注なし・台帳も書かない**。
★稼働中の `setup_engine.py` には触らない: 予定建値・SL・TP は既に台帳に入っているので、
  集計時に比を計算すれば足りる(新しく記録する必要がない=執行機を止めなくて済む)。

予定TP倍率 = |予定利確 − 予定建値| ÷ |予定建値 − 予定損切り|
  < 1.0 ... 「わるい賭け」(勝っても損切り幅より少ないのに、負けると損切り幅を失う)
  >= 1.0 ... 「よい賭け」

判定の窓は3つに分ける:
  ①発見に使った窓 (2026-09-15〜2026-11-30) = 判定に使わない。ここで閾値を決めたから。
  ②前向き窓 (2026-12-01〜)                  = ★これが判定の対象。
  ③近年の過去検証 (2024-01〜2026-06)        = 不採用だった(差+0.017R)。参考として並べる。

look-ahead の確認も一緒に出す: 予定値が「発火から何秒後に台帳へ書かれたか」。
発火より前に書かれていることはあり得ないので、遅れが大きい本は「注文前に見えた値」とは言い切れない。
"""
import os
import sys
import json
import datetime as dt
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import danger_gauge as dg

JST = dt.timezone(dt.timedelta(hours=9))
OUT_MD = os.path.join(HERE, "RESULTS_tpgate_shadow.md")

THR = 1.0                      # ★事前固定。動かさない
FWD_START = "2026-12-01"       # 前向き窓の開始(会長GOの日)
GATE_N = 30                    # 関門: わるい賭けが30本たまったら判定


def stats(rs):
    if not rs:
        return None
    n = len(rs)
    tot = sum(rs)
    sd = st.stdev(rs) if n > 1 else 0.0
    t = (tot / n) / (sd / (n ** 0.5)) if n > 1 and sd > 0 else 0.0
    peak = cum = dd = 0.0
    for x in rs:
        cum += x
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dict(n=n, avg=tot / n, tot=tot, win=100.0 * sum(1 for x in rs if x > 0) / n,
                dd=dd, t=t)


def row(lab, s):
    if s is None:
        return "| %s | 0 | — | — | — | — | — |" % lab
    return ("| %s | %d | %+.4f | %+.2f | %.1f%% | %+.2f | %+.2f |"
            % (lab, s["n"], s["avg"], s["tot"], s["win"], s["dd"], s["t"]))


def load():
    cm = dg._cost_model()
    out = []
    for r in dg._load():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        bt = int(r.get("break_time") or 0)
        if not bt:
            continue
        e = ra.get("entry", r.get("entry"))
        sl = ra.get("sl", r.get("sl"))
        tp = ra.get("tp", r.get("tp"))
        if e is None or sl is None or tp is None:
            continue
        risk = abs(float(e) - float(sl))
        if risk <= 0:
            continue
        # 予定値が台帳に書かれた遅れ(look-ahead の確認用)
        lag = None
        la = r.get("logged_at")
        if isinstance(la, str) and len(la) >= 19:
            try:
                t_logged = dt.datetime.strptime(la, "%Y-%m-%d %H:%M:%S").replace(tzinfo=JST)
                et = int(ra.get("entry_time") or bt)
                lag = (t_logged.timestamp() - et)
            except Exception:
                pass
        out.append(dict(
            id=r.get("id"),
            day=dt.datetime.fromtimestamp(bt, JST).strftime("%Y-%m-%d"),
            R=dg._net_R(ra, r.get("jst_hour"), cm),
            ratio=abs(float(tp) - float(e)) / risk,
            wk=r.get("wall_kind"), lag=lag))
    return out


def section(title, rows, note=""):
    good = [x["R"] for x in rows if x["ratio"] >= THR]
    bad = [x["R"] for x in rows if x["ratio"] < THR]
    allr = [x["R"] for x in rows]
    L = ["\n## %s（確定%d本）%s\n" % (title, len(rows), note),
         "| 区分 | 本数 | 平均R | 合計R | 勝率 | 最大落ち幅 | t |",
         "|---|---|---|---|---|---|---|",
         row("全部撃つ(今のやり方)", stats(allr)),
         row("よい賭け(残す)", stats(good)),
         row("わるい賭け(外す側)", stats(bad))]
    sg, sb = stats(good), stats(bad)
    if sg and sb:
        L.append("\n差（よい − わるい）= **%+.4fR/本**" % (sg["avg"] - sb["avg"]))
    return "\n".join(L)


def main():
    rows = load()
    disc = [x for x in rows if x["day"] < FWD_START]
    fwd = [x for x in rows if x["day"] >= FWD_START]
    now = dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M")

    L = ["# R-08 影の観測「割に合わない賭けを外す」 %s" % now,
         "",
         "会長GO 2026-12-01。**撃つのは全部のまま**・この集計は読取のみ・発注なし。",
         "予定TP倍率 = |予定利確−予定建値| ÷ |予定建値−予定損切り|。閾値 **%.1f**（事前固定・動かさない）。"
         % THR,
         "正本 `fertilizer/PREREG-TPGATE-2026-12-01.md`。",
         "",
         "## ★関門（事前固定）",
         "- 判定の対象は **%s 以降に発火した本だけ**。それ以前は閾値を決めるのに使った窓なので判定に使わない。"
         % FWD_START,
         "- **わるい賭けが%d本たまった時点で判定する。**" % GATE_N,
         "- 合格 = ①わるい賭けの平均R ≤ 0 ②差（よい − わるい）≥ +0.10R",
         "- 失敗 = わるい賭けの平均Rがプラス、または差が +0.10R 未満 → B（無効）へ移す",
         "- 合格しても撃ち方を変えるかは会長の判断（この表は観測）。"]

    sb = stats([x["R"] for x in fwd if x["ratio"] < THR])
    n_bad = sb["n"] if sb else 0
    L.append("")
    L.append("**進捗: わるい賭け %d / %d 本**%s" % (n_bad, GATE_N,
             "（★関門に到達・判定できる）" if n_bad >= GATE_N else "（サンプル不足）"))

    L.append(section("① 前向き窓（%s〜・★これが判定の対象）" % FWD_START, fwd,
                     "" if fwd else " — まだ0本"))
    L.append(section("② 発見に使った窓（2026-09-15〜11-30・判定に使わない）", disc))
    L.append("""
## ③ 近年の過去検証（2024-01〜2026-06・外壁・参考）

| 区分 | 本数 | 平均R |
|---|---|---|
| 全部 | 2,755 | -0.032 |
| よい賭け | 1,767 | -0.015 |
| わるい賭け | 988 | -0.062 |

差 +0.017R で**事前固定の基準（+0.03R）に届かず不採用**。
ただし順位は3年とも同じ向き（2024 +0.04 / 2025 +0.05 / 2026 +0.01）。
★期間が前向き窓と1日も重なっていない（過去検証は2026-06-30まで・台帳は2026-09-15から）。
""")

    lags = [x["lag"] for x in rows if x["lag"] is not None]
    if lags:
        L.append("## look-ahead の確認（予定値が台帳に書かれた遅れ）\n")
        L.append("発火から台帳に書かれるまで: 中央 %.0f秒 / 最大 %.0f秒 / 負の値(発火前) %d本"
                 % (st.median(lags), max(lags), sum(1 for x in lags if x < 0)))
        L.append("※予定値は注文判断の時点で決まる予約値だが、**台帳に書かれた時刻**が遅い本は")
        L.append("「注文前に見えた値」と言い切れない。遅れが大きい本が混ざっていないかの見張り。")

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT_MD)
    print("前向き窓: %d本 (わるい賭け %d/%d)" % (len(fwd), n_bad, GATE_N))


if __name__ == "__main__":
    main()
