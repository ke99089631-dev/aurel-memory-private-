# -*- coding: utf-8 -*-
"""
[c137b] 2026-12-24 — H171 の機構分解: 後ろ向き N = P(過去) + 1 + F(未来) のどちらが効いているか。
事前固定 §8-2 の延長（c137 本体で P4 が MISS したことを受けた、同じ推定量での分解）。
台帳のみ・新規 scan ゼロ・読取のみ。出力: data/c137b_past_future.md / .json
"""
import os, sys, json, time, datetime
import numpy as np
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224; B = 2000; START_DAY = "2026-09-24"
utcday = lambda ts: datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")
utcclock = lambda ts: int(ts) % 86400


def load_lane(fn):
    setups = {}; best = {}
    with open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace") as f:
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
    day_clocks = {}
    for sid, bt in setups.items():
        d = utcday(bt)
        if d >= START_DAY:
            day_clocks.setdefault(d, []).append(utcclock(bt))
    for d in day_clocks:
        day_clocks[d] = np.array(sorted(day_clocks[d]), float)
    rows = []
    for tid, (la, d) in best.items():
        bt = setups.get(tid)
        if bt is None or utcday(bt) < START_DAY:
            continue
        rows.append(dict(id=tid, day=utcday(bt), clock=utcclock(bt), bt=int(bt),
                         R=float(d["R"]),
                         hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan)))
    rows.sort(key=lambda r: r["bt"])
    return rows, day_clocks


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
    sx, sy = x.std(), y.std()
    return np.nan if sx == 0 or sy == 0 else float(((x - x.mean()) * (y - y.mean())).mean() / (sx * sy))

def spearman(x, y):
    return pearson(rankdata(x), rankdata(y))

def partial_clock(x, y, c, nbin=8):
    rx, ry = rankdata(x), rankdata(y)
    b = np.minimum((c / (86400.0 / nbin)).astype(int), nbin - 1)
    for bb in np.unique(b):
        s = b == bb
        if s.sum() >= 2:
            rx[s] -= rx[s].mean(); ry[s] -= ry[s].mean()
        else:
            rx[s] = 0.0; ry[s] = 0.0
    return pearson(rx, ry)

def band(v):
    return (float(np.percentile(v, 5)), float(np.percentile(v, 50)), float(np.percentile(v, 95)))


def donor_null(arrs, g, clock, y, which, rng, B=B):
    """which: 'P'=clock 未満の本数 / 'F'=clock 超の本数 / 'N'=総数。日ラベルを置換。"""
    ry = rankdata(y); nd = len(arrs); out = np.empty(B)
    gs = [np.where(g == i)[0] for i in range(nd)]
    for b in range(B):
        pi = rng.permutation(nd); X = np.empty(len(y))
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            lo = np.searchsorted(a, clock[idx], side="left")
            X[idx] = lo if which == "P" else (len(a) - np.searchsorted(a, clock[idx], side="right")
                                              if which == "F" else float(len(a)))
        out[b] = pearson(rankdata(X), ry) if X.std() > 0 else np.nan
    out = out[np.isfinite(out)]
    return out


rng = np.random.default_rng(SEED)
say("# [c137b] 機構分解 — 後ろ向き `N` のどこが効いているか（過去 `P` / 未来 `F`）")
say("")
say("`N_i = P_i + 1 + F_i`（同日の検出本数）。`P`= 建玉の break 時点で**既知**／`F`= その**後**に出た本数（取引時点では未知）。")
say("")
RES = {}
for lname, fn in [("M5", "setup_ledger.jsonl"), ("M15", "setup_ledger_15m.jsonl")]:
    rows, day_clocks = load_lane(fn)
    days = sorted(day_clocks); didx = {d: i for i, d in enumerate(days)}
    arrs = [day_clocks[d] for d in days]
    g = np.array([didx[r["day"]] for r in rows], int)
    clock = np.array([r["clock"] for r in rows], float)
    P = np.array([np.searchsorted(arrs[gi], c, side="left") for gi, c in zip(g, clock)], float)
    F = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], c, side="right") for gi, c in zip(g, clock)], float)
    N = np.array([len(arrs[gi]) for gi in g], float)
    hold = np.array([r["hold"] for r in rows], float)
    R = np.array([r["R"] for r in rows], float)
    m = np.isfinite(hold)
    say("## %s 車線（n=%d / %d 日）" % (lname, int(m.sum()), len(set(g.tolist()))))
    say("")
    say("- カナリア: `P+1+F == N` 全件一致: **%s** ・ `corr(P,F)` = %+.4f ・ `corr(P,clock)` = %+.4f ・ `corr(F,clock)` = %+.4f"
        % (bool(np.all(P + 1 + F == N)), spearman(P, F), spearman(P, clock), spearman(F, clock)))
    say("")
    say("| 状態量 | 観測可能性 | ρ(·, `hold`) | 偏ρ(clock統制) | ドナー日帰無 90% 帯(中央) | 判定 | ρ(·, `R`) |")
    say("|---|---|---|---|---|---|---|")
    out = {}
    for tag, X, w, obs in [("`P` 過去", P, "P", "**取引前に既知**"),
                           ("`F` 未来", F, "F", "取引時点で未知"),
                           ("`N` 総数", N, "N", "日が終わるまで未確定")]:
        rho = spearman(X[m], hold[m]); pr = partial_clock(X[m], hold[m], clock[m])
        lo, md, hi = band(donor_null(arrs, g[m], clock[m], hold[m], w, rng))
        hit = rho < lo or rho > hi
        rr = spearman(X[m], R[m])
        say("| %s | %s | **%+.4f** | %+.4f | [%+.4f, %+.4f] (%+.4f) | %s | %+.4f |"
            % (tag, obs, rho, pr, lo, hi, md, "**帯の外**" if hit else "帯の中", rr))
        out[w] = dict(rho=rho, partial=pr, lo=lo, med=md, hi=hi, hit=bool(hit), rho_R=rr)
    say("")
    # 未来側の寄与割合
    if np.isfinite(out["N"]["rho"]) and out["N"]["rho"] != 0:
        say("- **前向き `P` が後ろ向き `N` の強さに占める割合 = %.1f%%**（事前固定 P4 の基準 50%% に対し）。未来側 `F` は **%.1f%%**。"
            % (100 * abs(out["P"]["rho"] / out["N"]["rho"]), 100 * abs(out["F"]["rho"] / out["N"]["rho"])))
    say("")
    RES[lname] = out

RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ B=%d" % (RES["elapsed_sec"], SEED, B))
with open(os.path.join(DATA, "c137b_past_future.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c137b_past_future.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c137b_past_future.md / .json")
