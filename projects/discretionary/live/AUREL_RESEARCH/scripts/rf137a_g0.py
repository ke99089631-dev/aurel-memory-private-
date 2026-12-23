# -*- coding: utf-8 -*-
"""
[rf137a] G0 再現ゲート — c137d / c137c / c137b の決定的な量を独立実装で再計算して照合。
これを通らなければ以後の反証結果は全部破棄（rf136 と同じ規約）。
読取のみ。出力: data/rf137a_g0.md / .json
"""
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import (DATA, LANES, load_lane, build, day_clock_arrays, daybase,
                          spearman, partial, rankdata, pearson)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

TOL = 1e-9
RES = {"tol": TOL}

# ---------- 1. 凍結時刻の探索 ----------
say("# [rf137a] G0 再現ゲート")
say("")
say("## 1. 凍結時刻（台帳は稼働中で伸びる＝rf136 の教訓）")
say("")
say("c137d の計数 **M5 建玉 578 / `gap` 有効 537**・**M15 建玉 185 / 162** を再現する `logged_at` 上限を探す。")
say("")
cands = [None, "2026-12-24 00:30:00", "2026-12-24 00:33:00", "2026-12-24 00:35:00",
         "2026-12-24 00:40:00", "2026-12-24 01:00:00", "2026-12-24 02:00:00"]
say("| freeze | M5 建玉 | M5 gap有効 | M15 建玉 | M15 gap有効 | 一致 |")
say("|---|---|---|---|---|---|")
FREEZE = None; found = False
scan = {}
for fz in cands:
    r5, b5 = load_lane("setup_ledger.jsonl", fz); d5 = build(r5, b5)
    r15, b15 = load_lane("setup_ledger_15m.jsonl", fz); d15 = build(r15, b15)
    n5 = len(r5); g5 = int((np.isfinite(d5["GAP"]) & np.isfinite(d5["HOLD"])).sum())
    n15 = len(r15); g15 = int((np.isfinite(d15["GAP"]) & np.isfinite(d15["HOLD"])).sum())
    ok = (n5 == 578 and g5 == 537 and n15 == 185 and g15 == 162)
    scan[str(fz)] = dict(m5=n5, m5gap=g5, m15=n15, m15gap=g15, match=ok)
    say("| %s | %d | %d | %d | %d | %s |" % (fz or "なし(現在)", n5, g5, n15, g15, "**YES**" if ok else "no"))
    if ok and not found:
        FREEZE = fz; found = True
say("")
if not found:
    say("**G0 FAIL: 計数を再現する凍結時刻が見つからない。以後の反証は書かない。**")
    RES["freeze_found"] = False
    with open(os.path.join(DATA, "rf137a_g0.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(DATA, "rf137a_g0.json"), "w", encoding="utf-8") as f:
        json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
    sys.exit(1)
RES["freeze"] = FREEZE; RES["freeze_scan"] = scan; RES["freeze_found"] = True
say("**採用 FREEZE = `%s`**（以後すべてこの凍結で計算する）" % (FREEZE or "なし"))
say("")

# ---------- 2. c137d の再現 ----------
ref_d = json.load(open(os.path.join(DATA, "c137d_explore.json"), encoding="utf-8"))
ref_c = json.load(open(os.path.join(DATA, "c137c_blocking.json"), encoding="utf-8"))
ref_b = json.load(open(os.path.join(DATA, "c137b_past_future.json"), encoding="utf-8"))

checks = []
def chk(tag, mine, ref):
    d = abs(float(mine) - float(ref))
    ok = d < TOL
    checks.append(dict(tag=tag, mine=float(mine), ref=float(ref), diff=d, ok=bool(ok)))
    return ok

LANE = {}
say("## 2. c137d（`gap` などの探索表）の再現")
say("")
say("| 車線 | セル | 量 | 私 | c137d | 差 |")
say("|---|---|---|---|---|---|")
for lname, fn in LANES:
    rows, byday = load_lane(fn, FREEZE)
    D = build(rows, byday)
    LANE[lname] = dict(rows=rows, byday=byday, D=D)
    for tag, X in [("その日これまでの平均 `atr14`", D["A"]),
                   ("直前検出からの経過秒（テンポ）", D["GAP"]),
                   ("自分の `atr14`（対照）", D["OWN"])]:
        for yn, Y in [("`hold`", D["HOLD"]), ("`R`", D["R"])]:
            key = "%s|%s" % (tag, yn)
            ref = ref_d[lname][key]
            m = np.isfinite(X) & np.isfinite(Y)
            vals = dict(
                n=int(m.sum()),
                rho=spearman(X[m], Y[m]),
                rho_is=spearman(X[m & D["mIS"]], Y[m & D["mIS"]]),
                rho_oos=spearman(X[m & D["mOOS"]], Y[m & D["mOOS"]]),
                partial=partial(X[m], Y[m], D["CLK"][m]),
            )
            for q in ("n", "rho", "rho_is", "rho_oos", "partial"):
                ok = chk("c137d/%s/%s/%s" % (lname, key, q), vals[q], ref[q])
                if not ok or q == "rho":
                    say("| %s | %s | %s | %+.10f | %+.10f | %.2e%s |"
                        % (lname, key, q, vals[q], ref[q], abs(vals[q] - ref[q]), "" if ok else " **MISMATCH**"))
say("")

# ---------- 3. c137c / c137b の再現 ----------
say("## 3. c137c（`F` / `F_after`）と c137b（`P`/`F`/`N`）の再現")
say("")
say("| 車線 | 量 | 私 | c137 | 差 |")
say("|---|---|---|---|---|")
CF = {}
for lname, fn in LANES:
    rows = LANE[lname]["rows"]; byday = LANE[lname]["byday"]
    days, arrs = day_clock_arrays(byday)
    didx = {d: i for i, d in enumerate(days)}
    sub = [r for r in rows if r["xt"] is not None]
    g = np.array([didx[r["day"]] for r in sub], int)
    bclk = np.array([r["bt"] - daybase(r["day"]) for r in sub], float)
    xclk = np.array([r["xt"] - daybase(r["day"]) for r in sub], float)
    hold = np.array([r["hold"] for r in sub], float)
    Rv = np.array([r["R"] for r in sub], float)
    F = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], c, side="right") for gi, c in zip(g, bclk)], float)
    Faft = np.array([len(arrs[gi]) - np.searchsorted(arrs[gi], c, side="right") for gi, c in zip(g, xclk)], float)
    Fdur = F - Faft
    P = np.array([np.searchsorted(arrs[gi], c, side="left") for gi, c in zip(g, bclk)], float)
    N = np.array([len(arrs[gi]) for gi in g], float)
    m = np.isfinite(hold)
    CF[lname] = dict(sub=sub, days=days, arrs=arrs, g=g, bclk=bclk, xclk=xclk,
                     hold=hold, R=Rv, F=F, Faft=Faft, Fdur=Fdur, P=P, N=N, m=m)
    for tag, X, ref in [("`F` 全未来（break 以降）", F, ref_c[lname]["`F` 全未来（break 以降）"]),
                        ("`F_after` 決済後のみ", Faft, ref_c[lname]["`F_after` 決済後のみ"])]:
        v = dict(rho=spearman(X[m], hold[m]),
                 partial_break=partial(X[m], hold[m], np.minimum(bclk[m], 86399)),
                 partial_exit=partial(X[m], hold[m], np.minimum(xclk[m], 86399)))
        for q in v:
            ok = chk("c137c/%s/%s/%s" % (lname, tag, q), v[q], ref[q])
            if not ok or q == "rho":
                say("| %s | c137c %s %s | %+.10f | %+.10f | %.2e%s |"
                    % (lname, tag, q, v[q], ref[q], abs(v[q] - ref[q]), "" if ok else " **MISMATCH**"))
    for q, val in [("mean", Fdur[m].mean()), ("zero_frac", float((Fdur[m] == 0).mean())),
                   ("corr_hold", spearman(hold[m], Fdur[m]))]:
        ok = chk("c137c/%s/F_during/%s" % (lname, q), val, ref_c[lname]["F_during"][q])
        if not ok:
            say("| %s | F_during %s | %+.10f | %+.10f | **MISMATCH** |" % (lname, q, val, ref_c[lname]["F_during"][q]))
    for q, X in [("P", P), ("F", F), ("N", N)]:
        ref = ref_b[lname][q]
        ok1 = chk("c137b/%s/%s/rho" % (lname, q), spearman(X[m], hold[m]), ref["rho"])
        ok2 = chk("c137b/%s/%s/rho_R" % (lname, q), spearman(X[m], Rv[m]), ref["rho_R"])
        say("| %s | c137b %s ρ(·,hold) | %+.10f | %+.10f | %.2e%s |"
            % (lname, q, spearman(X[m], hold[m]), ref["rho"], abs(spearman(X[m], hold[m]) - ref["rho"]),
               "" if ok1 else " **MISMATCH**"))
say("")

npass = sum(1 for c in checks if c["ok"])
RES["checks"] = checks; RES["n_pass"] = npass; RES["n_total"] = len(checks)
say("## 4. G0 判定")
say("")
say("**%d / %d PASS**（許容差 %.0e）。最大差 = %.3e" % (npass, len(checks), TOL, max(c["diff"] for c in checks)))
if npass != len(checks):
    say("")
    say("**FAIL したセル:**")
    for c in checks:
        if not c["ok"]:
            say("- `%s` 私=%.10f c137=%.10f 差=%.3e" % (c["tag"], c["mine"], c["ref"], c["diff"]))
say("")
RES["elapsed_sec"] = round(time.time() - T0, 1)
say("---")
say("実行 %.1f 秒 ・ 読取のみ ・ 発注ゼロ ・ MT5 非接続" % RES["elapsed_sec"])
with open(os.path.join(DATA, "rf137a_g0.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
with open(os.path.join(DATA, "rf137a_g0.json"), "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf137a_g0.md / .json  (pass %d/%d)" % (npass, len(checks)))
