# -*- coding: utf-8 -*-
"""rf129d: C1 showed a pure sine beats s-hat. So MEASURE the type-I error of the
exhaustive-circular-shift test, then re-run the honest test.

Surrogate = AAFT (amplitude-adjusted Fourier transform) of the weight series:
identical marginal distribution, (near) identical power spectrum / autocorrelation,
and ZERO relation to R. Any calibrated test must reject these at ~5%."""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf129_common import (load, windows, w_from_s, s_index, allshift_var, cell,
                          save, KS, BURNIN)

T0 = time.time(); L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

d = load(); n = d["n"]; R = d["R"]; a = np.abs(R); risk = d["risk"]
wins = windows(d["year"], n)
w_hat = {K: w_from_s(s_index(a, K)) for K in KS}
w_p2 = {K: w_from_s(s_index(risk, K)) for K in KS}
res = {}


def aaft(x, rng):
    """Amplitude-adjusted FT surrogate: same marginal (exactly), same spectrum (approx.)."""
    m = len(x)
    g = np.sort(rng.standard_normal(m))
    ranks = np.argsort(np.argsort(x))
    y = g[ranks]                      # gaussianised x
    F = np.fft.rfft(y)
    ph = rng.random(len(F)) * 2 * np.pi
    ph[0] = 0.0
    if m % 2 == 0:
        ph[-1] = 0.0
    ys = np.fft.irfft(np.abs(F) * np.exp(1j * ph), n=m)
    return np.sort(x)[np.argsort(np.argsort(ys))]   # remap onto x's marginal


def shift_p(w, r):
    v, null = allshift_var(w, r)
    m = len(r)
    return float((np.sum(null <= v) + 1) / m), v, float(null.mean())


B = 400
rng = np.random.default_rng(20261222)
p(f"[D1] type-I error of c129's exhaustive-shift test. {B} AAFT surrogates per cell.")
p("     Surrogates carry NO information about R, so a calibrated test rejects 5% of them.")
d1 = {}
for nm, wsrc in (("s_hat", w_hat), ("trailing_risk_P2", w_p2)):
    for K in (25, 250):
        for wn in ("IS_2010_17", "OOS_2018_26", "recent_2022_26"):
            mask = wins[wn]; r = R[mask]; w = wsrc[K][mask]
            ps = np.empty(B); al = np.empty(B)
            for b in range(B):
                ws = aaft(w, rng)
                pb, vb, nmn = shift_p(ws, r)
                ps[b] = pb; al[b] = 100 * (1 - vb / nmn)
            pobs, vobs, nmnobs = shift_p(w, r)
            alobs = 100 * (1 - vobs / nmnobs)
            key = f"{nm}_K{K}_{wn}"
            honest = float((np.sum(al >= alobs) + 1) / (B + 1))
            d1[key] = {"typeI_at_05": float(np.mean(ps <= 0.05)),
                       "typeI_at_01": float(np.mean(ps <= 0.01)),
                       "surrogate_align_pct_mean": float(al.mean()),
                       "surrogate_align_pct_p95": float(np.percentile(al, 95)),
                       "observed_align_pct": alobs,
                       "shift_p_c129": pobs,
                       "honest_p_vs_surrogates": honest}
            p(f"   {nm:16s} K{K:<4d} {wn:14s}: shift-p(c129)={pobs:.4f}  "
              f"TYPE-I@0.05={100*np.mean(ps<=0.05):5.1f}%  @0.01={100*np.mean(ps<=0.01):5.1f}%  "
              f"| obs {alobs:+.2f}% vs surrogate mean {al.mean():+.2f}% p95 {np.percentile(al,95):+.2f}%  "
              f"=> HONEST p={honest:.4f}")
res["D1_typeI_and_honest_p"] = d1

# deterministic sine, same treatment, as the anchor
t = np.arange(n, dtype=float) / n
wsin = np.clip(1.0 + 0.45 * np.sin(2 * np.pi * 3 * t), 0.25, 4.0); wsin[:BURNIN] = 1.0
mask = wins["OOS_2018_26"]; r = R[mask]; w = wsin[mask]
pobs, vobs, nmn = shift_p(w, r); alobs = 100 * (1 - vobs / nmn)
al = np.empty(200)
for b in range(200):
    ws = aaft(w, rng); _, vb, nb = shift_p(ws, r); al[b] = 100 * (1 - vb / nb)
hp = float((np.sum(al >= alobs) + 1) / 201)
p(f"   {'sine_3cyc(no info)':16s} ---- OOS_2018_26: shift-p(c129)={pobs:.4f}  "
  f"| obs {alobs:+.2f}% vs surrogate mean {al.mean():+.2f}%  => HONEST p={hp:.4f}")
res["D1_sine_anchor"] = {"shift_p": pobs, "align_pct": alobs, "honest_p": hp,
                         "surrogate_mean": float(al.mean())}

# ---------- D2: effective number of independent shifts ----------
p("\n[D2] why the shift null fails: a smooth w has far fewer independent phases than m-1.")
for nm, wsrc in (("s_hat_K25", w_hat[25]), ("s_hat_K250", w_hat[250]), ("trailing_risk_K250", w_p2[250])):
    mask = wins["OOS_2018_26"]; w = wsrc[mask]; m = len(w)
    wc = w - w.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(wc)) ** 2, n=m)[:m // 2] / (wc @ wc)
    tau = 1 + 2 * np.sum(np.clip(ac[1:], 0, None))     # integrated autocorrelation time
    p(f"   {nm:20s} integrated autocorr time = {tau:8.1f} trades  "
      f"-> effective independent shifts ~ {m/tau:6.1f} (nominal m-1 = {m-1})")
    res.setdefault("D2_effective_shifts", {})[nm] = {"tau": float(tau), "eff_shifts": float(m / tau),
                                                     "nominal": int(m - 1)}

# ---------- D3: does ANYTHING survive the honest test? ----------
p("\n[D3] honest p (AAFT surrogates) across the full 12-cell table, s_hat:")
d3 = {}
B2 = 300
for wn in wins:
    row = []
    for K in KS:
        mask = wins[wn]; r = R[mask]; w = w_hat[K][mask]
        _, vobs, nmn = shift_p(w, r); alobs = 100 * (1 - vobs / nmn)
        al = np.empty(B2)
        for b in range(B2):
            ws = aaft(w, rng); _, vb, nb = shift_p(ws, r); al[b] = 100 * (1 - vb / nb)
        hp = float((np.sum(al >= alobs) + 1) / (B2 + 1))
        d3[f"{wn}_K{K}"] = {"align_pct": alobs, "honest_p": hp, "surr_mean": float(al.mean())}
        row.append(f"K{K}: {alobs:+.2f}% honest-p={hp:.4f}")
    p(f"   {wn:16s} " + " | ".join(row))
res["D3_honest_table"] = d3
nsig = sum(1 for v in d3.values() if v["honest_p"] <= 0.05)
p(f"   cells with honest p <= 0.05: {nsig}/12   (c129 reported 9/12 at p <= 0.023)")
res["D3_n_sig_honest"] = nsig

res["meta"] = {"runtime_sec": round(time.time() - T0, 1)}
save(res, "rf129d_typeI_honest", L)
p(f"[done] {res['meta']['runtime_sec']}s")
