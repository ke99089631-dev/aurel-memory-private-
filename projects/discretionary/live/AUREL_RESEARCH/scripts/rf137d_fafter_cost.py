# -*- coding: utf-8 -*-
"""
[rf137d] RF11 情報時刻の監査（look-ahead）/ RF7 §5 `F_after` の帰無を広げる（T2）/
         RF8 コスト 0×1×2× / T3 575 vs 578 / T4 比→差の言い直し
事前固定: data/rf137_prereg.md（RF11 は反証中に必要になった★事前固定外・憲章 5 条の look-ahead 検査）
読取のみ。出力: data/rf137d_fafter_cost.md / .json
"""
import os, sys, json, time, datetime
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LANES, BAR_SEC, START_DAY, load_lane, build, day_clock_arrays,
                          daybase, utcday, setup_log_times, jst_epoch,
                          spearman, partial, rankdata, pearson, clockbins, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
SEED = 20261224; FREEZE = "2026-12-24 00:33:00"; B = 2000
RES = {"freeze": FREEZE, "seed": SEED}
rng = np.random.default_rng(SEED)

say("# [rf137d] RF11 情報時刻監査 / RF7 `F_after` 帰無拡張 / RF8 コスト / T3 / T4")
say("")

# ================= RF11: look-ahead（憲章 5 条「未来情報混入を検査」） =================
say("## RF11 — ★事前固定外: `gap` / `P` は**本当に**取引前に既知か（台帳の情報時刻監査）")
say("")
say("c137 は `break_time` を「観測可能」と宣言した（方法論 454）。だが台帳に**書かれた**のは `logged_at`。")
say("両者の差が大きい検出は、当時リアルタイムには存在しなかった（起動時バックフィル等）。")
say("")
say("| 車線 | 窓内 setup 数 | `logged_at`−`break_time` 中央値 | 5% | 95% | **遅延 > 1 時間** | **遅延 > 6 時間** | 負（logged が先） |")
say("|---|---|---|---|---|---|---|---|")
LA = {}
for lname, fn in LANES:
    st = setup_log_times(fn, FREEZE)
    bt = np.array([v[0] for v in st.values()], float)
    la = np.array([jst_epoch(v[1]) for v in st.values()], float)
    keep = np.array([utcday(v[0]) >= START_DAY for v in st.values()])
    d = (la - bt)[keep & np.isfinite(la)]
    q = pct(d, (5, 50, 95))
    LA[lname] = dict(n=int(d.size), med=q[1], p5=q[0], p95=q[2],
                     gt1h=float((d > 3600).mean()), gt6h=float((d > 21600).mean()),
                     neg=float((d < 0).mean()))
    say("| %s | %d | **%.0f 秒** | %.0f | %.0f | **%.1f%%** | **%.1f%%** | %.1f%% |"
        % (lname, d.size, q[1], q[0], q[2], 100 * LA[lname]["gt1h"], 100 * LA[lname]["gt6h"], 100 * LA[lname]["neg"]))
RES["RF11_info_time"] = LA
say("")
say("（`logged_at` は JST 表記として解釈。中央値が 1 バイト長 ≒ %d/%d 秒の近傍なら実時間記録、"
    "9 時間 ≒ 32400 秒ずれるなら UTC 表記＝解釈ミス。下の数値で判定する。）" % (BAR_SEC["M5"], BAR_SEC["M15"]))
say("")

# ================= 共通の c137c 構造 =================
CF = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    days, arrs = day_clock_arrays(byday)
    didx = {d: i for i, d in enumerate(days)}
    sub = [r for r in rows if r["xt"] is not None and np.isfinite(r["hold"])]
    g = np.array([didx[r["day"]] for r in sub], int)
    bclk = np.array([r["bt"] - daybase(r["day"]) for r in sub], float)
    xclk = np.array([r["xt"] - daybase(r["day"]) for r in sub], float)
    hold = np.array([r["hold"] for r in sub], float)
    CF[lname] = dict(rows=rows, byday=byday, days=days, arrs=arrs, g=g,
                     bclk=bclk, xclk=xclk, hold=hold, sub=sub)

# ================= RF7: F_after の帰無を広げる =================
def donor_after(arrs, g, cut, y, rng, B=B):
    """c137c の帰無（cut を実測で固定）— 比較用に再実装"""
    ry = rankdata(y); nd = len(arrs); out = []
    gs = [np.where(g == i)[0] for i in range(nd)]
    for _ in range(B):
        pi = rng.permutation(nd); X = np.empty(len(y))
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            X[idx] = len(a) - np.searchsorted(a, cut[idx], side="right")
        if X.std() > 0:
            out.append(pearson(rankdata(X), ry))
    return np.array(out)


def donor_after_wide(arrs, g, bclk, dur, hold, strata, rng, B=B):
    """RF7 / N3: 日ラベル置換 ＋ (hold, dur) 対を break clock 層内で同時置換。
    `hold ↔ 決済時刻` の算術は対で動かすので完全に保存される。"""
    nd = len(arrs); gs = [np.where(g == i)[0] for i in range(nd)]
    sgs = [np.where(strata == s)[0] for s in np.unique(strata)]
    out = []
    for _ in range(B):
        pi = rng.permutation(nd)
        perm = np.arange(len(hold))
        for idx in sgs:
            if len(idx) >= 2:
                perm[idx] = idx[rng.permutation(len(idx))]
        h2 = hold[perm]; cut = bclk + dur[perm]
        X = np.empty(len(hold))
        for i in range(nd):
            idx = gs[i]
            if not len(idx):
                continue
            a = arrs[pi[i]]
            X[idx] = len(a) - np.searchsorted(a, cut[idx], side="right")
        if X.std() > 0 and np.std(h2) > 0:
            out.append(pearson(rankdata(X), rankdata(h2)))
    return np.array(out)


say("## RF7 — T2: §5 `F_after` の帯超過は「帰無が狭すぎた」だけか")
say("")
say("c137c の `donor_after` は `cut_clock` を**実測の決済時刻で固定**している ＝ 帰無が実現した `hold` に条件付いている。")
say("**N3**: 日ラベル置換 ＋ `(hold, dur)` 対を break clock 層内で同時置換（`dur = exit_clock − break_clock`）。")
say("")
RF7 = {}
for lname, _ in LANES:
    c = CF[lname]
    arrs, g, bclk, xclk, hold = c["arrs"], c["g"], c["bclk"], c["xclk"], c["hold"]
    dur = xclk - bclk
    Faft = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], x, side="right") for gi, x in zip(g, xclk)], float)
    rho = spearman(Faft, hold)
    # 算術の確認
    ratio = dur / np.maximum(hold * BAR_SEC[lname], 1.0)
    say("### %s 車線（n=%d）" % (lname, len(hold)))
    say("")
    say("- 算術の確認: `dur / (hold × %d 秒)` 中央値 **%.3f**（5%%–95%% %.2f–%.2f）・`corr(dur, hold)` = **%+.4f**"
        % (BAR_SEC[lname], float(np.median(ratio)), *pct(ratio, (5, 95)), spearman(dur, hold)))
    narrow = donor_after(arrs, g, xclk, hold, np.random.default_rng(SEED + 11))
    rows_ = []
    rows_.append(("c137c の帰無（`cut` 実測固定・私の再実装）", narrow))
    for nb, tag in [(8, "N3 広い帰無（3h 層で (hold,dur) 対を置換）"), (24, "N3 広い帰無（1h 層）")]:
        st = clockbins(bclk, nb)
        rows_.append((tag, donor_after_wide(arrs, g, bclk, dur, hold, st, np.random.default_rng(SEED + 12 + nb))))
    say("")
    say("| 帰無 | 5% | 中央 | 95% | 観測 ρ | 片側 p | 判定 |")
    say("|---|---|---|---|---|---|---|")
    o = {}
    for tag, nl in rows_:
        lo, md, hi = pct(nl)
        p = float((nl <= rho).mean())
        inside = lo <= rho <= hi
        o[tag] = dict(lo=lo, med=md, hi=hi, p_one=p, inside=bool(inside), B=len(nl))
        say("| %s | %+.4f | **%+.4f** | %+.4f | **%+.4f** | %.4f | %s |"
            % (tag, lo, md, hi, rho, p, "**帯の中 ⇒ 残差は消える**" if inside else "帯の外"))
    o["rho"] = rho
    RF7[lname] = o
    say("")
RES["RF7"] = RF7

# ================= RF8: コスト 0×/1×/2× =================
say("## RF8 — 取引可能性: `hold` は損益ではない。`gap`→`R` をコスト 0×/1×/2× で")
say("")
say("| 車線 | コスト取得可 | 平均コスト(R) | ρ(gap,R) 0× | 1× | 2× | 平均 R 0× | 1× | 2× |")
say("|---|---|---|---|---|---|---|---|---|")
RF8 = {}
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    sl = np.array([r["sl"] for r in rows], float)
    ep = np.array([r["entry_px"] for r in rows], float)
    sp = np.array([r["spread_pt"] for r in rows], float)
    slp = np.array([r["slip_pt"] for r in rows], float)
    dist = np.abs(ep - sl)
    costR = (sp + slp) / np.where(dist > 0, dist, np.nan)
    ok = np.isfinite(costR) & np.isfinite(D["GAP"]) & np.isfinite(D["R"])
    if ok.sum() < 30:
        say("| %s | **%d / %d（不足）** | — | — | — | — | — | — | — |" % (lname, int(ok.sum()), len(rows)))
        RF8[lname] = dict(n=int(ok.sum()), note="cost fields insufficient")
        continue
    r0 = D["R"][ok]; c1 = costR[ok]
    out = {}
    vals = []
    for k in (0, 1, 2):
        rr = r0 - k * c1
        vals.append((spearman(D["GAP"][ok], rr), float(rr.mean())))
    say("| %s | %d / %d | %.3f | %+.4f | %+.4f | %+.4f | %+.3f | %+.3f | %+.3f |"
        % (lname, int(ok.sum()), len(rows), float(np.mean(c1)),
           vals[0][0], vals[1][0], vals[2][0], vals[0][1], vals[1][1], vals[2][1]))
    RF8[lname] = dict(n=int(ok.sum()), n_total=len(rows), mean_costR=float(np.mean(c1)),
                      rho=[v[0] for v in vals], meanR=[v[1] for v in vals])
RES["RF8"] = RF8
say("")

# ================= T3: 575 vs 578 =================
say("## T3 — 申し送り #6: c136 の 575 本 と c137 の 578 本の差 3 本")
say("")
rows, byday = load_lane("setup_ledger.jsonl", FREEZE)
n_c137 = len(rows)
n_exitday = sum(1 for r in rows if r["xt"] is not None and utcday(r["xt"]) >= START_DAY)
n_hasexit = sum(1 for r in rows if r["xt"] is not None)
n_hashold = sum(1 for r in rows if np.isfinite(r["hold"]))
# break 日 >= START_DAY だが exit 日が同じ UTC 日より後ろ、など
cross = [r for r in rows if r["xt"] is not None and utcday(r["xt"]) != r["day"]]
# c136 規約（exit_time の UTC 日 >= START_DAY ・ setup 結合不要）を近似再現
say("| 集計規約 | 本数 |")
say("|---|---|")
say("| c137 規約（`break_time` の UTC 日 ≥ %s ・ setup 結合必須） | **%d** |" % (START_DAY, n_c137))
say("| 同上かつ `exit_time` を持つ | %d |" % n_hasexit)
say("| 同上かつ `hold_bars` を持つ | %d |" % n_hashold)
say("| **`exit_time` の UTC 日 ≥ %s** で数え直す（c136 規約） | **%d** |" % (START_DAY, n_exitday))
say("| 差 c137 − c136規約 | **%d** |" % (n_c137 - n_exitday))
say("| うち break 日 ≠ exit 日（UTC 日跨ぎ） | %d |" % len(cross))
RES["T3"] = dict(n_c137=n_c137, n_exitday=n_exitday, n_hasexit=n_hasexit,
                 n_hashold=n_hashold, n_cross=len(cross), diff=n_c137 - n_exitday)
say("")

# ================= T4: 比 -> 差 =================
say("## T4 — 申し送り #5: 「100% が未来側」は比の言明。差で言い直す（方法論 450）")
say("")
say("| 車線 | ρ(P,hold) | ρ(F,hold) | ρ(N,hold) | 比 \\|P\\|/\\|N\\| (c137 の言い方) | **差 ρ(F)−ρ(P)** | 差の日ブロック 90% CI | **ρ(P) の日ブロック 90% CI** |")
say("|---|---|---|---|---|---|---|---|")
T4 = {}
for lname, _ in LANES:
    c = CF[lname]
    arrs, g, bclk, xclk, hold, sub = c["arrs"], c["g"], c["bclk"], c["xclk"], c["hold"], c["sub"]
    P = np.array([np.searchsorted(arrs[gi], x, side="left") for gi, x in zip(g, bclk)], float)
    F = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], x, side="right") for gi, x in zip(g, bclk)], float)
    N = np.array([len(arrs[gi]) for gi in g], float)
    rP, rF, rN = spearman(P, hold), spearman(F, hold), spearman(N, hold)
    dayv = np.array([r["day"] for r in sub])
    days = sorted(set(dayv.tolist())); idx_by = {d: np.where(dayv == d)[0] for d in days}
    rr = np.random.default_rng(SEED + 21)
    dif = []; pp = []
    for _ in range(B):
        pick = rr.integers(0, len(days), len(days))
        idx = np.concatenate([idx_by[days[p]] for p in pick])
        if np.std(P[idx]) == 0 or np.std(F[idx]) == 0:
            continue
        a = spearman(P[idx], hold[idx]); bq = spearman(F[idx], hold[idx])
        dif.append(bq - a); pp.append(a)
    dq = pct(np.array(dif)); pq = pct(np.array(pp))
    T4[lname] = dict(rP=rP, rF=rF, rN=rN, ratio=abs(rP) / abs(rN), diff=rF - rP,
                     diff_lo=dq[0], diff_hi=dq[2], P_lo=pq[0], P_hi=pq[2],
                     P_covers0=bool(pq[0] <= 0 <= pq[2]))
    say("| %s | %+.4f | %+.4f | %+.4f | %.1f%% | **%+.4f** | [%+.4f, %+.4f] | [%+.4f, %+.4f]%s |"
        % (lname, rP, rF, rN, 100 * abs(rP) / abs(rN), rF - rP, dq[0], dq[2], pq[0], pq[2],
           "（0 を含む）" if pq[0] <= 0 <= pq[2] else "（0 を含まない）"))
RES["T4"] = T4
say("")
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ seed %d ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続" % (RES["elapsed_sec"], SEED))
with open(os.path.join(DATA, "rf137d_fafter_cost.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137d_fafter_cost.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137d_fafter_cost.md / .json")
