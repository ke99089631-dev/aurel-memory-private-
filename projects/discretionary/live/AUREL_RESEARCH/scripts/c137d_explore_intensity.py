# -*- coding: utf-8 -*-
"""
[c137d] 2026-12-24 — 探索（★事前固定に含まれない・主張に使わない・H175 の素材作り）
c137 の P4 MISS を受けて「状態量として“本数”が悪かっただけでは」を測る。
取引前に既知な日次状態の候補: (1) その日これまでの検出の平均 atr14, (2) 直前検出からの経過秒（テンポ）,
(3) 自分の break 時点 atr14。帰無は N1（3 時間ビン内シャッフル）のみ。
出力: data/c137d_explore.md / .json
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
SEED = 20261224; B = 1000; START_DAY = "2026-09-24"
utcday = lambda ts: datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")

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
def bucket_null(c, X, y, rng, nbin=8, B=B):
    rX = rankdata(X)
    b = np.minimum((c / (86400.0 / nbin)).astype(int), nbin - 1)
    gs = [np.where(b == bb)[0] for bb in np.unique(b)]
    out = np.empty(B)
    for i in range(B):
        yy = y.copy()
        for idx in gs:
            yy[idx] = y[rng.permutation(idx)]
        out[i] = pearson(rX, rankdata(yy))
    return out

def load(fn):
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
                    ft = (d.get("features") or {}).get("atr14")
                    setups[d["id"]] = (int(bt), float(ft) if isinstance(ft, (int, float)) else np.nan)
            elif k == "update":
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                tid = d.get("target")
                la = d.get("logged_at") or ""
                if tid and (tid not in best or la >= best[tid][0]):
                    best[tid] = (la, d)
    ev = sorted([(bt, a) for (bt, a) in setups.values() if utcday(bt) >= START_DAY])
    byday = {}
    for bt, a in ev:
        byday.setdefault(utcday(bt), []).append((bt, a))
    rows = []
    for tid, (la, d) in best.items():
        if tid not in setups:
            continue
        bt, own = setups[tid]
        if utcday(bt) < START_DAY:
            continue
        rows.append(dict(id=tid, day=utcday(bt), bt=bt, own=own,
                         R=float(d["R"]),
                         hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan)))
    rows.sort(key=lambda r: r["bt"])
    return rows, byday

rng = np.random.default_rng(SEED)
say("# [c137d] 探索（★事前固定外・主張に使わない・H175 の素材）")
say("")
say("問い: c137 の P4 MISS は「日次状態が無い」のか「**本数**という状態量が悪かった」のか。")
say("取引前に既知な別候補で測り直す。帰無は N1（3 時間ビン内シャッフル・B=1000）のみ ＝ **これは検定でなく目盛り合わせ**。")
say("")
RES = {}
for lname, fn in [("M5", "setup_ledger.jsonl"), ("M15", "setup_ledger_15m.jsonl")]:
    rows, byday = load(fn)
    base = {}
    A = []; GAP = []; OWN = []; CLK = []; HOLD = []; R = []; DAY = []
    for r in rows:
        d = r["day"]; lst = byday.get(d, [])
        prior = [(bt, a) for bt, a in lst if bt < r["bt"]]
        pa = [a for bt, a in prior if np.isfinite(a)]
        A.append(float(np.mean(pa)) if pa else np.nan)
        GAP.append(float(r["bt"] - prior[-1][0]) if prior else np.nan)
        OWN.append(r["own"]); HOLD.append(r["hold"]); R.append(r["R"]); DAY.append(d)
        b = int(datetime.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp())
        CLK.append(float(r["bt"] - b))
    A = np.array(A); GAP = np.array(GAP); OWN = np.array(OWN)
    CLK = np.array(CLK); HOLD = np.array(HOLD); R = np.array(R); DAY = np.array(DAY)
    tdays = sorted(set(DAY.tolist())); cut = (len(tdays) + 1) // 2
    isd = set(tdays[:cut])
    mIS = np.array([d in isd for d in DAY]); mOOS = ~mIS
    say("## %s 車線（建玉 %d 本 / %d 日）" % (lname, len(rows), len(tdays)))
    say("")
    say("| 状態量（取引前に既知） | 被説明 | n | ρ 在 | ρ 外 | ρ 全体 | 偏ρ(clock) 全体 | N1 帯 全体(中央) |")
    say("|---|---|---|---|---|---|---|---|")
    out = {}
    for tag, X in [("その日これまでの平均 `atr14`", A), ("直前検出からの経過秒（テンポ）", GAP), ("自分の `atr14`（対照）", OWN)]:
        for yn, Y in [("`hold`", HOLD), ("`R`", R)]:
            m = np.isfinite(X) & np.isfinite(Y)
            if m.sum() < 30:
                continue
            rho = spearman(X[m], Y[m])
            ri = spearman(X[m & mIS], Y[m & mIS]) if (m & mIS).sum() >= 30 else np.nan
            ro = spearman(X[m & mOOS], Y[m & mOOS]) if (m & mOOS).sum() >= 30 else np.nan
            pr = partial(X[m], Y[m], CLK[m])
            nl = bucket_null(CLK[m], X[m], Y[m], rng)
            lo, md, hi = (float(np.percentile(nl, 5)), float(np.percentile(nl, 50)), float(np.percentile(nl, 95)))
            mark = "**" if (rho < lo or rho > hi) else ""
            say("| %s | %s | %d | %s | %s | %s%+.4f%s | %+.4f | [%+.4f, %+.4f] (%+.4f) |"
                % (tag, yn, int(m.sum()),
                   ("%+.4f" % ri) if np.isfinite(ri) else "n/a",
                   ("%+.4f" % ro) if np.isfinite(ro) else "n/a",
                   mark, rho, mark, pr, lo, hi, md))
            out["%s|%s" % (tag, yn)] = dict(n=int(m.sum()), rho=rho, rho_is=ri, rho_oos=ro,
                                            partial=pr, lo=lo, med=md, hi=hi,
                                            hit=bool(rho < lo or rho > hi))
    say("")
    RES[lname] = out
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("**読み方**: 在と外で**符号が一致**し、かつ帯の外に出たものだけが H175 の事前固定候補。単一セルの発火は拾わない。")
say("")
say("---")
say("実行 %.1f 秒 ・ seed %d ・ B=%d ・ **探索のため多重検定補正なし＝主張に使わない**" % (RES["elapsed_sec"], SEED, B))
with open(os.path.join(DATA, "c137d_explore.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "c137d_explore.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/c137d_explore.md / .json")
