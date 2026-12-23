# -*- coding: utf-8 -*-
"""
[c137] 2026-12-24 cycle137 — H171: 日次状態は「取引前に観測できる」か（前向き検定）
事前固定: data/c137_prereg.md（コードを書く前に保存済み）。
台帳のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無改変（読取のみ）。
出力: data/c137_forward.md / data/c137_forward.json
"""
import os, sys, json, time, datetime
import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
B = 2000
START_DAY = "2026-09-24"          # 事前固定 §2
RES = {"prereg": "data/c137_prereg.md", "seed": SEED, "B": B, "start_day": START_DAY}


# ---------------- 読込（事前固定 §2・方法論 454: フィールドの所在を明記） ----------------
def utcday(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")

def utcclock(ts):
    return int(ts) % 86400

def load_lane(fn):
    """setup 行 -> break_time（検出時刻）。update 行 -> 成績。id<->target で結合。"""
    setups = {}
    best = {}
    path = os.path.join(LIVE, fn)
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            k = d.get("kind")
            if k == "setup":
                bt = d.get("break_time")
                if isinstance(bt, (int, float)) and d.get("id"):
                    setups[d["id"]] = int(bt)
            elif k == "update":
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                tid = d.get("target")
                if tid is None:
                    continue
                la = d.get("logged_at") or ""
                if tid not in best or la >= best[tid][0]:
                    best[tid] = (la, d)

    # 検出イベント（= 状態変数の母集団）: 期間内の全 setup
    ev = [(bt, sid) for sid, bt in setups.items() if utcday(bt) >= START_DAY]
    ev.sort()
    day_clocks = {}
    for bt, sid in ev:
        day_clocks.setdefault(utcday(bt), []).append(utcclock(bt))
    for d in day_clocks:
        day_clocks[d] = np.array(sorted(day_clocks[d]), float)

    rows = []
    for tid, (la, d) in best.items():
        bt = setups.get(tid)
        if bt is None:
            continue
        day = utcday(bt)
        if day < START_DAY:
            continue
        et = d.get("entry_time")
        rows.append(dict(
            id=tid, break_time=int(bt), day=day, clock=utcclock(bt),
            entry_clock=(utcclock(et) if isinstance(et, (int, float)) and utcday(et) == day else np.nan),
            R=float(d["R"]),
            mfe=(float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan),
            mae=(float(d["mae_R"]) if isinstance(d.get("mae_R"), (int, float)) else np.nan),
            hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan),
            sl=(1.0 if d.get("exit_reason") == "SL" else 0.0),
        ))
    rows.sort(key=lambda r: r["break_time"])
    return rows, day_clocks


# ---------------- 統計 ----------------
def rankdata(a):
    a = np.asarray(a, float)
    n = len(a)
    order = np.argsort(a, kind="mergesort")
    r = np.empty(n, float)
    r[order] = np.arange(1, n + 1, dtype=float)
    # 同順位は平均順位に
    s = a[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        if j > i:
            r[order[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return r

def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    sx, sy = x.std(), y.std()
    if sx == 0 or sy == 0:
        return np.nan
    return float(((x - x.mean()) * (y - y.mean())).mean() / (sx * sy))

def spearman(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5:
        return np.nan
    return pearson(rankdata(np.asarray(x, float)[m]), rankdata(np.asarray(y, float)[m]))

def partial_spearman_clock(x, y, clock, nbin=8):
    """clock を 8 ビンに切り、ビン内で順位を中心化してから相関（事前固定 §8-1）。"""
    m = np.isfinite(x) & np.isfinite(y) & np.isfinite(clock)
    if m.sum() < 20:
        return np.nan
    rx = rankdata(np.asarray(x, float)[m]); ry = rankdata(np.asarray(y, float)[m])
    c = np.asarray(clock, float)[m]
    b = np.minimum((c / (86400.0 / nbin)).astype(int), nbin - 1)
    for bb in np.unique(b):
        s = b == bb
        if s.sum() >= 2:
            rx[s] -= rx[s].mean(); ry[s] -= ry[s].mean()
        else:
            rx[s] = 0.0; ry[s] = 0.0
    return pearson(rx, ry)

def band(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) == 0:
        return (np.nan, np.nan, np.nan)
    return (float(np.percentile(v, 5)), float(np.percentile(v, 50)), float(np.percentile(v, 95)))


# ---------------- 状態変数 ----------------
def build_state(rows, day_clocks):
    days = sorted(day_clocks.keys())
    didx = {d: i for i, d in enumerate(days)}
    arrs = [day_clocks[d] for d in days]
    g = np.array([didx[r["day"]] for r in rows], int)
    clock = np.array([r["clock"] for r in rows], float)
    eclock = np.array([r["entry_clock"] for r in rows], float)
    P = np.array([int(np.searchsorted(arrs[gi], ci, side="left")) for gi, ci in zip(g, clock)], float)
    Pe = np.array([(int(np.searchsorted(arrs[gi], ei, side="left")) if np.isfinite(ei) else np.nan)
                   for gi, ei in zip(g, eclock)], float)
    N = np.array([len(arrs[gi]) for gi in g], float)
    return days, arrs, g, clock, P, Pe, N


def donor_null(arrs, g, clock, y, B, rng):
    """N2: 日ラベルを置換して P を作り直す（時刻の仕組みと日の忙しさの実分布を保存）。"""
    m = np.isfinite(y)
    g = g[m]; clock = clock[m]; y = y[m]
    ry = rankdata(y)
    nd = len(arrs)
    out = np.empty(B)
    gs = [np.where(g == i)[0] for i in range(nd)]
    for b in range(B):
        pi = rng.permutation(nd)
        Pp = np.empty(len(y))
        for i in range(nd):
            idx = gs[i]
            if len(idx):
                Pp[idx] = np.searchsorted(arrs[pi[i]], clock[idx], side="left")
        out[b] = pearson(rankdata(Pp), ry)
    return out


def bucket_null(clock, P, y, B, rng, nbin=8):
    """N1: 3 時間ビン内で成績値のみシャッフル。"""
    m = np.isfinite(y) & np.isfinite(P)
    P = P[m]; y = y[m]; c = clock[m]
    rP = rankdata(P)
    b = np.minimum((c / (86400.0 / nbin)).astype(int), nbin - 1)
    groups = [np.where(b == bb)[0] for bb in np.unique(b)]
    out = np.empty(B)
    for i in range(B):
        yy = y.copy()
        for idx in groups:
            yy[idx] = y[rng.permutation(idx)]
        out[i] = pearson(rP, rankdata(yy))
    return out


def cell(tag, arrs, g, clock, X, y, rng, do_null=True, Bn=None):
    Bn = Bn or B
    m = np.isfinite(X) & np.isfinite(y)
    n = int(m.sum())
    rho = spearman(X[m], y[m])
    pr = partial_spearman_clock(X, y, clock)
    d = dict(tag=tag, n=n, rho=rho, partial_rho=pr)
    if do_null and n >= 20:
        lo, md, hi = band(donor_null([a for a in arrs], g[m], clock[m], y[m], Bn, rng))
        d.update(n2_lo=lo, n2_med=md, n2_hi=hi, hit_n2=bool(np.isfinite(rho) and (rho < lo or rho > hi)))
        sd = float(np.std([lo, md, hi]))  # 参考のみ
        lo1, md1, hi1 = band(bucket_null(clock[m], X[m], y[m], max(500, Bn // 4), rng))
        d.update(n1_lo=lo1, n1_med=md1, n1_hi=hi1, hit_n1=bool(np.isfinite(rho) and (rho < lo1 or rho > hi1)))
        d["mde90"] = float(2.927 / np.sqrt(max(n - 3, 1)))
    return d


def fmt(d):
    def f(k, p=4):
        v = d.get(k)
        return ("%+.*f" % (p, v)) if isinstance(v, float) and np.isfinite(v) else "  n/a "
    hit2 = ("**HIT**" if d.get("hit_n2") else "miss") if "hit_n2" in d else "-"
    hit1 = ("HIT" if d.get("hit_n1") else "miss") if "hit_n1" in d else "-"
    return "| %s | %d | %s | %s | [%s, %s] (中央 %s) | %s | %s | %s |" % (
        d["tag"], d["n"], f("rho"), f("partial_rho"),
        f("n2_lo"), f("n2_hi"), f("n2_med"), hit2, hit1, f("mde90"))

HEAD = ("| セル | n | ρ(Spearman) | 偏ρ(clock統制) | N2 ドナー日帰無 90% 帯 | N2 | N1 | MDE90 |\n"
        "|---|---|---|---|---|---|---|---|")


# ================= 本体 =================
rng = np.random.default_rng(SEED)
say("# [c137] H171 前向き検定 — 日次状態は取引前に観測できるか")
say("")
say("事前固定: `data/c137_prereg.md`（コード着手前に保存）。台帳のみ・新規 scan ゼロ・読取のみ。")
say("")

LANES = [("M5", "setup_ledger.jsonl"), ("M15", "setup_ledger_15m.jsonl")]
all_out = {}

for lname, fn in LANES:
    rows, day_clocks = load_lane(fn)
    if len(rows) < 30:
        say("- %s: 建玉 %d 本 ＝ 検定不能" % (lname, len(rows)))
        continue
    days, arrs, g, clock, P, Pe, N = build_state(rows, day_clocks)
    hold = np.array([r["hold"] for r in rows], float)
    R = np.array([r["R"] for r in rows], float)
    mfe = np.array([r["mfe"] for r in rows], float)
    mae = np.array([r["mae"] for r in rows], float)
    slx = np.array([r["sl"] for r in rows], float)

    # ---- 定義域カナリア（方法論 449 の系） ----
    canary = dict(
        P_min=float(np.nanmin(P)), P_max=float(np.nanmax(P)),
        P_le_Nm1=bool(np.all(P <= N - 1)),
        monotone=bool(all(
            np.all(np.diff(P[g == i][np.argsort(clock[g == i])]) >= 0) for i in range(len(days)) if (g == i).sum() > 1)),
    )
    say("## %s 車線" % lname)
    say("")
    say("- 検出セットアップ: **%d 本 / %d 日**（%s〜%s）。閉じた建玉: **%d 本 / %d 日**。"
        % (int(sum(len(a) for a in arrs)), len(days), days[0], days[-1], len(rows), len(set(g.tolist()))))
    say("- カナリア: `P∈[%d,%d]` ・ `P ≤ N−1`: %s ・ 日内単調: %s ・ `hold` 欠損 %d / `R` 欠損 %d"
        % (canary["P_min"], canary["P_max"], canary["P_le_Nm1"], canary["monotone"],
           int((~np.isfinite(hold)).sum()), int((~np.isfinite(R)).sum())))
    if not (canary["P_le_Nm1"] and canary["monotone"]):
        say("- **カナリア違反 ⇒ 実装バグとして結果を破棄する（事前固定 §3）**")
    say("")

    # ---- 在/外（M5 のみ・事前固定 §4） ----
    if lname == "M5":
        tdays = sorted(set(np.array(days)[np.unique(g)].tolist()))
        k = len(tdays); cut = (k + 1) // 2
        is_days = set(tdays[:cut]); oos_days = set(tdays[cut:])
        dayof = np.array([days[i] for i in g])
        mIS = np.array([d in is_days for d in dayof])
        mOOS = ~mIS
        say("- 在/外の境界: 在 **%d 日 / %d 本**（%s〜%s）・外 **%d 日 / %d 本**（%s〜%s）"
            % (len(is_days), int(mIS.sum()), tdays[0], tdays[cut - 1],
               len(oos_days), int(mOOS.sum()), tdays[cut], tdays[-1]))
        say("")
    else:
        mIS = np.ones(len(rows), bool); mOOS = np.zeros(len(rows), bool)

    cells = []
    def sub(mask, tag, X, y):
        if mask.sum() < 20:
            return None
        gi = g[mask]
        return cell(tag, arrs, gi, clock[mask], X[mask], y[mask], rng)

    if lname == "M5":
        cells.append(sub(mIS, "P1 `hold` 在 (前向き P)", P, hold))
        cells.append(sub(mOOS, "P2 `hold` 外 (前向き P)", P, hold))
        cells.append(sub(np.ones(len(rows), bool), "`hold` 全体 (前向き P)", P, hold))
        cells.append(sub(np.ones(len(rows), bool), "P4対照 `hold` 全体 (後ろ向き N)", N, hold))
        cells.append(sub(np.ones(len(rows), bool), "変種 `hold` 全体 (entry時点 Pe)", Pe, hold))
        cells.append(sub(mIS, "P5 `R` 在 (前向き P)", P, R))
        cells.append(sub(mOOS, "P5 `R` 外 (前向き P)", P, R))
        cells.append(sub(np.ones(len(rows), bool), "`R` 全体 (後ろ向き N)", N, R))
        cells.append(sub(np.ones(len(rows), bool), "報告のみ `mfe` 全体 (P)", P, mfe))
        cells.append(sub(np.ones(len(rows), bool), "報告のみ `mae` 全体 (P)", P, mae))
        cells.append(sub(np.ones(len(rows), bool), "プラセボ `SL` ダミー 全体 (P)", P, slx))
    else:
        cells.append(sub(np.ones(len(rows), bool), "P3 `hold` 全期間 (前向き P)", P, hold))
        cells.append(sub(np.ones(len(rows), bool), "P3対照 `hold` 全期間 (後ろ向き N)", N, hold))
        cells.append(sub(np.ones(len(rows), bool), "`R` 全期間 (前向き P)", P, R))

    cells = [c for c in cells if c]
    say(HEAD)
    for c in cells:
        say(fmt(c))
    say("")

    # ---- 日水準の再現カナリア（c136 の −0.4136） ----
    dlvl = {}
    for i, d in enumerate(dayof if lname == "M5" else [days[x] for x in g]):
        dlvl.setdefault(d, []).append(i)
    nd_ = []; mh = []; mr = []
    for d, idx in dlvl.items():
        h = hold[idx]; r = R[idx]
        if np.isfinite(h).sum() >= 1:
            nd_.append(len(idx)); mh.append(np.nanmean(h)); mr.append(np.nanmean(r))
    rep_h = spearman(np.array(nd_, float), np.array(mh, float))
    rep_r = spearman(np.array(nd_, float), np.array(mr, float))
    say("- **日水準の再現（c136 の `corr(n_i, 日平均 hold) = −0.4136` のカナリア）**: "
        "日数 %d ・ Spearman(建玉本数, 日平均 `hold`) = **%+.4f** ・ 日平均 `R` = %+.4f"
        % (len(nd_), rep_h, rep_r))
    say("")

    all_out[lname] = dict(cells=cells, canary=canary, days=len(days), n_rows=len(rows),
                          n_setups=int(sum(len(a) for a in arrs)),
                          day_first=days[0], day_last=days[-1],
                          rep_day_hold=rep_h, rep_day_R=rep_r)

RES["lanes"] = all_out
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行時間 %.1f 秒 ・ seed %d ・ B=%d" % (RES["elapsed_sec"], SEED, B))

with open(os.path.join(DATA, "c137_forward.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c137_forward.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c137_forward.md / .json")
