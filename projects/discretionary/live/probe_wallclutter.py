# -*- coding: utf-8 -*-
"""
会長の気づき(2026-12-01 21:27): 「稼げるレンジは中壁を素直に超える / 稼げないレンジは中壁が
はっきりせず壁がいくつもある」。その機械版の一次計測。
使う数字 = 発火時に既に台帳へ書かれている features.wall_touches（抜ける前にその壁を何回触ったか）。
後から見た分割＝仮説用。採用判断には使わない。読取のみ・発注なし。
"""
import os, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "setup_ledger.jsonl")


def fold():
    recs = {}
    for ln in open(LED, encoding="utf-8"):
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
                for k in ("reaccel", "chase", "status"):
                    if k in r:
                        recs[sid][k] = r[k]
    return recs


rows = []
for sid, r in fold().items():
    ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
    if not ra or ra.get("status") != "closed" or ra.get("R") is None:
        continue
    f = r.get("features") or {}
    risk = abs((ra.get("entry") or 0) - (ra.get("sl") or 0))
    if risk <= 0:
        continue
    et = ra.get("entry_time") or r.get("break_time") or 0
    rows.append({
        "id": sid,
        "net": float(ra["R"]) - 0.56 / risk,
        "touches": f.get("wall_touches"),
        "kind": r.get("wall_kind"),
        "width": (r.get("up") or 0) - (r.get("dn") or 0),
        "month": pd.Timestamp(int(et), unit="s", tz="UTC").tz_convert("Asia/Tokyo").strftime("%Y-%m"),
        "tp_ratio": (abs((ra.get("tp") or 0) - (ra.get("entry") or 0)) / risk) if ra.get("tp") else np.nan,
    })

df = pd.DataFrame(rows)
df = df[df["touches"].notna()].copy()
df["touches"] = df["touches"].astype(int)

L = ["# 壁のごちゃつき（抜ける前の壁タッチ回数）と成績 — 前向き紙", ""]
L.append("生成 %s / n=%d（features.wall_touches がある確定本）" % (pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), len(df)))
L.append("正味R = 表示R − 0.56/リスク幅（既存の簡易コスト）。**後から見た分割＝仮説。採用判断には使わない。**")
L.append("")


def table(d, title, bins, labels):
    out = ["## " + title, "", "| タッチ回数 | 本数 | 勝率 | 平均 正味R | 合計 | t |", "|---|---|---|---|---|---|"]
    d = d.copy()
    d["b"] = pd.cut(d["touches"], bins=bins, labels=labels, right=True, include_lowest=True)
    for lab in labels:
        s = d[d["b"] == lab]["net"]
        if len(s) == 0:
            continue
        t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 1 and s.std(ddof=1) > 0 else float("nan")
        out.append("| %s | %d | %.0f%% | %+.3f | %+.1f | %.2f |" % (lab, len(s), 100 * (s > 0).mean(), s.mean(), s.sum(), t))
    s = d["net"]
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    out.append("| **全部** | %d | %.0f%% | **%+.3f** | %+.1f | %.2f |" % (len(s), 100 * (s > 0).mean(), s.mean(), s.sum(), t))
    out.append("")
    return out


BINS = [-1, 1, 3, 5, 9, 15, 10000]
LABS = ["0-1 (新鮮)", "2-3", "4-5", "6-9 (ごちゃつき?)", "10-15", "16+ (大物)"]
L += table(df, "全車線", BINS, LABS)
for k in sorted(df["kind"].dropna().unique()):
    L += table(df[df["kind"] == k], "車線 %s" % k, BINS, LABS)

# 月別の再現性（偶然の帯でないか）
L.append("## 月別の再現（新鮮0-3 vs ごちゃつき4-9 vs 大物10+）")
L.append("")
L.append("| 月 | 新鮮 n/平均 | ごちゃつき n/平均 | 大物 n/平均 |")
L.append("|---|---|---|---|")
for m in sorted(df["month"].unique()):
    d = df[df["month"] == m]
    a = d[d["touches"] <= 3]["net"]; b = d[(d["touches"] >= 4) & (d["touches"] <= 9)]["net"]; c = d[d["touches"] >= 10]["net"]
    L.append("| %s | %d / %+.3f | %d / %+.3f | %d / %+.3f |" % (
        m, len(a), a.mean() if len(a) else 0, len(b), b.mean() if len(b) else 0, len(c), c.mean() if len(c) else 0))
L.append("")

# 箱の広さで割る（レンジの広さが交絡していないか）
L.append("## 交絡の確認: 箱の全幅で分けても同じ向きか")
L.append("")
med = df["width"].median()
for nm, d in (("箱が狭い(中央値未満)", df[df["width"] < med]), ("箱が広い", df[df["width"] >= med])):
    a = d[d["touches"] <= 3]["net"]; b = d[(d["touches"] >= 4) & (d["touches"] <= 9)]["net"]; c = d[d["touches"] >= 10]["net"]
    L.append("- %s: 新鮮 %d本%+.3f / ごちゃつき %d本%+.3f / 大物 %d本%+.3f" % (
        nm, len(a), a.mean() if len(a) else 0, len(b), b.mean() if len(b) else 0, len(c), c.mean() if len(c) else 0))
L.append("")

out = os.path.join(HERE, "RESULTS_wallclutter.md")
with open(out, "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
