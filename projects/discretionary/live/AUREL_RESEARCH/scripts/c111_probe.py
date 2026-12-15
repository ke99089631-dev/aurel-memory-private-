# -*- coding: utf-8 -*-
"""
[cycle111 研究レーン] 2026-12-15 — probe（棚卸しのみ）
目的: cycle25（2026-11-09）が事前固定した**前向き 1 セル**の発火条件「台帳 post 2026-10-24 が n>=300」を
      **結果を一切見ずに**判定する。本 probe は **本数・時刻・risk のみ**を印字し、R・exit_reason・TP 率・
      mfe/mae を**一切計算しない**（覗き見防止）。台帳復元規則は c25 から逐語コピー。
入力: setup_ledger.jsonl（読取のみ）。出力: 標準出力 + data/c111_probe.json
"""
import os, json, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
t0 = time.time()

# ---- 台帳復元（c25/c3/c12 と同じ規則・逐語）----
state = {}; order = []; nrow = 0
with open(LEDGER, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        nrow += 1
        r = json.loads(line); k = r.get("kind")
        if k == "setup" and r.get("id"):
            if r["id"] not in state: order.append(r["id"])
            state[r["id"]] = dict(r)
        elif k == "update" and r.get("target"):
            st = state.setdefault(r["target"], {"id": r["target"]})
            for kk, vv in r.items():
                if kk in ("kind", "logged_at", "target"): continue
                st[kk] = vv
A = []
for sid in order:
    st = state[sid]; ra = st.get("reaccel")
    if not (isinstance(ra, dict) and ra.get("status") == "closed" and ra.get("R") is not None): continue
    e, sl, tp = float(ra["entry"]), float(ra["sl"]), float(ra["tp"]); risk = abs(e - sl)
    if risk <= 0: continue
    A.append(dict(t=int(ra["entry_time"]), te=int(ra["exit_time"]) if ra.get("exit_time") else None, risk=risk, entry=e))
A.sort(key=lambda d: d["t"])
f_ = lambda x: dt.datetime.fromtimestamp(int(x), dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
CUT = int(dt.datetime(2026, 10, 24, tzinfo=dt.timezone.utc).timestamp())          # c25 の FEED_TOL 変更日（entry_time で切る＝c25 script 逐語）
C25 = int(dt.datetime(2026, 11, 9, 6, 20, tzinfo=dt.timezone.utc).timestamp())    # c25 の台帳最終 entry（凍結済み・結果ではない）

post  = [d for d in A if d["t"] >= CUT]
pre   = [d for d in A if d["t"] <  CUT]
p_is  = [d for d in post if d["t"] <= C25]   # c25 が既に見た分（IS）
p_oos = [d for d in post if d["t"] >  C25]   # c25 以降の新データ（OOS・一度も見ていない）
cut_e = [d for d in A if d["te"] is not None and d["te"] >= CUT]  # exit_time で切った場合（backlog 本文の表記）

out = dict(
    ledger_rows=nrow, closed_reaccel=len(A), entry_first=f_(A[0]["t"]), entry_last=f_(A[-1]["t"]),
    n_pre_1024=len(pre), n_post_1024=len(post), n_post_IS_to_c25=len(p_is), n_post_OOS_after_c25=len(p_oos),
    n_post_by_exit_time=len(cut_e),
    n_at_c25_reproduce=sum(1 for d in A if d["t"] <= C25),
    gate_n300_met=bool(len(post) >= 300),
    risk_med_post=float(np.median([d["risk"] for d in post])) if post else None,
    risk_med_post_oos=float(np.median([d["risk"] for d in p_oos])) if p_oos else None,
    price_med_post=float(np.median([d["entry"] for d in post])) if post else None,
    weeks_post=len(set(dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar()[:2] for d in post)),
    weeks_oos=len(set(dt.datetime.fromtimestamp(d["t"], dt.timezone.utc).isocalendar()[:2] for d in p_oos)),
    secs=round(time.time() - t0, 2),
)
print(json.dumps(out, ensure_ascii=False, indent=1))
print("\n[NOTE] 本 probe は R / exit_reason / mfe / mae を一度も読んでいない（覗き見防止）。")
json.dump(out, open(os.path.join(DATA, "c111_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
