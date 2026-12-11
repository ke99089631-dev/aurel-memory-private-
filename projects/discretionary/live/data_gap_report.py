# -*- coding: utf-8 -*-
"""
欠測（足が古くて何も記録しなかった時間）の集計 → RESULTS_data_gap.md。
会長GO 2026-12-11。読取のみ・発注なし。

見るもの:
  - エンジンごとの欠測の合計時間と、相場が開いている時間に対する割合。
  - 欠測が「荒れた相場」に偏っていないか（＝一番見たい局面だけ抜ける罠。Codex 2026-12-11 の指摘）。
    ここでは代用として JST の時間帯（本物帯 07-12 / ダマシ巣 00-05 / 中立）で割る。
  - 終わりの行が無いエピソード（欠測中にプロセスが落ちた＝未終了）も必ず出す。
"""
import os
import json
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
GAP_LOG = os.path.join(HERE, "data_gap_log.jsonl")
OUT = os.path.join(HERE, "RESULTS_data_gap.md")
JST = dt.timezone(dt.timedelta(hours=9))
import data_fresh                                   # noqa: E402  market_open を共有する


def _rows():
    if not os.path.exists(GAP_LOG):
        return []
    out = []
    with open(GAP_LOG, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def _zone(epoch):
    jh = dt.datetime.fromtimestamp(int(epoch), JST).hour
    return "本物帯(07-12)" if 7 <= jh < 12 else ("ダマシ巣(00-05)" if 0 <= jh < 5 else "中立")


def episodes(rows):
    """gap_start → (tick...) → gap_end を1件にまとめる。未終了は open=True。"""
    cur = {}
    eps = []
    for r in rows:
        e = r.get("engine")
        k = r.get("kind")
        if k == "gap_start":
            if e in cur:
                cur[e]["end"] = r["ts"]; cur[e]["open"] = True; eps.append(cur.pop(e))
            cur[e] = {"engine": e, "reason": r.get("reason"), "start": r["ts"],
                      "end": r["ts"], "open": True}
        elif k == "gap_tick" and e in cur:
            cur[e]["end"] = r["ts"]
        elif k == "gap_end" and e in cur:
            cur[e]["end"] = r["ts"]; cur[e]["open"] = False
            eps.append(cur.pop(e))
    eps.extend(cur.values())
    for x in eps:
        x["dur_min"] = round((x["end"] - x["start"]) / 60.0, 1)
    return sorted(eps, key=lambda x: x["start"])


def _open_minutes(t0, t1):
    """t0〜t1 のうち相場が開いている分数（15分刻みで数える）。"""
    step = 900
    m = 0
    t = int(t0)
    while t < t1:
        if data_fresh.market_open(t):
            m += 15
        t += step
    return m


def main():
    rows = _rows()
    eps = episodes(rows)
    now = int(dt.datetime.now().timestamp())
    L = []
    L.append("# 足の鮮度の門 — 欠測の記録\n")
    L.append("生成 %s ／ 事前固定 `data_fresh.py`（会長GO 2026-12-11）\n"
             % dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    L.append("古い足（source=hist）や遅れた足のサイクルは**何も記録しない**。その時間をここに残す。")
    L.append("**欠測を黙って捨てないのが目的**（荒れた相場に欠測が偏ると、一番見たい局面だけ抜ける）。\n")
    if not eps:
        L.append("## 今のところ欠測なし\n")
        L.append("門を入れてから、古い足で判定したサイクルは**0件**。")
    else:
        t0 = min(x["start"] for x in eps)
        openmin = max(1, _open_minutes(t0, now))
        L.append("## エンジンごとの合計\n")
        L.append("| エンジン | 欠測の回数 | 合計(分) | 相場が開いている時間に対する割合 | 未終了 |")
        L.append("|---|---|---|---|---|")
        engs = sorted({x["engine"] for x in eps})
        for e in engs:
            xs = [x for x in eps if x["engine"] == e]
            tot = sum(x["dur_min"] for x in xs)
            opn = sum(1 for x in xs if x.get("open"))
            L.append("| %s | %d | %.1f | %.2f%% | %d |"
                     % (e, len(xs), tot, 100.0 * tot / openmin, opn))
        L.append("\n## 時間帯の偏り（欠測の合計分）\n")
        L.append("| 時間帯 | 分 |")
        L.append("|---|---|")
        agg = {}
        for x in eps:
            agg[_zone(x["start"])] = agg.get(_zone(x["start"]), 0) + x["dur_min"]
        for k in ("本物帯(07-12)", "中立", "ダマシ巣(00-05)"):
            L.append("| %s | %.1f |" % (k, agg.get(k, 0.0)))
        L.append("\n## 直近20件\n")
        L.append("| 開始(JST) | エンジン | 理由 | 分 | 終了済み |")
        L.append("|---|---|---|---|---|")
        for x in eps[-20:][::-1]:
            L.append("| %s | %s | %s | %.1f | %s |"
                     % (dt.datetime.fromtimestamp(x["start"], JST).strftime("%m-%d %H:%M"),
                        x["engine"], x.get("reason"), x["dur_min"],
                        "いいえ" if x.get("open") else "はい"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("saved:", OUT, "/ episodes:", len(eps))


if __name__ == "__main__":
    main()
