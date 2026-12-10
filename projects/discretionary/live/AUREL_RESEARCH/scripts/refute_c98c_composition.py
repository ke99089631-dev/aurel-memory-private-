# REFUTE c98 / part C: the kill shot. Decompose d_R(Q3/H) into exit-composition vs
# within-stratum terms, and isolate what makes blk0 carry 32x the TIME-exit rate.
# READ-ONLY. Existing cache only. No new scan, no MT5, no orders, no production writes.
import json, os, csv, math
import numpy as np

RES = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(RES, "data", "refute_c98c_composition_result.md")
OUTJ = os.path.join(RES, "data", "refute_c98c_composition.json")

d = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
FROZEN = d["frozen"]
rows = []
for t in d["trades"]:
    m = t.get("mfe") or []; a = t.get("mae") or []
    if not m or not a:
        continue
    rows.append((t["entry_time"], t["year"], t["jh"], t["risk"], max(m), max(a),
                 t["exit_reason"], t["hold"], len(m)))
et = np.array([r[0] for r in rows], float); yr = np.array([r[1] for r in rows], int)
jh = np.array([r[2] for r in rows], int); risk = np.array([r[3] for r in rows], float)
mfeR = np.array([r[4] for r in rows], float); maeR = np.array([r[5] for r in rows], float)
er = np.array([r[6] for r in rows]); hold = np.array([r[7] for r in rows], float)
nbar = np.array([r[8] for r in rows], int)

kn, lc = [], []
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            kn.append(float(row["known"])); lc.append(math.exp(float(row["lc"])))
        except Exception:
            pass
kn = np.asarray(kn, float); lc = np.asarray(lc, float)
o = np.argsort(kn); kn, lc = kn[o], lc[o]
pos = np.searchsorted(kn, et, side="right") - 1
price = np.where(pos >= 0, lc[np.clip(pos, 0, None)], np.nan)
keep = np.isfinite(price) & (price > 0) & (risk > 0)
et, yr, jh, risk, mfeR, maeR, er, hold, nbar, price = [
    x[keep] for x in (et, yr, jh, risk, mfeR, maeR, er, hold, nbar, price)]
N = len(et)
relw = risk / price * 1e4
mfe_bp = mfeR * relw
utc_day = (et // 86400).astype(np.int64)
dcode = np.unique(utc_day, return_inverse=True)[1]; nD = dcode.max() + 1
jb = np.where(jh < 8, 0, np.where(jh < 14, 1, np.where(jh < 20, 2, 3)))
G0, G1 = jb == 0, jb == 1
dow = ((et // 86400 + 4) % 7).astype(int)   # 1970-01-01 = Thursday -> 0=Mon

def diff_se(v, g1, g2):
    n1, n2 = int(g1.sum()), int(g2.sum())
    if n1 < 20 or n2 < 20:
        return float("nan"), float("nan"), n1, n2
    m1, m2 = v[g1].mean(), v[g2].mean()
    psi = np.zeros(N); psi[g1] = (v[g1] - m1) / n1; psi[g2] -= (v[g2] - m2) / n2
    s = np.bincount(dcode, weights=psi, minlength=nD)
    return float(m1 - m2), float(math.sqrt((s * s).sum())), n1, n2

L = []; w = L.append
w("# REFUTE c98 part C — 生き残り Q3/H の R 側は「出口構成」か")
w("")
w(f"N = {N}・frozen = {FROZEN}・MAX_HOLD = **{FROZEN['MAX_HOLD']}** 本（M5 ⇒ 24 時間）")
w("")

# ---------- 1. exit composition decomposition of d_R ----------
w("## 1. d_R の出口構成分解（恒等式）")
w("")
w("E[mfe|blk] = Σ_e p(e|blk)·E[mfe|blk,e] ⇒ d = Σ_e Δp_e·Ē_e + Σ_e p̄_e·ΔE_e")
w("（第1項 = **構成**・第2項 = **層内**）")
w("")
EX = ["SL", "TP", "TIME"]
for unit, vv in (("U_R", mfeR), ("U_bp", mfe_bp)):
    w(f"### {unit}")
    w("")
    w("| 出口 | p(e\\|blk0) | p(e\\|blk1) | Δp | E[\\|blk0,e] | E[\\|blk1,e] | Δp·Ē | p̄·ΔE |")
    w("|---|---|---|---|---|---|---|---|")
    comp = inner = 0.0
    det = {}
    for e in EX:
        me = er == e
        p0 = float((me & G0).sum() / G0.sum()); p1 = float((me & G1).sum() / G1.sum())
        n0e, n1e = int((me & G0).sum()), int((me & G1).sum())
        E0 = float(vv[me & G0].mean()) if n0e else float("nan")
        E1 = float(vv[me & G1].mean()) if n1e else float("nan")
        Eb = np.nanmean([E0, E1]); pb = (p0 + p1) / 2
        c_ = (p0 - p1) * Eb
        i_ = pb * ((E0 - E1) if (n0e and n1e) else 0.0)
        comp += c_; inner += i_
        det[f"{unit}|{e}"] = dict(p0=p0, p1=p1, E0=E0, E1=E1, n0=n0e, n1=n1e, comp=c_, inner=i_)
        w(f"| {e} | {p0:.4f} | {p1:.4f} | **{p0-p1:+.4f}** | {E0:.4f} | {E1:.4f} | **{c_:+.4f}** | {i_:+.4f} |")
    dtot = float(vv[G0].mean() - vv[G1].mean())
    w("")
    w(f"**合計: d({unit}) = {dtot:+.4f} = 構成 {comp:+.4f} + 層内 {inner:+.4f}** "
      f"（構成シェア **{comp/dtot*100:+.1f}%**・残差 {dtot-comp-inner:+.2e}）")
    w("")

# ---------- 2. drop TIME: does the flip exist among resolved trades? ----------
w("## 2. TIME 本（MAX_HOLD 打切り）を落とすと反転は残るか")
w("")
res_m = er != "TIME"
w("| 標本 | n1/n2 | d_R | \\|d\\|/2SE | d_bp | \\|d\\|/2SE | 反転 | hard |")
w("|---|---|---|---|---|---|---|---|")
out2 = {}
for nm, msk in (("全本（c98 の Q3）", np.ones(N, bool)), ("SL+TP のみ（TIME 除外）", res_m)):
    dR, sR, n1, n2 = diff_se(mfeR, G0 & msk, G1 & msk)
    dB, sB, _, _ = diff_se(mfe_bp, G0 & msk, G1 & msk)
    fl = np.sign(dR) != np.sign(dB)
    hard = bool(fl and abs(dR) > 2 * sR and abs(dB) > 2 * sB)
    out2[nm] = dict(dR=dR, sR=sR, dB=dB, sB=sB, flip=bool(fl), hard=hard, n1=n1, n2=n2)
    w(f"| {nm} | {n1}/{n2} | {dR:+.4f} | {abs(dR)/(2*sR):.2f} | {dB:+.4f} | {abs(dB)/(2*sB):.2f} | "
      f"{'FLIP' if fl else '**一致**'} | {'**yes**' if hard else '**NO**'} |")
w("")

# ---------- 3. where does blk0's TIME rate come from? ----------
w("## 3. blk0 の TIME 率 32 倍はどこから来るか（JST 時刻別・曜日別）")
w("")
w("| JST 時 | n | TIME 率 | 平均 hold | 平均 path 本数 |")
w("|---|---|---|---|---|")
for h in range(24):
    g = jh == h
    if g.sum() < 20:
        continue
    w(f"| {h} | {int(g.sum())} | **{(er[g]=='TIME').mean():.4f}** | {hold[g].mean():.1f} | {nbar[g].mean():.1f} |")
w("")
w("| 曜日(0=Mon) | n | blk0 n | blk0 TIME 率 | blk1 n | blk1 TIME 率 |")
w("|---|---|---|---|---|---|")
for k in range(7):
    g = dow == k
    a, b = g & G0, g & G1
    if g.sum() < 20:
        continue
    w(f"| {k} | {int(g.sum())} | {int(a.sum())} | {(er[a]=='TIME').mean() if a.sum() else float('nan'):.4f} | "
      f"{int(b.sum())} | {(er[b]=='TIME').mean() if b.sum() else float('nan'):.4f} |")
w("")
w("| ブロック | n | TIME 率 | 平均 hold | hold=MAX の率 | 平均 mfe_R(TIME) | 平均 mfe_R(SL) | 平均 mfe_R(TP) |")
w("|---|---|---|---|---|---|---|---|")
for nm, g in (("blk0 0-7h", G0), ("blk1 8-13h", G1), ("blk2 14-19h", jb == 2), ("blk3 20-23h", jb == 3)):
    tm = (er == "TIME") & g
    w(f"| {nm} | {int(g.sum())} | {(er[g]=='TIME').mean():.4f} | {hold[g].mean():.1f} | "
      f"{(hold[g]>=FROZEN['MAX_HOLD']-1).mean():.4f} | {mfeR[tm].mean() if tm.sum() else float('nan'):.4f} | "
      f"{mfeR[(er=='SL')&g].mean():.4f} | {mfeR[(er=='TP')&g].mean():.4f} |")
w("")

# ---------- 4. TIME-rate stability by year + flip without TIME, per year ----------
w("## 4. TIME 非対称と反転の年次安定性")
w("")
w("| 年 | blk0 TIME 率 | blk1 TIME 率 | 全本 反転 | TIME 除外 反転 |")
w("|---|---|---|---|---|")
nf_all = nf_res = nyy = 0
for y in np.unique(yr):
    s = yr == y
    a, b = G0 & s, G1 & s
    if a.sum() < 20 or b.sum() < 20:
        continue
    nyy += 1
    dR1 = mfeR[a].mean() - mfeR[b].mean(); dB1 = mfe_bp[a].mean() - mfe_bp[b].mean()
    ar, br = a & res_m, b & res_m
    dR2 = mfeR[ar].mean() - mfeR[br].mean(); dB2 = mfe_bp[ar].mean() - mfe_bp[br].mean()
    f1 = np.sign(dR1) != np.sign(dB1); f2 = np.sign(dR2) != np.sign(dB2)
    nf_all += f1; nf_res += f2
    w(f"| {y} | {(er[a]=='TIME').mean():.4f} | {(er[b]=='TIME').mean():.4f} | "
      f"{'FLIP' if f1 else '-'} | {'FLIP' if f2 else '-'} |")
w("")
w(f"**反転年: 全本 {nf_all}/{nyy} → TIME 除外 {nf_res}/{nyy}**")
w("")

json.dump(dict(N=N, frozen=FROZEN, decomp=det, out2=out2,
               time_rate={"blk%d" % b: float((er[(jb == b)] == "TIME").mean()) for b in range(4)},
               hold_mean={"blk%d" % b: float(hold[jb == b].mean()) for b in range(4)},
               nflip_all=int(nf_all), nflip_resolved=int(nf_res), nyears=int(nyy)),
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
