# -*- coding: utf-8 -*-
"""
[c138c] F2 の MISS を解釈可能にする — 大遅延の約半分は「バッチ（停止→再起動の一括埋め）」ではない。
その第 2 機構は何か。事前固定外の機構探索（主張には使わない・§探索）。
読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ。
"""
import os, sys, json, datetime, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE); DATA = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
from rf137_common import utcday, jst_epoch

FREEZE = "2026-12-24 06:00:00"
LANES = [("M5", "setup_ledger.jsonl", 300), ("M15", "setup_ledger_15m.jsonl", 900)]
HOUR = 3600.0
L = []; OUT = {}
def say(s=""):
    L.append(s); print(s)


def load(fn):
    rows = []
    with open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            la = d.get("logged_at") or ""
            if la and la > FREEZE:
                continue
            if d.get("kind") != "setup" or not isinstance(d.get("break_time"), (int, float)):
                continue
            rows.append(dict(id=d.get("id"), bt=int(d["break_time"]), la=la, la_ep=jst_epoch(la),
                             wk=d.get("wall_kind"), jh=d.get("jst_hour"), st=d.get("status"),
                             mode=d.get("entry_mode"), t2=(d.get("touch2") is not None)))
    rows.sort(key=lambda r: r["la_ep"])
    for i, r in enumerate(rows):
        prev = rows[i - 1]["la_ep"] if i > 0 else None
        nxt = rows[i + 1]["la_ep"] if i + 1 < len(rows) else None
        near = ((prev is not None and r["la_ep"] - prev <= 60) or
                (nxt is not None and nxt - r["la_ep"] <= 60))
        r["in_batch"] = bool(near)
        r["dlog"] = r["la_ep"] - r["bt"]
    return rows


say("# [c138c] 大遅延の第 2 機構（F2 の MISS の正体）— 事前固定外・探索・主張に使わない")
say()
for lane, fn, bar in LANES:
    rows = load(fn)
    big = [r for r in rows if r["dlog"] > HOUR]
    solo = [r for r in big if not r["in_batch"]]
    say(f"## 車線 {lane} — 遅延>1h {len(big)} 件のうち **非バッチ（単独で遅く書かれた）{len(solo)} 件**")
    say()
    if not solo:
        say("なし"); say(); continue

    dl = np.array([r["dlog"] for r in solo], float)
    say("### (1) 単独遅延の delta_log の集中（丸まった値か）")
    say()
    say(f"p25/p50/p75 = {np.percentile(dl,25):,.0f} / {np.median(dl):,.0f} / {np.percentile(dl,75):,.0f} s ・ "
        f"max {dl.max():,.0f} s")
    rounded = collections.Counter()
    for v in dl:
        rounded[round(v / 3600.0)] += 1
    say("delta_log を時間に丸めた上位: " + " ・ ".join(f"**{h}h × {c}**" for h, c in rounded.most_common(6)))
    say()

    say("### (2) 書込時刻（JST hour）は特定の時刻に集中するか = 定時スイープ機構の指紋")
    say()
    hh_solo = collections.Counter(int(r["la"][11:13]) for r in solo if len(r["la"]) >= 13)
    hh_all = collections.Counter(int(r["la"][11:13]) for r in rows if len(r["la"]) >= 13 and r["dlog"] <= HOUR)
    say("| JST hour | 単独遅延の書込 | 参考: 遅延<=1h の書込 |")
    say("|---|---|---|")
    for h in sorted(set(list(hh_solo) + list(hh_all))):
        if hh_solo.get(h, 0) == 0 and hh_all.get(h, 0) < 30:
            continue
        say(f"| {h:02d} | **{hh_solo.get(h,0)}** | {hh_all.get(h,0)} |")
    top = hh_solo.most_common(3)
    say()
    say("最頻 書込 hour: " + " ・ ".join(f"**{h:02d} 時 × {c}（{c/len(solo)*100:.0f}%）**" for h, c in top))
    say()

    say("### (3) break 側の時刻 — 遅く書かれる検出はいつ起きたか")
    say()
    bh_solo = collections.Counter(int(datetime.datetime.fromtimestamp(r["bt"], datetime.timezone(datetime.timedelta(hours=9))).hour) for r in solo)
    bh_rt = collections.Counter(int(datetime.datetime.fromtimestamp(r["bt"], datetime.timezone(datetime.timedelta(hours=9))).hour)
                                for r in rows if r["dlog"] <= HOUR)
    nrt = sum(bh_rt.values())
    say("| break JST hour | 単独遅延 n | 単独遅延 % | 実時間記録 % | 比 |")
    say("|---|---|---|---|---|")
    for h in range(24):
        a = bh_solo.get(h, 0); b = bh_rt.get(h, 0)
        if a == 0 and b == 0:
            continue
        pa = a / len(solo) * 100; pb = b / max(nrt, 1) * 100
        say(f"| {h:02d} | {a} | {pa:.1f}% | {pb:.1f}% | {('%.2f' % (pa/pb)) if pb > 0 else '—'}× |")
    say()

    say("### (4) 単独遅延は特定の属性に偏るか")
    say()
    for key, lab in (("wk", "wall_kind"), ("mode", "entry_mode"), ("st", "status")):
        cs = collections.Counter(str(r[key]) for r in solo)
        cr = collections.Counter(str(r[key]) for r in rows if r["dlog"] <= HOUR)
        tot_r = sum(cr.values())
        parts = []
        for k in sorted(set(list(cs) + list(cr))):
            parts.append(f"`{k}` 遅{cs.get(k,0)/len(solo)*100:.0f}% / 実{cr.get(k,0)/max(tot_r,1)*100:.0f}%")
        say(f"- **{lab}**: " + " ・ ".join(parts))
    say()
    OUT[lane] = dict(n_big=len(big), n_solo=len(solo),
                     solo_dlog_p50=float(np.median(dl)),
                     top_log_hours=[[int(h), int(c)] for h, c in top],
                     rounded_hours=[[int(h), int(c)] for h, c in rounded.most_common(6)])
    say("---"); say()

with open(os.path.join(DATA, "c138c_second_mechanism.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=str)
with open(os.path.join(DATA, "c138c_second_mechanism.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n[written] data/c138c_second_mechanism.{json,md}")
