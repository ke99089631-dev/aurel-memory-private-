# -*- coding: utf-8 -*-
"""
[REFUTE] cycle103 - attack 1: the LIVE SIGN REVERSAL.

c103's single most load-bearing NEW number is
    live 2026 Oct-Nov, n=172:  e[span_R] = -0.413 [-0.840, -0.005]
which carries P4 MISS, finding section 1-7, and section 9's rejection of H103's general form
("2025/2026/live では gap は +0.124 / +0.024 / -0.413").

In `c103b_fe_and_live_fix.py:208` the volatility window used for that regression is NOT fixed:

    best = max(tolrep, key=lambda W: tolrep[W]["corr_risk"])

i.e. W is chosen from {14, 15, 48, 288} to MAXIMISE corr(log risk, log V) - the correlation
between the regressor and the dependent variable of the e[risk] leg. Since
    e[span_R] = e[span_px] - e[risk]
and the reversal is driven entirely by e[risk] = +0.866 being large, the estimator is selected on
the outcome it is then used to claim. The 16y cache benchmark in Q4c uses a HARD-CODED vol(48,0),
so the live-vs-cache comparison is asymmetric: the live window was searched, the cache window was not.

PRE-STATED (written before any number below prints):
  A1 window curve. Run W in {6,12,14,15,24,36,48,72,96,144,288}. BREAK if e[span_R] changes sign
     or its 95% CI covers 0 for a MAJORITY (>= 6/11) of windows.
  A2 selection-aware CI. Bootstrap the procedure AS DEFINED: inside each day-block draw, re-select
     best W by corr_risk, then compute e[span_R]. BREAK if that CI covers 0.
  A3 cluster count. Report distinct days. BREAK if < 25 (a 200-draw percentile CI whose upper
     bound is -0.005 is not readable with that few clusters).
  A4 bootstrap stability. B = 4000, 3 seeds. BREAK if the upper bound crosses 0 under any seed.
  A5 day jackknife. BREAK if leaving out any single day flips the sign of e[span_R].
  A6 entry-bar leakage. span starts at the entry bar (k0+1), whose range is partly realised before
     entry. Re-run with span from k0+2. Report (no pre-set break bar; diagnostic).
  A7 robustness. Theil-Sen and 2% trimmed log V. Report.
SURVIVES only if A1-A5 all fail to break.

Read-only. Existing caches only. No new scan. No orders.
"""
import json, os, time
import numpy as np

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
out = []
def P(s=""):
    out.append(str(s)); print(s)

def roll_sum(x, w):
    cs = np.cumsum(np.r_[0.0, x]); r = np.full(len(x), np.nan); r[w - 1:] = cs[w:] - cs[:-w]; return r
def ols(Y, X):
    A = np.column_stack([np.ones(len(Y)), X]); b, *_ = np.linalg.lstsq(A, Y, rcond=None); return b

class DayBoot:
    def __init__(self, days, rng):
        self.rng = rng
        o = np.argsort(days, kind="stable"); self.order = o
        d = days[o]; chg = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
        self.starts = chg; self.lens = np.diff(np.r_[chg, len(d)]); self.nd = len(chg)
    def draw(self):
        pick = self.rng.integers(0, self.nd, self.nd); Ls = self.lens[pick]; tot = int(Ls.sum())
        off = np.r_[0, np.cumsum(Ls)[:-1]]
        return self.order[np.arange(tot) - np.repeat(off, Ls) + np.repeat(self.starts[pick], Ls)]

# ---------------------------------------------------------------- 0. load, exactly as c103b did
rows = {}
for l in open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8"):
    l = l.strip()
    if not l: continue
    try: d = json.loads(l)
    except Exception: continue
    r = d.get("reaccel")
    if isinstance(r, dict) and "entry_time" in r: rows[d.get("target")] = r
LV = [r for r in rows.values() if r.get("status") == "closed" and r.get("mfe_R") is not None
      and r.get("entry") and r.get("sl") and r.get("retest_tol")]
let = np.array([int(r["entry_time"]) for r in LV])
lrisk = np.array([abs(float(r["entry"]) - float(r["sl"])) for r in LV])
ltol = np.array([float(r["retest_tol"]) for r in LV])
lday = let // 86400

mb = json.load(open(os.path.join(D, "bars_m5_merged_1008_1105.json")))["bars"]
bt = np.array([int(b["time"]) for b in mb]); bh = np.array([float(b["high"]) for b in mb])
bl = np.array([float(b["low"]) for b in mb]); bc = np.array([float(b["close"]) for b in mb])
bpc = np.r_[bc[0], bc[:-1]]
btr = np.maximum(bh - bl, np.maximum(np.abs(bh - bpc), np.abs(bl - bpc)))
ov = (let > bt[300]) & (let < bt[-80])
k0 = np.clip(np.searchsorted(bt, let[ov], side="left") - 1, 0, None)
risk_o = lrisk[ov]; tol_o = ltol[ov]; day_o = lday[ov]

WINS = [6, 12, 14, 15, 24, 36, 48, 72, 96, 144, 288]
K = 12

def build(W, span_off=1):
    """returns (lrisk, span_px, logV, day) on the common finite subset for vol window W."""
    S = roll_sum(btr, W); Vl = S[k0] / W
    o = np.isfinite(Vl) & (Vl > 0) & ((k0 + K + span_off) < len(bt))
    ixs = (k0[o] + span_off)[:, None] + np.arange(K)[None, :]
    sp = bh[ixs].max(1) - bl[ixs].min(1)
    oo = sp > 0
    return risk_o[o][oo], sp[oo], np.log(Vl[o][oo]), day_o[o][oo]

P("# [REFUTE] cycle103 - attack 1: is the live sign reversal a window-selection artifact?")
P("")
P(f"- live closed rows with entry/sl/tol = {len(LV)}; inside the M5 bar cache = {int(ov.sum())}")
P(f"- bar cache span: {time.strftime('%Y-%m-%d', time.gmtime(bt[0]))} .. "
  f"{time.strftime('%Y-%m-%d', time.gmtime(bt[-1]))}  ({len(bt):,} bars)")
rk, sp, lv, dy = build(48)
nd = len(np.unique(dy))
P(f"- **A3: the live regression has n = {len(rk)} rows but only {nd} distinct days** "
  f"(mean {len(rk)/nd:.1f} setups/day; max in one day = {np.bincount(np.unique(dy, return_inverse=True)[1]).max()})")
P(f"  c103b drew B=200 day-block resamples from {nd} clusters and read the 2.5%/97.5% percentiles; "
  f"the reported upper bound was -0.005.")
P("")

# ---------------------------------------------------------------- A1 window curve
P("## A1. The window curve (c103b searched the four starred rows, then reported only W=48)")
P("")
P("| W (bars) | n | corr(log risk, log V) | e[risk] | e[span_px] | **e[span_R]** | 95% CI (B=4000) | covers 0? |")
P("|---|---|---|---|---|---|---|---|")
rng = np.random.default_rng(20261211)
curve = {}
for W in WINS:
    rk, sp, lv, dy = build(W)
    cr = float(np.corrcoef(np.log(rk), lv)[0, 1])
    e_r = float(ols(np.log(rk), lv[:, None])[1])
    e_s = float(ols(np.log(sp), lv[:, None])[1])
    e_g = float(ols(np.log(sp / rk), lv[:, None])[1])
    db = DayBoot(dy, rng); v = []
    for _ in range(4000):
        i = db.draw()
        v.append(ols(np.log(sp[i] / rk[i]), lv[i][:, None])[1])
    v = np.array(v); loq, hiq = float(np.quantile(v, .025)), float(np.quantile(v, .975))
    cov = (loq <= 0 <= hiq)
    curve[W] = dict(n=len(rk), corr_risk=cr, e_risk=e_r, e_span=e_s, e_spanR=e_g, lo=loq, hi=hiq,
                    covers0=bool(cov))
    star = " *" if W in (14, 15, 48, 288) else ""
    P(f"| {W}{star} | {len(rk)} | {cr:+.3f} | {e_r:+.3f} | {e_s:+.3f} | **{e_g:+.3f}** | "
      f"[{loq:+.3f},{hiq:+.3f}] | {'**YES**' if cov else 'no'} |")
ncov = sum(1 for W in WINS if curve[W]["covers0"])
npos = sum(1 for W in WINS if curve[W]["e_spanR"] > 0)
P("")
P(f"- **{ncov}/{len(WINS)} windows have a 95% CI covering 0**; **{npos}/{len(WINS)} have a POSITIVE "
  f"point estimate** (i.e. no reversal at all).")
P(f"- among the four windows c103b actually searched, corr_risk = "
  f"{ {W: round(curve[W]['corr_risk'],3) for W in (14,15,48,288)} } -> argmax picked 48, "
  f"whose e[risk] = {curve[48]['e_risk']:+.3f} is the largest of the four "
  f"({ {W: round(curve[W]['e_risk'],3) for W in (14,15,48,288)} }).")
P("")

# ---------------------------------------------------------------- A2 selection-aware bootstrap
P("## A2. Bootstrap the procedure AS DEFINED (re-select best-W inside every draw)")
P("")
rng2 = np.random.default_rng(777001)
SEARCH = [14, 15, 48, 288]
pre = {W: build(W) for W in SEARCH}
dy0 = pre[48][3]
db = DayBoot(dy0, rng2)
sel_v, sel_W = [], []
for _ in range(4000):
    i = db.draw()
    bestW, bestc = None, -9
    for W in SEARCH:
        rk, sp, lv, _ = pre[W]
        if len(rk) != len(dy0): continue
        cc = np.corrcoef(np.log(rk[i]), lv[i])[0, 1]
        if cc > bestc: bestc, bestW = cc, W
    rk, sp, lv, _ = pre[bestW]
    sel_v.append(ols(np.log(sp[i] / rk[i]), lv[i][:, None])[1]); sel_W.append(bestW)
sel_v = np.array(sel_v)
sl, sh = float(np.quantile(sel_v, .025)), float(np.quantile(sel_v, .975))
wsel = {W: int(np.sum(np.array(sel_W) == W)) for W in SEARCH}
P(f"- selection-aware 95% CI of e[span_R] = **[{sl:+.3f}, {sh:+.3f}]**  (point {curve[48]['e_spanR']:+.3f})")
P(f"- how often each window won the argmax inside the bootstrap: {wsel}  "
  f"(W=48 won {100*wsel[48]/len(sel_W):.0f}% of draws -> the estimator is not even stable)")
P(f"- share of draws with e[span_R] >= 0: **{float((sel_v>=0).mean()):.3f}** "
  f"(one-sided bootstrap p for 'reversal is real')")
P("")

# ---------------------------------------------------------------- A4 seed stability at W=48
P("## A4. Bootstrap stability of the ONE cell c103 reported (W=48, fixed)")
P("")
rk, sp, lv, dy = build(48)
yg = np.log(sp / rk)
P("| seed | B | 95% CI of e[span_R] | upper bound |")
P("|---|---|---|---|")
a4 = {}
for sd in (10306112, 1, 20261211, 424242):
    r = np.random.default_rng(sd); db = DayBoot(dy, r)
    for B in (200, 4000):
        v = np.array([ols(yg[i := db.draw()], lv[i][:, None])[1] for _ in range(B)])
        lo_, hi_ = float(np.quantile(v, .025)), float(np.quantile(v, .975))
        a4[f"{sd}|{B}"] = dict(lo=lo_, hi=hi_)
        P(f"| {sd} | {B} | [{lo_:+.3f},{hi_:+.3f}] | {'**>0**' if hi_ > 0 else f'{hi_:+.4f}'} |")
P("")

# ---------------------------------------------------------------- A5 day jackknife
P("## A5. Leave-one-day-out jackknife (W=48)")
P("")
uj = np.unique(dy); jk = []
for d_ in uj:
    m = dy != d_
    jk.append(float(ols(yg[m], lv[m][:, None])[1]))
jk = np.array(jk)
worst = int(np.argmax(jk))
P(f"- range of e[span_R] over {len(uj)} leave-one-day-out fits: **[{jk.min():+.3f}, {jk.max():+.3f}]**")
P(f"- dropping the single day {time.strftime('%Y-%m-%d', time.gmtime(int(uj[worst])*86400))} "
  f"moves it to **{jk.max():+.3f}** ({'SIGN FLIPS' if jk.max() > 0 else 'sign holds'})")
P(f"- days whose removal flips the sign: {int((jk>0).sum())}/{len(uj)}")
P("")

# ---------------------------------------------------------------- A6 entry-bar leakage
P("## A6. Does the entry bar itself carry the result? (span start offset)")
P("")
P("| span window | n | e[risk] | e[span_px] | e[span_R] |")
P("|---|---|---|---|---|")
a6 = {}
for off in (1, 2, 3):
    rk2, sp2, lv2, dy2 = build(48, span_off=off)
    a6[off] = dict(n=len(rk2), e_risk=float(ols(np.log(rk2), lv2[:, None])[1]),
                   e_span=float(ols(np.log(sp2), lv2[:, None])[1]),
                   e_spanR=float(ols(np.log(sp2 / rk2), lv2[:, None])[1]))
    P(f"| bars k0+{off} .. k0+{off+K-1} | {len(rk2)} | {a6[off]['e_risk']:+.3f} | "
      f"{a6[off]['e_span']:+.3f} | **{a6[off]['e_spanR']:+.3f}** |")
P("")

# ---------------------------------------------------------------- A7 robustness
P("## A7. Robust / trimmed versions of the same cell (W=48)")
P("")
a7 = {}
try:
    from scipy import stats as sps
    ts_r = sps.theilslopes(np.log(rk), lv)[0]; ts_s = sps.theilslopes(np.log(sp), lv)[0]
    ts_g = sps.theilslopes(yg, lv)[0]
    a7["theilsen"] = dict(e_risk=float(ts_r), e_span=float(ts_s), e_spanR=float(ts_g))
    P(f"- Theil-Sen: e[risk] {ts_r:+.3f} / e[span_px] {ts_s:+.3f} / **e[span_R] {ts_g:+.3f}**")
except Exception as ex:
    P(f"- Theil-Sen unavailable ({ex})")
q = np.quantile(lv, [.02, .98]); mt = (lv >= q[0]) & (lv <= q[1])
a7["trim2"] = dict(n=int(mt.sum()), e_spanR=float(ols(yg[mt], lv[mt][:, None])[1]),
                   e_risk=float(ols(np.log(rk[mt]), lv[mt][:, None])[1]))
P(f"- 2% trimmed log V (n={int(mt.sum())}): e[risk] {a7['trim2']['e_risk']:+.3f} / "
  f"**e[span_R] {a7['trim2']['e_spanR']:+.3f}**")
P("")

# ---------------------------------------------------------------- verdict block
P("## Grading of A1-A5 (pre-stated bars)")
P("")
g = {
 "A1 majority of windows cover 0 or flip sign": bool(ncov >= 6 or npos >= 6),
 "A2 selection-aware CI covers 0": bool(sl <= 0 <= sh),
 "A3 fewer than 25 day clusters": bool(nd < 25),
 "A4 upper bound crosses 0 under some seed": bool(any(v["hi"] > 0 for v in a4.values())),
 "A5 some single day flips the sign": bool((jk > 0).any()),
}
for k, v in g.items():
    P(f"- {'BREAK' if v else 'held '}  {k}")
P("")
P(f"**attack-1 break score = {sum(g.values())}/5**")
P("")
P(f"runtime {time.time()-T0:.1f}s")
json.dump(dict(n_live=len(LV), n_reg=len(rk), n_days=int(nd), curve=curve,
               selection_aware=dict(lo=sl, hi=sh, p_ge0=float((sel_v >= 0).mean()), won=wsel),
               seed_stability=a4, jackknife=dict(lo=float(jk.min()), hi=float(jk.max()),
               n_flip=int((jk > 0).sum()), n_days=len(uj)), span_offset=a6, robust=a7, grading=g,
               runtime_s=round(time.time() - T0, 1)),
          open(os.path.join(D, "refute_c103a_live_window.json"), "w"), indent=1, default=float)
open(os.path.join(D, "refute_c103a_live_window.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/refute_c103a_live_window.md / .json")
