# -*- coding: utf-8 -*-
"""
[rf137] 共通モジュール — 反証レーン（読取のみ）
c137d / c137c の推定量を**独立実装**で再現するための最小限の道具。
推定量そのもの（rankdata/pearson/spearman/partial）は c137 と同じ定義を使う。
これを変えてしまうと「同じ量を壊した」と言えなくなるため（rf136 の G0 規約）。
"""
import os, json, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)
START_DAY = "2026-09-24"
BAR_SEC = {"M5": 300, "M15": 900}
LANES = [("M5", "setup_ledger.jsonl"), ("M15", "setup_ledger_15m.jsonl")]


def utcday(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")


def daybase(d):
    return int(datetime.datetime.strptime(d, "%Y-%m-%d")
               .replace(tzinfo=datetime.timezone.utc).timestamp())


# ---------- 推定量（c137 と同一定義・改変禁止） ----------
def rankdata(a):
    a = np.asarray(a, float); n = len(a)
    o = np.argsort(a, kind="mergesort"); r = np.empty(n, float); r[o] = np.arange(1, n + 1, dtype=float)
    s = a[o]; i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        if j > i:
            r[o[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r


def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    sx, sy = x.std(), y.std()
    return np.nan if sx == 0 or sy == 0 else float(((x - x.mean()) * (y - y.mean())).mean() / (sx * sy))


def spearman(x, y):
    return pearson(rankdata(x), rankdata(y))


def partial(x, y, c, nbin=8):
    """順位をビン内で中心化してから相関（c137 と同一）。nbin=8 ⇒ 3 時間ビン。"""
    rx, ry = rankdata(x), rankdata(y)
    b = np.minimum((np.asarray(c, float) / (86400.0 / nbin)).astype(int), nbin - 1)
    for bb in np.unique(b):
        s = b == bb
        if s.sum() >= 2:
            rx[s] -= rx[s].mean(); ry[s] -= ry[s].mean()
        else:
            rx[s] = 0.0; ry[s] = 0.0
    return pearson(rx, ry)


def clockbins(c, nbin):
    return np.minimum((np.asarray(c, float) / (86400.0 / nbin)).astype(int), nbin - 1)


def bucket_null(c, X, y, rng, nbin=8, B=1000):
    """N1: clock ビン内で y のみシャッフル（c137d と同一）。"""
    rX = rankdata(X)
    b = clockbins(c, nbin)
    gs = [np.where(b == bb)[0] for bb in np.unique(b)]
    out = np.empty(B)
    for i in range(B):
        yy = y.copy()
        for idx in gs:
            yy[idx] = y[rng.permutation(idx)]
        out[i] = pearson(rX, rankdata(yy))
    return out


def pct(a, q=(5, 50, 95)):
    a = np.asarray(a, float)
    return tuple(float(np.percentile(a, x)) for x in q)


# ---------- 台帳ローダ（凍結つき・読取のみ） ----------
def load_lane(fn, freeze=None):
    """
    freeze: "YYYY-MM-DD HH:MM:SS" 以降に書かれた行を無視する（台帳は稼働中で伸びるため）。
    返り値:
      rows   : 閉じた建玉（c137d の規約: setup と結合でき break 日 >= START_DAY）
      byday  : 日 -> [(break_time, atr14), ...]  全検出（建玉に至らないものも含む）
    """
    setups = {}; best = {}; aux = {}; slog = {}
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
                    setups[d["id"]] = (int(bt), float(ft) if isinstance(ft, (int, float)) else np.nan)
                    slog[d["id"]] = la          # ★ 情報時刻の監査用: setup 行が書かれた時刻
                    aux.setdefault(d["id"], {})
                    for q in ("sl", "entry"):
                        if isinstance(d.get(q), (int, float)):
                            aux[d["id"]][q] = float(d[q])
            elif k == "update":
                tid = d.get("target")
                if tid:
                    a = aux.setdefault(tid, {})
                    for q in ("spread_pt", "slip_pt"):
                        if isinstance(d.get(q), (int, float)):
                            a[q] = float(d[q])
                if tid and isinstance(d.get("entry"), (int, float)):
                    aux[tid]["entry"] = float(d["entry"])
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                if tid and (tid not in best or la >= best[tid][0]):
                    best[tid] = (la, d)

    byday = {}
    for bt, a in sorted([(bt, a) for (bt, a) in setups.values() if utcday(bt) >= START_DAY]):
        byday.setdefault(utcday(bt), []).append((bt, a))

    rows = []
    for tid, (la, d) in best.items():
        if tid not in setups:
            continue
        bt, own = setups[tid]
        day = utcday(bt)
        if day < START_DAY:
            continue
        xt = d.get("exit_time"); et = d.get("entry_time")
        a = aux.get(tid, {})
        rows.append(dict(
            id=tid, day=day, bt=int(bt), own=own,
            setup_logged=slog.get(tid, ""),
            sl=a.get("sl", np.nan), entry_px=a.get("entry", np.nan),
            exit_px=(float(d["exit"]) if isinstance(d.get("exit"), (int, float)) else np.nan),
            spread_pt=a.get("spread_pt", np.nan), slip_pt=a.get("slip_pt", np.nan),
            xt=(int(xt) if isinstance(xt, (int, float)) else None),
            et=(int(et) if isinstance(et, (int, float)) else None),
            R=float(d["R"]),
            mae=(float(d["mae_R"]) if isinstance(d.get("mae_R"), (int, float)) else np.nan),
            mfe=(float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan),
            reason=d.get("exit_reason"),
            spread=(float(d["spread_pt"]) if isinstance(d.get("spread_pt"), (int, float)) else np.nan),
            slip=(float(d["slip_pt"]) if isinstance(d.get("slip_pt"), (int, float)) else np.nan),
            hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan),
        ))
    rows.sort(key=lambda r: r["bt"])
    return rows, byday


def build(rows, byday):
    """c137d と同じ派生量を作る。"""
    A, GAP, OWN, CLK, HOLD, R, MAE, DAY = [], [], [], [], [], [], [], []
    ORD = []        # その日の何本目の検出か（0 始まり）= P
    for r in rows:
        lst = byday.get(r["day"], [])
        prior = [(bt, a) for bt, a in lst if bt < r["bt"]]
        pa = [a for bt, a in prior if np.isfinite(a)]
        A.append(float(np.mean(pa)) if pa else np.nan)
        GAP.append(float(r["bt"] - prior[-1][0]) if prior else np.nan)
        ORD.append(len(prior))
        OWN.append(r["own"]); HOLD.append(r["hold"]); R.append(r["R"]); MAE.append(r["mae"])
        DAY.append(r["day"])
        CLK.append(float(r["bt"] - daybase(r["day"])))
    out = dict(A=np.array(A), GAP=np.array(GAP), OWN=np.array(OWN), CLK=np.array(CLK),
               HOLD=np.array(HOLD), R=np.array(R), MAE=np.array(MAE),
               ORD=np.array(ORD, int), DAY=np.array(DAY))
    tdays = sorted(set(out["DAY"].tolist()))
    cut = (len(tdays) + 1) // 2
    isd = set(tdays[:cut])
    out["mIS"] = np.array([d in isd for d in out["DAY"]])
    out["mOOS"] = ~out["mIS"]
    out["tdays"] = tdays
    out["gidx"] = np.array([tdays.index(d) for d in out["DAY"]], int)
    return out


def setup_log_times(fn, freeze=None):
    """★情報時刻の監査用: 全 setup 行の (break_time, logged_at 文字列) を返す。
    `gap`/`P` は break_time から作られるが、実際に**台帳に書かれた**のは logged_at。
    後者が break_time より大きく遅れていれば、その検出は当時リアルタイムには存在しなかった。"""
    out = {}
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
            if d.get("kind") == "setup" and d.get("id") and isinstance(d.get("break_time"), (int, float)):
                out[d["id"]] = (int(d["break_time"]), la)
    return out


def jst_epoch(s):
    """'YYYY-MM-DD HH:MM:SS'（JST と仮定）-> epoch 秒。台帳の logged_at は JST 表記。"""
    if not s:
        return np.nan
    try:
        dt = datetime.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return np.nan
    return dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp()


def day_clock_arrays(byday):
    """日 -> その日の全検出の日内 clock（昇順 float 配列）"""
    days = sorted(byday)
    return days, [np.array(sorted(bt - daybase(d) for bt, a in byday[d]), float) for d in days]
