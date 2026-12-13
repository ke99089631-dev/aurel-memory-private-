# -*- coding: utf-8 -*-
"""
c105a - H104-A main test: PRE-REGISTERED size-conditional reversal gradient.
Pre-registration: data/c105_prereg.md (written before this ran; probe printed first).

G = rev(Q5) - rev(Q1), year = unit of inference.
Null N3g = randomise the SIGN of every increment, keep |r| in place
           => quintile labels bit-identical, null centre of G is exactly 0.
Also: the pre-registered counter-argument check = horizon decay h in {1,2,3,6,12} bars.

Read-only. Existing npz only. NO new M5 scan, NO new path cache.
"""
import json, os, time
import numpy as np

T0 = time.time()
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
rng = np.random.default_rng(105001)
B = 200
out = []
def P(s=""):
    out.append(str(s)); print(s)

def load(sym):
    f = "XAU_m5_ohlc.npz" if sym == "XAU" else f"{sym}_m5_close.npz"
    z = np.load(os.path.join(D, "macro", f))
    return z["ts"].astype(np.int64), z["close"].astype(float)

def pairs(r, yr, dow, h):
    """index i such that r[i] and r[i+h] are both valid weekday nonzero increments."""
    m = (dow >= 1) & (dow <= 5) & np.isfinite(r) & (np.abs(r) > 0)
    ok = np.zeros(len(r), bool)
    ok[:-h] = m[:-h] & m[h:]
    return np.flatnonzero(ok)

def agg(v):
    v = np.asarray(v, float)
    if len(v) < 3: return float("nan"), float("nan"), float("nan")
    return float(v.mean()), float(1.96 * v.std(ddof=1) / np.sqrt(len(v))), float(v.std(ddof=1))

MK = ("XAU", "US500", "US100")
WIN = (("IS <=2017", 1990, 2017), ("OOS >=2018", 2018, 2099))
res = {}

P("# c105a - PRE-REGISTERED size-conditional reversal gradient (H104-A)")
P("")
P("Definitional parity with c104e. Quintiles of |r_t| computed WITHIN year.")
P("rev = share with sign(r_t+h) = -sign(r_t). G = rev(Q5) - rev(Q1). Year = unit of inference.")
P(f"Null N3g = sign randomisation ({B} draws), |r| held in place => quintile labels identical,")
P("           null centre of G exactly 0; the draws give the null sd and the overdispersion check.")
P("")

CACHE = {}
for sym in MK:
    ts, c = load(sym)
    dow = ((ts // 86400 + 4) % 7).astype(np.int64)
    yr = ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    r = np.r_[np.nan, np.diff(np.log(np.where(c > 0, c, np.nan)))]
    CACHE[sym] = (yr, dow, r)
    del ts, c

# ---------------- main cells: h = 1 ----------------
P("## 1. 主セル（h=1 ＝ 5分増分）")
P("")
P("| market | window | years | rev Q1 | rev Q2 | rev Q3 | rev Q4 | rev Q5 | **G = Q5-Q1** | 95% CI | monotone | null mean | null sd | **z vs null** | 年sd/帰無sd |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for sym in MK:
    yr, dow, r = CACHE[sym]
    for wn, a, b_ in WIN:
        idx = pairs(r, yr, dow, 1)
        idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
        years = sorted(set(yr[idx].tolist()))
        per_year_rev = {k: [] for k in range(5)}
        per_year_G, null_G_draws = [], np.zeros(B)
        nyear = 0
        for y in years:
            j = idx[yr[idx] == y]
            if len(j) < 2000: continue
            x, xn = r[j], r[j + 1]
            q = np.quantile(np.abs(x), [.2, .4, .6, .8])
            lab = np.searchsorted(q, np.abs(x), side="right")
            sx, sxn = np.sign(x), np.sign(xn)
            revs = []
            for k in range(5):
                s = lab == k
                v = float(np.mean(sx[s] != sxn[s]))
                per_year_rev[k].append(v); revs.append(v)
            per_year_G.append(revs[4] - revs[0]); nyear += 1
            # null: fresh iid signs for this year's pairs (|r| and labels untouched)
            m1, m5 = lab == 0, lab == 4
            n1, n5 = int(m1.sum()), int(m5.sum())
            null_G_draws += (rng.binomial(n5, 0.5, B) / n5 - rng.binomial(n1, 0.5, B) / n1)
        null_G_draws /= max(nyear, 1)
        rv = {k: agg(per_year_rev[k]) for k in range(5)}
        gm, gci, gsd = agg(per_year_G)
        nmu, nsd = float(null_G_draws.mean()), float(null_G_draws.std(ddof=1))
        mono = all(rv[k][0] <= rv[k + 1][0] for k in range(4))
        zz = (gm - nmu) / nsd if nsd > 0 else float("nan")
        res[f"{sym}|{wn}"] = dict(years=nyear, G=gm, ci=gci, year_sd=gsd, null_mu=nmu, null_sd=nsd,
                                  z=zz, monotone=bool(mono), n_pairs=int(len(idx)),
                                  rev={str(k): rv[k][:2] for k in range(5)},
                                  G_per_year=[float(v) for v in per_year_G])
        P(f"| {sym} | {wn} | {nyear} | " + " | ".join(f"{rv[k][0]:.4f}" for k in range(5)) +
          f" | **{gm:+.4f}** | [{gm-gci:+.4f},{gm+gci:+.4f}] | {'5/5' if mono else 'no'} | "
          f"{nmu:+.5f} | {nsd:.5f} | **{zz:+.1f}** | {gsd/nsd if nsd>0 else float('nan'):.1f} |")
P("")
P(f"[main cells {time.time()-T0:.1f}s]")
P("")

# ---------------- pre-registered counter-argument: horizon decay ----------------
P("## 2. 事前固定の反証検査 = 水平線減衰（§5: 配信ノイズの平均回帰か）")
P("")
P("h 本先の増分の符号で rev を引く。ノイズの平均回帰なら h=3 までに崩れる。")
P("破壊条件（事前固定）= XAU の G が h=6 で帰無 sd の 2 倍未満なら G は配信ノイズとして閉じる。")
P("")
P("| market | window | h=1 | h=2 | h=3 | h=6 | h=12 | h=6 の z | h=12 の z |")
P("|---|---|---|---|---|---|---|---|---|")
HS = (1, 2, 3, 6, 12)
hres = {}
for sym in MK:
    yr, dow, r = CACHE[sym]
    for wn, a, b_ in WIN:
        row, zrow = {}, {}
        for h in HS:
            idx = pairs(r, yr, dow, h)
            idx = idx[(yr[idx] >= a) & (yr[idx] <= b_)]
            gs, nd = [], np.zeros(B); ny = 0
            for y in sorted(set(yr[idx].tolist())):
                j = idx[yr[idx] == y]
                if len(j) < 2000: continue
                x, xn = r[j], r[j + h]
                q = np.quantile(np.abs(x), [.2, .8])
                m1, m5 = np.abs(x) <= q[0], np.abs(x) > q[1]
                gs.append(float(np.mean(np.sign(x[m5]) != np.sign(xn[m5]))) -
                          float(np.mean(np.sign(x[m1]) != np.sign(xn[m1]))))
                n1, n5 = int(m1.sum()), int(m5.sum())
                nd += (rng.binomial(n5, 0.5, B) / n5 - rng.binomial(n1, 0.5, B) / n1); ny += 1
            nd /= max(ny, 1)
            gm = agg(gs)[0]; nsd = float(nd.std(ddof=1))
            row[h] = gm; zrow[h] = (gm - float(nd.mean())) / nsd if nsd > 0 else float("nan")
        hres[f"{sym}|{wn}"] = dict(G=row, z=zrow)
        P(f"| {sym} | {wn} | " + " | ".join(f"{row[h]:+.4f}" for h in HS) +
          f" | **{zrow[6]:+.1f}** | {zrow[12]:+.1f} |")
P("")
P(f"total runtime {time.time()-T0:.1f}s")
json.dump(dict(meta=dict(B=B, runtime_s=round(time.time() - T0, 1), prereg="data/c105_prereg.md"),
               main=res, horizon={k: dict(G={str(a): b for a, b in v["G"].items()},
                                          z={str(a): b for a, b in v["z"].items()}) for k, v in hres.items()}),
          open(os.path.join(D, "c105a_size_sign_gradient.json"), "w"), indent=1, default=float)
open(os.path.join(D, "c105a_size_sign_gradient_result.md"), "w", encoding="utf-8").write("\n".join(out))
print("WROTE data/c105a_size_sign_gradient_result.md / .json")
