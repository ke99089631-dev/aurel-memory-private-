# -*- coding: utf-8 -*-
"""
[rf144] probe — 反証レーン。c144 の G0/主統計量を独立に再現し、
c144 が一度も見ていない「凍結時点の打ち切り（censoring/survivorship）」の母数を数える。
読取のみ・新規 scan ゼロ・書込は AUREL_RESEARCH/ 配下のみ。
"""
import os, sys, json, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIVE = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
from rf137_common import load_lane, build, rankdata, clockbins, utcday, DATA, LANES, START_DAY

FREEZE = "2026-12-24 12:30:00"
OUT = {"freeze": FREEZE, "target": "c144 (H198)"}


def groups_by_key(key):
    return {v: np.where(key == v)[0] for v in np.unique(key)}


def centered_within(vals, idx_groups, min_n=2):
    c = np.zeros(len(vals))
    for g in idx_groups.values():
        if len(g) >= min_n:
            r = rankdata(vals[g]); c[g] = r - r.mean()
    return c


def simple_stat(cX, cY):
    den = np.sqrt((cX * cX).sum() * (cY * cY).sum())
    return float((cX * cY).sum() / den) if den > 0 else np.nan


def census(fn, freeze):
    """台帳を独立に走査: setup / 建玉あり / 終端(R+exit_reason)あり を分けて数える。"""
    setups, has_entry, has_term = {}, set(), set()
    for line in open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        la = d.get("logged_at") or ""
        if freeze is not None and la and la > freeze:
            continue
        if d.get("kind") == "setup":
            bt = d.get("break_time")
            if isinstance(bt, (int, float)) and d.get("id"):
                setups[d["id"]] = int(bt)
        elif d.get("kind") == "update":
            t = d.get("target")
            if not t:
                continue
            if isinstance(d.get("entry"), (int, float)) or d.get("entry_time"):
                has_entry.add(t)
            if d.get("R") is not None and d.get("exit_reason"):
                has_term.add(t)
    return setups, has_entry, has_term


for tag, fn in LANES:
    rows, byday = load_lane(fn, freeze=FREEZE)
    o = build(rows, byday)
    ok = np.isfinite(o["R"])
    R = o["R"][ok]; DAY = o["DAY"][ok]; ORDv = o["ORD"][ok].astype(float)
    rws = [r for r in rows if np.isfinite(r["R"])]
    SL = np.array([1.0 if r["reason"] == "SL" else 0.0 for r in rws])
    dg = groups_by_key(DAY)
    t1b = simple_stat(centered_within(ORDv, dg), centered_within(SL, dg))
    t1r = simple_stat(centered_within(ORDv, dg), centered_within(R, dg))

    setups, has_entry, has_term = census(fn, FREEZE)
    # ORD（その日の何本目の検出か）を全 setup について再構成
    bylist = {}
    for sid, bt in setups.items():
        d = utcday(bt)
        if d >= START_DAY:
            bylist.setdefault(d, []).append((bt, sid))
    ordmap = {}
    for d, lst in bylist.items():
        for i, (bt, sid) in enumerate(sorted(lst)):
            ordmap[sid] = i
    ent = sorted(has_entry & set(setups))
    cens = [s for s in ent if s not in has_term]
    closed = [s for s in ent if s in has_term]
    # 打ち切り建玉の ORD 分布 vs 決着済みの ORD 分布
    oc = np.array([ordmap.get(s, -1) for s in cens], float)
    oo = np.array([ordmap.get(s, -1) for s in closed], float)
    res = dict(n_setup=len(setups), n_entered=len(ent), n_closed=len(closed),
               n_censored_at_freeze=len(cens),
               censored_frac=(len(cens) / len(ent) if ent else None),
               ORD_mean_censored=(float(oc.mean()) if len(oc) else None),
               ORD_mean_closed=(float(oo.mean()) if len(oo) else None),
               censored_days=sorted({utcday(setups[s]) for s in cens})[-8:],
               n_rows_used=int(len(R)), K=len(dg), meanR=float(R.mean()),
               T1b_repro=t1b, T1R_repro=t1r)
    # 建玉時点で既知の量が揃っているか（コスト倍 attack の可否）
    fin = lambda k: int(sum(1 for r in rws if np.isfinite(r.get(k, np.nan))))
    res["field_finite"] = {k: fin(k) for k in ("entry_px", "sl", "spread_pt", "slip", "hold", "mfe", "mae")}
    OUT[tag] = res
    print(f"=== {tag} n={len(R)} K={len(dg)} meanR={R.mean():+.5f} T1b={t1b:+.6f} T1R={t1r:+.6f}")
    print(f"    setups={len(setups)} entered={len(ent)} closed={len(closed)} CENSORED={len(cens)}"
          f" ORDmean cens={res['ORD_mean_censored']} closed={res['ORD_mean_closed']}")
    print(f"    finite: {res['field_finite']}")

p = os.path.join(DATA, "rf144_probe.json")
json.dump(OUT, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("->", p)
