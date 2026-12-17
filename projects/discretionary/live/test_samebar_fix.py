# -*- coding: utf-8 -*-
"""直した判定順序の回帰テスト（読取のみ・台帳に書かない）。
足の窓の中の全候補について、新しい順序で再計算し、台帳（古い順序で作られた）と突き合わせる。
期待: 変わるのは「同じ足で発動と崩壊が両方起きた本」だけ。それ以外は1本も変わらない。
"""
import io, json, os, sys
import numpy as np
import pandas as pd
import urllib.request

HERE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
sys.path.insert(0, HERE)
os.chdir(HERE)
import setup_engine as SE

API = "http://100.73.107.61:8793/api/data?n=5000"


def main():
    d = json.loads(urllib.request.urlopen(API, timeout=40).read().decode("utf-8"))
    df = pd.DataFrame(d["bars"])
    df["dt"] = pd.to_datetime(df["time"], unit="s", utc=True)
    m5 = df.set_index("dt")[["open", "high", "low", "close"]]
    o = m5["open"].to_numpy(); h = m5["high"].to_numpy()
    l = m5["low"].to_numpy();  c = m5["close"].to_numpy()
    idx = m5.index; n = len(m5)
    t_of = {int(t.timestamp()): k for k, t in enumerate(idx)}

    recs = {}
    for ln in io.open(os.path.join(HERE, "setup_ledger.jsonl"), encoding="utf-8"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("kind") == "setup":
            recs[r["id"]] = dict(r)
        elif r.get("kind") == "update" and recs.get(r.get("target")):
            for k, v in r.items():
                if k not in ("kind", "target"):
                    recs[r["target"]][k] = v

    same, diff, nocmp = 0, [], 0
    for rid, r in recs.items():
        ra = r.get("reaccel")
        if not isinstance(ra, dict):
            continue
        ib = t_of.get(int(r["break_time"]))
        if ib is None or ib + 1 > n - 1:
            continue
        new = SE._reaccel_from(o, h, l, c, idx, ib, r["side"], float(r["wall"]),
                               float(r["sl"]), float(r["tp"]), n)
        old_st, new_st = ra.get("status"), new.get("status")
        old_e, new_e = ra.get("entry"), new.get("entry")
        old_R, new_R = ra.get("R"), new.get("R")
        if old_st == new_st and old_e == new_e and old_R == new_R:
            same += 1
        elif new_st in ("waiting", "open") or old_st in ("waiting", "open"):
            nocmp += 1          # まだ動いている本は比較対象外
        else:
            diff.append((rid, r["side"], old_st, new_st, old_e, new_e, old_R, new_R,
                         new.get("same_bar_order")))

    print("窓内で比較できた本: 一致 %d / 不一致 %d / 未決着で比較外 %d" % (same, len(diff), nocmp))
    print("")
    if diff:
        print("| id | 向き | 前の判定 | 新しい判定 | 新しい建値 | 新しいR | 同じ足の本か |")
        print("|---|---|---|---|---|---|---|")
        for x in diff:
            print("| %s | %s | %s | %s | %s | %s | %s |" %
                  (x[0], x[1], x[2], x[3], x[5], x[7], "はい" if x[8] else "**いいえ(想定外)**"))
    print("")
    print("期待: 不一致はすべて『同じ足の本＝はい』。1つでも『いいえ』があれば、直し方が余計な所を動かしている。")


if __name__ == "__main__":
    main()
