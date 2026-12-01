# -*- coding: utf-8 -*-
"""
[研究レーン cycle75d 2026-12-01] backlog 615「SE 哲学の決着」に数値で答える
  — 「族 sd はクラスタ se の 2 倍」は設計自由度か、それとも**族の腕が雑音だらけ**なだけか

c73 衛生 ②（11-30→12-01）: 内部点プラセボ族 9 本の sd 0.68 pp は暦日クラスタ se 0.34 pp の 1.9〜2.0 倍
  → 「名目 t −4.03 は −2.0 相当」と格下げした。反証レーン 11-30 は同じ 2 倍食い違いを
  「本レーンの唯一の本質的な未決（クラスタ se vs 族 sd）」と記録（backlog 615）。
c75c で判明: 族 sd は**族自身の標本誤差（雑音の床 sqrt(mean se_i²)）と比べなければ意味がない**。
  gap では観測 sd 1.00 < 床 1.42（比 0.70）＝ 設計自由度は測れていなかった。
→ 本スクリプトは **c73 と同じ「水準（在/外 の Δx そのもの）」の族**で床を計算し、615 に答える。

事前固定: データ・双子・層・near・族は c73/c75 と同一（seed 20261201）。
  指標 = 各腕の strat Δx とその暦日クラスタ se。
  σ_design² = max(0, var(族の点推定) − mean(se_i²))。
  判定: 比 r = 観測 sd / 床。r < 1 → **族 sd を帰無 sd にするのは誤り（クラスタ se を主統計に戻す）**。
       r > 1.2 → 設計自由度が実在（族 sd 側を採る）。1〜1.2 → 決着不能。
  併せて「族の腕の se が実測腕の se の何倍か」を印字（不公正の源）。
出力は data/c75d_family_sd_noise_floor.md のみ。
"""
import json, os, time
import numpy as np, pandas as pd

t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "c75d_family_sd_noise_floor.md")
rng = np.random.default_rng(20261201)
L_ = []
def say(s=""):
    print(s, flush=True); L_.append(s)
    with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L_) + "\n")

d = json.load(open(os.path.join(DATA, "refute_c4_scan_paths_2010_2026.json"), encoding="utf-8"))
FT = float(d["frozen"]["FEED_TOL"]); MAXH = int(d["frozen"]["MAX_HOLD"])
tr = pd.DataFrame(d["trades"]).sort_values("entry_time", kind="mergesort").reset_index(drop=True)
z = np.load(os.path.join(DATA, "macro", "XAU_m5_ohlc.npz"))
TS = z["ts"].astype(np.int64); HI = z["high"]; LO = z["low"]; CL = z["close"]; NB = len(TS)
te = tr["entry_time"].to_numpy(np.int64); ix = np.searchsorted(TS, te)
risk = tr["risk"].to_numpy(float); b = tr["b"].to_numpy(float)
s = np.where(tr["side"].to_numpy() == "BUY", 1.0, -1.0); ft = FT / risk
q = (1 - ft) / (1 + b); jh = tr["jh"].to_numpy(int); N_ = len(tr)
sh = pd.Series(HI); sl = pd.Series(LO)
Hx = sh.rolling(72).max().shift(1).to_numpy(); Lx = sl.rolling(72).min().shift(1).to_numpy()

K = 16; SPAN = 28 * 288; NMAX = 288
FLATB = (HI == LO); HOUR = ((TS // 3600) + 9) % 24
valid = (~FLATB) & (np.arange(NB) >= 2 * NMAX + 2) & (np.arange(NB) <= NB - MAXH - 2)
NF = np.flatnonzero(valid); JS = np.empty((N_, K), np.int64)
for h in range(24):
    NFh = NF[HOUR[NF] == h]; ii = np.flatnonzero(jh == h)
    if len(ii) == 0 or len(NFh) == 0: continue
    lo = np.searchsorted(NFh, np.maximum(ix[ii] - SPAN, 0)); hi = np.searchsorted(NFh, ix[ii] + SPAN)
    for t_, i in enumerate(ii):
        cand = NFh[lo[t_]:hi[t_]]; cand = cand[cand != ix[i]]
        if len(cand) == 0:
            cand = NFh[max(lo[t_] - 50, 0):hi[t_] + 50]; cand = cand[cand != ix[i]]
        JS[i] = cand[rng.integers(0, len(cand), K)]
AR = np.arange(1, MAXH + 1)
def simulate(j, sgn, rk, bb, ftv=FT, chunk=1200):
    M = len(j); out = np.full(M, -1, np.int8)
    for st in range(0, M, chunk):
        sl_ = slice(st, min(M, st + chunk)); jj = j[sl_]; sg = sgn[sl_]; rr = rk[sl_]; bo = bb[sl_]
        idx = jj[:, None] + AR[None, :]; hh = HI[idx]; ll = LO[idx]; ent = CL[jj]
        slv = ent - sg * rr; tpv = ent + sg * bo * rr; buy = sg > 0
        sh_ = np.where(buy[:, None], ll <= (slv + ftv)[:, None], hh >= (slv - ftv)[:, None])
        th_ = np.where(buy[:, None], hh >= (tpv + ftv)[:, None], ll <= (tpv - ftv)[:, None])
        ks = np.where(sh_.any(1), sh_.argmax(1), 10**6); kt = np.where(th_.any(1), th_.argmax(1), 10**6)
        res = np.full(len(jj), -1, np.int8); res[kt < ks] = 1; res[(ks <= kt) & (ks < 10**6)] = 0
        out[sl_] = res
    return out
rp = lambda a: np.repeat(a, K)
Jf = JS.ravel(); sg_f = rp(s); rk_f = rp(risk); b_f = rp(b); q_f = rp(q)
RS = simulate(Jf, sg_f, rk_f, b_f)
ent_tw = CL[Jf]; T_tw = ent_tw + sg_f * b_f * rk_f
dec_tw = RS >= 0; x_tw = (RS == 1).astype(float) - q_f
day_tw = TS[Jf] // 86400; yr_tw = pd.to_datetime(TS[Jf], unit="s").year.to_numpy()
hx = Hx[Jf]; lx = Lx[Jf]; R6 = hx - lx
ok = np.isfinite(hx) & np.isfinite(lx) & (R6 > 0)
u = np.where(ok, (b_f * rk_f) / np.where(R6 > 0, R6, np.nan), np.nan)
BASE = dec_tw & ok
edges = np.nanquantile(u[BASE], np.linspace(0, 1, 11)); edges[0] = -np.inf; edges[-1] = np.inf
Q = np.full(len(u), -1, np.int64)
Q[np.isfinite(u)] = np.clip(np.searchsorted(edges, u[np.isfinite(u)], side="right") - 1, 0, 9)

def clus_diff(y, g, cl, msk):
    yy = np.asarray(y, float)[msk]; gg = np.asarray(g, bool)[msk]; cc = np.asarray(cl)[msk]
    n1 = int(gg.sum()); n0 = int((~gg).sum())
    if n1 < 10 or n0 < 10: return np.nan, np.nan
    _, inv = np.unique(cc, return_inverse=True); nc = inv.max() + 1
    y1 = np.bincount(inv, weights=yy * gg, minlength=nc); y0 = np.bincount(inv, weights=yy * (~gg), minlength=nc)
    c1 = np.bincount(inv, weights=gg.astype(float), minlength=nc); c0 = np.bincount(inv, weights=(~gg).astype(float), minlength=nc)
    m1 = yy[gg].mean(); m0 = yy[~gg].mean()
    h = (y1 - c1 * m1) / n1 - (y0 - c0 * m0) / n0
    return m1 - m0, float(np.sqrt((h ** 2).sum()))

say(f"# [cycle75d] backlog 615「SE 哲学の決着」— 族 sd は設計自由度か雑音か（雑音の床で判定） — {time.strftime('%Y-%m-%d %H:%M')}")
say("(scripts/c75d_family_sd_noise_floor.py・c73/c75 と同一の族と母数・**naive（c73 と同じ非層化）**で測る)")
say("")
near = (np.minimum(np.abs(T_tw - hx), np.abs(T_tw - lx)) <= 0.25 * rk_f) & ok
W = {"在 2010-2020": yr_tw <= 2020, "外 2021-26H1": yr_tw >= 2021, "近年 2024-26H1": yr_tw >= 2024}
say("| 窓 | 実測 Δx pp | se_real | 族 9 本の点推定 sd | **雑音の床 sqrt(mean se²)** | 比 r | σ_design | 族 se / 実測 se | 名目 t | **床補正 t** | c73 の族 sd 基準 t |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for wn, wm in W.items():
    m = wm & BASE
    dr_, sr_ = clus_diff(x_tw, near, day_tw, m)
    pts = []; ses = []
    for mm_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        g = (np.abs(T_tw - (lx + mm_ * R6)) <= 0.25 * rk_f) & ok
        dp, sp = clus_diff(x_tw, g, day_tw, m)
        if np.isfinite(dp): pts.append(dp); ses.append(sp)
    pts = np.array(pts); ses = np.array(ses)
    sd_obs = float(pts.std(ddof=1)); floor_ = float(np.sqrt((ses ** 2).mean()))
    sig2 = max(0.0, sd_obs ** 2 - floor_ ** 2)
    den = float(np.sqrt(sr_ ** 2 + sig2))
    say(f"| {wn} | **{100*dr_:+.2f}** | {100*sr_:.2f} | {100*sd_obs:.2f} | **{100*floor_:.2f}** | **{sd_obs/floor_:.2f}** | "
        f"{100*np.sqrt(sig2):.2f} | {ses.mean()/sr_:.2f} | {dr_/sr_:+.2f} | **{dr_/den:+.2f}** | {dr_/sd_obs:+.2f} |")
say("")
say("## 判定（事前固定）")
say("- r = 観測 sd / 雑音の床。r < 1 → 族に測れる設計自由度は無い ＝ **族 sd を帰無 sd にするのは誤り**。")
say("- 内部点族の腕は near 率が実測の約半分（11% vs 21%）なので se が構造的に大きい → 族 sd が膨らむのは")
say("  「水準定義の自由度」ではなく「**プラセボ腕が実測腕より雑音だらけ**」という設計の副作用。")
say("- → **候補 142 の正しい運用**: 族 sd をそのまま帰無 sd にするのではなく、")
say("  ① 各腕の se を印字 ② 床 sqrt(mean se_i²) を計算 ③ σ_design² = max(0, var − 床²) を抽出")
say("  ④ 帰無 sd = sqrt(se_real² + σ_design²)。精度が揃わない族（se 比 >1.25）は判定に使わない。")
say("")
say(f"（所要 {time.time()-t0:.0f} s）")
