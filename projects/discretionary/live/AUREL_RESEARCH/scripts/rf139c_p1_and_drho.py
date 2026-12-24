# -*- coding: utf-8 -*-
"""
rf139c — 標的 2: c139 §4-c「P1 PASS（9/12）＝ MDE80 は n^(-1/2) で外挿できる」と
         §4-f/方法論 464「比較は MDE をちょうど 2 倍にする」
AURELIAN 反証レーン rf139 / 2026-12-24 / 読取のみ

C1 ★P1 の合否規則そのものが検出力校正されていない（c139 は P2 でチャネルを校正したが、
   P1 の「12 セル中 9」という閾値は一度も校正していない）。
   (i) β=0.5（べき乗則が真）と (ii) β=0（MDE は n に依存しない＝自明な帰無）の 2 世界で、
   c139 の規則（HIT = 予測/実測 ∈ [0.75,1.333]・P1a か P1b の**どちらかで可**）の合格率を測る。
   雑音は c139 §7 の自己申告 ±10% を使う。
C2 境界脆弱性: 実測 12 セルの比を ±10% で揺らし、HIT 数の分布と P(>=9) を出す。
C3 指数の推定: ratio = (n_ref/n)^(0.5-β) ⇒ β を各セルで推定。β<0.5 なら H185
   （事前固定に MDE80 = MDE_ref*sqrt(n_ref/n) と書く）は**系統的に楽観側**。
C4 「比較 = 2 倍」の分解: sd(Δρ) = sd(ρ_IS − ρ_OOS) = sqrt(2)*sd(ρ_half) = 2*sd(ρ_full)。
   ＝ 2 倍のうち sqrt(2) は**標本を半分にした分**、残り sqrt(2) が**差を取った分**。
   実データ（gap, hold）＋ レーン標準の clock ビン内帰無で数値確認する。
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rf137_common import DATA, LANES, spearman, rankdata, clockbins
from rf138_common import load_full, make_byday, derive

T0 = time.time()
FREEZE = "2026-12-24 12:30:00"
RNG = np.random.default_rng(1390003)
LO, HI = 0.75, 1.0 / 0.75          # c139 の HIT 窓 [0.75, 1.333]

# c139_power_map.json の実測（n は c139 が使った定義: CH-prop のみ n_det、他は n_trades / n_days）
SUB = {
    "M5-full": dict(n_trades=584, n_days=71, n_det=792),
    "M5-IS":   dict(n_trades=300, n_days=36, n_det=400),
    "M5-OOS":  dict(n_trades=284, n_days=35, n_det=392),
    "M15-full": dict(n_trades=186, n_days=39, n_det=305),
}
RATIOS = {   # (ratio_a = n_trades 版, ratio_b = n_days 版)  None = 未到達
    ("M5-IS", "CH-rho"): (1.0392680614957834, 1.0460674983815463),
    ("M5-IS", "CH-muR"): (1.076649950982508, 1.083693959800819),
    ("M5-IS", "CH-medHold"): (1.3495678973811849, 1.3583974785847945),
    ("M5-IS", "CH-prop"): (1.1042900767872579, 1.102119022717762),
    ("M5-OOS", "CH-rho"): (1.0494686743303523, 1.0423591389945188),
    ("M5-OOS", "CH-muR"): (None, None),
    ("M5-OOS", "CH-medHold"): (0.7558534712246374, 0.7507330068469722),
    ("M5-OOS", "CH-prop"): (0.9949874371066199, 0.9969954864491615),
    ("M15-full", "CH-rho"): (1.0488005343610451, 0.7986193329154041),
    ("M15-full", "CH-muR"): (1.4163340884959217, 1.0784813202150596),
    ("M15-full", "CH-medHold"): (2.838941362225373, 2.1617394181321905),
    ("M15-full", "CH-prop"): (0.9952978107812234, 0.8333688218865166),
}
CHANNELS = ("CH-rho", "CH-muR", "CH-medHold", "CH-prop")
TARGETS = ("M5-IS", "M5-OOS", "M15-full")


def nkey(ch, which):
    if ch == "CH-prop":
        return "n_det"
    return "n_trades" if which == "a" else "n_days"


def hit_prob_mc(beta, sigma, M, rng, pass_line=9):
    """β を真の指数として c139 の規則の合格率を MC で測る。
    予測 = MDE_ref*(n_ref/n)^0.5、真の実測 = MDE_ref*(n_ref/n)^beta （+ 乗法雑音 sigma）。
    HIT = ratio_a か ratio_b のどちらかが [0.75,1.333]。"""
    hits_dist = np.zeros(13, int)
    pass_cnt = 0
    for _ in range(M):
        h = 0
        for sub in TARGETS:
            for ch in CHANNELS:
                if RATIOS[(sub, ch)][0] is None:     # 未到達セルは c139 と同じく MISS 固定
                    continue
                ok = False
                for which in ("a", "b"):
                    k = nkey(ch, which)
                    r = SUB["M5-full"][k] / SUB[sub][k]
                    # 予測/実測 = r^0.5 / (r^beta * exp(eps))  ;  eps ~ N(0, sigma)
                    ratio = r ** (0.5 - beta) * np.exp(rng.normal(0, sigma))
                    if LO <= ratio <= HI:
                        ok = True
                h += int(ok)
        hits_dist[h] += 1
        pass_cnt += int(h >= pass_line)
    return pass_cnt / M, hits_dist / M


def main():
    out = {}

    # ---------- C1: P1 合否規則の検出力校正 ----------
    c1 = {}
    for sigma in (0.05, 0.10, 0.15):
        row = {}
        for beta, name in ((0.5, "beta0.5_powerlaw_TRUE"), (0.0, "beta0_no_scaling_NULL"),
                           (0.25, "beta0.25_half_scaling"), (0.4, "beta0.4")):
            p, dist = hit_prob_mc(beta, sigma, 20000, RNG)
            row[name] = dict(P_pass=p, mean_hits=float(np.dot(np.arange(13), dist)))
        c1[f"sigma{sigma}"] = row
        print(f"[{time.time()-T0:5.1f}s] C1 sigma={sigma}: " +
              " | ".join(f"{k.split('_')[0]} P(PASS)={v['P_pass']:.3f} E[hits]={v['mean_hits']:.2f}"
                         for k, v in row.items()), flush=True)
    out["C1_rule_calibration"] = c1

    # ---------- C2: 実測セルの境界脆弱性 ----------
    M = 50000
    cnt = np.zeros(13, int)
    for _ in range(M):
        h = 0
        for sub in TARGETS:
            for ch in CHANNELS:
                ra, rb = RATIOS[(sub, ch)]
                if ra is None:
                    continue
                e = np.exp(RNG.normal(0, 0.10))
                if (LO <= ra * e <= HI) or (LO <= rb * e <= HI):
                    h += 1
        cnt[h] += 1
    dist = cnt / M
    p_ge9 = float(dist[9:].sum())
    print(f"[{time.time()-T0:5.1f}s] C2 observed-cell perturbation (+-10%): "
          f"P(hits>=9)={p_ge9:.3f}  E[hits]={np.dot(np.arange(13),dist):.2f}  "
          f"dist7..11={[round(x,3) for x in dist[7:12]]}", flush=True)
    out["C2_boundary_fragility"] = dict(sigma=0.10, P_pass=p_ge9,
                                       mean_hits=float(np.dot(np.arange(13), dist)),
                                       dist={str(i): float(dist[i]) for i in range(13)})
    # 境界からの距離
    marg = {}
    for (sub, ch), (ra, rb) in RATIOS.items():
        if ra is None:
            continue
        best = min(abs(np.log(r) - np.log(LO)) if r < 1 else abs(np.log(HI) - np.log(r))
                   for r in (ra, rb))
        marg[f"{sub}/{ch}"] = dict(ratio_a=ra, ratio_b=rb, log_margin_to_boundary=float(best),
                                   pct_margin=float(np.exp(best) - 1.0))
    out["C2_margins"] = marg
    tight = sorted(marg.items(), key=lambda kv: kv[1]["pct_margin"])[:4]
    for k, v in tight:
        print(f"           margin {k:22s} = {v['pct_margin']*100:5.1f}%  (ratio {v['ratio_a']:.3f})",
              flush=True)

    # ---------- C3: 指数 β の推定 ----------
    betas = {}
    for sub in TARGETS:
        for ch in CHANNELS:
            ra, rb = RATIOS[(sub, ch)]
            if ra is None:
                continue
            k = nkey(ch, "a")
            r = SUB["M5-full"][k] / SUB[sub][k]
            betas[f"{sub}/{ch}"] = float(0.5 - np.log(ra) / np.log(r))
    vals = np.array(list(betas.values()))
    print(f"[{time.time()-T0:5.1f}s] C3 beta_hat (n_trades/n_det 版, 11 cells): "
          f"median={np.median(vals):.3f} mean={vals.mean():.3f} "
          f"[{vals.min():.3f},{vals.max():.3f}]  #(<0.5)={int((vals<0.5).sum())}/{len(vals)}",
          flush=True)
    # medHold を除いた（c139 が「外挿しない」と認めたチャネル）
    v2 = np.array([v for kk, v in betas.items() if "medHold" not in kk])
    print(f"           excl CH-medHold ({len(v2)} cells): median={np.median(v2):.3f} "
          f"mean={v2.mean():.3f} #(<0.5)={int((v2<0.5).sum())}/{len(v2)}", flush=True)
    # H185 の算術が将来の n でどれだけ楽観になるか
    nfut = {"n x2": 2.0, "n x4": 4.0, "n x10": 10.0}
    bmed = float(np.median(v2))
    opt = {k: float(v ** (0.5 - bmed)) for k, v in nfut.items()}
    print(f"           H185 understatement at beta={bmed:.3f}: " +
          " ".join(f"{k}: {v:.2f}x" for k, v in opt.items()), flush=True)
    out["C3_exponent"] = dict(beta_by_cell=betas, median_all=float(np.median(vals)),
                              median_excl_medHold=bmed,
                              h185_understatement=opt)

    # ---------- C4: 「比較 = 2 倍」の分解 ----------
    c4 = {}
    for lane, fn in LANES:
        S, ROWS = load_full(fn, freeze=FREEZE)
        D = derive(ROWS, make_byday(S))
        m = np.isfinite(D["GAP"]) & np.isfinite(D["HOLD"]) & np.isfinite(D["CLK"])
        x, y, clk, day = D["GAP"][m], D["HOLD"][m], D["CLK"][m], D["DAY"][m]
        days = sorted(set(day.tolist()))
        cut = (len(days) + 1) // 2
        isd = set(days[:cut])
        mIS = np.array([dd in isd for dd in day])
        n = int(m.sum())

        def null_sd(xx, yy, cc, B=4000):
            b = clockbins(cc, 8)
            gs = [np.where(b == bb)[0] for bb in np.unique(b)]
            o = np.empty(B)
            for i in range(B):
                yv = yy.copy()
                for idx in gs:
                    yv[idx] = yy[RNG.permutation(idx)]
                o[i] = spearman(xx, yv)
            return o

        nf = null_sd(x, y, clk)
        ni = null_sd(x[mIS], y[mIS], clk[mIS])
        no = null_sd(x[~mIS], y[~mIS], clk[~mIS])
        sd_f, sd_i, sd_o = nf.std(ddof=1), ni.std(ddof=1), no.std(ddof=1)
        sd_d = float(np.sqrt(sd_i ** 2 + sd_o ** 2))     # 独立半標本の差
        c4[lane] = dict(n=n, n_IS=int(mIS.sum()), n_OOS=int((~mIS).sum()),
                        sd_rho_full=float(sd_f), sd_rho_IS=float(sd_i), sd_rho_OOS=float(sd_o),
                        sd_dRho=sd_d,
                        ratio_half_over_full=float(((sd_i + sd_o) / 2) / sd_f),
                        ratio_dRho_over_half=float(sd_d / ((sd_i + sd_o) / 2)),
                        ratio_dRho_over_full=float(sd_d / sd_f),
                        sqrt2=float(np.sqrt(2)))
        print(f"[{time.time()-T0:5.1f}s] C4 {lane}: n={n} sd(rho_full)={sd_f:.4f} "
              f"sd(rho_half)={(sd_i+sd_o)/2:.4f} sd(dRho)={sd_d:.4f} | "
              f"half/full={c4[lane]['ratio_half_over_full']:.3f} "
              f"dRho/half={c4[lane]['ratio_dRho_over_half']:.3f} "
              f"dRho/full={c4[lane]['ratio_dRho_over_full']:.3f} (sqrt2={np.sqrt(2):.3f})",
              flush=True)
    out["C4_comparison_decomposition"] = c4

    path = os.path.join(DATA, "rf139c_p1_and_drho.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    print(f"[{time.time()-T0:5.1f}s] wrote {path}")


if __name__ == "__main__":
    main()
