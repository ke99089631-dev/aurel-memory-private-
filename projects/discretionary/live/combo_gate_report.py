# -*- coding: utf-8 -*-
"""
会長の問い(2026-12-02)「トレンド避け＋悪い賭けを抜く、の設定での今の再加速の成績は？」
 R-01 トレンド避け: ブレイク時の24h効率比 ER>=0.12 は撃たない（ERが測れない本は撃つ＝実装どおり）
 R-08 悪い賭けを抜く: 予定の利幅 ÷ 損切り幅 が 1.0 未満の本は撃たない
コストは2通り: 今の表示(0.56一律) と 実弾版(その本の時刻の実測スプレッド+手数料0.06)。
読取のみ・発注なし・撃ち方は変えない（紙は全部撃ったまま／これは「もし外していたら」の集計）。
"""
import os, io, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "setup_ledger.jsonl")
SPREAD = os.path.join(HERE, "spread_log.jsonl")
LABELS = os.path.join(HERE, "reaccel_regime_labels.json")
OUT = os.path.join(HERE, "RESULTS_combo_gate.md")

COMMISSION, OLD_FLAT, SP_FALLBACK = 0.06, 0.56, 0.16
ER_TREND, TP_MIN = 0.12, 1.0


def load_spread():
    ts, sp, byh = [], [], {}
    for ln in io.open(SPREAD, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        ts.append(int(d["ts"])); sp.append(float(d["spread_pt"]))
        byh.setdefault(int(d["jst_hour"]), []).append(float(d["spread_pt"]))
    o = np.argsort(np.array(ts))
    return np.array(ts)[o], np.array(sp)[o], {h: float(np.median(v)) for h, v in byh.items()}


def fold():
    recs = {}
    for ln in io.open(LED, encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = dict(r)
        elif r.get("kind") == "update":
            sid = r.get("target")
            if sid in recs:
                for k in ("reaccel", "status"):
                    if k in r:
                        recs[sid][k] = r[k]
    return recs


def stat(s):
    if len(s) == 0:
        return "n=0", 0, 0.0, 0.0, 0.0, float("nan")
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 1 and s.std(ddof=1) > 0 else float("nan")
    return "", len(s), 100 * (s > 0).mean(), s.mean(), s.sum(), t


def dd(s):
    c = s.cumsum().to_numpy()
    return float((c - np.maximum.accumulate(c)).min()) if len(c) else 0.0


def main():
    sts, ssp, byh = load_spread()
    labels = json.load(io.open(LABELS, encoding="utf-8")) if os.path.exists(LABELS) else {}
    rows = []
    for sid, r in fold().items():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        e, s_, tp = ra.get("entry"), ra.get("sl"), ra.get("tp")
        if not (e and s_ and tp):
            continue
        risk = abs(float(e) - float(s_))
        if risk <= 0:
            continue
        et = int(ra.get("entry_time") or r.get("break_time") or 0)
        ts = pd.Timestamp(et, unit="s", tz="UTC").tz_convert("Asia/Tokyo")
        i = int(np.searchsorted(sts, et))
        cand = [j for j in (i - 1, i) if 0 <= j < len(sts) and abs(int(sts[j]) - et) <= 300]
        sp = float(ssp[cand[0]]) if cand else byh.get(ts.hour, SP_FALLBACK)
        lab = labels.get(sid) or {}
        er = lab.get("er")
        R = float(ra["R"])
        rows.append({"id": sid, "ts": ts, "month": ts.strftime("%Y-%m"),
                     "er": er, "trend": (er is not None and float(er) >= ER_TREND),
                     "labeled": er is not None,
                     "plan": abs(float(tp) - float(e)) / risk,
                     "old": R - OLD_FLAT / risk,
                     "real": R - (sp + COMMISSION) / risk})
    df = pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)
    df["keep_r01"] = ~df["trend"]                 # ERが無い本は撃つ（実装どおり）
    df["keep_r08"] = df["plan"] >= TP_MIN
    df["keep_both"] = df["keep_r01"] & df["keep_r08"]

    L = ["# トレンド避け＋悪い賭けを抜く — 今の再加速の成績", ""]
    L.append("生成 %s ／ 再加速 確定 %d本 ／ ERラベル有り %d本（無い本は「撃つ」側に入れる＝実装どおり）" % (
        pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(df), int(df["labeled"].sum())))
    L.append("")
    L.append("トレンド避け = 効率比0.12以上は撃たない ／ 悪い賭け = 予定の利幅が損切り幅より小さい本は撃たない")
    L.append("")
    L.append("## 全期間（9月〜今日）")
    L.append("")
    L.append("| 設定 | 本数 | 勝率 | 平均R(今の表示) | 平均R(実弾版) | 合計R(実弾版) | 最大の落ち幅 | t(実弾版) |")
    L.append("|---|---|---|---|---|---|---|---|")
    for name, m in (("全部撃つ（今）", pd.Series(True, index=df.index)),
                    ("トレンド避けだけ", df["keep_r01"]),
                    ("悪い賭けを抜くだけ", df["keep_r08"]),
                    ("**両方（会長の最良）**", df["keep_both"])):
        d = df[m]
        _, n, w, mo, _, _ = stat(d["old"])
        _, n, w, mr, sr, t = stat(d["real"])
        L.append("| %s | %d | %.0f%% | %+.3f | **%+.3f** | %+.1f | %.1f | %.2f |" % (
            name, n, w, mo, mr, sr, dd(d["real"]), t))
    L.append("")
    L.append("## 月ごと（両方かけた時・実弾版）")
    L.append("")
    L.append("| 月 | 全部撃つ | 両方かける | 本数(全部→両方) |")
    L.append("|---|---|---|---|")
    for mth, g in df.groupby("month"):
        b = g[g["keep_both"]]
        L.append("| %s | %+.3f | **%+.3f** | %d → %d |" % (
            mth, g["real"].mean(), b["real"].mean() if len(b) else 0.0, len(g), len(b)))
    L.append("")
    L.append("## 外した本は何だったか")
    L.append("")
    for name, m in (("トレンドで外した本", df["trend"]),
                    ("悪い賭けで外した本", ~df["keep_r08"]),
                    ("どちらかで外した本", ~df["keep_both"])):
        d = df[m]
        if len(d):
            L.append("- %s: %d本 平均%+.3f 合計%+.1f（この分を捨てることになる）" % (name, len(d), d["real"].mean(), d["real"].sum()))
    L.append("")
    L.append("## 読み方の注意")
    L.append("")
    L.append("- これは**後から外した集計**。トレンド避けは11-16に先に決めて採用した本物の事前固定だが、")
    L.append("  悪い賭けを抜く方は12-01に見つけたばかりで、前向きの判定はまだ1本も終わっていない。")
    L.append("- 外した本の合計がマイナスなので、**本数が減っても合計Rは増えている**（過去検証では逆だった。")
    L.append("  近年2024-26では外した側もプラスで、絞ると合計が落ちた。前向きと過去で食い違う＝未解決の問題）。")
    L.append("- ERラベルが無い本は「撃つ」側に入れている（ERが測れない時は撃つ＝実装と同じ）。")
    L.append("")
    cut = pd.Timestamp("2026-11-16 17:00", tz="Asia/Tokyo")
    fwd = df[df["ts"] >= cut]
    L.append("## ★後出しでない部分だけ（トレンド避けを採用した11-16 17時 以降）")
    L.append("")
    L.append("| 設定 | 本数 | 平均R(実弾版) | 合計R | t |")
    L.append("|---|---|---|---|---|")
    for name, m in (("全部撃つ", pd.Series(True, index=fwd.index)),
                    ("トレンド避けだけ", fwd["keep_r01"]),
                    ("両方", fwd["keep_both"])):
        d = fwd[m]["real"]
        _, n, w, mr, sr, t = stat(d)
        L.append("| %s | %d | %+.3f | %+.1f | %.2f |" % (name, n, mr, sr, t))
    L.append("")
    L.append("→ 向きは同じだが**まだ偶然と区別できない**（tが2に届かない）。")
    L.append("上の全期間の t=2.7 は条件を見つけた窓を含んでいるので、優位の証拠として読まないこと。")
    with io.open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
