# -*- coding: utf-8 -*-
"""
[c138a] H178 — 台帳の書込遅延 delta_log は観測器の都合か、市場・成績の関数か。
事前固定 = AUREL_RESEARCH/data/c138_prereg.md（本スクリプトを書く前に保存済み）
読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ。
"""
import os, sys, json, datetime
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
from rf137_common import (rankdata, pearson, spearman, utcday, daybase, jst_epoch)  # 推定量は改変しない

FREEZE = "2026-12-24 06:00:00"
START_DAY = "2026-09-24"
LANES = [("M5", "setup_ledger.jsonl", 300), ("M15", "setup_ledger_15m.jsonl", 900)]
SEED = 20261224
B = 1000
HOUR = 3600.0

OUT = {"freeze": FREEZE, "seed": SEED, "lanes": {}}
L = []
def say(s=""):
    L.append(s); print(s)


# ---------------- ローダ（情報時刻つき・読取のみ） ----------------
def load(fn):
    setups = {}        # id -> dict
    upd_entry = {}     # id -> (entry_time, logged_at of first row carrying entry)
    best = {}          # id -> (logged_at, final update dict with R)
    nlines = 0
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
            if la and la > FREEZE:
                continue
            nlines += 1
            k = d.get("kind")
            if k == "setup":
                bt = d.get("break_time")
                if isinstance(bt, (int, float)) and d.get("id"):
                    setups[d["id"]] = dict(
                        id=d["id"], bt=int(bt), la=la, la_ep=jst_epoch(la),
                        et=(int(d["entry_time"]) if isinstance(d.get("entry_time"), (int, float)) else None),
                        kind_wall=d.get("wall_kind"),
                        atr=(d.get("features") or {}).get("atr14"),
                    )
            elif k == "update":
                tid = d.get("target")
                if not tid:
                    continue
                if isinstance(d.get("entry_time"), (int, float)) and tid not in upd_entry:
                    upd_entry[tid] = (int(d["entry_time"]), la)
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                if tid not in best or la >= best[tid][0]:
                    best[tid] = (la, d)
    return setups, upd_entry, best, nlines


def daynull_rho(X, Y, days, rng, B=B):
    """ドナー日帰無: 日ラベルを置換し、各建玉の X をドナー日の X プールから引く。
    日内の X 分布を保ちつつ、日と Y の対応だけを壊す。"""
    ud = sorted(set(days))
    pool = {d: X[np.asarray(days) == d] for d in ud}
    didx = {d: np.where(np.asarray(days) == d)[0] for d in ud}
    out = np.empty(B)
    for i in range(B):
        perm = rng.permutation(len(ud))
        XX = X.copy()
        for j, d in enumerate(ud):
            src = pool[ud[perm[j]]]
            idx = didx[d]
            XX[idx] = src[rng.integers(0, len(src), len(idx))]
        out[i] = spearman(XX, Y)
    return out


def dayblock_ci(X, Y, days, rng, B=B):
    ud = sorted(set(days)); days = np.asarray(days)
    didx = [np.where(days == d)[0] for d in ud]
    out = []
    for i in range(B):
        pick = rng.integers(0, len(ud), len(ud))
        idx = np.concatenate([didx[p] for p in pick])
        if len(idx) < 5:
            continue
        r = spearman(X[idx], Y[idx])
        if np.isfinite(r):
            out.append(r)
    return (float(np.percentile(out, 5)), float(np.percentile(out, 95))) if out else (np.nan, np.nan)


def batches(la_eps, thr):
    """logged_at 昇順で隣接差 <= thr を連結。返り値: 各要素のバッチサイズ。"""
    o = np.argsort(la_eps, kind="mergesort")
    s = la_eps[o]
    size = np.ones(len(s), int)
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and (s[j + 1] - s[j]) <= thr:
            j += 1
        size[i:j + 1] = (j - i + 1)
        i = j + 1
    out = np.empty(len(s), int); out[o] = size
    return out


say("# [c138a] H178 — 台帳の書込遅延 `delta_log` は観測器の都合か、成績の関数か")
say()
say(f"凍結 `logged_at <= {FREEZE}` ・ seed {SEED} ・ ドナー日帰無 B={B} ・ 読取のみ・新規 scan ゼロ")
say()

rng_global = np.random.default_rng(SEED)
F = {}   # 事前固定の合否

for lane, fn, bar in LANES:
    rng = np.random.default_rng(SEED + (0 if lane == "M5" else 1))
    setups, upd_entry, best, nlines = load(fn)
    ids = sorted(setups)
    bt = np.array([setups[i]["bt"] for i in ids], float)
    la = np.array([setups[i]["la_ep"] for i in ids], float)
    ok = np.isfinite(la)
    d_log = la - bt
    say(f"## 車線 {lane}（`{fn}`・凍結後 行 {nlines}・setup {len(ids)}・`logged_at` 解釈可 {int(ok.sum())}）")
    say()

    # ---- 自己反証 B: logged_at は JST か UTC か（仮定ではなく測定） ----
    med_jst = float(np.median(d_log[ok]))
    med_utc = float(np.median(d_log[ok] + 32400.0))
    neg_jst = float((d_log[ok] < 0).mean())
    neg_utc = float((d_log[ok] + 32400.0 < 0).mean())
    say("### 自己反証 B — `logged_at` のタイムゾーンをデータに決めさせる")
    say()
    say("| 仮定 | median delta_log (s) | バー数 | delta_log < 0 の割合（因果的に不可能） |")
    say("|---|---|---|---|")
    say(f"| **JST（事前固定）** | {med_jst:,.0f} | {med_jst/bar:.2f} | {neg_jst*100:.2f}% |")
    say(f"| UTC | {med_utc:,.0f} | {med_utc/bar:.2f} | {neg_utc*100:.2f}% |")
    say()
    tzv = "JST" if (abs(med_jst) < abs(med_utc) and neg_jst <= neg_utc) else "判定不能/UTC 寄り"
    say(f"⇒ **{tzv}**（JST 仮定で median ≒ {med_jst/bar:.2f} バー・負値 {neg_jst*100:.2f}%）")
    say()

    # ---- F1: 分布 ----
    dl = d_log[ok]
    q = {p: float(np.percentile(dl, p)) for p in (1, 5, 25, 50, 75, 90, 95, 99)}
    f1 = (q[50] <= 2 * bar) and (q[95] >= 10 * max(q[50], 1e-9))
    say("### F1 — 遅延は「連続ノイズ」か「稀なバッチ」か")
    say()
    say("| p1 | p5 | p25 | **p50** | p75 | p90 | **p95** | p99 | max |")
    say("|---|---|---|---|---|---|---|---|---|")
    say("| " + " | ".join(f"{q[p]:,.0f}" for p in (1, 5, 25, 50, 75, 90, 95, 99)) + f" | {dl.max():,.0f} |")
    say()
    say(f"median = **{q[50]:,.0f} s = {q[50]/bar:.2f} バー**（基準 <= 2 バー = {2*bar} s）・"
        f"p95/median = **{q[95]/max(q[50],1e-9):.1f}×**（基準 >= 10×）")
    say(f"遅延 > 1h: **{(dl>HOUR).mean()*100:.1f}%**（{int((dl>HOUR).sum())}/{len(dl)}）・"
        f"> 6h: **{(dl>6*HOUR).mean()*100:.1f}%**・> 1 日: **{(dl>86400).mean()*100:.1f}%**")
    say(f"**F1 = {'HIT' if f1 else 'MISS'}**")
    say()

    # ---- F2 + 自己反証 C: バッチ ----
    say("### F2 — 大遅延（>1h）はバックフィル機構（同時刻の一括書込）か／自己反証 C = 閾値掃引")
    say()
    say("| バッチ閾値 (s) | 遅延>1h のうちバッチ所属 | 遅延<=1h のうちバッチ所属 | 最大バッチ | バッチ数(>=2) |")
    say("|---|---|---|---|---|")
    sweep = {}
    for thr in (10, 60, 300, 1800):
        bs = batches(la[ok], thr)
        big = dl > HOUR
        p_big = float((bs[big] >= 2).mean()) if big.sum() else np.nan
        p_sml = float((bs[~big] >= 2).mean()) if (~big).sum() else np.nan
        nb = len(set(np.where(bs >= 2)[0].tolist())) and int(np.sum(bs >= 2))
        sweep[thr] = dict(p_big=p_big, p_small=p_sml, maxbatch=int(bs.max()))
        say(f"| {thr} | **{p_big*100:.1f}%** | {p_sml*100:.1f}% | {bs.max()} | {int((bs>=2).sum())} 件が所属 |")
    f2 = (sweep[60]["p_big"] >= 0.60) if lane == "M5" else None
    say()
    say(f"**F2（M5 基準・閾値 60 s）= {'HIT' if f2 else ('MISS' if f2 is False else 'n/a(参考)')}**"
        f"  — {lane} の 60 s 版バッチ所属率 {sweep[60]['p_big']*100:.1f}%")
    say()

    # ---- F4 + 自己反証 D: 建玉化率 ----
    has_entry = np.array([(setups[i]["et"] is not None) or (i in upd_entry) for i in ids])
    he = has_entry[ok]
    big = dl > HOUR
    r_big = float(he[big].mean()) if big.sum() else np.nan
    r_sml = float(he[~big].mean()) if (~big).sum() else np.nan
    # 置換検定（片側: big の方が低い）
    obs = r_big - r_sml
    perm = np.empty(B)
    for i in range(B):
        hh = rng.permutation(he)
        perm[i] = hh[big].mean() - hh[~big].mean()
    p4 = float((perm <= obs).mean())
    # 自己反証 D: 最初のバッチ（seed 群）を除く
    bs60 = batches(la[ok], 60)
    o = np.argsort(la[ok], kind="mergesort")
    first_batch_ids = set()
    if bs60[o[0]] >= 2:
        first_batch_ids = set(o[:bs60[o[0]]].tolist())
    keep = np.array([i not in first_batch_ids for i in range(len(dl))])
    r_big_d = float(he[keep & big].mean()) if (keep & big).sum() else np.nan
    r_sml_d = float(he[keep & ~big].mean()) if (keep & ~big).sum() else np.nan
    f4 = (r_big < r_sml) and (p4 < 0.10)
    say("### F4 — バックフィルされた検出は取引されているか（建玉化率）／自己反証 D = seed 群を除く")
    say()
    say("| 群 | n | 建玉化率 | seed 群除外後 n | 除外後 建玉化率 |")
    say("|---|---|---|---|---|")
    say(f"| delta_log > 1h | {int(big.sum())} | **{r_big*100:.1f}%** | {int((keep&big).sum())} | {r_big_d*100:.1f}% |")
    say(f"| delta_log <= 1h | {int((~big).sum())} | **{r_sml*100:.1f}%** | {int((keep&~big).sum())} | {r_sml_d*100:.1f}% |")
    say()
    say(f"差 = {obs*100:+.1f} pt ・ 置換 p(片側 低い) = **{p4:.4f}** ・ 最初のバッチ n={len(first_batch_ids)}")
    say(f"**F4 = {'HIT' if f4 else 'MISS'}**（予測方向 = 低い）")
    say()

    # ---- 閉じた建玉と F3 ----
    rows = []
    for tid, (lau, d) in best.items():
        if tid not in setups:
            continue
        s = setups[tid]
        day = utcday(s["bt"])
        if day < START_DAY:
            continue
        if not np.isfinite(s["la_ep"]):
            continue
        rows.append(dict(id=tid, day=day, bt=s["bt"], dlog=s["la_ep"] - s["bt"],
                         R=float(d["R"]),
                         hold=(float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan),
                         mfe=(float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan)))
    rows.sort(key=lambda r: r["bt"])
    days_all = sorted(set(r["day"] for r in rows))
    cut = (len(days_all) + 1) // 2
    isd = set(days_all[:cut])
    X = np.array([r["dlog"] for r in rows]); DAYS = [r["day"] for r in rows]
    mIS = np.array([d in isd for d in DAYS])

    say(f"### 自己反証 A（★F3 の解釈を縛る）— 閉じた建玉 n={len(rows)} における delta_log の実効レンジ")
    say()
    if len(rows):
        qq = {p: float(np.percentile(X, p)) for p in (5, 25, 50, 75, 95, 99)}
        nbig = int((X > HOUR).sum())
        say("| p5 | p25 | p50 | p75 | p95 | p99 | max | **>1h の本数** | ユニーク値 |")
        say("|---|---|---|---|---|---|---|---|---|")
        say("| " + " | ".join(f"{qq[p]:,.0f}" for p in (5, 25, 50, 75, 95, 99)) +
            f" | {X.max():,.0f} | **{nbig}** | {len(set(X.tolist()))} |")
        say()
        if nbig < 10:
            say(f"⇒ **delta_log > 1h の閉じた建玉は {nbig} 本しかない。F3 は検定ではなく目盛り合わせ。主張を取り下げる。**")
        else:
            say(f"⇒ delta_log > 1h の閉じた建玉 {nbig} 本 = F3 に実効レンジあり。")
    say()

    say("### F3★ — 遅延は成績と独立か（閉じた建玉・Spearman・ドナー日帰無 90% 帯）")
    say()
    say("| y | 窓 | n | rho | 日ブロック 90% CI | ドナー日帰無 90% 帯 | 帯の外か |")
    say("|---|---|---|---|---|---|---|")
    f3cells = []
    for yname in ("R", "hold", "mfe"):
        Y_all = np.array([r[yname] for r in rows], float)
        for wname, m in (("在", mIS), ("外", ~mIS), ("全", np.ones(len(rows), bool))):
            sel = m & np.isfinite(Y_all) & np.isfinite(X)
            if sel.sum() < 20:
                say(f"| {yname} | {wname} | {int(sel.sum())} | — | — | — | n 不足 |")
                continue
            xs = np.log1p(np.maximum(X[sel], 0.0)); ys = Y_all[sel]
            dd = [DAYS[i] for i in np.where(sel)[0]]
            r = spearman(xs, ys)
            lo, hi = dayblock_ci(xs, ys, dd, np.random.default_rng(SEED + 7))
            nl = daynull_rho(xs, ys, dd, np.random.default_rng(SEED + 11))
            nlo, nhi = float(np.percentile(nl, 5)), float(np.percentile(nl, 95))
            outside = (r < nlo) or (r > nhi)
            if wname in ("在", "外"):
                f3cells.append(outside)
            say(f"| {yname} | {wname} | {int(sel.sum())} | **{r:+.4f}** | [{lo:+.4f}, {hi:+.4f}] | "
                f"[{nlo:+.4f}, {nhi:+.4f}] | {'**外**' if outside else '中'} |")
    f3 = (not any(f3cells)) if f3cells else None
    say()
    say(f"**F3 = {'HIT（独立・帯の中）' if f3 else ('MISS（どこかが帯の外）' if f3 is False else 'n/a')}** "
        f"— 在/外セル {sum(f3cells)}/{len(f3cells)} が帯の外")
    say()

    # ---- F5: 時代ドリフト ----
    mon = {}
    for i, idd in enumerate(ids):
        if not ok[i]:
            continue
        mon.setdefault(utcday(setups[idd]["bt"])[:7], []).append(d_log[i])
    say("### F5 — delta_log は時代ドリフト家族か（break 月別）")
    say()
    say("| 月 | n | median delta_log (s) | バー | >1h 割合 | 建玉化率 |")
    say("|---|---|---|---|---|---|")
    meds = []
    for mk in sorted(mon):
        v = np.array(mon[mk])
        sel = np.array([utcday(setups[idd]["bt"])[:7] == mk for idd in ids]) & ok
        say(f"| {mk} | {len(v)} | {np.median(v):,.0f} | {np.median(v)/bar:.2f} | "
            f"{(v>HOUR).mean()*100:.1f}% | {has_entry[sel].mean()*100:.1f}% |")
        meds.append(float(np.median(v)))
    ratio = (max(meds) / max(min(meds), 1e-9)) if meds else np.nan
    f5 = ratio >= 1.5
    say()
    say(f"月別 median の最大/最小 = **{ratio:.2f}×**（基準 >= 1.5×）・**F5 = {'HIT' if f5 else 'MISS'}**")
    say()

    F[lane] = dict(F1=f1, F2=f2, F3=f3, F4=f4, F5=f5)
    OUT["lanes"][lane] = dict(
        n_setup=len(ids), n_logok=int(ok.sum()), bar=bar, tz_verdict=tzv,
        median_dlog=q[50], p95_dlog=q[95], frac_gt1h=float((dl > HOUR).mean()),
        frac_gt6h=float((dl > 6 * HOUR).mean()), frac_gt1d=float((dl > 86400).mean()),
        batch_sweep=sweep, entry_rate_big=r_big, entry_rate_small=r_sml,
        entry_rate_big_noseed=r_big_d, entry_rate_small_noseed=r_sml_d, p_F4=p4,
        n_closed=len(rows), closed_dlog_gt1h=int((X > HOUR).sum()) if len(rows) else 0,
        closed_dlog_p95=(float(np.percentile(X, 95)) if len(rows) else None),
        month_median_ratio=ratio, flags=F[lane])
    say("---")
    say()

say("## 事前固定の集計")
say()
say("| # | M5 | M15 |")
say("|---|---|---|")
for k in ("F1", "F2", "F3", "F4", "F5"):
    def fmt(v):
        return "HIT" if v is True else ("MISS" if v is False else "n/a")
    say(f"| {k} | {fmt(F['M5'][k])} | {fmt(F['M15'][k])} |")
hits = sum(1 for k in ("F1", "F2", "F3", "F4", "F5") if F["M5"][k] is True)
say()
say(f"**M5 車線の HIT = {hits}/5**")
OUT["hits_M5"] = hits

with open(os.path.join(DATA, "c138a_logtime_catalog.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=str)
with open(os.path.join(DATA, "c138a_logtime_catalog.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n[written] data/c138a_logtime_catalog.{json,md}")
