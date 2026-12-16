# rf114b - follow-ups the first pass forced:
#  (1) PAIRED month-block bootstrap on the OOS difference between the real variance clock and the
#      information-free clocks (B2/B3 fired in OOS only; my thresholds were conjunctive over both windows).
#  (2) c114 §7-1 / H114-A: is the OOS weakness staleness (profile flattening) or a weaker clock?
# READ-ONLY. Existing caches only. No MT5. No orders. Writes only under AUREL_RESEARCH/.
import json, os, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time(); BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = []
def P(s=""):
    print(s); OUT.append(str(s))
NBIN, CAP = 336, 576
RNG = np.random.default_rng(11402)

P("# rf114b - paired bootstrap on 'dumb clock beats the variance clock out of sample', plus the staleness test")
P("")
P("## pre-fixed thresholds (set before running)")
P("| id | test | verdict rule |")
P("|---|---|---|")
P("| C1 | paired OOS ratio difference (real - alternative) | P2 ('variance itself is the clock') BROKEN if the 90% CI of the difference is entirely > 0 for an information-free clock |")
P("| C2 | staleness | if OOS-estimated (look-ahead) weights push the OOS ratio below 0.55, the OOS weakness is staleness, not a weaker clock -> c114 §7-1 CONFIRMED and H114-A answered |")
P("")

z = np.load(os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz"))
ts, cl = z["ts"].astype(np.int64), z["close"]
d = json.load(open(os.path.join(BASE, "data", "c1_reaccel_paths_2010_2026.json"))); tr = d["trades"]
def binof(t):
    t = np.asarray(t, dtype=np.int64)
    return ((((t // 86400) + 3) % 7) * 48 + ((t % 86400) // 1800)).astype(np.int64)
ent = np.array([t["entry_time"] for t in tr], dtype=np.int64)
yr  = np.array([t["year"] for t in tr], dtype=np.int64)
L   = np.array([len(t["mfe"]) for t in tr], dtype=np.int64)
jh  = np.array([datetime.fromtimestamp(int(t), timezone.utc).hour for t in ent], dtype=np.int64)
mon = np.array([datetime.fromtimestamp(int(t), timezone.utc).strftime("%Y-%m") for t in ent])
N = len(tr)
mfe_flat = np.concatenate([np.asarray(t["mfe"], dtype=np.float32) for t in tr])
off = np.zeros(N + 1, dtype=np.int64); off[1:] = np.cumsum(L)
bar_bin = binof(np.repeat(ent, L) + 300 * (np.arange(len(mfe_flat), dtype=np.int64) - np.repeat(off[:-1], L) + 1))
Y2018 = int(datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp())
bbin = binof(ts); r2 = np.zeros(len(ts)); r2[1:] = np.log(cl[1:] / cl[:-1]) ** 2
def make_w(mask, cntref=None):
    s = np.bincount(bbin[mask], weights=r2[mask], minlength=NBIN)
    n = np.bincount(bbin[mask], minlength=NBIN).astype(float)
    w = np.where(n > 0, s / np.maximum(n, 1), 0.0)
    nn = n if cntref is None else cntref
    return w / ((w * nn).sum() / nn.sum()), n
W_cc, cnt = make_w(ts < Y2018)
def renorm(w, c=None):
    c = cnt if c is None else c
    return w / max((w * c).sum() / c.sum(), 1e-12)
G8 = jh // 3
OOSm = yr >= 2018; ISm = yr <= 2017
def st_of(k, s=0.5): return mfe_flat[off[:-1] + k - 1] >= s
def k_budget(W, c):
    v = np.cumsum(W[bar_bin]); b = np.where(off[:-1] > 0, v[off[:-1] - 1], 0.0)
    return np.minimum(np.clip(np.searchsorted(v, b + c, side="left") - off[:-1] + 1, 1, None), L)
def k_required(W, c, cap=CAP, chunk=2000):
    out = np.full(N, cap + 1, dtype=np.int64); steps = 300 * np.arange(1, cap + 1, dtype=np.int64)
    for s in range(0, N, chunk):
        e = min(s + chunk, N)
        cu = np.cumsum(W[binof(ent[s:e, None] + steps[None, :])].astype(np.float64), axis=1)
        h = cu >= c
        out[s:e] = np.where(h.any(axis=1), h.argmax(axis=1) + 1, cap + 1)
    return out

st_bar = st_of(np.minimum(12, L))
st_var = st_of(k_budget(W_cc, 12))
kr12 = k_required(W_cc, 12)
cg = np.array([int(np.median(kr12[ISm & (G8 == g)])) for g in range(8)])
st_dil = st_of(np.minimum(cg[G8], L))
st_exit = st_of(L)
pop = cnt > 0
med = np.median(W_cc[pop])
W_bin = renorm(np.where(W_cc > med, W_cc[pop & (W_cc > med)].mean(), W_cc[pop & (W_cc <= med)].mean()) * pop)
st_bin = st_of(k_budget(W_bin, 12))
rk = np.zeros(NBIN); rk[pop] = (np.argsort(np.argsort(W_cc[pop])) + 1) / (pop.sum() + 1.0)
st_rank = st_of(k_budget(renorm(rk), 12))

ALT = {"per-group constant dilation (8 ints, IS-fit)": st_dil,
       "look-till-exit (k=L, no profile at all)": st_exit,
       "binary two-level aligned": st_bin,
       "rank-only": st_rank}

def Dsd(st, idx, gg):
    fs = [st[idx][gg == g].mean() for g in range(8) if (gg == g).sum() > 0]
    return float(np.std(fs, ddof=1))

P("## C1 - PAIRED month-block bootstrap, OOS only (B=2000). Lower ratio = better collapse.")
P("")
P("The weights are estimated on IS bars, so the IS ratio is partly in-sample fit. OOS is the honest window.")
P("")
idx_all = np.where(OOSm)[0]
umon = np.unique(mon[OOSm]); pool = [np.where((mon == u) & OOSm)[0] for u in umon]
B = 2000
boot = {k: np.empty(B) for k in ["real"] + list(ALT)}
for b in range(B):
    pick = RNG.integers(0, len(pool), len(pool))
    ii = np.concatenate([pool[p] for p in pick]); gg = G8[ii]
    db = Dsd(st_bar, ii, gg)
    boot["real"][b] = Dsd(st_var, ii, gg) / db if db > 0 else np.nan
    for k, s in ALT.items():
        boot[k][b] = Dsd(s, ii, gg) / db if db > 0 else np.nan
P("| clock | OOS point ratio | boot median | 90% CI | diff vs real (real - alt) | **90% CI of diff** | beats real? |")
P("|---|---|---|---|---|---|---|")
pt = {"real": Dsd(st_var, idx_all, G8[idx_all]) / Dsd(st_bar, idx_all, G8[idx_all])}
for k, s in ALT.items():
    pt[k] = Dsd(s, idx_all, G8[idx_all]) / Dsd(st_bar, idx_all, G8[idx_all])
lo_, hi_ = np.nanpercentile(boot["real"], [5, 95])
P("| **XAU 336-bin variance profile (c114)** | **%.3f** | %.3f | [%.3f, %.3f] | - | - | - |" % (pt["real"], np.nanmedian(boot["real"]), lo_, hi_))
C1_broken = False; C1 = {}
for k in ALT:
    df = boot["real"] - boot[k]
    dl, dh = np.nanpercentile(df, [5, 95])
    beats = dl > 0
    if beats: C1_broken = True
    C1[k] = [pt[k], float(np.nanmedian(df)), float(dl), float(dh), bool(beats)]
    a, bq = np.nanpercentile(boot[k], [5, 95])
    P("| %s | %.3f | %.3f | [%.3f, %.3f] | %+.3f | **[%+.3f, %+.3f]** | %s |" %
      (k, pt[k], np.nanmedian(boot[k]), a, bq, np.nanmedian(df), dl, dh,
       "**YES (CI>0)**" if beats else ("directionally" if np.nanmedian(df) > 0 else "no")))
P("")
P("C1 verdict: **%s**" % ("BROKEN - an information-free aligned clock beats the variance profile out of sample "
                          "with the 90% CI of the paired difference entirely above 0" if C1_broken else
                          "survived - no information-free clock significantly beats the variance profile OOS"))
P("")

P("## C2 - staleness: is the OOS weakness a flatter profile, or a weaker clock? (c114 §7-1 / H114-A)")
P("")
yrs = np.array([datetime.fromtimestamp(int(t), timezone.utc).year for t in ts[::12]], dtype=np.int64)
P("| block | sd(log W) over populated bins | p90/p10 of W | busiest/quietest 30-min bin |")
P("|---|---|---|---|")
blocks = [(2010, 2013), (2014, 2017), (2018, 2021), (2022, 2026)]
sdlog = {}
for a, b in blocks:
    m = (ts >= int(datetime(a, 1, 1, tzinfo=timezone.utc).timestamp())) & (ts < int(datetime(b + 1, 1, 1, tzinfo=timezone.utc).timestamp()))
    Wb, nb = make_w(m)
    pb = (nb > 0) & (Wb > 0)
    sdlog["%d-%d" % (a, b)] = float(np.std(np.log(Wb[pb])))
    P("| %d-%d | %.3f | %.2f | %.2f |" % (a, b, sdlog["%d-%d" % (a, b)],
      float(np.percentile(Wb[pb], 90) / max(np.percentile(Wb[pb], 10), 1e-9)), float(Wb[pb].max() / max(Wb[pb].min(), 1e-9))))
P("")
W_oos, cnt_o = make_w(ts >= Y2018)
st_oosw = st_of(k_budget(np.where(np.isfinite(W_oos), W_oos, 0.0), 12))
r_oosw = Dsd(st_oosw, idx_all, G8[idx_all]) / Dsd(st_bar, idx_all, G8[idx_all])
P("OOS ratio with IS-estimated weights (c114, zero look-ahead): **%.3f**" % pt["real"])
P("OOS ratio with OOS-estimated weights (look-ahead, upper bound on what a perfect profile could do): **%.3f**" % r_oosw)
C2 = r_oosw < 0.55
P("")
P("C2 verdict: **%s**" % ("staleness CONFIRMED - c114 §7-1's own candidate explanation is right and H114-A is answered"
                          if C2 else "staleness REJECTED - even a look-ahead profile does not recover the IS collapse, so the clock itself is weaker in OOS"))
P("")

P("## sanity - randomised group labels (D should be noise, ratio ~1)")
rg = RNG.integers(0, 8, N)
P("randomised-group OOS ratio: %.3f (expect ~1.0)" % (Dsd(st_var, idx_all, rg[idx_all]) / Dsd(st_bar, idx_all, rg[idx_all])))
P("")
P("runtime %.1f s" % (time.time() - T0))
open(os.path.join(BASE, "data", "rf114b_paired_result.md"), "w", encoding="utf-8").write("\n".join(OUT))
json.dump({"C1": C1, "C1_broken": bool(C1_broken), "point_ratios_OOS": pt,
           "sd_log_W_by_block": sdlog, "ratio_OOS_with_OOS_weights": float(r_oosw), "C2_staleness": bool(C2),
           "runtime_s": round(time.time() - T0, 1)},
          open(os.path.join(BASE, "data", "rf114b_paired.json"), "w"), indent=1)
print("WROTE data/rf114b_paired_result.md + .json")
