# -*- coding: utf-8 -*-
"""cycle131 / H145 - WHICH measurement is wrong?
rf130 A6 showed a KNOWN LOSER (breakeven SL) scores OOS z=+8.34 on the path cache,
stronger than c130's new finding (z=+3.09), and concluded "the cache manufactures gains".
H145-A: that z=8.34 comes from an INTERNAL RESOLUTION ASYMMETRY inside rule E
(trigger at intrabar `mfe`, stop detected only by close or by a threshold placed at the
TRIGGER-TIME cumulative MAE, i.e. far below breakeven) - an asymmetry rule B does not have.

PRE-REGISTERED in data/c131_prereg.md.  READ-ONLY.  No orders.  No MT5.  No new scan.
Existing cache + production ledger (read-only) only.
"""
import json, os, time
import numpy as np
import rf130_common as C

T0 = time.time()
LIVE_LEDGER = r"C:\Users\user\.aurel\memory\projects\discretionary\live\setup_ledger.jsonl"
L = []
def say(s):
    print(s); L.append(s)

d = C.load()
n = d["n"]
R, risk, year, exitr, fp = d["R"], d["risk"], d["year"], d["exit_reason"], d["full_path"]
MFE, MAE, CL = C.paths(d["tr"])
b_SL = np.array([C.first_cross(m, 1.0) for m in MAE], np.int64)
WIN = (("IS", d["m_is"]), ("OOS", d["m_oos"]), ("RECENT", d["m_rec"]))
res = {"prereg": "data/c131_prereg.md"}

say(f"[load] n={n} t={time.time()-T0:.1f}s  windows IS/OOS/RECENT="
    f"{int(d['m_is'].sum())}/{int(d['m_oos'].sum())}/{int(d['m_rec'].sum())}  full_path={fp.mean():.4f}")

EPS = 1e-12

# ---------------------------------------------------------------- rule E, 3 resolutions
def rule_E(X, mode):
    """move SL to entry once mfe >= X.  mode = UPPER (rf130 A6) / MID / LOWER (prereg sec.2)."""
    re_ = R.copy()
    changed = np.zeros(n, bool)
    trig = np.zeros(n, bool)
    mae_k = np.full(n, np.nan)
    hit_bar = np.full(n, -1, np.int64)
    for i in range(n):
        mfe, mae, cl = MFE[i], MAE[i], CL[i]
        k = C.first_cross(mfe, X)
        if k >= len(mfe) or b_SL[i] <= k:
            continue
        trig[i] = True
        mae_k[i] = mae[k]
        hit = -1
        if mode == "LOWER":
            prev = mae[k - 1] if k > 0 else 0.0
            if mae[k] > prev + EPS:            # bar k itself printed a new adverse extreme > 0
                hit = k                        #   => bar k traded below entry AND reached +X
        if hit < 0:
            base = mae[k]
            for j in range(k + 1, len(cl)):
                if mode == "UPPER":
                    cond = (cl[j] <= 0.0) or (mae[j] > base + EPS)
                else:                          # MID / LOWER: provable per-bar breach of entry
                    cond = (cl[j] <= 0.0) or (mae[j] > mae[j - 1] + EPS)
                if cond:
                    hit = j
                    break
        if hit >= 0:
            re_[i] = 0.0
            changed[i] = True
            hit_bar[i] = hit
    return re_, changed, trig, mae_k, hit_bar

# ---------------------------------------------------------------- rule B, same-bar tie
def rule_B(T, tie):
    b_TP = np.array([C.first_cross(m, T) for m in MFE], np.int64)
    rb = R.copy()
    if tie == "SL":                                   # c130 / rf130 default (pessimistic)
        hit_tp = (b_TP < b_SL) & (b_TP < C.INF)
        hit_sl = (b_SL <= b_TP) & (b_SL < C.INF)
    else:                                             # TP priority (optimistic)
        hit_tp = (b_TP <= b_SL) & (b_TP < C.INF)
        hit_sl = (b_SL < b_TP) & (b_SL < C.INF)
    rb[hit_tp] = T
    rb[hit_sl] = -1.0
    return rb, (hit_tp | hit_sl), b_TP

# ================================================================= A0 identity audit
say("\n=== A0  IDENTITY AUDIT - a trade that reached +X and then ended at -1R MUST have crossed entry ===")
A0 = {}
for X in (0.5, 1.0, 1.5):
    row = {}
    for mode in ("UPPER", "MID", "LOWER"):
        _, chg, trig, _, _ = rule_E(X, mode)
        must = trig & (R == -1.0) & (b_SL < C.INF)        # provably crossed 0 after trigger
        miss_all = must & ~chg
        miss_fp = must & fp & ~chg
        row[mode] = {"n_trig": int(trig.sum()), "n_must_cross": int(must.sum()),
                     "n_missed": int(miss_all.sum()),
                     "miss_rate": float(miss_all.sum() / max(1, must.sum())),
                     "n_must_cross_fullpath": int((must & fp).sum()),
                     "n_missed_fullpath": int(miss_fp.sum()),
                     "miss_rate_fullpath": float(miss_fp.sum() / max(1, (must & fp).sum()))}
        v = row[mode]
        say(f"  X={X} {mode:5s} | triggered {v['n_trig']:5d} | provably crossed entry "
            f"{v['n_must_cross']:4d} | MISSED by the detector {v['n_missed']:4d} "
            f"({v['miss_rate']:.3f})   [full-path only: {v['n_missed_fullpath']}/"
            f"{v['n_must_cross_fullpath']} = {v['miss_rate_fullpath']:.3f}]")
    A0[f"X{X}"] = row
res["A0_identity_audit"] = A0

# ================================================================= A1 rule E gains
say("\n=== A1  rule E (breakeven SL, the KNOWN LOSER) at three detection resolutions ===")
A1 = {}
store_E = {}
for X in (0.5, 1.0, 1.5):
    for mode in ("UPPER", "MID", "LOWER"):
        rE, chg, trig, mae_k, _ = rule_E(X, mode)
        store_E[(X, mode)] = (rE, chg, trig, mae_k)
        DE = rE - R
        row = {lbl: float(DE[m].mean()) for lbl, m in WIN}
        row["frac_changed"] = float(chg[d["ok"]].mean())
        Lb = C.acf_block_len(DE[d["m_oos"]])
        row["boot_OOS"] = C.block_boot_mean(DE[d["m_oos"]], n_boot=2000, L=Lb)
        A1[f"X{X}_{mode}"] = row
        say(f"  E X={X} {mode:5s} | IS {row['IS']:+.5f}  OOS {row['OOS']:+.5f}  "
            f"RECENT {row['RECENT']:+.5f} | changed {row['frac_changed']:.3f} "
            f"| OOS z={row['boot_OOS']['z']:+.2f} p={row['boot_OOS']['p_two']:.4f}")
res["A1_ruleE_resolutions"] = A1

# ================================================================= A2 rule B tie span
say("\n=== A2  rule B (fixed TP cap, c130's finding) - same-bar tie span ===")
A2 = {}
for T in (1.0, 2.0, 3.0):
    for tie in ("SL", "TP"):
        rb, chg, _ = rule_B(T, tie)
        DB = rb - R
        row = {lbl: float(DB[m].mean()) for lbl, m in WIN}
        row["frac_changed"] = float((np.abs(DB) > 1e-9)[d["ok"]].mean())
        Lb = C.acf_block_len(DB[d["m_oos"]])
        row["boot_OOS"] = C.block_boot_mean(DB[d["m_oos"]], n_boot=2000, L=Lb)
        A2[f"T{T}_tie{tie}"] = row
        say(f"  B T={T} tie->{tie} | IS {row['IS']:+.5f}  OOS {row['OOS']:+.5f}  "
            f"RECENT {row['RECENT']:+.5f} | changed {row['frac_changed']:.3f} "
            f"| OOS z={row['boot_OOS']['z']:+.2f}")
res["A2_ruleB_tie"] = A2

# ================================================================= A3 the two spans (P1/P2/P3)
say("\n=== A3  pre-registered comparison (P1 / P2 / P3) ===")
gE_u = A1["X0.5_UPPER"]["OOS"]; gE_m = A1["X0.5_MID"]["OOS"]; gE_l = A1["X0.5_LOWER"]["OOS"]
gB_sl = A2["T2.0_tieSL"]["OOS"]; gB_tp = A2["T2.0_tieTP"]["OOS"]
span_E = gE_u - gE_l
span_B = gB_tp - gB_sl
P1 = bool(gE_u != 0 and (gE_u - gE_m) / abs(gE_u) >= 0.50)
P2 = bool(gE_l <= 0.01)
P3 = bool(abs(span_E) > 0 and abs(span_B) / abs(span_E) < 0.20)
say(f"  rule E X=0.5 OOS: UPPER {gE_u:+.5f} -> MID {gE_m:+.5f} "
    f"(reduction {100*(gE_u-gE_m)/abs(gE_u):.1f}%) -> LOWER {gE_l:+.5f}")
say(f"  span_E = {span_E:+.5f}   |   rule B T=2 OOS: tieSL {gB_sl:+.5f} tieTP {gB_tp:+.5f} "
    f"span_B = {span_B:+.5f}   ratio |span_B|/|span_E| = {abs(span_B)/abs(span_E) if span_E else float('nan'):.4f}")
say(f"  P1 (E drops >=50% on MID)          = {P1}")
say(f"  P2 (E LOWER <= +0.01R)             = {P2}")
say(f"  P3 (|span_B|/|span_E| < 1/5)       = {P3}")
res["A3_spans"] = {"gE_UPPER": gE_u, "gE_MID": gE_m, "gE_LOWER": gE_l,
                   "gB_tieSL": gB_sl, "gB_tieTP": gB_tp,
                   "span_E": span_E, "span_B": span_B,
                   "ratio": abs(span_B) / abs(span_E) if span_E else None,
                   "P1": P1, "P2": P2, "P3": P3}

# ================================================================= A4 mechanism (P4)
say("\n=== A4  mechanism: where does the UPPER detector put its stop? (P4) ===")
A4 = {}
for X in (0.5, 1.0, 1.5):
    _, _, trig, mae_k = store_E[(X, "UPPER")]
    v = mae_k[trig & d["ok"]]
    A4[f"X{X}"] = {"n": int(v.size), "median_mae_at_trigger": float(np.median(v)),
                   "mean": float(v.mean()), "q25": float(np.percentile(v, 25)),
                   "q75": float(np.percentile(v, 75)),
                   "frac_deeper_than_0.25R": float((v > 0.25).mean())}
    a = A4[f"X{X}"]
    say(f"  X={X} | mae at trigger bar: median {a['median_mae_at_trigger']:.3f}R "
        f"mean {a['mean']:.3f}R IQR [{a['q25']:.3f},{a['q75']:.3f}] | "
        f"frac > 0.25R = {a['frac_deeper_than_0.25R']:.3f}  (n={a['n']})")
P4 = bool(A4["X0.5"]["median_mae_at_trigger"] > 0.25)
say(f"  P4 (median mae at trigger > 0.25R) = {P4}")
res["A4_mechanism"] = A4; res["A4_P4"] = P4

# ================================================================= A5 cost on changed trades
say("\n=== A5  cost charged ONLY to trades whose R actually changed (methodology 434) ===")
A5 = {}
for key, (rr, label) in {
        "E_X0.5_UPPER": (store_E[(0.5, "UPPER")][0], "E UPPER"),
        "E_X0.5_MID":   (store_E[(0.5, "MID")][0],   "E MID"),
        "E_X0.5_LOWER": (store_E[(0.5, "LOWER")][0], "E LOWER")}.items():
    D = rr - R
    m = d["m_oos"]
    aff = m & (np.abs(D) > 1e-9)
    g = float(D[m].mean())
    frac = float(aff.sum() / m.sum())
    cost1 = frac * float(C.TRIG_SPREAD / np.median(risk[aff])) if aff.sum() else 0.0
    A5[key] = {"gain": g, "frac_changed": frac, "cost_1sp": cost1,
               "net_1sp": g - cost1, "breakeven_sp": (g / cost1) if cost1 > 0 else None,
               "median_D_affected": float(np.median(D[aff])) if aff.sum() else None,
               "frac_improved_affected": float((D[aff] > 0).mean()) if aff.sum() else None}
    a = A5[key]
    say(f"  {label:8s} OOS gain {a['gain']:+.5f} | changed {a['frac_changed']:.3f} | "
        f"1sp cost {a['cost_1sp']:.5f} -> net {a['net_1sp']:+.5f} | breakeven "
        f"{a['breakeven_sp'] if a['breakeven_sp'] is None else round(a['breakeven_sp'],2)} sp | "
        f"median_D {a['median_D_affected']:+.4f} improved {a['frac_improved_affected']:.3f}")
res["A5_cost"] = A5

# ================================================================= A6 live ledger (P5)
say("\n=== A6  EXTERNAL CHECK on the production ledger (forward, real fills) - P5 ===")
last = {}
for line in open(LIVE_LEDGER, "r", encoding="utf-8"):
    line = line.strip()
    if not line:
        continue
    r = json.loads(line)
    ra = r.get("reaccel")
    if isinstance(ra, dict) and r.get("target"):
        last[r["target"]] = ra
cl_tr = [v for v in last.values()
         if v.get("status") == "closed" and v.get("mfe_R") is not None and v.get("R") is not None]
mfe_l = np.array([t["mfe_R"] for t in cl_tr], float)
R_l = np.array([t["R"] for t in cl_tr], float)
er_l = np.array([t.get("exit_reason", "?") for t in cl_tr])
say(f"  ledger closed trades n={len(cl_tr)}  SL rate overall {float((er_l=='SL').mean()):.3f}")
A6 = {"n_closed": len(cl_tr), "sl_rate_overall": float((er_l == "SL").mean()), "by_X": {}}
# cache counterpart, matched window 2024-2026
m_match = d["ok"] & (year >= 2024)
for X in (0.5, 1.0, 1.5):
    sel = mfe_l >= X
    led = float((er_l[sel] == "SL").mean()) if sel.sum() else float("nan")
    _, chg_u, trig, _ = store_E[(X, "UPPER")]
    tm = trig & m_match
    cache_give = float(((R == -1.0) & tm).sum() / max(1, tm.sum()))
    cache_det = float(chg_u[tm].mean()) if tm.sum() else float("nan")
    A6["by_X"][f"X{X}"] = {"ledger_n": int(sel.sum()), "ledger_sl_rate_after_mfe": led,
                           "cache_n_2024plus": int(tm.sum()),
                           "cache_sl_rate_after_trigger": cache_give,
                           "cache_UPPER_detect_rate": cache_det}
    say(f"  mfe>={X}R | LEDGER n={int(sel.sum()):3d} ended SL {led:.3f}  ||  CACHE(2024+) "
        f"n={int(tm.sum()):4d} ended SL {cache_give:.3f} | UPPER detector flagged "
        f"{cache_det:.3f} of them as breakeven-stopped")
P5 = bool(A6["by_X"]["X0.5"]["ledger_sl_rate_after_mfe"] >=
          A6["by_X"]["X0.5"]["cache_sl_rate_after_trigger"])
say(f"  P5 (ledger giveback >= cache giveback) = {P5}")
res["A6_ledger"] = A6; res["A6_P5"] = P5

# ================================================================= verdict
hits = {"P1": P1, "P2": P2, "P3": P3, "P4": P4, "P5": P5}
nhit = sum(hits.values())
confirmed = bool(P1 and P3 and nhit >= 3)
rejected = bool((not P1) and (not P3))
say("\n=== VERDICT (frozen rule: CONFIRMED = P1 and P3 and hits>=3) ===")
say(f"  {hits}  -> HIT {nhit}/5   CONFIRMED={confirmed}  H145A_REJECTED={rejected}")
res["verdict"] = {"hits": hits, "n_hit": nhit, "confirmed": confirmed, "rejected": rejected}

res["runtime_s"] = round(time.time() - T0, 1)
C.save(res, "c131_resolution_asymmetry", L)
say(f"[done] {res['runtime_s']}s")
