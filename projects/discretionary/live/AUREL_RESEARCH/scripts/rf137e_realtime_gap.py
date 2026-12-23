# -*- coding: utf-8 -*-
"""
[rf137e] ★本サイクル最強の反証: RF11b 実時間 `gap`（look-ahead の除去）
     + RF12 `gap` は atr14 の雑なプロキシか / RF13 日の影響度 / RF8b コスト（spread_log 由来）/ T3b 凍結掃引
読取のみ。出力: data/rf137e_realtime.md / .json
"""
import os, sys, json, time, datetime
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LIVE, LANES, BAR_SEC, START_DAY, load_lane, build, day_clock_arrays,
                          daybase, utcday, setup_log_times, jst_epoch,
                          spearman, partial, rankdata, pearson, clockbins, bucket_null, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
SEED = 20261224; FREEZE = "2026-12-24 00:33:00"; B = 2000
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf137e] RF11b 実時間 `gap` / RF12 vol プロキシ / RF13 影響度 / RF8b コスト / T3b 凍結掃引")
say("")

def dayboot(day_of, X, y, rng, B=B):
    days = sorted(set(day_of.tolist())); idx_by = {d: np.where(day_of == d)[0] for d in days}
    out = []
    for _ in range(B):
        pick = rng.integers(0, len(days), len(days))
        idx = np.concatenate([idx_by[days[p]] for p in pick])
        xx, yy = X[idx], y[idx]
        m = np.isfinite(xx) & np.isfinite(yy)
        if m.sum() >= 30 and np.std(xx[m]) > 0 and np.std(yy[m]) > 0:
            out.append(spearman(xx[m], yy[m]))
    return np.array(out)

def donor_gap_null(arrs, g, clk, y, rng, B=B):
    nd = len(arrs); gs = [np.where(g == i)[0] for i in range(nd)]
    out = []
    for _ in range(B):
        pi = rng.permutation(nd); X = np.full(len(y), np.nan)
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            k = np.searchsorted(a, clk[idx], side="left"); ok = k > 0
            X[idx[ok]] = clk[idx[ok]] - a[k[ok] - 1]
        m = np.isfinite(X) & np.isfinite(y)
        if m.sum() >= 30 and np.std(X[m]) > 0:
            out.append(spearman(X[m], y[m]))
    return np.array(out)

# ============ RF11b 実時間 gap ============
say("## RF11b — ★本サイクル最強の反証: **実時間 `gap`**（台帳に書かれていた検出だけを使う）")
say("")
say("RF11 で判明: M5 の **12.9%**・M15 の **31.0%** の検出は `break_time` より **1 時間以上後**に台帳へ書かれている")
say("（M15 は **17.6%** が 6 時間超・95 パーセンタイル **7.2 日**）。")
say("`gap` は「同一 UTC 日の直前検出までの秒数」だが、その直前検出が**まだ書かれていなかった**なら、")
say("取引時点の実際の `gap` は**もっと長かった**（または存在しなかった）。c137 の「取引前に既知」は `break_time` の宣言であって、")
say("**台帳の書込時刻による検査を受けていない**。")
say("")
OUT = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    st = setup_log_times(fn, FREEZE)
    # 日 -> [(break_time, logged_epoch)]
    byday2 = {}
    for sid, (bt, la) in st.items():
        d = utcday(bt)
        if d >= START_DAY:
            byday2.setdefault(d, []).append((int(bt), jst_epoch(la)))
    for d in byday2:
        byday2[d].sort()
    GAP_RT = np.full(len(rows), np.nan); GAP_RTE = np.full(len(rows), np.nan)
    P_RT = np.full(len(rows), np.nan)
    for i, r in enumerate(rows):
        lst = byday2.get(r["day"], [])
        # (1) 判断時刻 = 自分の break_time
        pri = [bt for bt, le in lst if bt < r["bt"] and np.isfinite(le) and le <= r["bt"]]
        if pri:
            GAP_RT[i] = r["bt"] - max(pri)
        P_RT[i] = len(pri)
        # (2) 判断時刻 = 自分の entry_time（より緩い＝情報が多い）
        cut = r["et"] if r["et"] is not None else r["bt"]
        pri2 = [bt for bt, le in lst if bt < r["bt"] and np.isfinite(le) and le <= cut]
        if pri2:
            GAP_RTE[i] = r["bt"] - max(pri2)
    HOLD, DAY, CLK, GAP = D["HOLD"], D["DAY"], D["CLK"], D["GAP"]
    m0 = np.isfinite(GAP) & np.isfinite(HOLD)
    rho0 = spearman(GAP[m0], HOLD[m0])
    say("### %s 車線（c137 の `gap`: ρ=%+.4f・n=%d）" % (lname, rho0, int(m0.sum())))
    say("")
    chg = np.isfinite(GAP) & np.isfinite(GAP_RT) & (np.abs(GAP - GAP_RT) > 0.5)
    lost = np.isfinite(GAP) & ~np.isfinite(GAP_RT)
    say("- `gap` が変わる建玉 **%d / %d（%.1f%%）**・実時間では**直前検出が存在しない** %d 本（`gap` 定義不能）"
        % (int(chg.sum()), int(np.isfinite(GAP).sum()), 100 * chg.sum() / max(np.isfinite(GAP).sum(), 1), int(lost.sum())))
    if chg.sum():
        say("- 変わった建玉の `gap` 比（実時間 / c137）: 中央値 **%.2f×**・最大 %.1f×"
            % (float(np.median(GAP_RT[chg] / np.maximum(GAP[chg], 1))), float(np.max(GAP_RT[chg] / np.maximum(GAP[chg], 1)))))
    say("")
    say("| `gap` の版 | n | ρ(·,`hold`) | c137 比 | 日ブロック 90% CI | 0 を含む | ドナー日帰無 90% 帯 | 判定 |")
    say("|---|---|---|---|---|---|---|---|")
    o = {}
    days, arrs = day_clock_arrays(byday)
    didx = {d: i for i, d in enumerate(days)}
    g_all = np.array([didx[d] for d in DAY], int)
    for tag, X in [("c137（`break_time` だけで作る）", GAP),
                   ("**実時間（判断時刻 = 自分の break）**", GAP_RT),
                   ("実時間（判断時刻 = 自分の entry・緩い）", GAP_RTE)]:
        mm = np.isfinite(X) & np.isfinite(HOLD)
        if mm.sum() < 30:
            continue
        rr = spearman(X[mm], HOLD[mm])
        bb = pct(dayboot(DAY[mm], X[mm], HOLD[mm], np.random.default_rng(SEED + 31)))
        nl = donor_gap_null(arrs, g_all[mm], CLK[mm], HOLD[mm], np.random.default_rng(SEED + 32), B=1000)
        q = pct(nl); inside = q[0] <= rr <= q[2]
        o[tag] = dict(n=int(mm.sum()), rho=rr, frac=rr / rho0, lo=bb[0], hi=bb[2],
                      covers0=bool(bb[0] <= 0 <= bb[2]), null_lo=q[0], null_med=q[1], null_hi=q[2],
                      inside=bool(inside))
        say("| %s | %d | **%+.4f** | %.2f× | [%+.4f, %+.4f] | %s | [%+.4f, %+.4f] (%+.4f) | %s |"
            % (tag, int(mm.sum()), rr, rr / rho0, bb[0], bb[2],
               "**はい**" if bb[0] <= 0 <= bb[2] else "いいえ", q[0], q[2], q[1],
               "**帯の中**" if inside else "帯の外"))
    OUT[lname] = dict(RF11b=o)
    say("")

# ============ RF12 vol プロキシ / RF13 影響度 ============
say("## RF12 — `gap` は「日次状態」か、それとも `atr14`（局所ボラ）の雑なプロキシか")
say("")
say("偏順位相関 `ρ(gap,hold·atr)` = (ρxy − ρxz·ρyz) / √((1−ρxz²)(1−ρyz²))")
say("")
say("| 車線 | ρ(gap,hold) | ρ(gap,atr14) | ρ(hold,atr14) | **偏ρ(gap,hold \\| 自分の atr14)** | 残存率 | 偏ρ(gap,hold \\| その日これまでの平均atr14) |")
say("|---|---|---|---|---|---|---|")
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    G, H, O, A = D["GAP"], D["HOLD"], D["OWN"], D["A"]
    def pcor(x, y, z):
        m = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
        rxy, rxz, ryz = spearman(x[m], y[m]), spearman(x[m], z[m]), spearman(y[m], z[m])
        return (rxy - rxz * ryz) / np.sqrt(max((1 - rxz ** 2) * (1 - ryz ** 2), 1e-12)), rxy, rxz, ryz
    p1, rxy, rxz, ryz = pcor(G, H, O)
    p2 = pcor(G, H, A)[0]
    say("| %s | %+.4f | %+.4f | %+.4f | **%+.4f** | %.2f× | %+.4f |" % (lname, rxy, rxz, ryz, p1, p1 / rxy, p2))
    OUT[lname]["RF12"] = dict(rho=rxy, rho_gap_atr=rxz, rho_hold_atr=ryz, partial_own=p1, partial_prior=p2)
say("")

say("## RF13 — 日の影響度（leave-one-day-out ジャックナイフ）")
say("")
say("| 車線 | n日 | ρ | 1 日除去の最大 |Δρ| | 最悪 1 日除去後 ρ | 最悪 3 日除去後 ρ | 元比 |")
say("|---|---|---|---|---|---|---|")
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    G, H, DAY = D["GAP"], D["HOLD"], D["DAY"]
    m = np.isfinite(G) & np.isfinite(H)
    r0 = spearman(G[m], H[m]); days = sorted(set(DAY[m].tolist()))
    jk = []
    for d in days:
        s = m & (DAY != d)
        jk.append((spearman(G[s], H[s]), d))
    jk.sort()
    worst3 = set(d for _, d in jk[:3])
    s3 = m & np.array([d not in worst3 for d in DAY])
    r3 = spearman(G[s3], H[s3])
    say("| %s | %d | %+.4f | %.4f | **%+.4f**（%s 除去） | **%+.4f** | %.2f× |"
        % (lname, len(days), r0, max(abs(v - r0) for v, _ in jk), jk[0][0], jk[0][1], r3, r3 / r0))
    OUT[lname]["RF13"] = dict(rho=r0, min_jk=jk[0][0], min_day=jk[0][1], drop3=r3, frac3=r3 / r0,
                              max_abs_delta=max(abs(v - r0) for v, _ in jk))
say("")

# ============ RF8b コスト ============
say("## RF8b — コスト 0×/1×/2×（台帳の `spread_pt` は 8/578 しか無い ⇒ `spread_log*.jsonl` から引く）")
say("")
say("| 車線 | n | 平均 spread(pt) | 平均コスト(R) | ρ(gap,R) 0× | 1× | 2× | 平均R 0× | 1× | 2× | 勝率 0× | 2× |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|")
for lname, fn in LANES:
    sfn = "spread_log.jsonl" if lname == "M5" else "spread_log_15m.jsonl"
    ts = []; sp = []
    p = os.path.join(LIVE, sfn)
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if isinstance(d.get("ts"), (int, float)) and isinstance(d.get("spread_pt"), (int, float)):
                    ts.append(int(d["ts"])); sp.append(float(d["spread_pt"]))
    ts = np.array(ts, float); sp = np.array(sp, float)
    o = np.argsort(ts); ts, sp = ts[o], sp[o]
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    tgt = np.array([(r["et"] if r["et"] is not None else r["bt"]) for r in rows], float)
    k = np.searchsorted(ts, tgt, side="right") - 1
    sval = np.where((k >= 0) & (np.abs(tgt - ts[np.clip(k, 0, len(ts) - 1)]) <= 3600),
                    sp[np.clip(k, 0, len(ts) - 1)], np.nan)
    sl = np.array([r["sl"] for r in rows], float); ep = np.array([r["entry_px"] for r in rows], float)
    dist = np.abs(ep - sl)
    costR = sval / np.where(dist > 0, dist, np.nan)
    ok = np.isfinite(costR) & np.isfinite(D["GAP"]) & np.isfinite(D["R"])
    if ok.sum() < 30:
        say("| %s | %d（不足） | — | — | — | — | — | — | — | — | — | — |" % (lname, int(ok.sum())))
        continue
    r0 = D["R"][ok]; c1 = costR[ok]
    rr = [r0 - k_ * c1 for k_ in (0, 1, 2)]
    say("| %s | %d | %.3f | %.3f | %+.4f | %+.4f | %+.4f | %+.3f | %+.3f | %+.3f | %.1f%% | %.1f%% |"
        % (lname, int(ok.sum()), float(np.nanmean(sval[ok])), float(np.mean(c1)),
           spearman(D["GAP"][ok], rr[0]), spearman(D["GAP"][ok], rr[1]), spearman(D["GAP"][ok], rr[2]),
           rr[0].mean(), rr[1].mean(), rr[2].mean(), 100 * (rr[0] > 0).mean(), 100 * (rr[2] > 0).mean()))
    OUT[lname]["RF8b"] = dict(n=int(ok.sum()), mean_spread=float(np.nanmean(sval[ok])),
                              mean_costR=float(np.mean(c1)),
                              rho=[spearman(D["GAP"][ok], x) for x in rr],
                              meanR=[float(x.mean()) for x in rr],
                              win=[float((x > 0).mean()) for x in rr])
say("")

# ============ T3b 凍結掃引 ============
say("## T3b — 申し送り #6 の決着: 575 / 578 は**定義ではなく時刻**の関数か")
say("")
say("| freeze（`logged_at` 上限） | c137 規約の M5 建玉数 |")
say("|---|---|")
t3 = {}
for fz in ["2026-12-23 12:00:00", "2026-12-23 18:00:00", "2026-12-23 21:00:00", "2026-12-23 21:50:00",
           "2026-12-23 23:00:00", "2026-12-24 00:33:00", None]:
    r, b = load_lane("setup_ledger.jsonl", fz)
    t3[str(fz)] = len(r)
    say("| %s | **%d** |" % (fz or "凍結なし（現在）", len(r)))
RES["T3b"] = t3
say("")
RES["lanes"] = OUT
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続 ・ 新規 scan ゼロ" % (RES["elapsed_sec"], SEED))
with open(os.path.join(DATA, "rf137e_realtime.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137e_realtime.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137e_realtime.md / .json")
