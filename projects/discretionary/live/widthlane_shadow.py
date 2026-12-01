# -*- coding: utf-8 -*-
"""
R-10 箱の広さレーン（影の観測）。事前固定 fertilizer/PREREG-WIDTH-2026-12-01.md。
会長の問い(2026-12-01)「稼げるレンジの条件を抽出して今後の材料にしたい」の1本目。
撃ち方は一切変えない。台帳を読んで「広い箱 vs 狭い箱」を数えるだけ。読取のみ・発注なし。
"""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LED = os.path.join(HERE, "setup_ledger.jsonl")
OUT = os.path.join(HERE, "RESULTS_widthlane_shadow.md")

WIDTH_CUT = 35.0                     # 事前固定（9〜11月の中央値）
START = pd.Timestamp("2026-12-02 00:00", tz="Asia/Tokyo")
GATE_MID, GATE_JUDGE, GATE_STOP = 100, 300, 800
COST = 0.56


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
                for k in ("reaccel", "status"):
                    if k in r:
                        recs[sid][k] = r[k]
    return recs


def rows():
    out = []
    for sid, r in fold().items():
        ra = r.get("reaccel") if isinstance(r.get("reaccel"), dict) else None
        if not ra or ra.get("status") != "closed" or ra.get("R") is None:
            continue
        risk = abs((ra.get("entry") or 0) - (ra.get("sl") or 0))
        if risk <= 0:
            continue
        et = ra.get("entry_time") or r.get("break_time") or 0
        ts = pd.Timestamp(int(et), unit="s", tz="UTC").tz_convert("Asia/Tokyo")
        w = (r.get("up") or 0) - (r.get("dn") or 0)
        if w <= 0:
            continue
        out.append({"id": sid, "ts": ts, "day": ts.normalize(), "net": float(ra["R"]) - COST / risk,
                    "width": float(w), "wide": bool(w >= WIDTH_CUT), "kind": r.get("wall_kind")})
    return pd.DataFrame(out).sort_values("ts")


def day_boot_ci(d, n_boot=4000, seed=7):
    """日でまとめた並べ替えで（広い−狭い）の平均差の95%区間。"""
    days = d["day"].unique()
    if len(days) < 3:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    by = {k: v for k, v in d.groupby("day")}
    diffs = []
    for _ in range(n_boot):
        pick = rng.choice(days, size=len(days), replace=True)
        s = pd.concat([by[k] for k in pick])
        a = s[s["wide"]]["net"]; b = s[~s["wide"]]["net"]
        if len(a) < 2 or len(b) < 2:
            continue
        diffs.append(a.mean() - b.mean())
    if len(diffs) < 100:
        return (float("nan"), float("nan"))
    return (float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5)))


def block(d, title):
    L = ["### %s" % title, "", "| 箱 | 本数 | 勝率 | 平均 正味R | 合計 |", "|---|---|---|---|---|"]
    for lab, s in (("広い(35以上)", d[d["wide"]]["net"]), ("狭い(35未満)", d[~d["wide"]]["net"])):
        if len(s) == 0:
            L.append("| %s | 0 | - | - | - |" % lab); continue
        L.append("| %s | %d | %.0f%% | %+.3f | %+.1f |" % (lab, len(s), 100 * (s > 0).mean(), s.mean(), s.sum()))
    a = d[d["wide"]]["net"]; b = d[~d["wide"]]["net"]
    if len(a) and len(b):
        lo, hi = day_boot_ci(d)
        L.append("")
        L.append("差（広い − 狭い） = **%+.3fR**  95%%区間 %s" % (
            a.mean() - b.mean(), "計算に日数が足りない" if np.isnan(lo) else "[%+.3f, %+.3f]" % (lo, hi)))
        if not np.isnan(lo):
            if lo > 0:
                L.append("→ 区間の下限が0を超えている（合格の形）")
            elif hi <= 0:
                L.append("→ 区間の上限が0以下（棄却の形）")
            else:
                L.append("→ 区間が0をまたぐ＝**まだ分からない**")
    L.append("")
    return L


def main():
    df = rows()
    fwd = df[df["ts"] >= START]
    L = ["# R-10 箱の広さレーン（影の観測・撃ち方は変えていない）", ""]
    L.append("生成 %s ／ 事前固定 PREREG-WIDTH-2026-12-01.md ／ 境界 全幅 %.1f ／ 前向き開始 %s" % (
        pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), WIDTH_CUT, START.strftime("%Y-%m-%d")))
    L.append("")
    nw, nn = int(fwd["wide"].sum()), int((~fwd["wide"]).sum())
    L.append("**進み具合: 広い %d/%d本 ・ 狭い %d/%d本（中間報告は各100本＝約2か月、判定は各300本）**" % (
        nw, GATE_JUDGE, nn, GATE_JUDGE))
    L.append("")
    if len(fwd) == 0:
        L.append("前向きの本はまだ0本。12-02の発火から数え始める。")
    else:
        L += block(fwd, "前向き（12-02以降・これが判定に使う唯一の数字）")
    L.append("---")
    L.append("")
    L.append("## 参考（判定には使わない）")
    L.append("")
    L.append("発見に使った窓なので、ここが良く見えても意味は無い。")
    L.append("")
    past = df[(df["ts"] < START) & (df["ts"] >= pd.Timestamp("2026-11-01", tz="Asia/Tokyo"))]
    if len(past):
        L += block(past, "11-01〜12-01（発見に使った窓）")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
