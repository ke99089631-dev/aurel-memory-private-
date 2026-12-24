# -*- coding: utf-8 -*-
"""
[rf138] 共通モジュール — 反証レーン（読取のみ）
c138 の家族ラベル（A/B/C/mid）を**独立実装**で作り直し、c136/c137 の推定量を
任意の部分母数で再計算できるようにする。推定量の定義は rf137_common から借りる（改変禁止）。
"""
import os, sys, json, datetime
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LIVE, LANES, START_DAY, BAR_SEC, utcday, daybase,
                          rankdata, pearson, spearman, partial, clockbins, pct)

# c138 §3 の家族境界（目視選択・RF5 で攻撃する）
FAM_A_MAX = 1200.0
FAM_B_LO, FAM_B_HI = 3000.0, 7200.0


def jst_epoch(s):
    if not s:
        return np.nan
    try:
        dt = datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return np.nan
    return dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp()


def family(d):
    """c138 §3 と同一定義。"""
    if not np.isfinite(d):
        return "?"
    if d <= FAM_A_MAX:
        return "A"
    if d < FAM_B_LO:
        return "mid"
    if d < FAM_B_HI:
        return "B"
    return "C"


POST_FIELDS = ("R", "exit_reason", "exit_time", "mfe_R", "mae_R", "hold_bars", "outcome", "spread_pt", "slip_pt")


def load_full(fn, freeze=None):
    """
    台帳を 1 パスで読み、setup 単位の全情報を返す（読取のみ）。
    返り値 S: id -> dict(bt, atr, logged, dlog, fam, month, day, has_entry, post_fields:set, last_update)
    返り値 ROWS: 閉じた建玉（rf137_common.load_lane と同じ規約）
    """
    setups, aux, best, post = {}, {}, {}, {}
    ent = {}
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
            if freeze is not None and la and la > freeze:
                continue
            k = d.get("kind")
            if k == "setup":
                bt = d.get("break_time")
                if isinstance(bt, (int, float)) and d.get("id"):
                    ft = (d.get("features") or {}).get("atr14")
                    setups[d["id"]] = dict(bt=int(bt), atr=(float(ft) if isinstance(ft, (int, float)) else np.nan),
                                           logged=la)
                    aux.setdefault(d["id"], {})
                    for q in ("sl", "entry"):
                        if isinstance(d.get(q), (int, float)):
                            aux[d["id"]][q] = float(d[q])
                    if isinstance(d.get("entry_time"), (int, float)):
                        ent[d["id"]] = int(d["entry_time"])
                    ps = post.setdefault(d["id"], set())
                    for q in POST_FIELDS:
                        if d.get(q) is not None:
                            ps.add(q)
            elif k == "update":
                tid = d.get("target")
                if not tid:
                    continue
                a = aux.setdefault(tid, {})
                for q in ("spread_pt", "slip_pt"):
                    if isinstance(d.get(q), (int, float)):
                        a[q] = float(d[q])
                if isinstance(d.get("entry"), (int, float)):
                    a["entry"] = float(d["entry"])
                if isinstance(d.get("entry_time"), (int, float)):
                    ent.setdefault(tid, int(d["entry_time"]))
                ps = post.setdefault(tid, set())
                for q in POST_FIELDS:
                    if d.get(q) is not None:
                        ps.add(q)
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                if tid not in best or la >= best[tid][0]:
                    best[tid] = (la, d)

    S = {}
    for tid, s in setups.items():
        day = utcday(s["bt"])
        if day < START_DAY:
            continue
        dl = jst_epoch(s["logged"]) - s["bt"] if s["logged"] else np.nan
        S[tid] = dict(id=tid, bt=s["bt"], atr=s["atr"], logged=s["logged"], dlog=dl,
                      fam=family(dl), day=day, month=day[:7],
                      has_entry=(tid in ent), et=ent.get(tid),
                      post=post.get(tid, set()) - {"spread_pt", "slip_pt"},
                      post_all=post.get(tid, set()))

    ROWS = []
    for tid, (la, d) in best.items():
        if tid not in S:
            continue
        s = S[tid]
        xt, et = d.get("exit_time"), d.get("entry_time")
        ROWS.append(dict(id=tid, day=s["day"], month=s["month"], bt=s["bt"], own=s["atr"],
                         fam=s["fam"], dlog=s["dlog"],
                         xt=(int(xt) if isinstance(xt, (int, float)) else None),
                         et=(int(et) if isinstance(et, (int, float)) else s["et"]),
                         R=float(d["R"]),
                         mae=(float(d["mae_R"]) if isinstance(d.get("mae_R"), (int, float)) else np.nan),
                         mfe=(float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan),
                         hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan),
                         reason=d.get("exit_reason")))
    ROWS.sort(key=lambda r: r["bt"])
    return S, ROWS


def make_byday(S, keep=None):
    """検出集合（setup）から byday を作る。keep(s)->bool で部分母数にできる。"""
    bd = {}
    for s in S.values():
        if keep is not None and not keep(s):
            continue
        bd.setdefault(s["day"], []).append((s["bt"], s["atr"]))
    for d in bd:
        bd[d].sort()
    return bd


def derive(rows, byday):
    """c137d と同じ派生量（N / gap / P=ORD / clock / hold / R）を部分母数で作る。"""
    out = dict(N=[], GAP=[], ORD=[], CLK=[], HOLD=[], R=[], MFE=[], MAE=[], DAY=[], FAM=[], MONTH=[], DLOG=[])
    for r in rows:
        lst = byday.get(r["day"], [])
        prior = [bt for bt, a in lst if bt < r["bt"]]
        out["N"].append(float(len(lst)))
        out["GAP"].append(float(r["bt"] - prior[-1]) if prior else np.nan)
        out["ORD"].append(float(len(prior)))
        out["CLK"].append(float(r["bt"] - daybase(r["day"])))
        out["HOLD"].append(r["hold"]); out["R"].append(r["R"])
        out["MFE"].append(r["mfe"]); out["MAE"].append(r["mae"])
        out["DAY"].append(r["day"]); out["FAM"].append(r["fam"]); out["MONTH"].append(r["month"])
        out["DLOG"].append(r["dlog"])
    for k in out:
        out[k] = np.array(out[k], float) if k not in ("DAY", "FAM", "MONTH") else np.array(out[k])
    return out


def rho_safe(x, y, nmin=30):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < nmin or np.std(x[m]) == 0 or np.std(y[m]) == 0:
        return np.nan, int(m.sum())
    return spearman(x[m], y[m]), int(m.sum())


def partial_safe(x, y, c, nbin=8, nmin=30):
    m = np.isfinite(x) & np.isfinite(y) & np.isfinite(c)
    if m.sum() < nmin or np.std(x[m]) == 0 or np.std(y[m]) == 0:
        return np.nan, int(m.sum())
    return partial(x[m], y[m], c[m], nbin=nbin), int(m.sum())


def dayblock_boot_rho(day_of, X, y, rng, B=2000, nmin=30):
    """日クラスタの復元抽出で ρ の分布を作る（rf137b RF4 と同一設計）。"""
    days = sorted(set(day_of.tolist()))
    idx_by = {d: np.where(day_of == d)[0] for d in days}
    nd = len(days); out = []
    for _ in range(B):
        pick = rng.integers(0, nd, nd)
        idx = np.concatenate([idx_by[days[p]] for p in pick])
        xx, yy = X[idx], y[idx]
        m = np.isfinite(xx) & np.isfinite(yy)
        if m.sum() >= nmin and np.std(xx[m]) > 0 and np.std(yy[m]) > 0:
            out.append(spearman(xx[m], yy[m]))
    return np.array(out)


def halfwidth90(a):
    if len(a) < 50:
        return np.nan
    lo, _, hi = pct(a, (5, 50, 95))
    return float((hi - lo) / 2.0)
