# -*- coding: utf-8 -*-
"""
[cityl111 研究レーン] 2026-12-15 — needs data の棚卸し決着（cycle110 §供.M の指摘への回答）
「XAU スワップの side 別実測」は **11 サイクル連続で未着手の needs data**。本スクリプトは取得に行く前に
**そもそもスワップが我々の建玉に発生し得るか**を台帳で測る（＝必要データかどうかを先に決める）。
スワップはロールオーバー時刻（ブローカー 00:00 サーバ時刻 ≈ 21:00/22:00 UTC）を跨いだ建玉にだけ課される。
出力: data/c111d_rollover_exposure_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); LIVE = os.path.dirname(ROOT)
DATA = os.path.join(ROOT, "data"); LEDGER = os.path.join(LIVE, "setup_ledger.jsonl")
OUT = os.path.join(DATA, "c111d_rollover_exposure_result.md")
t0 = time.time(); L = []
def say(s=""): print(s, flush=True); L.append(s)
say(f"# [cycle111d] スワップは我々の建玉に発生し得るか（needs data の要否判定）— {time.strftime('%Y-%m-%d %H:%M')}")

state = {}; order = []
with open(LEDGER, "r", encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line: continue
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
    if not ra.get("exit_time"): continue
    A.append(dict(t=int(ra["entry_time"]), te=int(ra["exit_time"]), R=float(ra["R"]),
                  hold=ra.get("hold_bars"), side=st.get("side")))
A.sort(key=lambda d: d["t"])
say(f"- 台帳 再加速 closed（exit_time あり）n={len(A)}")

hold = np.array([d["hold"] for d in A if d["hold"] is not None], float)
dur = np.array([(d["te"] - d["t"]) / 60.0 for d in A], float)   # 分
say(f"- hold 本数 分位 p25/50/75/90/99/max = " + "/".join(f"{np.quantile(hold,q):.0f}" for q in (.25,.5,.75,.9,.99)) + f"/{hold.max():.0f}")
say(f"- 建玉時間（分） 分位 p50/90/99/max = " + "/".join(f"{np.quantile(dur,q):.0f}" for q in (.5,.9,.99)) + f"/{dur.max():.0f}")

say("\n## ロールオーバー跨ぎ（21:00 / 22:00 UTC の両仮定・サーバ時刻 00:00 は季節で変わるため両方）")
res = {}
for roll_h in (21, 22):
    cross = []
    for d in A:
        t0_ = dt.datetime.fromtimestamp(d["t"], dt.timezone.utc); t1_ = dt.datetime.fromtimestamp(d["te"], dt.timezone.utc)
        n = 0; cur = t0_.replace(hour=roll_h, minute=0, second=0, microsecond=0)
        if cur <= t0_: cur += dt.timedelta(days=1)
        while cur <= t1_:
            n += 1; cur += dt.timedelta(days=1)
        cross.append(n)
    cross = np.array(cross)
    k = int((cross > 0).sum())
    say(f"- roll {roll_h}:00 UTC: 跨いだ本 **{k}/{len(A)} = {k/len(A)*100:.2f}%**・跨ぎ回数合計 {int(cross.sum())}（1 本あたり平均 {cross.mean():.3f} 回）")
    if k:
        sid = collections.Counter(d["side"] for d, c in zip(A, cross) if c > 0)
        say(f"  跨いだ本の side {dict(sid)}・それらの平均R {np.mean([d['R'] for d, c in zip(A, cross) if c > 0]):+.3f}（n{k}）")
    res[f"roll{roll_h}"] = dict(crossed=k, n=len(A), pct=float(k/len(A)*100), total_crossings=int(cross.sum()))

say("\n## コスト換算（スワップが仮に大きくても効くのは跨いだ本だけ）")
for roll_h in (21, 22):
    k = res[f"roll{roll_h}"]["total_crossings"]
    for sw_usd in (0.5, 2.0, 5.0):   # 1 ロットあたりの 1 泊スワップの仮定幅（USD・符号は side 依存なので絶対値）
        say(f"- roll {roll_h}: 1 泊 {sw_usd:.1f} USD/lot 仮定 → 台帳全体で {k} 泊 ⇒ 1 本あたり {k*sw_usd/len(A):.4f} USD"
            f"（risk 中央値 8.28 USD 比 **{k*sw_usd/len(A)/8.28:.5f} R/本**）")
say("- 比較: 実測コスト中央値 0.0306 R/本（スプレッド＋滑り・cycle4）。")

say(f"\n- 実行 {time.time()-t0:.1f} s・台帳 1 本の読みのみ・MT5 非接続・外部通信なし")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(res, open(os.path.join(DATA, "c111d_rollover_exposure.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
