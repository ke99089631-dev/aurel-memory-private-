# -*- coding: utf-8 -*-
"""
[c137c] 2026-12-24 — 最も重大な反証（補遺 C）: c137b の「未来側 `F` が全部」は、
建玉が開いている間に検出が止まる（＝長い hold が後続検出を機械的に減らす）だけではないか。
分解: F = F_during(建玉の生存中に出た本数) + F_after(決済後に出た本数)。
台帳のみ・新規 scan ゼロ・読取のみ。出力: data/c137c_blocking.md / .json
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
    day_abs = {}
    for sid, bt in setups.items():
        d = utcday(bt)
        if d >= START_DAY:
            day_abs.setdefault(d, []).append(int(bt))
    for d in day_abs:
        day_abs[d] = np.array(sorted(day_abs[d]), float)
    rows = []
    for tid, (la, d) in best.items():
        bt = setups.get(tid)
        et = d.get("exit_time")
        if bt is None or utcday(bt) < START_DAY or not isinstance(et, (int, float)):
            continue
        rows.append(dict(id=tid, day=utcday(bt), bt=int(bt), xt=int(et),
                         R=float(d["R"]),
                         hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan)))
    rows.sort(key=lambda r: r["bt"])
    return rows, day_abs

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
def partial(x, y, c, nbin=8):
    rx, ry = rankdata(x), rankdata(y)
    b = np.minimum((c / (86400.0 / nbin)).astype(int), nbin - 1)
    for bb in np.unique(b):
        s = b == bb
        if s.sum() >= 2:
            rx[s] -= rx[s].mean(); ry[s] -= ry[s].mean()
        else:
            rx[s] = 0.0; ry[s] = 0.0
    return pearson(rx, ry)

def donor_after(arrs, g, cut_clock, y, rng, B=B):
    """帰無: 日ラベル置換。X = ドナー日で clock > cut の本数。cut は各建玉の決済時刻（固定）。"""
    ry = rankdata(y); nd = len(arrs); out = []
    gs = [np.where(g == i)[0] for i in range(nd)]
    for b in range(B):
        pi = rng.permutation(nd); X = np.empty(len(y))
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            X[idx] = len(a) - np.searchsorted(a, cut_clock[idx], side="right")
        if X.std() > 0:
            out.append(pearson(rankdata(X), ry))
    return np.array(out)

rng = np.random.default_rng(SEED)
say("# [c137c] 最も重大な反証 — 「未来側 `F`」は建玉中の検出停止（機械的遮断）か")
say("")
say("`F = F_during`（建玉の生存中に出た検出）` + F_after`（決済後に出た検出）。")
say("遮断説が正しければ (a) `F_during` は系統的に 0 に潰れ、(b) `F_after` に落とすと関係が消える。")
say("")
RES = {}
for lname, fn in [("M5", "setup_ledger.jsonl"), ("M15", "setup_ledger_15m.jsonl")]:
    rows, day_abs = load_lane(fn)
    days = sorted(day_abs); didx = {d: i for i, d in enumerate(days)}
    # 絶対時刻 -> 日内 clock（同日の 00:00 UTC 起点）
    base = {d: int(datetime.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp())
            for d in days}
    arrs = [day_abs[d] - base[d] for d in days]
    g = np.array([didx[r["day"]] for r in rows], int)
    bclk = np.array([r["bt"] - base[r["day"]] for r in rows], float)
    xclk = np.array([r["xt"] - base[r["day"]] for r in rows], float)
    hold = np.array([r["hold"] for r in rows], float)
    R = np.array([r["R"] for r in rows], float)
    # 決済が翌 UTC 日に跨る建玉は xclk > 86400 になる（そのまま使う＝その日の残りは 0 本）
    F = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], c, side="right") for gi, c in zip(g, bclk)], float)
    Faft = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], c, side="right") for gi, c in zip(g, xclk)], float)
    Fdur = F - Faft
    m = np.isfinite(hold)
    cross = int((xclk > 86400).sum())
    say("## %s 車線（n=%d / %d 日・UTC 日を跨いで決済した建玉 %d 本）" % (lname, int(m.sum()), len(set(g.tolist())), cross))
    say("")
    say("- `F_during` の分布: 平均 **%.2f** ・中央値 **%.1f** ・0 の割合 **%.1f%%** ・最大 %d"
        % (Fdur[m].mean(), float(np.median(Fdur[m])), 100.0 * float((Fdur[m] == 0).mean()), int(Fdur[m].max())))
    say("- `corr(hold, F_during)` = **%+.4f**（遮断説の予測は**正の強い値**＝長く持つほど“その間に出た本数”が増える。"
        "遮断が起きているなら逆に 0 に張り付く）" % spearman(hold[m], Fdur[m]))
    say("")
    say("| 状態量 | ρ(·, `hold`) | 偏ρ(break clock統制) | 偏ρ(**exit clock**統制) | ドナー日帰無 90% 帯(中央) | 判定 | ρ(·,`R`) |")
    say("|---|---|---|---|---|---|---|")
    out = {}
    for tag, X, cut in [("`F` 全未来（break 以降）", F, bclk), ("`F_after` 決済後のみ", Faft, xclk)]:
        rho = spearman(X[m], hold[m])
        p_b = partial(X[m], hold[m], np.minimum(bclk[m], 86399))
        p_x = partial(X[m], hold[m], np.minimum(xclk[m], 86399))
        nl = donor_after(arrs, g[m], cut[m], hold[m], rng)
        lo, md, hi = float(np.percentile(nl, 5)), float(np.percentile(nl, 50)), float(np.percentile(nl, 95))
        hit = rho < lo or rho > hi
        say("| %s | **%+.4f** | %+.4f | %+.4f | [%+.4f, %+.4f] (%+.4f) | %s | %+.4f |"
            % (tag, rho, p_b, p_x, lo, hi, md, "**帯の外**" if hit else "帯の中", spearman(X[m], R[m])))
        out[tag] = dict(rho=rho, partial_break=p_b, partial_exit=p_x, lo=lo, med=md, hi=hi, hit=bool(hit))
    say("")
    out["F_during"] = dict(mean=float(Fdur[m].mean()), zero_frac=float((Fdur[m] == 0).mean()),
                           corr_hold=spearman(hold[m], Fdur[m]))
    RES[lname] = out
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ B=%d" % (RES["elapsed_sec"], SEED, B))
with open(os.path.join(DATA, "c137c_blocking.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c137c_blocking.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c137c_blocking.md / .json")
