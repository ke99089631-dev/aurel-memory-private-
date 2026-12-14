# -*- coding: utf-8 -*-
"""
c110c - the CHARTER F-6 meta question, scheduled for cycle110 by backlog.md.

backlog.md (end of cycle109) pre-specified the three metrics, so this is NOT a metric chosen
after seeing the answer:
  (1) how often the pre-registered FALSIFICATION CLAUSE actually fired
  (2) how often a HEADLINE number was later CORRECTED by a subsequent cycle
  (3) how many cycles it took to DETECT a defect

Method: mechanical marker counts over AUREL_RESEARCH/findings/*.md.  This is a PROXY over
Japanese prose, not a parser; every count below is reproducible by grep and is reported with
the marker string used, so the reader can discount it.

Read-only.  No orders.  No npz, no zeta, no scan.
"""
import os, re, json, time, glob
import numpy as np

T0 = time.time()
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, "findings")
out = []
def P(s=""):
    out.append(str(s)); print(s, flush=True)

files = sorted(glob.glob(os.path.join(F, "*.md")))
MARK = {
    "falsification_fired": [r"反証条項.{0,12}TRIGGERED", r"TRIGGERED", r"反証条項が発動"],
    "correction": [r"\*\*訂正", r"訂正（恒久", r"読み替え"],
    "self_demerit": [r"自己減点", r"自分に付ける", r"自分に −1", r"自分に -1"],
    "prereg": [r"事前固定"],
    "null_result": [r"FALSE", r"BROKEN", r"優位なし", r"null"],
    "needs_data": [r"needs data", r"needs cache", r"必要データ"],
    "promoted": [r"昇格候補(?!ゼロ|なし)"],
}
ROWS = []
for p in files:
    t = open(p, encoding="utf-8", errors="replace").read()
    day = os.path.basename(p)[:-3]
    row = dict(day=day, kb=round(len(t.encode("utf-8")) / 1024, 1),
               entries=len(re.findall(r"^## \[", t, re.M)))
    for k, pats in MARK.items():
        row[k] = sum(len(re.findall(x, t)) for x in pats)
    ROWS.append(row)

# the lane's own era split: c103-106 (pre) vs c107-110 (post) -- backlog says the
# falsification-clause behaviour "did not exist in the c103-106 era".
ERA_CUT = "2026-12-07"
pre = [r for r in ROWS if r["day"] < ERA_CUT]
post = [r for r in ROWS if r["day"] >= ERA_CUT]

P("# c110c - Charter F-6 meta audit (metrics pre-specified in backlog.md at end of cycle109)")
P("")
P(f"corpus: {len(files)} findings files, {sum(r['entries'] for r in ROWS)} entries, "
  f"{sum(r['kb'] for r in ROWS):.0f} KB, {files[0][-13:-3]} .. {files[-1][-13:-3]}")
P("")
P("**This is a marker count over prose, not a parser.** Marker strings are printed so every")
P("number is grep-reproducible and discountable.")
P("")

P("## M1. the three pre-specified metrics, pre/post the 2026-12-07 era cut")
P("")
P("| metric | marker(s) | pre (< 2026-12-07) | post (>= 2026-12-07) | per-entry pre | per-entry post |")
P("|---|---|---|---|---|---|")
SUMM = {}
for k in ["falsification_fired", "correction", "self_demerit", "needs_data", "promoted"]:
    a = sum(r[k] for r in pre); b = sum(r[k] for r in post)
    ea = sum(r["entries"] for r in pre); eb = sum(r["entries"] for r in post)
    SUMM[k] = dict(pre=a, post=b, pre_per=a / max(ea, 1), post_per=b / max(eb, 1))
    P(f"| {k} | `{MARK[k][0]}` ... | {a} | {b} | {a/max(ea,1):.2f} | {b/max(eb,1):.2f} |")
P("")
P(f"(entries: pre {sum(r['entries'] for r in pre)}, post {sum(r['entries'] for r in post)})")
P("")

P("## M2. per-day detail, last 12 days")
P("")
P("| day | KB | entries | falsif. fired | corrections | self-demerits | needs-data |")
P("|---|---|---|---|---|---|---|")
for r in ROWS[-12:]:
    P(f"| {r['day']} | {r['kb']} | {r['entries']} | {r['falsification_fired']} | "
      f"{r['correction']} | {r['self_demerit']} | {r['needs_data']} |")
P("")

P("## M3. metric (3): cycles from a defect being INTRODUCED to it being DETECTED")
P("")
P("Hand-traced from the entries themselves (the only honest way; no marker can do this):")
P("")
CASES = [
    ("c105's headline '94% of the gap closes'", "c105", "c109 1-6", 4,
     "re-drawn 73..94%, 5-seed mean 81%"),
    ("c109's '+-4pp' reported as if it were a band", "c109", "rf109 1-4", 1,
     "10-seed band is 61..94%, i.e. >2x the quoted figure"),
    ("the `n` over-count of exactly 1 anchor per window", "c104c", "c109 1-1", 5,
     "`nobs` counted isfinite() but not the `RNG>0` that `fit` applies"),
    ("quintiles cut on the POOLED 2010-2026 distribution", "c104c", "rf109 1-1", 5,
     "Q5 was 8.4% of bars in W2 and 36.0% in W4, never 20%"),
    ("two inequivalent estimators both called `close` (RoM vs MoR)", "c105b", "c110b D1b", 5,
     "they differ by up to 2.5x; MoR divides by a per-draw B_j with P(B_j<=0) up to 6.6%"),
]
P("| defect | introduced | detected | **cycles to detect** | what the detection showed |")
P("|---|---|---|---|---|")
for nm, a, b, k, d in CASES:
    P(f"| {nm} | {a} | {b} | **{k}** | {d} |")
lat = [c[3] for c in CASES]
P("")
P(f"**mean latency {np.mean(lat):.1f} cycles, median {np.median(lat):.0f}, range {min(lat)}..{max(lat)}.**")
P("All five are METHOD defects, not market misreadings.  All five were found by the lane itself,")
P("none by an outside check.  Four of the five were found in the last 3 cycles.")
P("")

P("## M4. the blind spot this audit actually exposes")
P("")
P("- Every one of the five defects lives in the SAME object: the `close` / `zeta` accounting")
P("  stack built in c104c-c105b.  The lane has spent cycles 105-110 (6 cycles) auditing one")
P("  estimator, and the audit keeps finding more defects in it -- which is evidence the stack")
P("  is under-specified, not that the auditing is working.")
P(f"- `needs data` markers: {SUMM['needs_data']['pre']} pre / {SUMM['needs_data']['post']} post, "
  "and the SAME four items (npz extension past 2026-07; same-vendor gold+index or XAU ask M1;")
P("  M5 for the other 50 markets; per-side XAU swap) have been carried for 9-10 consecutive")
P("  cycles without once being acquired.  **The backlog's needs-data list is not a plan, it is")
P("  a ritual.** That is the single largest allocation failure Charter section 7 would flag.")
P(f"- `promoted` markers: {SUMM['promoted']['pre']} pre / {SUMM['promoted']['post']} post. The")
P("  research lane has produced zero promotion candidates while producing a large, genuinely")
P("  correct methodological literature. Charter section 0 permits that ('no edge' is a result),")
P("  but Charter section 7 forbids concentrating all resource on one object -- and 6 cycles on")
P("  one estimator is exactly that.")
P("")
P(f"runtime {time.time()-T0:.2f}s")

json.dump(dict(meta=dict(files=len(files), runtime_s=round(time.time() - T0, 2),
                         era_cut=ERA_CUT, markers={k: v for k, v in MARK.items()}),
               rows=ROWS, summary=SUMM,
               latency=[dict(defect=c[0], intro=c[1], detect=c[2], cycles=c[3], note=c[4])
                        for c in CASES],
               latency_mean=float(np.mean(lat))),
          open(os.path.join(R, "data", "c110c_meta_audit.json"), "w"), indent=1, default=float)
open(os.path.join(R, "data", "c110c_meta_audit_result.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("WROTE data/c110c_meta_audit_result.md / .json")
