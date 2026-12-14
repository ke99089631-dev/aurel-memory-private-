# -*- coding: utf-8 -*-
"""
REFUTE cycle106 -- probe only. Read-only.
Counts censoring/openness per lane, field availability, tie structure.
NOTHING here is a test; this is the census the attack scripts need.
"""
import json, os
import numpy as np
from collections import Counter, defaultdict

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"


def load_all(fn):
    """every setup + merged updates, WITHOUT the closed filter (that filter is the thing under test)."""
    setups, upd = {}, defaultdict(dict)
    for line in open(os.path.join(LIVE, fn), encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "setup":
            setups[d["id"]] = d
        elif d.get("kind") == "update" and d.get("target"):
            for k, v in d.items():
                if k not in ("kind", "target", "logged_at"):
                    upd[d["target"]][k] = v
    return setups, upd


for fn in ("setup_ledger.jsonl", "setup_ledger_15m.jsonl"):
    s, u = load_all(fn)
    print("=" * 74)
    print(f"{fn}: total setups={len(s)}  setups with >=1 update={sum(1 for i in s if i in u)}")
    st = Counter(u.get(i, {}).get("status") for i in s)
    print(f"  status: {dict(st)}")
    hasR = sum(1 for i in s if "R" in u.get(i, {}))
    closed = sum(1 for i in s if u.get(i, {}).get("status") == "closed")
    closedR = sum(1 for i in s if u.get(i, {}).get("status") == "closed" and "R" in u.get(i, {}))
    print(f"  has R={hasR}  status==closed={closed}  closed&R={closedR}  (lane uses closed&R)")
    # closed but missing R -> censored by the loader
    miss = [i for i in s if u.get(i, {}).get("status") == "closed" and "R" not in u.get(i, {})]
    print(f"  closed but NO R (dropped silently) = {len(miss)}")
    # field availability among closed&R
    keys = Counter()
    for i in s:
        uu = u.get(i, {})
        if uu.get("status") == "closed" and "R" in uu:
            for k in ("mfe_R", "mae_R", "hold_bars", "exit_time", "entry_time", "entry"):
                if k in uu:
                    keys[k] += 1
    print(f"  field presence among closed&R: {dict(keys)}")
    # tie structure of hold_bars + the exit_time==entry_time population
    hb, eq, gt, lt = [], 0, 0, 0
    for i in s:
        uu = u.get(i, {})
        if uu.get("status") != "closed" or "R" not in uu:
            continue
        if "hold_bars" in uu:
            hb.append(float(uu["hold_bars"]))
        et, xt = uu.get("entry_time"), uu.get("exit_time")
        if et is not None and xt is not None:
            if xt == et:
                eq += 1
            elif xt > et:
                gt += 1
            else:
                lt += 1
    hb = np.array(hb, float)
    if len(hb):
        print(f"  hold_bars: n={len(hb)} unique={len(set(hb.tolist()))} "
              f"frac<=0={np.mean(hb <= 0):.3f} frac<=1={np.mean(hb <= 1):.3f} "
              f"median={np.median(hb):.1f} mean={hb.mean():.2f} max={hb.max():.0f}")
        print(f"  hold_bars value counts (top): {Counter(hb.tolist()).most_common(8)}")
    print(f"  exit_time vs entry_time: == {eq}   > {gt}   < {lt}")
