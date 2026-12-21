# -*- coding: utf-8 -*-
"""rf127d — SELF-BREAK (CHARTER supp. C applied to rf127 itself).

My whole verdict rests on one claim: "observed ICC_q sits inside a block-preserving
null". That is worthless unless the block null can DETECT a real calendar-quarter
effect. So: plant synthetic quarter effects of known size into |R| and measure the
block null's power. If power is low, rf127's verdict must be INCONCLUSIVE, not BROKEN.

Also: confirm the one quantity that DID beat the block null (1[exit=TIME]) with larger B
and a calendar-season breakdown, and check the off>0 artifact in make_blocks.

READ-ONLY, existing caches only, no scan/MT5/orders.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf127_common import ROOT, load, icc, icc_vs_blocks, null_blocks, runs_of, make_blocks, qlabel

L = []; OUT = {}
def say(s=""):
    print(s); L.append(s)

d = load(); R = d["R"]; q = d["q"]; aR = np.abs(R); N = len(R)
say("# rf127d — self-break: does the block-preserving null have POWER?  n=%d" % N)

# ------------------------------------------------- 1. power against planted effects
say()
say("## 1. POWER: plant a true calendar-quarter effect of known size into |R|")
say("   (quarter-constant shift drawn once per quarter; target ICC_add = tau^2/(tau^2+var))")
sd = aR.std(ddof=1)
say("   sd(|R|) = %.4f   observed ICC_q(|R|) = %+.5f" % (sd, icc(aR, q, 30)[0]))
say("%-12s | %-9s | %9s | %9s | %9s | %7s | %s"
    % ("planted ICC", "tau", "mean obs", "blk_mu", "blk_p95", "p_blk", "rejected at .05?"))
rng = np.random.default_rng(777)
uq = np.unique(q)
for tgt in (0.000, 0.005, 0.010, 0.020, 0.027, 0.050):
    tau = sd * np.sqrt(tgt / max(1e-12, 1 - tgt)) if tgt > 0 else 0.0
    rej = 0; obs_l = []; p_l = []
    for rep in range(6):
        eff = rng.normal(0, tau, len(uq))
        y = aR + eff[np.searchsorted(uq, q)]
        o = icc_vs_blocks(y, q, 30, 200, 9000 + rep)
        obs_l.append(o["obs"]); p_l.append(o["p_blk"]); rej += int(o["p_blk"] <= 0.05)
    say("%-12.3f | %-9.4f | %+9.5f | %+9.5f | %+9.5f | %7.3f | %d/6"
        % (tgt, tau, np.mean(obs_l), o["blk_mean"], o["blk_p95"], np.mean(p_l), rej))
    OUT.setdefault("power", {})[str(tgt)] = dict(tau=float(tau), mean_obs=float(np.mean(obs_l)),
                                                 mean_p=float(np.mean(p_l)), rejected=int(rej))

# ------------------------------------------- 2. off>0 artifact + null cell geometry
say()
say("## 2. is my null's geometry comparable to the observed cells? (off>0 drops a stub)")
ln = runs_of(q)
for off in (0, 50, 147, 293):
    lab = make_blocks(N, ln, off)
    v, k, n0, nn = icc(aR, lab, 30)
    say("   off=%3d -> k=%d  n0=%.1f  n=%d  ICC=%+.5f   (observed: k=66 n0=293.7 n=19404)"
        % (off, k, n0, nn, v))
    OUT.setdefault("geometry", {})[str(off)] = dict(k=k, n0=n0, n=nn, icc=v)
# fixed-offset variant: shuffle run order only, no stub
rng2 = np.random.default_rng(778)
nb0 = np.array([icc(aR, make_blocks(N, rng2.permutation(ln), 0), 30)[0] for _ in range(400)])
obs = icc(aR, q, 30)[0]
say("   null with off=0 only (no stub, B=400): mu=%+.5f p95=%+.5f  p=%.3f  [obs %+.5f]"
    % (nb0.mean(), np.percentile(nb0, 95), float((nb0 >= obs).mean()), obs))
OUT["null_off0"] = dict(mean=float(nb0.mean()), p95=float(np.percentile(nb0, 95)),
                        p=float((nb0 >= obs).mean()), obs=float(obs))

# ------------------------------------------- 3. confirm the ONE survivor: 1[TIME]
say()
say("## 3. the only quantity that BEAT the block null: 1[exit=TIME] (a MAX_HOLD=288 artifact)")
tm = (d["exr"] == "TIME").astype(float)
o = icc_vs_blocks(tm, q, 30, 1000, 779)
say("   ICC_q(1[TIME]) = %+.5f  blk_mu %+.5f  blk_p95 %+.5f  p_blk %.4f  (B=1000)"
    % (o["obs"], o["blk_mean"], o["blk_p95"], o["p_blk"]))
say("   Bonferroni over the ~44 ICC tests run in rf127a/b/c: alpha = %.5f" % (0.05 / 44))
qn = q % 4
say("   calendar-quarter-of-year timeout rate (is it a season?):")
for i in range(4):
    m = qn == i
    say("     Q%d: n=%5d  P(TIME)=%.4f" % (i + 1, m.sum(), tm[m].mean()))
say("   month-of-year timeout rate:")
import datetime as _dt
mo = np.array([_dt.datetime.fromtimestamp(int(t), tz=_dt.timezone.utc).month for t in d["et"]])
say("     " + "  ".join("%02d:%.3f" % (m, tm[mo == m].mean()) for m in range(1, 13)))
OUT["TIME_survivor"] = dict(o, bonf_alpha=0.05 / 44,
                            by_qofyear=[float(tm[qn == i].mean()) for i in range(4)],
                            by_month=[float(tm[mo == m].mean()) for m in range(1, 13)])

json.dump(OUT, open(os.path.join(ROOT, "data", "rf127d_selfcheck.json"), "w"),
          indent=1, default=float)
open(os.path.join(ROOT, "data", "rf127d_log.txt"), "w", encoding="utf-8").write("\n".join(L))
print("\n[written] data/rf127d_selfcheck.json + rf127d_log.txt")
