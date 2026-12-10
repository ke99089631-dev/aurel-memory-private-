# REFUTE c98 / part D: integrity of `jh`, and the clean (pre-entry-observable) version of
# the composition attack -- drop Friday, which needs no conditioning on exit_reason.
# Also robustness of the H98-B pre-test to the JST-6 market-break outlier.
# READ-ONLY. Existing cache/npz only. No new scan, no MT5, no orders, no production writes.
import json, os, csv, math
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RES, "data", "refute_c98d_friday_result.md")

d = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
FR = d["frozen"]
rows = [(t["entry_time"], t["year"], t["jh"], t["risk"], max(t["mfe"]), t["exit_reason"], t["hold"])
        for t in d["trades"] if (t.get("mfe") and t.get("mae"))]
et = np.array([r[0] for r in rows], float); yr = np.array([r[1] for r in rows], int)
jh = np.array([r[2] for r in rows], int); risk = np.array([r[3] for r in rows], float)
mfeR = np.array([r[4] for r in rows], float); er = np.array([r[5] for r in rows])
hold = np.array([r[6] for r in rows], float)

kn, lc = [], []
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            kn.append(float(row["known"])); lc.append(math.exp(float(row["lc"])))
        except Exception:
            pass
kn = np.asarray(kn); lc = np.asarray(lc)
o = np.argsort(kn); kn, lc = kn[o], lc[o]
pos = np.searchsorted(kn, et, side="right") - 1
price = np.where(pos >= 0, lc[np.clip(pos, 0, None)], np.nan)
keep = np.isfinite(price) & (price > 0) & (risk > 0)
et, yr, jh, risk, mfeR, er, hold, price = [x[keep] for x in (et, yr, jh, risk, mfeR, er, hold, price)]
N = len(et)
relw = risk / price * 1e4; mfe_bp = mfeR * relw
dcode = np.unique((et // 86400).astype(np.int64), return_inverse=True)[1]; nD = dcode.max() + 1
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
G0, G1 = jb == 0, jb == 1

L = []; w = L.append
w("# REFUTE c98 part D — `jh` の整合性と、出口に条件付けない版の構成攻撃")
w("")

# ---------- 1. integrity: does cached jh equal JST hour of entry_time? ----------
jh_calc = (((et + 9 * 3600) // 3600) % 24).astype(int)
agree = float((jh_calc == jh).mean())
w(f"## 1. `jh` の整合性: cache の `jh` vs entry_time から再計算した JST 時 ⇒ 一致率 **{agree:.6f}**")
if agree < 1.0:
    bad = np.where(jh_calc != jh)[0][:5]
    w("")
    w("不一致の例: " + "・".join(f"jh {jh[i]} vs {jh_calc[i]}" for i in bad))
w("")

# ---------- 2. weekday structure, correctly labelled ----------
# 1970-01-01 = Thursday. (days+3)%7 with 0=Mon.
dow = ((et // 86400 + 3) % 7).astype(int)
NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
w("## 2. 曜日（UTC・正しいラベル。part C の表は 0=Sun ずれでした）")
w("")
w("| UTC 曜日 | n | blk0 n | blk0 TIME 率 | blk1 n | blk1 TIME 率 |")
w("|---|---|---|---|---|---|")
for k in range(7):
    g = dow == k
    if g.sum() == 0:
        continue
    a, b = g & G0, g & G1
    w(f"| {NAMES[k]} | {int(g.sum())} | {int(a.sum())} | {(er[a]=='TIME').mean() if a.sum() else float('nan'):.4f} | "
      f"{int(b.sum())} | {(er[b]=='TIME').mean() if b.sum() else float('nan'):.4f} |")
w("")

def diff_se(v, g1, g2):
    n1, n2 = int(g1.sum()), int(g2.sum())
    if n1 < 20 or n2 < 20:
        return float("nan"), float("nan"), n1, n2
    m1, m2 = v[g1].mean(), v[g2].mean()
    psi = np.zeros(N); psi[g1] = (v[g1] - m1) / n1; psi[g2] -= (v[g2] - m2) / n2
    s = np.bincount(dcode, weights=psi, minlength=nD)
    return float(m1 - m2), float(math.sqrt((s * s).sum())), n1, n2

# ---------- 3. the clean attack: drop Friday (known at entry, no post-treatment conditioning) ----------
w("## 3. **入口時点で既知**の除外で殴る（出口に条件付けない＝competing-risks の罠を踏まない）")
w("")
fri = dow == 4
w("| 標本 | n1/n2 | blk0 TIME 率 | d_R | \\|d\\|/2SE | d_bp | \\|d\\|/2SE | 反転 | hard |")
w("|---|---|---|---|---|---|---|---|---|")
out = {}
for nm, msk in (("全本（c98 の Q3）", np.ones(N, bool)),
                ("**金曜を除外**", ~fri),
                ("金曜のみ", fri),
                ("金曜除外 ＋ TIME 除外", (~fri) & (er != "TIME"))):
    a, b = G0 & msk, G1 & msk
    dR, sR, n1, n2 = diff_se(mfeR, a, b)
    dB, sB, _, _ = diff_se(mfe_bp, a, b)
    if not np.isfinite(dR):
        w(f"| {nm} | {n1}/{n2} | - | n<20 | | | | | |"); continue
    fl = np.sign(dR) != np.sign(dB)
    hard = bool(fl and abs(dR) > 2 * sR and abs(dB) > 2 * sB)
    out[nm] = dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl), hard=hard, n1=n1, n2=n2)
    w(f"| {nm} | {n1}/{n2} | {(er[a]=='TIME').mean():.4f} | {dR:+.4f} | {abs(dR)/(2*sR):.2f} | "
      f"{dB:+.4f} | {abs(dB)/(2*sB):.2f} | {'FLIP' if fl else '**一致**'} | {'**yes**' if hard else '**NO**'} |")
w("")
# how much of d_R does Friday carry?
pf0 = float((fri & G0).sum() / G0.sum()); pf1 = float((fri & G1).sum() / G1.sum())
dR_all = mfeR[G0].mean() - mfeR[G1].mean()
dR_nf = mfeR[G0 & ~fri].mean() - mfeR[G1 & ~fri].mean()
w(f"金曜は blk0 の **{pf0*100:.1f}%**・blk1 の {pf1*100:.1f}%。"
  f"金曜を落とすと d_R は {dR_all:+.4f} → {dR_nf:+.4f}（**{(1-dR_nf/dR_all)*100:.1f}% が金曜由来**）")
w("")

# ---------- 4. H98-B pre-test robustness (drop the JST-6 market-break outlier) ----------
w("## 4. H98-B 先回り検定の頑健性（JST 6 時は市場休止で m5 レンジ 1.28 bp の外れ値）")
w("")
z = np.load(os.path.join(RES, "data", "macro", "XAU_m5_ohlc.npz"))
ts, hi, lo, cl = z["ts"], z["high"], z["low"], z["close"]
ok = np.isfinite(hi) & np.isfinite(lo) & np.isfinite(cl) & (cl > 0)
ts, hi, lo, cl = ts[ok], hi[ok], lo[ok], cl[ok]
jhm = (((ts + 9 * 3600) // 3600) % 24).astype(int)
rng_bp = (hi - lo) / cl * 1e4
nbars = np.array([int((jhm == h).sum()) for h in range(24)])
prof_rng = np.array([rng_bp[jhm == h].mean() for h in range(24)])
prof_relw = np.array([np.median(relw[jh == h]) for h in range(24)])
blk_of = np.where(np.arange(24) < 8, 0, np.where(np.arange(24) < 14, 1, np.where(np.arange(24) < 20, 2, 3)))
w(f"m5 本数の時刻分布（休止の確認）: 最小 {nbars.min()} @ JST {int(np.argmin(nbars))}・中位 {int(np.median(nbars))}")
w("")
w("| 標本 | 時刻数 | 傾き β | R² | 残差 blk0−blk1 | t |")
w("|---|---|---|---|---|---|")
for nm, sel in (("全 24 時刻", np.ones(24, bool)),
                ("JST 6 を除外", np.arange(24) != 6),
                ("JST 6,7 を除外", (np.arange(24) != 6) & (np.arange(24) != 7))):
    x = np.log(prof_rng[sel]); y = np.log(prof_relw[sel])
    A = np.vstack([np.ones(sel.sum()), x]).T
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ beta
    r2 = 1 - res.var() / y.var()
    b_ = blk_of[sel]
    r0, r1 = res[b_ == 0].mean(), res[b_ == 1].mean()
    n0, n1 = int((b_ == 0).sum()), int((b_ == 1).sum())
    s = res.std(ddof=2)
    t = (r0 - r1) / (s * math.sqrt(1 / n0 + 1 / n1))
    w(f"| {nm} | {sel.sum()} | {beta[1]:+.4f} | {r2:.4f} | {r0-r1:+.4f} | **{t:+.2f}** |")
w("")
w("傾き β は 1 から遠い（relw はボラの約 0.1 乗でしか動かない）⇒ 「壁幅はボラに比例している」は**比例では無い**。")
w("")
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
