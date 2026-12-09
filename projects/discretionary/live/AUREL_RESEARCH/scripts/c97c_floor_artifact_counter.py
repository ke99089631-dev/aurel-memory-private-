# -*- coding: utf-8 -*-
"""
cycle97c — 自分の結論に対する最も重大な反証をコードで測る。

c97b X3 は「path 統計（hold↓・E[R|TP]↑・E[mfe_R|SL]↑・裾↑）が年で単調に動く
＝レジームドリフト」と読んだ。最も重大な反証:
  **それは市場のレジームではなく、MIN_SL_W=3.0 という「固定USDの床」が
    金価格 1100→4300 USD の非定常の中で効かなくなっただけ**（R の単位が年ごとに別物）。
  床に張り付いている年は risk が USD で一定 ⇒ ボラが上がれば mfe は R で自動的に太る。

検定:
  C1 年別の床張り付き率 share(risk ≤ 3.001)
  C2 床を割らない部分集合（risk > 3.0 厳密、= 床が無関係な本）だけで同じ年トレンドが残るか
  C3 R でなく「価格に対する相対」で測る: mfe_USD / price（bp）と risk/price（bp）の年トレンド
  C4 ボラで正規化: mfe_R|SL を risk/price で割る（= 1 bp あたり何 R 動いたか）の年トレンド
"""
import json, os, math, collections, statistics as st

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
T = cache["trades"]
yrs = sorted(set(t["year"] for t in T))

def spearman(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if y == y]
    xs = [a for a, _ in pairs]; ys = [b for _, b in pairs]
    def rk(v):
        s_ = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0]*len(v)
        for pos, i in enumerate(s_): r[i] = pos + 1.0
        return r
    a, b = rk(xs), rk(ys); n = len(xs)
    ma, mb = st.mean(a), st.mean(b)
    num = sum((a[i]-ma)*(b[i]-mb) for i in range(n))
    den = math.sqrt(sum((x-ma)**2 for x in a)*sum((x-mb)**2 for x in b))
    return (num/den if den > 0 else float('nan')), n

p("="*100)
p("cycle97c — 最も重大な反証: 『path の年トレンドは MIN_SL_W=3.0 の固定USD床の人工物』")
p("="*100)
p("")
p("| year | n | 床張付率 | risk med | --- 全体 --- E[mfe\\|SL] | 裾P(≥2) | --- risk>3.0 のみ --- n | E[mfe\\|SL] | 裾P(≥2) | risk med |")
p("|---|---|---|---|---|---|---|---|---|---|")
rows = {}
for y in yrs:
    sub = [t for t in T if t["year"] == y]
    fl = sum(1 for t in sub if t["risk"] <= 3.001)
    sl_all = [max(t["mfe"]) for t in sub if t["exit_reason"] == "SL" and t["mfe"]]
    nf = [t for t in sub if t["risk"] > 3.001]
    sl_nf = [max(t["mfe"]) for t in nf if t["exit_reason"] == "SL" and t["mfe"]]
    rows[y] = dict(
        n=len(sub), floor=fl/len(sub), riskmed=st.median([t["risk"] for t in sub]),
        mfe_all=(st.mean(sl_all) if sl_all else float('nan')),
        tail_all=(sum(1 for v in sl_all if v >= 2)/len(sl_all) if sl_all else float('nan')),
        n_nf=len(nf),
        mfe_nf=(st.mean(sl_nf) if sl_nf else float('nan')),
        tail_nf=(sum(1 for v in sl_nf if v >= 2)/len(sl_nf) if sl_nf else float('nan')),
        riskmed_nf=(st.median([t["risk"] for t in nf]) if nf else float('nan')),
        n_sl_nf=len(sl_nf),
    )
    r = rows[y]
    p(f"| {y} | {r['n']} | {r['floor']:.3f} | {r['riskmed']:.3f} | {r['mfe_all']:+.4f} | {r['tail_all']:.4f} | "
      f"{r['n_nf']} | {r['mfe_nf']:+.4f} | {r['tail_nf']:.4f} | {r['riskmed_nf']:.3f} |")

p("")
p("## C1/C2 床の効果と、床を割らない部分集合でのトレンド")
for key, lab in (("floor", "床張付率"), ("mfe_all", "E[mfe|SL] 全体"), ("tail_all", "裾P(≥2) 全体"),
                 ("mfe_nf", "E[mfe|SL] risk>3 のみ"), ("tail_nf", "裾P(≥2) risk>3 のみ"),
                 ("riskmed_nf", "risk med (risk>3)")):
    rho, n = spearman([float(y) for y in yrs], [rows[y][key] for y in yrs])
    p(f"- Spearman(year, {lab}) = {rho:+.4f}  (n_year {n})")

# 床張り付き率 vs mfe の年横断相関（人工物説の直接検定）
rho_f, _ = spearman([rows[y]["floor"] for y in yrs], [rows[y]["mfe_all"] for y in yrs])
p(f"- **Spearman(床張付率, E[mfe|SL]) = {rho_f:+.4f}** （人工物説が正しければ強い負）")

# 床張り付き率を固定した層内トレンド: 床未満/床以上 の2層で前期/後期
early = [t for t in T if t["year"] <= 2019]
late = [t for t in T if t["year"] >= 2024]
def sl_stats(rows_, lo=None):
    sub = rows_ if lo is None else [t for t in rows_ if t["risk"] > lo]
    sl = [max(t["mfe"]) for t in sub if t["exit_reason"] == "SL" and t["mfe"]]
    return (len(sl), (st.mean(sl) if sl else float('nan')),
            (sum(1 for v in sl if v >= 2)/len(sl) if sl else float('nan')))
p("")
p("## C2b 前期(2010-2019) vs 後期(2024-2026) を risk 帯でそろえる")
p("")
p("| risk 帯 [USD] | 前期 n_SL | 前期 E[mfe\\|SL] | 前期 裾 | 後期 n_SL | 後期 E[mfe\\|SL] | 後期 裾 | Δ裾 |")
p("|---|---|---|---|---|---|---|---|")
bands = [(3.0, 3.5), (3.5, 4.5), (4.5, 6.0), (6.0, 10.0), (10.0, 1e9)]
for lo, hi in bands:
    e = [t for t in early if lo <= t["risk"] < hi]
    l_ = [t for t in late if lo <= t["risk"] < hi]
    ne, me, te = sl_stats(e); nl, ml, tl = sl_stats(l_)
    p(f"| [{lo},{hi if hi<1e8 else '∞'}) | {ne} | {me:+.4f} | {te:.4f} | {nl} | {ml:+.4f} | {tl:.4f} | "
      f"{(tl-te) if (tl==tl and te==te) else float('nan'):+.4f} |")

p("")
p("## C3/C4 価格相対・ボラ正規化での年トレンド（R 単位を捨てる）")
p("")
p("| year | risk/price med [bp] | E[mfe_USD\\|SL] | E[mfe/price\\|SL] [bp] | E[mfe_R/(risk/price)] |")
p("|---|---|---|---|---|")
# price は記録に無い ⇒ XAU_daily_er.csv から年中位終値を代用（既存データ）
import csv
price_by_year = {}
pth = os.path.join(RES, "data", "macro", "XAU_daily_er.csv")
try:
    with open(pth, encoding="utf-8") as f:
        rd = csv.reader(f)
        hdr = next(rd)
        ci = {h: i for i, h in enumerate(hdr)}
        ckey = next((k for k in ("close", "Close", "c", "px", "price") if k in ci), None)
        dkey = next((k for k in ("date", "Date", "dt", "day") if k in ci), None)
        buf = collections.defaultdict(list)
        for row in rd:
            try:
                y = int(str(row[ci[dkey]])[:4]); buf[y].append(float(row[ci[ckey]]))
            except Exception:
                continue
        price_by_year = {y: st.median(v) for y, v in buf.items() if v}
except Exception as e:
    p(f"- (price 系列の読込に失敗: {e} ⇒ C3/C4 は risk を代理に使う)")

c3 = {}
for y in yrs:
    sub = [t for t in T if t["year"] == y]
    px = price_by_year.get(y)
    sl = [(max(t["mfe"]), t["risk"]) for t in sub if t["exit_reason"] == "SL" and t["mfe"]]
    if not sl or not px:
        p(f"| {y} | n/a | n/a | n/a | n/a |")
        continue
    rb = st.median([t["risk"] for t in sub]) / px * 1e4
    mfe_usd = st.mean([m * r for m, r in sl])
    mfe_bp = st.mean([m * r / px * 1e4 for m, r in sl])
    mfe_norm = st.mean([m / (r / px * 1e4) for m, r in sl])
    c3[y] = dict(rb=rb, mfe_usd=mfe_usd, mfe_bp=mfe_bp, mfe_norm=mfe_norm, px=px)
    p(f"| {y} | {rb:.2f} | {mfe_usd:.3f} | {mfe_bp:.2f} | {mfe_norm:.4f} |")
if c3:
    ks = sorted(c3)
    for key, lab in (("rb", "risk/price [bp]"), ("mfe_bp", "E[mfe/price|SL] [bp]"),
                     ("mfe_norm", "E[mfe_R/(risk/price bp)]")):
        rho, n = spearman([float(y) for y in ks], [c3[y][key] for y in ks])
        p(f"- Spearman(year, {lab}) = {rho:+.4f} (n_year {n})")

out = os.path.join(RES, "data", "c97c_floor_counter_result.md")
open(out, "w", encoding="utf-8").write("\n".join(L))
json.dump(dict(rows=rows, c3=c3), open(os.path.join(RES, "data", "c97c_floor_counter.json"), "w",
                                      encoding="utf-8"), ensure_ascii=False, indent=1)
p("")
p(f"- 書込: {out}")
