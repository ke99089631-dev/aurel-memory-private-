# -*- coding: utf-8 -*-
"""
cycle106c -- THE identification check for c106 (sec.4 / supp.C: break it with code, not prose).
If the M15 lane's trades are largely the SAME price events as the M5 lane's, then
"the dimensionless shape agrees across scales" is near-tautological (duplicate observations),
not evidence of self-similarity.
Also: is the 1.33x width ratio a detected-structure property or a hard-coded SL buffer?
Read-only.
"""
import json, os, math
import numpy as np
from collections import defaultdict, Counter

LIVE = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
OUT = os.path.join(LIVE, "AUREL_RESEARCH", "data")


def load2(fn):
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
    out = []
    for sid, s in setups.items():
        u = upd.get(sid, {})
        if u.get("status") != "closed" or "R" not in u:
            continue
        entry, sl = u.get("entry", s.get("entry")), s.get("sl")
        if entry is None or sl is None:
            continue
        risk = abs(float(entry) - float(sl))
        if risk <= 0:
            continue
        out.append(dict(id=sid, side=s.get("side"), wall=float(s.get("wall")),
                        pool=float(s.get("pool") or 0.0), up=float(s.get("up") or 0),
                        dn=float(s.get("dn") or 0), entry=float(entry), sl=float(sl), risk=risk,
                        break_time=int(s.get("break_time") or 0),
                        entry_time=int(u.get("entry_time") or 0), R=float(u["R"]),
                        exit_reason=u.get("exit_reason"), wall_kind=s.get("wall_kind")))
    return out


m5, m15 = load2("setup_ledger.jsonl"), load2("setup_ledger_15m.jsonl")
t0 = max(min(r["entry_time"] for r in m5 if r["entry_time"] > 0),
         min(r["entry_time"] for r in m15 if r["entry_time"] > 0))
m5o = [r for r in m5 if r["entry_time"] >= t0]
m15o = [r for r in m15 if r["entry_time"] >= t0]
res = {"n5": len(m5o), "n15": len(m15o)}

# ---- (A) duplicate-event rate: an M15 trade is a "duplicate" if an M5 trade has the same side
#          and an entry within +/-TOL minutes AND a wall within 0.5 * min(risk)
print("(A) duplicate-event rate (same side, |dt| <= TOL min, |wall diff| <= 0.5*min(risk))")
res["duplicates"] = {}
for TOL in (15, 30, 60, 120):
    dup = 0
    for b in m15o:
        for a in m5o:
            if a["side"] != b["side"]:
                continue
            if abs(a["entry_time"] - b["entry_time"]) > TOL * 60:
                continue
            if abs(a["wall"] - b["wall"]) <= 0.5 * min(a["risk"], b["risk"]):
                dup += 1
                break
    print(f"    TOL={TOL:4d} min -> {dup:3d}/{len(m15o)} = {dup/len(m15o):.3f} of M15 trades have an M5 twin")
    res["duplicates"][TOL] = dict(n_dup=dup, rate=dup / len(m15o))

# weaker: same side and overlapping in time at all (ignore wall)
for TOL in (15, 60):
    dup = sum(1 for b in m15o if any(a["side"] == b["side"] and
                                     abs(a["entry_time"] - b["entry_time"]) <= TOL * 60 for a in m5o))
    print(f"    [side+time only] TOL={TOL} min -> {dup}/{len(m15o)} = {dup/len(m15o):.3f}")
    res["duplicates"][f"side_time_{TOL}"] = dup / len(m15o)

# ---- (B) is the width ratio structure or buffer? decompose risk = |entry-wall| + |wall-sl|
print("(B) decomposition of risk into detector width vs fixed buffer")
for nm, rs in (("M5", m5o), ("M15", m15o)):
    pool = np.array([r["pool"] for r in rs], float)
    band = np.array([abs(r["up"] - r["dn"]) for r in rs], float)
    risk = np.array([r["risk"] for r in rs], float)
    buf = np.array([abs(r["wall"] - r["sl"]) for r in rs], float)
    ent = np.array([abs(r["entry"] - r["wall"]) for r in rs], float)
    print(f"    {nm}: median pool={np.median(pool):.3f} band(up-dn)={np.median(band):.3f} "
          f"risk={np.median(risk):.3f} |wall-sl|={np.median(buf):.3f} |entry-wall|={np.median(ent):.3f}")
    res[f"decomp_{nm}"] = dict(pool=float(np.median(pool)), band=float(np.median(band)),
                               risk=float(np.median(risk)), wall_sl=float(np.median(buf)),
                               entry_wall=float(np.median(ent)))
for key in ("pool", "band", "risk", "wall_sl", "entry_wall"):
    a, b = res["decomp_M5"][key], res["decomp_M15"][key]
    if a > 0:
        print(f"    k[{key}] = {b/a:.3f}   H = {math.log(b/a)/math.log(3):+.3f}")
        res.setdefault("k_by_component", {})[key] = dict(k=b / a, H=math.log(b / a) / math.log(3))

# ---- (C) how much calendar time do the two lanes actually share?
d5 = set(r["entry_time"] // 86400 for r in m5o)
d15 = set(r["entry_time"] // 86400 for r in m15o)
print(f"(C) active days: M5={len(d5)} M15={len(d15)} shared={len(d5 & d15)} "
      f"(jaccard {len(d5&d15)/len(d5|d15):.3f}); trades/day M5={len(m5o)/len(d5):.2f} M15={len(m15o)/len(d15):.2f}")
res["days"] = dict(n5=len(d5), n15=len(d15), shared=len(d5 & d15),
                   jaccard=len(d5 & d15) / len(d5 | d15),
                   per_day_5=len(m5o) / len(d5), per_day_15=len(m15o) / len(d15))

# ---- (D) if duplicates exist, are the duplicated pairs' R correlated?
pairs = []
for b in m15o:
    cand = [a for a in m5o if a["side"] == b["side"] and abs(a["entry_time"] - b["entry_time"]) <= 3600
            and abs(a["wall"] - b["wall"]) <= 0.5 * min(a["risk"], b["risk"])]
    if cand:
        a = min(cand, key=lambda z: abs(z["entry_time"] - b["entry_time"]))
        pairs.append((a["R"], b["R"]))
if len(pairs) >= 10:
    x = np.array([p[0] for p in pairs]); y = np.array([p[1] for p in pairs])
    r = float(np.corrcoef(x, y)[0, 1])
    agree = float(np.mean(np.sign(x) == np.sign(y)))
    print(f"(D) matched pairs n={len(pairs)}: corr(R_M5,R_M15)={r:+.3f} sign agreement={agree:.3f} "
          f"(independent -> corr 0, sign agreement ~0.5 at these base rates)")
    res["matched_pairs"] = dict(n=len(pairs), corr=r, sign_agreement=agree,
                                meanR_5=float(x.mean()), meanR_15=float(y.mean()))
else:
    print(f"(D) matched pairs n={len(pairs)} -- too few to correlate")
    res["matched_pairs"] = dict(n=len(pairs))

with open(os.path.join(OUT, "c106c_identification.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("saved -> data/c106c_identification.json")
