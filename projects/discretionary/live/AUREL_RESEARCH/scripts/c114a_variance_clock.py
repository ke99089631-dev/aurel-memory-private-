# c114a - does the reaccel excursion run on a variance budget clock instead of bar count?
# pre-registration: data/c114_prereg.md (written before this file)
# READ-ONLY on all production data. Existing caches only. No new M5 scan. No MT5. No orders.
import json, os, sys, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = []
def P(s=""):
    print(s)
    OUT.append(str(s))

C_CLOCK   = 12       # pre-registered: 12 units (bar clock = 1 hour)
START_R   = 0.5      # pre-registered "started" threshold
NBIN      = 336      # 7 * 48 half-hour bins of the week
B_PLACEBO = 200
RNG = np.random.default_rng(114)

P("# c114a - variance-budget clock vs bar clock for the reaccel excursion")
P("")
P("prereg: data/c114_prereg.md | c = %d clock units | started := mfe >= %.1fR | bins = %d (week x 30min)" % (C_CLOCK, START_R, NBIN))
P("")

# ---------------------------------------------------------------- load caches
z = np.load(os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz"))
ts, op, hi, lo, cl = z["ts"].astype(np.int64), z["open"], z["high"], z["low"], z["close"]
d = json.load(open(os.path.join(BASE, "data", "c1_reaccel_paths_2010_2026.json")))
tr = d["trades"]
P("bars %d (%s .. %s) | reaccel paths %d (cache generated %s)" % (
    len(ts),
    datetime.fromtimestamp(int(ts[0]), timezone.utc).strftime("%Y-%m-%d"),
    datetime.fromtimestamp(int(ts[-1]), timezone.utc).strftime("%Y-%m-%d"),
    len(tr), d["generated"]))

# ---------------------------------------------------------------- S5: calendar assert
def binof(t):
    t = np.asarray(t, dtype=np.int64)
    # 1970-01-01 was a Thursday -> weekday(Mon=0) = (days + 3) % 7
    wd = ((t // 86400) + 3) % 7
    sod = t % 86400
    return (wd * 48 + (sod // 1800)).astype(np.int64)

_chk = ts[:: max(1, len(ts) // 5000)]
for t in _chk[:400]:
    dt = datetime.fromtimestamp(int(t), timezone.utc)
    assert int(binof(t)) == dt.weekday() * 48 + dt.hour * 2 + dt.minute // 30, ("bin assert failed", t)
P("S5 calendar assert: PASS on %d sampled timestamps (weekday/hour/minute vs stdlib)" % 400)

# ---------------------------------------------------------------- build flat path arrays
ent  = np.array([t["entry_time"] for t in tr], dtype=np.int64)
yr   = np.array([t["year"] for t in tr], dtype=np.int64)
Rfin = np.array([t["R"] for t in tr], dtype=float)
hold = np.array([t["hold"] for t in tr], dtype=np.int64)
jh_c = np.array([t["jh"] for t in tr], dtype=np.int64)
L    = np.array([len(t["mfe"]) for t in tr], dtype=np.int64)
wk   = np.array([1 if t["wall_kind"] == "outer" else 0 for t in tr], dtype=np.int64)

hr_re = np.array([datetime.fromtimestamp(int(t), timezone.utc).hour for t in ent], dtype=np.int64)
P("S5 jh recheck: cache jh vs recomputed UTC hour mismatches = %d / %d" % (int((hr_re != jh_c).sum()), len(tr)))
P("len(mfe) vs hold+1: equal %d / %d  (len==hold: %d, other: %d) -> using len(mfe) as authoritative path length"
  % (int((L == hold + 1).sum()), len(tr), int((L == hold).sum()), int(((L != hold) & (L != hold + 1)).sum())))

keep = L >= 1
P("dropped L==0 paths: %d" % int((~keep).sum()))
idx = np.where(keep)[0]
ent, yr, Rfin, L, jh = ent[idx], yr[idx], Rfin[idx], L[idx], hr_re[idx]
wk = wk[idx]
N = len(idx)

mfe_flat = np.concatenate([np.asarray(tr[i]["mfe"], dtype=np.float32) for i in idx])
off = np.zeros(N + 1, dtype=np.int64); off[1:] = np.cumsum(L)
assert off[-1] == len(mfe_flat)
# timestamp of path bar j (j = 1..L) of trade i
bar_ts = np.repeat(ent, L) + 300 * (np.arange(len(mfe_flat), dtype=np.int64) - np.repeat(off[:-1], L) + 1)
bar_bin = binof(bar_ts)
P("flat path bars %d | median path length %d | window IS 2010-2017 n=%d, OOS 2018-2026H1 n=%d"
  % (len(mfe_flat), int(np.median(L)), int((yr <= 2017).sum()), int((yr >= 2018).sum())))
P("")

# ---------------------------------------------------------------- weights (IS bars only -> zero look-ahead for OOS)
bbin = binof(ts)
byr  = np.array([datetime.fromtimestamp(int(t), timezone.utc).year for t in ts[::1]], dtype=np.int64) if False else None
# cheap year: ts boundary for 2018-01-01
Y2018 = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp())
is_bar = ts < Y2018

r2 = np.zeros(len(ts)); r2[1:] = np.log(cl[1:] / cl[:-1]) ** 2            # (i) close-to-close
pk = (np.log(np.maximum(hi, 1e-9) / np.maximum(lo, 1e-9)) ** 2) / (4 * np.log(2))  # (ii) Parkinson

def make_w(v, mask):
    s = np.bincount(bbin[mask], weights=v[mask], minlength=NBIN)
    n = np.bincount(bbin[mask], minlength=NBIN).astype(float)
    w = np.where(n > 0, s / np.maximum(n, 1), 0.0)
    norm = (w * n).sum() / n.sum()          # bar-count-weighted mean = 1
    return w / norm, n

W_cc, cnt = make_w(r2, is_bar)
W_pk, _   = make_w(pk, is_bar)
P("weights estimated on IS bars only (%d bars, %d/%d bins populated); normalised to bar-count-weighted mean 1" %
  (int(is_bar.sum()), int((cnt > 0).sum()), NBIN))
P("W_cc  min %.4f  p10 %.4f  median %.4f  p90 %.4f  max %.4f" %
  tuple(np.percentile(W_cc[cnt > 0], [0, 10, 50, 90, 100])))
P("corr(log W_cc, log W_pk) over populated bins = %+.4f" %
  np.corrcoef(np.log(W_cc[(cnt > 0) & (W_cc > 0) & (W_pk > 0)]), np.log(W_pk[(cnt > 0) & (W_cc > 0) & (W_pk > 0)]))[0, 1])

# S6 dead-fill confession
dead = (hi == lo)
P("S6 dead-fill: %.2f%% of all cache bars have hi==lo; weight mass in bins where dead-fill > 50%% of bars = %.2f%% of bars"
  % (100 * dead.mean(), 100 * cnt[np.bincount(bbin, weights=dead.astype(float), minlength=NBIN) /
                                  np.maximum(np.bincount(bbin, minlength=NBIN), 1) > 0.5].sum() / cnt.sum()))
P("")

# ---------------------------------------------------------------- clock machinery
def started_bar(c):
    k = np.minimum(c, L)
    return mfe_flat[off[:-1] + k - 1] >= START_R

def started_budget(W, c, bins=None):
    bb = bar_bin if bins is None else bins
    vcum = np.cumsum(W[bb])                       # globally non-decreasing
    base = np.where(off[:-1] > 0, vcum[off[:-1] - 1], 0.0)
    gidx = np.searchsorted(vcum, base + c, side="left")
    k = np.clip(gidx - off[:-1] + 1, 1, None)
    k = np.minimum(k, L)
    return mfe_flat[off[:-1] + k - 1] >= START_R, k

def disp(started, grp, mask, min_n=200):
    """raw sd of group start-rates + sampling-noise-corrected excess sd"""
    fs, ns = [], []
    for g in range(24):
        m = mask & (grp == g)
        if m.sum() == 0:
            continue
        fs.append(started[m].mean()); ns.append(m.sum())
    fs = np.array(fs); ns = np.array(ns, dtype=float)
    raw = fs.std(ddof=1)
    noise = (fs * (1 - fs) / ns).mean()
    return raw, float(np.sqrt(max(0.0, raw ** 2 - noise))), fs, ns

WIN = {"IS 2010-2017": yr <= 2017, "OOS 2018-2026H1": yr >= 2018}

# ---------------------------------------------------------------- S1 POWER CONFESSION (before any coefficient)
P("## S1 - power confession, printed BEFORE any budget-clock number (prereg sec.4)")
P("")
sb = started_bar(C_CLOCK)
P("| window | n | groups(n>=200) | min group n | pooled F(bar,12) | **D(bar) raw sd** | excess sd | sampling noise sd |")
P("|---|---|---|---|---|---|---|---|")
base_D = {}
for wn, m in WIN.items():
    raw, exc, fs, ns = disp(sb, jh, m)
    base_D[wn] = (raw, exc)
    P("| %s | %d | %d/24 | %d | %.4f | **%.4f** | %.4f | %.4f |" %
      (wn, int(m.sum()), int((ns >= 200).sum()), int(ns.min()), sb[m].mean(), raw, exc, np.sqrt((fs*(1-fs)/ns).mean())))
P("")
UNTESTABLE = all(base_D[w][0] < 0.03 for w in WIN)
P("prereg (R3) `D(bar) < 0.03 in both windows` -> %s" % ("**FIRED: P1 UNTESTABLE**" if UNTESTABLE else "not fired (there is room to shrink)"))
P("prereg (S2) all 24 groups n>=200 -> %s" % ("PASS" if all(disp(sb, jh, m)[3].min() >= 200 for m in WIN.values()) else "FAIL -> would merge to 8 groups"))
P("")

# ---------------------------------------------------------------- P1
P("## P1 - does the budget clock collapse the entry-hour curves?")
P("")
P("| window | variance def | D(bar) | D(budget) | **ratio** | excess-sd ratio | pooled F(budget,12) | median bars to budget 12 |")
P("|---|---|---|---|---|---|---|---|")
res_P1 = {}
for wn, m in WIN.items():
    for dn, W in (("cc (close-to-close)", W_cc), ("pk (Parkinson)", W_pk)):
        sv, kv = started_budget(W, C_CLOCK)
        raw, exc, fs, ns = disp(sv, jh, m)
        r0, e0 = base_D[wn]
        res_P1[(wn, dn)] = (r0, raw, raw / r0, (exc / e0 if e0 > 0 else float("nan")))
        P("| %s | %s | %.4f | %.4f | **%.3f** | %.3f | %.4f | %d |" %
          (wn, dn, r0, raw, raw / r0, (exc / e0 if e0 > 0 else float("nan")), sv[m].mean(), int(np.median(kv[m]))))
P("")
for wn in WIN:
    a, b = res_P1[(wn, "cc (close-to-close)")][2], res_P1[(wn, "pk (Parkinson)")][2]
    P("S4 two-definition check %s: ratio_cc %.3f vs ratio_pk %.3f -> discrepancy %.3fx (threshold 1.30x)%s" %
      (wn, a, b, max(a, b) / min(a, b), "  **FIRED -> magnitude INCONCLUSIVE**" if max(a, b)/min(a, b) >= 1.30 else ""))
_po = np.ones(len(yr), dtype=bool)
rp, _, _, _ = disp(started_budget(W_cc, C_CLOCK)[0], jh, _po)
rb, _, _, _ = disp(sb, jh, _po)
P("S4 pooled (both windows together): D(bar) %.4f -> D(budget,cc) %.4f = ratio %.3f" % (rb, rp, rp / rb))
P("")
P("prereg P1 `ratio <= 0.70 in BOTH windows` (cc) -> %s" %
  ("**HIT**" if all(res_P1[(w, "cc (close-to-close)")][2] <= 0.70 for w in WIN) else "**MISS**"))
P("prereg (R1) `ratio >= 1.0 in OOS` -> %s" %
  ("**FIRED: H114 REJECTED**" if res_P1[("OOS 2018-2026H1", "cc (close-to-close)")][2] >= 1.0 else "not fired"))
P("")

# ---------------------------------------------------------------- P2 alpha sweep
P("## P2 - the clock exponent alpha (w^alpha); alpha=0 IS the bar clock")
P("")
ALPHAS = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
P("| window | " + " | ".join("a=%.2f" % a for a in ALPHAS) + " | **alpha\\*** |")
P("|---" * (len(ALPHAS) + 2) + "|")
alpha_star = {}
for wn, m in WIN.items():
    row = []
    for a in ALPHAS:
        if a == 0.0:
            Wa = np.ones(NBIN)
        else:
            Wa = W_cc ** a
            nn = cnt.copy(); Wa = Wa / ((Wa * nn).sum() / nn.sum())
        sv, _ = started_budget(Wa, C_CLOCK)
        row.append(disp(sv, jh, m)[0])
    alpha_star[wn] = ALPHAS[int(np.argmin(row))]
    P("| %s | " % wn + " | ".join("%.4f" % v for v in row) + " | **%.2f** |" % alpha_star[wn])
P("")
P("prereg P2 `alpha* in [0.6, 1.6] in both windows` -> %s   (IS %.2f / OOS %.2f)" %
  ("**HIT**" if all(0.6 <= alpha_star[w] <= 1.6 for w in WIN) else "**MISS**",
   alpha_star["IS 2010-2017"], alpha_star["OOS 2018-2026H1"]))
P("prereg sec.5(b) `alpha* < 0.6 => R-normalisation already did the work, H114 partly rejected` -> %s" %
  ("FIRED" if any(alpha_star[w] < 0.6 for w in WIN) else "not fired"))
P("")

# ---------------------------------------------------------------- S3 placebo clock
P("## S3 - placebo clock (random permutation of the 336 weekly weights, B=%d)" % B_PLACEBO)
P("")
P("| window | observed ratio | placebo ratio p05 | median | p95 | one-sided p (placebo <= observed) |")
P("|---|---|---|---|---|---|")
pvals = {}
for wn, m in WIN.items():
    obs = res_P1[(wn, "cc (close-to-close)")][2]
    r0 = base_D[wn][0]
    rr = np.empty(B_PLACEBO)
    for b in range(B_PLACEBO):
        Wp = RNG.permutation(W_cc)
        nn = cnt.copy(); Wp = Wp / max((Wp * nn).sum() / nn.sum(), 1e-12)
        sv, _ = started_budget(Wp, C_CLOCK)
        rr[b] = disp(sv, jh, m)[0] / r0
    pv = float((rr <= obs).mean())
    pvals[wn] = pv
    P("| %s | **%.3f** | %.3f | %.3f | %.3f | **%.4f** |" % (wn, obs, *np.percentile(rr, [5, 50, 95]), pv))
P("")
ps = sorted(pvals.items(), key=lambda kv: kv[1])
holm = {}
for i, (k, v) in enumerate(ps):
    holm[k] = min(1.0, v * (2 - i))
P("Holm (2 tests): " + " | ".join("%s p=%.4f -> %.4f" % (k, pvals[k], holm[k]) for k in pvals))
P("prereg (R2) `placebo p >= 0.10` -> %s" %
  ("**FIRED: INCONCLUSIVE (mechanical)**" if any(v >= 0.10 for v in holm.values()) else "not fired"))
P("")

# ---------------------------------------------------------------- S6 weekend-exclusion robustness
P("## S6 - is it just 'do not count the weekend'?")
P("")
LOWQ = np.percentile(W_cc[cnt > 0], 10)
frac_low = np.zeros(N)
lowmask = (W_cc[bar_bin] <= LOWQ).astype(float)
cs = np.concatenate([[0.0], np.cumsum(lowmask)])
frac_low = (cs[off[1:]] - cs[off[:-1]]) / L
wknd = np.array([(((t // 86400) + 3) % 7) >= 4 for t in ent])  # entry Fri/Sat/Sun
no_wk = frac_low < 0.01
P("share of path bars in the lowest-decile-weight bins: mean %.3f | paths with none of them: %d/%d" %
  (frac_low.mean(), int(no_wk.sum()), N))
P("")
P("| subset | window | n | D(bar) | D(budget) | ratio |")
P("|---|---|---|---|---|---|")
for sname, smask in (("all", np.ones(N, bool)), ("paths with NO low-weight bars", no_wk)):
    for wn, m in WIN.items():
        mm = m & smask
        if mm.sum() < 500:
            P("| %s | %s | %d | (n<500, skipped) | | |" % (sname, wn, int(mm.sum()))); continue
        r0 = disp(sb, jh, mm)[0]
        sv, _ = started_budget(W_cc, C_CLOCK)
        r1 = disp(sv, jh, mm)[0]
        P("| %s | %s | %d | %.4f | %.4f | **%.3f** |" % (sname, wn, int(mm.sum()), r0, r1, r1 / r0))
P("")

# ---------------------------------------------------------------- P3 exit consequence
P("## P3 - the non-starter diagnosis: does the budget clock make its hit-rate homogeneous?")
P("(R is used ONLY as the frequency P(final R > 0 | non-starter). No mean-R / no edge magnitude. Appendix D2.)")
P("")
sv_cc, _ = started_budget(W_cc, C_CLOCK)
win = Rfin > 0
P("| window | clock | pooled P(R>0 \\| non-starter) | non-starters n | sd across hours | excess sd | min group n |")
P("|---|---|---|---|---|---|---|")
p3 = {}
for wn, m in WIN.items():
    for cn, st in (("bar", sb), ("budget(cc)", sv_cc)):
        ns_mask = m & (~st)
        fs, nn = [], []
        for g in range(24):
            gm = ns_mask & (jh == g)
            if gm.sum() >= 30:
                fs.append(win[gm].mean()); nn.append(gm.sum())
        fs = np.array(fs); nn = np.array(nn, float)
        raw = fs.std(ddof=1); noise = (fs * (1 - fs) / nn).mean()
        p3[(wn, cn)] = raw
        P("| %s | %s | %.4f | %d | **%.4f** | %.4f | %d |" %
          (wn, cn, win[ns_mask].mean(), int(ns_mask.sum()), raw, np.sqrt(max(0, raw**2 - noise)), int(nn.min())))
P("")
P("prereg P3 `sd_budget <= 0.85 * sd_bar in both windows` -> %s" %
  ("**HIT**" if all(p3[(w, "budget(cc)")] <= 0.85 * p3[(w, "bar")] for w in WIN) else "**MISS**"))
for wn in WIN:
    P("  %s: %.4f -> %.4f  (ratio %.3f)" % (wn, p3[(wn, "bar")], p3[(wn, "budget(cc)")], p3[(wn, "budget(cc)")]/p3[(wn, "bar")]))
P("")

# ---------------------------------------------------------------- per-hour table (evidence, not a filter)
P("## appendix - start rate by entry hour (descriptive; NOT an entry filter, Appendix D)")
P("")
P("| hour UTC | n | IS weight of entry bin | F(bar,12) | F(budget,12) | median bars to budget 12 |")
P("|---|---|---|---|---|---|")
_, kv = started_budget(W_cc, C_CLOCK)
ebin = binof(ent)
for g in range(0, 24):
    m = jh == g
    P("| %02d | %d | %.3f | %.4f | %.4f | %d |" %
      (g, int(m.sum()), float(np.median(W_cc[ebin[m]])), sb[m].mean(), sv_cc[m].mean(), int(np.median(kv[m]))))
P("")
P("runtime %.1f s" % (time.time() - T0))

# ---------------------------------------------------------------- persist
open(os.path.join(BASE, "data", "c114a_variance_clock_result.md"), "w", encoding="utf-8").write("\n".join(OUT))
json.dump({
    "c": C_CLOCK, "start_R": START_R, "nbin": NBIN, "n_paths": int(N),
    "D_bar": {k: v[0] for k, v in base_D.items()},
    "P1": {"%s|%s" % k: {"D_bar": v[0], "D_budget": v[1], "ratio": v[2], "excess_ratio": v[3]} for k, v in res_P1.items()},
    "alpha_star": alpha_star, "placebo_p": pvals, "placebo_p_holm": holm,
    "P3_sd": {"%s|%s" % k: v for k, v in p3.items()},
    "runtime_s": round(time.time() - T0, 1),
}, open(os.path.join(BASE, "data", "c114a_variance_clock.json"), "w"), indent=1)
print("WROTE data/c114a_variance_clock_result.md + .json")
