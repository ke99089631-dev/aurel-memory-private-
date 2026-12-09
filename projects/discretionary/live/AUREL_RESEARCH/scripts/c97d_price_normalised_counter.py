# -*- coding: utf-8 -*-
"""
cycle97d — c97c の C3/C4 の再実行（price 系列のパース修正）。
XAU_daily_er.csv は day = epoch 日数, lc = log(close)。price = exp(lc)。

反証の生き残り形を決着させる: 「固定USD の risk 帯でそろえても裾が太るのは、
2026 の同じ USD の stop が *相対的に* ずっとタイトだからではないか」。
⇒ risk/price（相対 stop 幅, bp）でそろえて同じ比較をする。これが効果を消せば、
   path の『レジームドリフト』は尺度の人工物。残れば本物。
"""
import json, os, math, csv, collections, statistics as st, datetime as dt

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]

# ---- price: day(epoch日数) -> close
px_by_day = {}
with open(os.path.join(RES, "data", "macro", "XAU_daily_er.csv"), encoding="utf-8") as f:
    rd = csv.DictReader(f)
    for row in rd:
        try:
            d = int(row["day"]); lc = float(row["lc"])
        except Exception:
            continue
        px_by_day[d] = math.exp(lc)
days = sorted(px_by_day)
p(f"- price 系列: n={len(days)}  {dt.datetime.utcfromtimestamp(days[0]*86400).date()} 〜 "
  f"{dt.datetime.utcfromtimestamp(days[-1]*86400).date()}  "
  f"close {px_by_day[days[0]]:.1f} → {px_by_day[days[-1]]:.1f}")

def price_at(ts):
    d = ts // 86400
    for k in (d, d-1, d-2, d-3, d+1):
        if k in px_by_day:
            return px_by_day[k]
    return None

# ---- 各トレードに相対 stop 幅 rb=risk/price*1e4 [bp] を付与
rows = []
miss = 0
for t in T:
    px = price_at(t["entry_time"])
    if px is None:
        miss += 1; continue
    rb = t["risk"] / px * 1e4
    mfe = (max(t["mfe"]) if t["mfe"] else None)
    rows.append(dict(year=t["year"], er=t["exit_reason"], risk=t["risk"], px=px, rb=rb,
                     mfe=mfe, hold=t["hold"], R=t["R"]))
p(f"- price 紐付け: {len(rows)}/{len(T)} 本（欠落 {miss}）")

def spearman(xs, ys):
    pr = [(x, y) for x, y in zip(xs, ys) if y == y]
    xs = [a for a, _ in pr]; ys = [b for _, b in pr]
    def rk(v):
        s_ = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0]*len(v)
        for pos, i in enumerate(s_): r[i] = pos + 1.0
        return r
    a, b = rk(xs), rk(ys); n = len(xs)
    ma, mb = st.mean(a), st.mean(b)
    num = sum((a[i]-ma)*(b[i]-mb) for i in range(n))
    den = math.sqrt(sum((x-ma)**2 for x in a)*sum((x-mb)**2 for x in b))
    return (num/den if den > 0 else float('nan'))

yrs = sorted(set(r["year"] for r in rows))
p("")
p("## C3 年別: 相対 stop 幅と、価格相対で測った逆走前の含み益")
p("")
p("| year | price med | risk/price med [bp] | n_SL | E[mfe_R\\|SL] | E[mfe_bp\\|SL] | 裾P(mfe_R≥2) |")
p("|---|---|---|---|---|---|---|")
c3 = {}
for y in yrs:
    sub = [r for r in rows if r["year"] == y]
    sl = [r for r in sub if r["er"] == "SL" and r["mfe"] is not None]
    c3[y] = dict(px=st.median([r["px"] for r in sub]),
                 rb=st.median([r["rb"] for r in sub]),
                 n_sl=len(sl),
                 mfe_R=st.mean([r["mfe"] for r in sl]),
                 mfe_bp=st.mean([r["mfe"] * r["rb"] for r in sl]),
                 tail=sum(1 for r in sl if r["mfe"] >= 2) / len(sl))
    d = c3[y]
    p(f"| {y} | {d['px']:.1f} | {d['rb']:.2f} | {d['n_sl']} | {d['mfe_R']:+.4f} | {d['mfe_bp']:.2f} | {d['tail']:.4f} |")
for k, lab in (("rb", "risk/price [bp]"), ("mfe_R", "E[mfe_R|SL]"),
               ("mfe_bp", "E[mfe_bp|SL]"), ("tail", "裾P(mfe_R≥2)")):
    p(f"- Spearman(year, {lab}) = {spearman([float(y) for y in yrs], [c3[y][k] for y in yrs]):+.4f}")

# ---- C4 決着: 相対 stop 幅 rb でそろえて前期/後期を比較
p("")
p("## C4 決着検定: 相対 stop 幅 rb [bp] でそろえる（反証の生き残り形を殺せるか）")
early = [r for r in rows if r["year"] <= 2019]
late = [r for r in rows if r["year"] >= 2024]
allrb = sorted(r["rb"] for r in rows)
def qq(xs, u):
    i = u * (len(xs) - 1); lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)
edges = [qq(allrb, u) for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
p(f"- rb の全体 5 分位境界 [bp] = {[round(e,3) for e in edges]}")
p("")
p("| rb 帯 [bp] | 前期 n_SL | 前期 E[mfe_R\\|SL] | 前期 裾 | 後期 n_SL | 後期 E[mfe_R\\|SL] | 後期 裾 | ΔE | Δ裾 | z(裾) |")
p("|---|---|---|---|---|---|---|---|---|---|")
def two_prop_z(k1, n1, k2, n2):
    if min(n1, n2) == 0: return float('nan')
    pp = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    return ((k1 / n1 - k2 / n2) / se if se > 0 else float('nan'))
band_res = []
for i in range(5):
    lo, hi = edges[i], edges[i + 1]
    sel = lambda L_: [r for r in L_ if r["er"] == "SL" and r["mfe"] is not None and lo <= r["rb"] < (hi if i < 4 else 1e9)]
    e, l_ = sel(early), sel(late)
    if not e or not l_:
        p(f"| [{lo:.2f},{hi:.2f}) | {len(e)} | - | - | {len(l_)} | - | - | - | - | - |"); continue
    me, ml = st.mean([r["mfe"] for r in e]), st.mean([r["mfe"] for r in l_])
    te = sum(1 for r in e if r["mfe"] >= 2) / len(e)
    tl = sum(1 for r in l_ if r["mfe"] >= 2) / len(l_)
    z = two_prop_z(sum(1 for r in l_ if r["mfe"] >= 2), len(l_), sum(1 for r in e if r["mfe"] >= 2), len(e))
    band_res.append(dict(lo=lo, hi=hi, ne=len(e), nl=len(l_), me=me, ml=ml, te=te, tl=tl,
                         dE=ml - me, dT=tl - te, z=z))
    p(f"| [{lo:.2f},{hi:.2f}) | {len(e)} | {me:+.4f} | {te:.4f} | {len(l_)} | {ml:+.4f} | {tl:.4f} | "
      f"{ml-me:+.4f} | {tl-te:+.4f} | {z:+.3f} |")

pos_E = sum(1 for b in band_res if b["dE"] > 0)
pos_T = sum(1 for b in band_res if b["dT"] > 0)
sig_T = sum(1 for b in band_res if b["z"] == b["z"] and b["z"] >= 2)
p("")
p(f"- rb 帯を固定して後期 > 前期 となる帯: E[mfe_R|SL] {pos_E}/{len(band_res)} / 裾 {pos_T}/{len(band_res)}"
  f"（うち z≥2 は {sig_T} 本）")
p("")
if pos_T >= 4 and sig_T >= 3:
    verd = ("反証は破壊される（尺度の人工物では説明できない）: 相対 stop 幅をそろえても "
            "後期の裾は有意に太い ⇒ path 幾何のレジームドリフトは本物")
elif pos_T <= 2:
    verd = ("反証が生存し、c97 の読みは破壊される: 相対 stop 幅でそろえると差が消える "
            "⇒ 『path が太った』は R 尺度/相対タイトさの人工物")
else:
    verd = "決着不能（帯によって符号が割れる）⇒ UNDECIDED として登記"
p(f"**C4 判定: {verd}**")

out = os.path.join(RES, "data", "c97d_price_normalised_result.md")
open(out, "w", encoding="utf-8").write("\n".join(L))
json.dump(dict(c3=c3, bands=band_res, pos_E=pos_E, pos_T=pos_T, sig_T=sig_T, verdict=verd),
          open(os.path.join(RES, "data", "c97d_price_normalised.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
p("")
p(f"- 書込: {out}")
