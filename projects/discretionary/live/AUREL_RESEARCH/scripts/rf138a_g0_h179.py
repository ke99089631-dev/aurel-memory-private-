# -*- coding: utf-8 -*-
"""
[rf138a] G0 再現ゲート + RF1（H179 本体）+ RF2（c138 の判定基準への攻撃＝matched-n プラセボ）
事前固定: data/rf138_prereg.md    読取のみ・新規 scan ゼロ・MT5 非接続
出力: data/rf138a_g0_h179.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf138_common import (DATA, LANES, load_full, make_byday, derive, rho_safe, partial_safe,
                          dayblock_boot_rho, halfwidth90, spearman, pearson, pct)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

SEED = 20261224
FREEZE = "2026-12-24 06:00:00"      # c138 と同一
B_BOOT = 2000
B_PLACEBO = 1000
RES = {"freeze": FREEZE, "seed": SEED}

say("# [rf138a] G0 再現 + RF1(H179) + RF2(基準への攻撃)")
say("")
say("事前固定 `data/rf138_prereg.md`・凍結 `%s`（c138 と同一）・seed %d" % (FREEZE, SEED))
say("")

REF_FAM = {"M5": dict(A=661, B=98, C=81, mid=27), "M15": dict(A=220, B=45, C=69, mid=32)}
REF_RHO = {"M5": dict(N_hold=-0.2059, gap_hold=+0.1208), "M15": dict(N_hold=-0.2800, gap_hold=+0.2438)}

LANE = {}
for lname, fn in LANES:
    S, ROWS = load_full(fn, FREEZE)
    LANE[lname] = (S, ROWS)

# ================= G0 =================
say("## G0 — 再現ゲート（独立実装）")
say("")
say("| 車線 | setup 総数 | A | B | C | mid | c138 の A/B/C/mid | 一致 |")
say("|---|---|---|---|---|---|---|---|")
g0_fam_ok = True
RES["G0"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    cnt = {k: 0 for k in ("A", "B", "C", "mid", "?")}
    for s in S.values():
        cnt[s["fam"]] += 1
    ref = REF_FAM[lname]
    ok = all(cnt[k] == ref[k] for k in ("A", "B", "C", "mid"))
    g0_fam_ok &= ok
    say("| %s | %d | %d | %d | %d | %d | %d/%d/%d/%d | %s |" % (
        lname, len(S), cnt["A"], cnt["B"], cnt["C"], cnt["mid"],
        ref["A"], ref["B"], ref["C"], ref["mid"], "OK" if ok else "**NG**"))
    RES["G0"]["fam_" + lname] = dict(mine=cnt, ref=ref, ok=bool(ok), n_setup=len(S))
say("")

say("| 車線 | 閉じた建玉 | ρ(N,hold) 私 | c137 | 差 | ρ(gap,hold) 私 | c137d | 差 | 判定 |")
say("|---|---|---|---|---|---|---|---|---|")
g0_rho_ok = True
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    bd = make_byday(S)
    D = derive(ROWS, bd)
    rN, nN = rho_safe(D["N"], D["HOLD"])
    rG, nG = rho_safe(D["GAP"], D["HOLD"])
    dN = rN - REF_RHO[lname]["N_hold"]; dG = rG - REF_RHO[lname]["gap_hold"]
    ok = abs(dN) <= 0.005 and abs(dG) <= 0.005
    g0_rho_ok &= ok
    say("| %s | %d | %+.4f (n=%d) | %+.4f | %+.4f | %+.4f (n=%d) | %+.4f | %+.4f | %s |" % (
        lname, len(ROWS), rN, nN, REF_RHO[lname]["N_hold"], dN,
        rG, nG, REF_RHO[lname]["gap_hold"], dG, "OK" if ok else "**NG**"))
    RES["G0"]["rho_" + lname] = dict(N_hold=rN, N_hold_ref=REF_RHO[lname]["N_hold"], n_N=nN,
                                     gap_hold=rG, gap_hold_ref=REF_RHO[lname]["gap_hold"], n_gap=nG,
                                     ok=bool(ok), n_closed=len(ROWS))
say("")
say("**G0 判定: 家族人数 %s / ρ %s**" % ("PASS" if g0_fam_ok else "FAIL", "PASS" if g0_rho_ok else "FAIL"))
say("")

# ---- G0a 診断: 家族人数のズレの原因（START_DAY 窓）----
say("### G0a — 家族人数のズレの診断: `START_DAY=2026-09-24` の窓")
say("")
say("`rf137_common` 系（c136/c137 の母数）は **break 日 < 2026-09-24 を捨てる**。c138 のカタログは捨てていない可能性。")
say("")
say("| 車線 | 窓外(break<START_DAY) 総数 | うち A | B | C | mid | 窓内+窓外 の C | c138 の C |")
say("|---|---|---|---|---|---|---|---|")
RES["G0a"] = {}
for lname, fn in LANES:
    S_all, _ = load_full(fn, FREEZE)
    # 窓外も含めて数え直す（load_full は START_DAY で切るので、生で読み直す）
    import json as _j
    from rf138_common import jst_epoch as _je, family as _fam
    from rf137_common import LIVE as _LIVE, utcday as _ud
    out_cnt = {k: 0 for k in ("A", "B", "C", "mid", "?")}
    tot_cnt = {k: 0 for k in ("A", "B", "C", "mid", "?")}
    with open(os.path.join(_LIVE, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = _j.loads(line)
            except Exception:
                continue
            la = d.get("logged_at") or ""
            if la and la > FREEZE:
                continue
            if d.get("kind") != "setup" or not isinstance(d.get("break_time"), (int, float)):
                continue
            fam = _fam(_je(la) - int(d["break_time"]) if la else float("nan"))
            tot_cnt[fam] += 1
            if _ud(int(d["break_time"])) < "2026-09-24":
                out_cnt[fam] += 1
    say("| %s | %d | %d | %d | %d | %d | %d | %d |" % (
        lname, sum(out_cnt.values()) - out_cnt["?"], out_cnt["A"], out_cnt["B"], out_cnt["C"], out_cnt["mid"],
        tot_cnt["C"], REF_FAM[lname]["C"]))
    RES["G0a"][lname] = dict(outside=out_cnt, total=tot_cnt, ref_C=REF_FAM[lname]["C"])
say("")

# c136 の n_i ↔ 日平均 hold（日単位）
say("### G0b — c136 の `corr(n_i, 日平均 hold)` の再現（参照 −0.4136 / Spearman −0.2346・72 日）")
say("")
say("| 車線 | 日の定義 | 日数 | Pearson | Spearman |")
say("|---|---|---|---|---|")
RES["G0b"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    for daykey, label in (("day", "break 日"), ("xday", "決済日")):
        import datetime as _dt
        agg = {}
        for r in ROWS:
            if not np.isfinite(r["hold"]):
                continue
            if daykey == "day":
                dk = r["day"]
            else:
                if r["xt"] is None:
                    continue
                dk = _dt.datetime.fromtimestamp(int(r["xt"]), _dt.timezone.utc).strftime("%Y-%m-%d")
            agg.setdefault(dk, []).append(r["hold"])
        ks = sorted(agg)
        ni = np.array([len(agg[k]) for k in ks], float)
        mh = np.array([np.mean(agg[k]) for k in ks], float)
        if len(ks) >= 10:
            say("| %s | %s | %d | %+.4f | %+.4f |" % (lname, label, len(ks), pearson(ni, mh), spearman(ni, mh)))
            RES["G0b"]["%s_%s" % (lname, daykey)] = dict(ndays=len(ks), pearson=pearson(ni, mh),
                                                         spearman=spearman(ni, mh))
say("")

# ================= RF1 / RF2 =================
say("## RF1 — H179 本体: 部分母数での再計算")
say("")
say("母数: **(a) full / (b) 家族B除外 / (c) 2026-11 除外 / (d) 2026-11 のみ**。")
say("除外は **2 流儀**で行う: `row` = 閉じた建玉だけ落とす（N/gap の分母は full のまま）／")
say("`rebuild` = 検出集合そのものを落として **N/gap を作り直す**（c138 の『母数』の素直な読み）。")
say("")

def subsets(S, ROWS):
    out = {}
    out["a_full"] = (lambda s: True, lambda r: True)
    out["b_noB"] = (lambda s: s["fam"] != "B", lambda r: r["fam"] != "B")
    out["c_noNov"] = (lambda s: s["month"] != "2026-11", lambda r: r["month"] != "2026-11")
    out["d_NovOnly"] = (lambda s: s["month"] == "2026-11", lambda r: r["month"] == "2026-11")
    return out

ESTS = [("rho_N_hold", "ρ(N,hold)"), ("rho_gap_hold", "ρ(gap,hold)"),
        ("prho_gap_hold", "ρ(gap,hold|clock8)"), ("rho_P_hold", "ρ(P,hold)"),
        ("rho_N_R", "ρ(N,R)")]

def estimates(D):
    o = {}
    o["rho_N_hold"] = rho_safe(D["N"], D["HOLD"])
    o["rho_gap_hold"] = rho_safe(D["GAP"], D["HOLD"])
    o["prho_gap_hold"] = partial_safe(D["GAP"], D["HOLD"], D["CLK"])
    o["rho_P_hold"] = rho_safe(D["ORD"], D["HOLD"])
    o["rho_N_R"] = rho_safe(D["N"], D["R"])
    return o

RES["RF1"] = {}
rng = np.random.default_rng(SEED)
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    subs = subsets(S, ROWS)
    say("### %s" % lname)
    say("")
    # full の日ブロック CI 半幅（基準）
    bd_full = make_byday(S); D_full = derive(ROWS, bd_full)
    base = estimates(D_full)
    hw = {}
    for key, _ in ESTS:
        X = dict(rho_N_hold=D_full["N"], rho_gap_hold=D_full["GAP"], prho_gap_hold=D_full["GAP"],
                 rho_P_hold=D_full["ORD"], rho_N_R=D_full["N"])[key]
        Y = dict(rho_N_hold=D_full["HOLD"], rho_gap_hold=D_full["HOLD"], prho_gap_hold=D_full["HOLD"],
                 rho_P_hold=D_full["HOLD"], rho_N_R=D_full["R"])[key]
        bs = dayblock_boot_rho(D_full["DAY"], X, Y, np.random.default_rng(SEED + 7), B=B_BOOT)
        hw[key] = halfwidth90(bs)
    say("| 推定量 | (a) full | (b) 家族B除外 row | (b) rebuild | (c) 11月除外 row | (c) rebuild | (d) 11月のみ | full の日ブロック CI 半幅 | **判定(c-rebuild)** |")
    say("|---|---|---|---|---|---|---|---|---|")
    tab = {}
    for key, lab in ESTS:
        cells = {}
        for sk, (fs, fr) in subs.items():
            for mode in ("row", "rebuild"):
                rows2 = [r for r in ROWS if fr(r)]
                bd2 = make_byday(S, keep=(fs if mode == "rebuild" else None))
                D2 = derive(rows2, bd2)
                cells[(sk, mode)] = estimates(D2)[key]
        d_c = cells[("c_noNov", "rebuild")][0] - base[key][0]
        verdict = "n/a"
        if np.isfinite(d_c) and np.isfinite(hw[key]):
            verdict = "**汚染実証**" if abs(d_c) > hw[key] else "帯の中"
        def f(t):
            return ("%+.4f (%d)" % (t[0], t[1])) if np.isfinite(t[0]) else "—"
        say("| %s | %s | %s | %s | %s | %s | %s | %.4f | %s |" % (
            lab, f(base[key]), f(cells[("b_noB", "row")]), f(cells[("b_noB", "rebuild")]),
            f(cells[("c_noNov", "row")]), f(cells[("c_noNov", "rebuild")]),
            f(cells[("d_NovOnly", "rebuild")]), hw[key], verdict))
        tab[key] = dict(full=base[key], halfwidth=hw[key],
                        cells={"%s|%s" % k: v for k, v in cells.items()},
                        delta_c_rebuild=(d_c if np.isfinite(d_c) else None),
                        verdict=verdict)
    RES["RF1"][lname] = tab
    say("")

# ---------------- RF2 matched-n placebo ----------------
say("## RF2 — ★c138 の判定基準そのものへの攻撃（matched-n / matched-block プラセボ）")
say("")
say("11 月を抜くと n が減って CI 半幅が広がる ⇒ 「|Δρ| < 半幅」は検出力不足でも成立する。")
say("そこで **11 月除外で落ちた日数と同じ日数**を 11 月以外から落として Δρ を作り、実データの位置を見る。")
say("- `P-rand` = ランダムな日を k 日落とす（B=%d）" % B_PLACEBO)
say("- `P-block` = **連続する k 日**のブロックを落とす（11 月が暦の連続ブロックである事実を保存）")
say("")
RES["RF2"] = {}
for lname, fn in LANES:
    S, ROWS = LANE[lname]
    alldays = sorted({s["day"] for s in S.values()})
    novdays = [d for d in alldays if d.startswith("2026-11")]
    nondays = [d for d in alldays if not d.startswith("2026-11")]
    k = len(novdays)
    bd_full = make_byday(S); D_full = derive(ROWS, bd_full)
    base = estimates(D_full)

    def drop_days(dropset):
        rows2 = [r for r in ROWS if r["day"] not in dropset]
        bd2 = make_byday(S, keep=lambda s: s["day"] not in dropset)
        return estimates(derive(rows2, bd2))

    real = drop_days(set(novdays))
    # ★修正: P-rand は**全日**から k 日を抽く（非11月から抽くと M15 で k=全非11月日数となり退化する）。
    #   帰無「日は交換可能」の下では不偏、対立「11月が特別」の下では保守的（抽いた集合も11月を一部含むため）。
    rg = np.random.default_rng(SEED + 101)
    PR = {key: [] for key, _ in ESTS}
    for _ in range(B_PLACEBO):
        ds = set(rg.choice(alldays, size=k, replace=False).tolist())
        e = drop_days(ds)
        for key, _ in ESTS:
            if np.isfinite(e[key][0]):
                PR[key].append(abs(e[key][0] - base[key][0]))
    # P-block: 連続 k 日。まず「11月を含まない窓」を探し、本数が足りなければ全窓にして**退化を明示**する。
    rg2 = np.random.default_rng(SEED + 202)
    nb = max(1, len(alldays) - k + 1)
    starts_clean = [i for i in range(nb)
                    if not any(alldays[j].startswith("2026-11") for j in range(i, min(i + k, len(alldays))))]
    block_mode = "11月を含まない連続窓"
    starts = starts_clean
    if len(starts_clean) < 5:
        starts = list(range(nb)); block_mode = "**退化: 11月を含まない窓が %d 本しか無い ⇒ 全窓（11月を含む）**" % len(starts_clean)
    PB = {key: [] for key, _ in ESTS}
    for i in starts if len(starts) <= 400 else rg2.choice(starts, 400, replace=True).tolist():
        e = drop_days(set(alldays[i:i + k]))
        for key, _ in ESTS:
            if np.isfinite(e[key][0]):
                PB[key].append(abs(e[key][0] - base[key][0]))
    say("**P-block の母数: %s（窓 %d 本・うち 11月非混入 %d 本）**" % (block_mode, len(starts), len(starts_clean)))
    say("")
    say("### %s — 全 %d 日のうち 11 月 %d 日（%.0f%%）・残 %d 日" % (
        lname, len(alldays), k, 100.0 * k / max(1, len(alldays)), len(alldays) - k))
    say("")
    say("| 推定量 | full | 11月除外 | Δρ(実) | P-rand \\|Δρ\\| p50 / p95 (uniq) | 実の位置(%ile) | P-block \\|Δρ\\| p50 / p95 (uniq) | 実の位置(%ile) | 判定 |")
    say("|---|---|---|---|---|---|---|---|---|")
    o = {}
    for key, lab in ESTS:
        dreal = real[key][0] - base[key][0]
        if not np.isfinite(dreal):
            say("| %s | — | — | — | — | — | — | — | n/a |" % lab); continue
        pr = np.array(PR[key]); pb = np.array(PB[key])
        pct_r = 100.0 * float(np.mean(pr <= abs(dreal))) if len(pr) else np.nan
        pct_b = 100.0 * float(np.mean(pb <= abs(dreal))) if len(pb) else np.nan
        vr = "**11月は特別**" if (np.isfinite(pct_r) and pct_r >= 95) else "普通の k 日と区別不能"
        if np.isfinite(pct_b) and pct_b >= 95 and not (np.isfinite(pct_r) and pct_r >= 95):
            vr = "block のみ特別"
        nur, nub = len(np.unique(np.round(pr, 6))), len(np.unique(np.round(pb, 6)))
        if min(nur, nub) < 5:
            vr = "**退化(uniq<5) ⇒ 判定不能**"
        say("| %s | %+.4f | %+.4f | %+.4f | %.4f / %.4f (%d) | **%.1f** | %.4f / %.4f (%d) | **%.1f** | %s |" % (
            lab, base[key][0], real[key][0], dreal,
            (np.percentile(pr, 50) if len(pr) else np.nan), (np.percentile(pr, 95) if len(pr) else np.nan), nur, pct_r,
            (np.percentile(pb, 50) if len(pb) else np.nan), (np.percentile(pb, 95) if len(pb) else np.nan), nub, pct_b, vr))
        o[key] = dict(full=base[key][0], nonov=real[key][0], delta=dreal,
                      prand_p50=(float(np.percentile(pr, 50)) if len(pr) else None),
                      prand_p95=(float(np.percentile(pr, 95)) if len(pr) else None), pct_rand=pct_r,
                      pblock_p50=(float(np.percentile(pb, 50)) if len(pb) else None),
                      pblock_p95=(float(np.percentile(pb, 95)) if len(pb) else None), pct_block=pct_b,
                      verdict=vr, n_placebo_rand=len(pr), n_placebo_block=len(pb))
    RES["RF2"][lname] = dict(ndays=len(alldays), nov_days=k, cells=o)
    say("")

say("")
say("_実行 %.1f 秒・発注ゼロ・本番ファイル無改変・新規 scan ゼロ_" % (time.time() - T0))
open(os.path.join(DATA, "rf138a_g0_h179.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "rf138a_g0_h179.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else float(o))
print("\nwrote data/rf138a_g0_h179.{md,json}")
