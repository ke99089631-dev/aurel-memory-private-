"""
refute_c79 (第2波) — 第1波の注入を **c79 の事前固定した判定式そのもの**で判定し直し、
                      盲点の (f, δ) 地図と「直し方」を出す
AURELIAN 反証レーン / 2026-12-02

第1波の反省（自分の手続きの誤り・先に書く）:
  第1波 §4 の「掴んだ腕」列は `t ≥ 3` を検出の印にしたが、**ベースラインでも Z_C θ2 の t は +4.71**
  （自己の per-bet 効果）なので、この列は注入の検出を測っていない。判定は c79 の事前固定だけで行う:
    閉鎖宣言 = (全腕 per-bar ΔG の 95% 上限 < Δ_equiv 0.10 bp)
               ∧ (f ≥ 1% の全 per-bet 腕で 95% 上限 < c)
    経済的 PASS = どれかの per-bet 腕で 95% 下限 > c
  また第1波の予測 P1（盲点は外の本の ≥10%）は **外れ**（Z_ALL 2.23%・Z_S/Z_V 0.00%）。
  盲点の「容量」は 2.23% しかない。だから地図は f ≤ 2.2% に限って描く。

★第2波の問い（走る前に宣言）:
  Q1: 盲点（在 cnt ∈ [40,200) の Z_ALL 状態）に δ を注入したとき、
      c79 の判定式が「閉鎖」を宣言し続ける (f, δ) の領域はどこまでか。
  Q2: その領域の中で、注入した優位は経済的にどれだけ大きいか（正味 (δ−c) × 外の本数）。
  Q3: ★直し方: cnt 門 200 → 30 に下げるだけで同じ注入を掴めるか（＝これは実装の瑕疵か、原理的な限界か）。
  Q4: 対照: **可視**状態（在 cnt ≥ 200）への注入は、どの δ から判定式が反応するか。

走る前の予測（3 本）:
  P7: f = 1%・δ = 8·c（正味 +5.6 bp/本 × 約 3600 本）でも per-bar 上限は Δ_equiv を超えない
      （f·δ = 0.065 bp）→ 「閉鎖」宣言が続く。
  P8: cnt 門を 30 に下げると、同じ注入で 95% 下限 > c の腕が出る（＝実装の瑕疵であって原理的限界ではない）。
  P9: 可視状態への注入は δ = 1·c でも判定式が反応する（f ≥ 1% の腕の上限が c を超える）。

安全: 読取り専用・既存 npz/csv のみ・発注なし・本番非編集・書込は AUREL_RESEARCH のみ。seed 7902。
"""
import os, time, runpy, sys
import numpy as np
import pandas as pd

t0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data")
MAC = os.path.join(OUT, "macro")
LN2 = np.log(2.0)
COST_USD = 0.16
NY = "America/New_York"
DELTA_EQUIV = 0.10
LINES = []


def P(s=""):
    print(s)
    LINES.append(s)


def clus_se(v, day):
    ud, dc = np.unique(day, return_inverse=True)
    ds = np.bincount(dc, weights=v - v.mean(), minlength=len(ud))
    return float(np.sqrt((ds ** 2).sum()) / len(v))


def state_stats(x, v, day, S, min_cnt=200):
    ud, di = np.unique(day, return_inverse=True)
    ND = len(ud)
    key = x.astype(np.int64) * ND + di
    M = S * ND
    sxd = np.bincount(key, weights=v, minlength=M).reshape(S, ND)
    nxd = np.bincount(key, minlength=M).reshape(S, ND).astype(np.float64)
    n_x = nxd.sum(1)
    mu = np.where(n_x > 0, sxd.sum(1) / np.maximum(n_x, 1.0), 0.0)
    dev = sxd - nxd * mu[:, None]
    se = np.sqrt((dev ** 2).sum(1)) / np.maximum(n_x, 1.0)
    tv = np.where((n_x >= min_cnt) & (se > 0), mu / np.where(se > 0, se, 1.0), 0.0)
    return mu, se, tv, n_x


# ---------------------------------------------------------------- データ（c79 と同一）
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64)
close = z["close"].astype(np.float64)
r = np.zeros(len(close)); r[1:] = np.diff(np.log(close))
contig = np.zeros(len(ts), bool); contig[1:] = (np.diff(ts) == 300)
valid = contig & (r != 0.0)
a = 1.0 - np.exp(-LN2 / 288.0)
sc = np.empty(len(r)); cur = np.nan
for i in range(len(r)):
    sc[i] = cur
    if valid[i]:
        cur = abs(r[i]) if not np.isfinite(cur) else cur + a * (abs(r[i]) - cur)
zr = np.where(valid & np.isfinite(sc) & (sc > 0), r / np.where(sc > 0, sc, 1.0), np.nan)
valid = valid & np.isfinite(zr)
year = (ts.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
IS = (year >= 2010) & (year <= 2020); OS = (year >= 2021); RE = (year >= 2024)
CUT = np.quantile(zr[valid & IS], [1 / 3, 2 / 3])
bin3 = np.full(len(r), -1, np.int64); bin3[valid] = np.digitize(zr[valid], CUT)
cost_bp = {k: COST_USD / float(np.median(close[valid & m])) * 1e4
           for k, m in [("in", IS), ("out", OS), ("recent", RE)]}

z2 = np.load(os.path.join(MAC, "US500_m5_close.npz"))
ts2 = z2["ts"].astype(np.int64); c2 = z2["close"].astype(np.float64)
r2 = np.zeros(len(c2)); r2[1:] = np.diff(np.log(c2))
cg2 = np.zeros(len(ts2), bool); cg2[1:] = (np.diff(ts2) == 300)
v2 = cg2 & (r2 != 0.0)
s2 = np.empty(len(r2)); cur = np.nan
for i in range(len(r2)):
    s2[i] = cur
    if v2[i]:
        cur = abs(r2[i]) if not np.isfinite(cur) else cur + a * (abs(r2[i]) - cur)
zr2 = np.where(v2 & np.isfinite(s2) & (s2 > 0), r2 / np.where(s2 > 0, s2, 1.0), np.nan)
v2 = v2 & np.isfinite(zr2)
y2 = (ts2.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
cut2 = np.quantile(zr2[v2 & (y2 >= 2010) & (y2 <= 2020)], [1 / 3, 2 / 3])
b2 = np.where(v2, 1 + np.digitize(zr2, cut2), 0).astype(np.int64)
pos2 = np.searchsorted(ts2, ts)
hit = (pos2 < len(ts2)) & (ts2[np.clip(pos2, 0, len(ts2) - 1)] == ts)
zS = np.where(hit, b2[np.clip(pos2, 0, len(ts2) - 1)], -1).astype(np.int64)

g = pd.read_csv(os.path.join(MAC, "GVZCLS.csv"))
g["d"] = pd.to_datetime(g["observation_date"])
g = g[np.isfinite(pd.to_numeric(g["GVZCLS"], errors="coerce"))]
gd = np.asarray((g["d"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1), dtype=np.int64)
gv = np.asarray(pd.to_numeric(g["GVZCLS"]), dtype=np.float64)
pos = np.searchsorted(gd, ts // 86400 - 1, side="right") - 1
gvz_bar = np.where(pos >= 0, gv[np.clip(pos, 0, len(gv) - 1)], np.nan)
qv = np.nanquantile(gvz_bar[valid & IS], [1 / 3, 2 / 3])
zV = np.where(np.isfinite(gvz_bar), np.digitize(gvz_bar, qv), -1).astype(np.int64)


def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for yy in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=yy, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1:
                rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4:
                rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)


cpi = pd.DatetimeIndex(pd.read_csv(os.path.join(MAC, "CPI_dates.csv"))["date"].map(pd.Timestamp))
fom = pd.read_csv(os.path.join(MAC, "FOMC_dates.csv"))
fom = pd.DatetimeIndex(fom.loc[fom["scheduled"] == 1, "date"].map(pd.Timestamp))
et = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
et_day = pd.DatetimeIndex(et.date)
et_min = np.asarray(et.hour * 60 + et.minute, dtype=np.int64)
d830 = pd.DatetimeIndex(sorted(set(nfp_dates_v2().normalize()) | set(cpi.normalize())))
is830 = np.isin(et_day.values.astype("datetime64[D]"), d830.values.astype("datetime64[D]"))
isfom = np.isin(et_day.values.astype("datetime64[D]"), fom.normalize().values.astype("datetime64[D]"))
zC = np.zeros(len(r), np.int64)
zC[is830 & (et_min >= 480) & (et_min < 510)] = 1
zC[is830 & (et_min >= 510) & (et_min < 750)] = 2
zC[isfom & (et_min >= 840) & (et_min < 1080)] = 3

csum = np.concatenate([[0.0], np.cumsum(r)])
cv = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
K, H = 3, 1
tall = np.arange(K - 1, len(valid) - H, dtype=np.int64)
tall = tall[(cv[tall + H + 1] - cv[tall - K + 1]) == (H + K)]
tall = tall[(csum[tall + H + 1] - csum[tall + 1]) != 0.0]
yr_all = csum[tall + H + 1] - csum[tall + 1]
x0_all = bin3[tall] + 3 * bin3[tall - 1] + 9 * bin3[tall - 2]
day_all = ts[tall] // 86400

ARMS = [("Z_S", zS, 4), ("Z_V", zV, 3), ("Z_C", zC, 4), ("Z_ALL", None, 48), ("Z_only", None, 48)]
WIN = {"in": IS, "out": OS}
wmask_idx = {w: np.where(m[tall])[0] for w, m in WIN.items()}


def arm_states(name, zarr, L, idx):
    bi = tall[idx]
    if name in ("Z_ALL", "Z_only"):
        za = np.maximum(zS[bi], 0) * 12 + np.maximum(zV[bi], 0) * 4 + zC[bi]
        keep = (zV[bi] >= 0) & (zS[bi] >= 0)
        if name == "Z_ALL":
            return x0_all[idx], x0_all[idx] + 27 * za, 27, 27 * 48, keep
        return np.zeros(len(idx), np.int64), za, 1, 48, keep
    zz = zarr[bi]
    return x0_all[idx], x0_all[idx] + 27 * np.maximum(zz, 0), 27, 27 * L, zz >= 0


def criteria(yr_use, min_cnt=200):
    """c79 の事前固定した判定式を丸ごと回す。"""
    arms_out = []
    for (name, zarr, L) in ARMS:
        i_in = wmask_idx["in"]
        x0i, x1i, S0, S1, kin = arm_states(name, zarr, L, i_in)
        x0i, x1i = x0i[kin], x1i[kin]
        yri = yr_use[i_in][kin]; dayi = day_all[i_in][kin]
        sg0 = np.sign(np.bincount(x0i, weights=yri, minlength=S0))
        sg1 = np.sign(np.bincount(x1i, weights=yri, minlength=S1))
        mu, _, tv, n_x = state_stats(x1i, yri * 1e4, dayi, S1, min_cnt)
        idx = wmask_idx["out"]
        x0o, x1o, _, _, ko = arm_states(name, zarr, L, idx)
        x0o, x1o = x0o[ko], x1o[ko]
        yro = yr_use[idx][ko]; dayo = day_all[idx][ko]
        g0 = yro * sg0[x0o] * 1e4 if S0 > 1 else np.zeros(len(yro))
        d = yro * sg1[x1o] * 1e4 - g0
        se_d = clus_se(d, dayo)
        legs = []
        for th in (2.0, 3.0, 4.0):
            pick = (np.abs(tv) >= th)[x1o]
            f = float(pick.mean())
            if pick.sum() < 200:
                legs.append(dict(th=th, f=f, ok=False)); continue
            v = yro[pick] * np.sign(mu[x1o[pick]]) * 1e4
            se = clus_se(v, dayo[pick])
            legs.append(dict(th=th, f=f, ok=True, g=float(v.mean()), se=se,
                             hi=float(v.mean() + 1.96 * se), lo=float(v.mean() - 1.96 * se),
                             t=float(v.mean() / se)))
        arms_out.append(dict(name=name, perbar=float(d.mean()), se=se_d,
                             hi=float(d.mean() + 1.96 * se_d), legs=legs))
    cc = cost_bp["out"]
    bar_ok = all(A["hi"] < DELTA_EQUIV for A in arms_out)
    bind = []
    for A in arms_out:
        for Lg in A["legs"]:
            if Lg["ok"] and Lg["f"] >= 0.01 and Lg["hi"] >= cc:
                bind.append(f"{A['name']}θ{Lg['th']:.0f}(上限{Lg['hi']/cc:.2f}c)")
    econ = [f"{A['name']}θ{Lg['th']:.0f}(下限{Lg['lo']:+.3f})" for A in arms_out for Lg in A["legs"]
            if Lg["ok"] and Lg["lo"] > cc]
    maxhi = max((Lg["hi"] / cc for A in arms_out for Lg in A["legs"] if Lg["ok"]), default=float("nan"))
    maxbar = max(A["hi"] for A in arms_out)
    return dict(arms=arms_out, bar_ok=bar_ok, bind=bind, econ=econ,
                closed=(bar_ok and not bind), maxhi=maxhi, maxbar=maxbar)


P("# refute_c79 第2波 — 盲点の (f, δ) 地図と直し方（判定は c79 の事前固定式のみ）")
P(f"走行 {time.strftime('%Y-%m-%d %H:%M:%S')}  seed 7902  Δ_equiv {DELTA_EQUIV:.2f} bp・外 c {cost_bp['out']:.3f} bp")
P("")

base = criteria(yr_all)
P(f"- ベースライン（注入なし）: 閉鎖宣言 **{base['closed']}**・per-bar 上限の最大 {base['maxbar']:+.4f}"
  f"・per-bet 上限÷c の最大 {base['maxhi']:.3f}・経済的 PASS {'YES' if base['econ'] else 'NO'}")
P("")

idx_all = np.arange(len(tall))
_, x1_full, _, S1_full, keep_full = arm_states("Z_ALL", None, 48, idx_all)
in_m = np.zeros(len(tall), bool); in_m[wmask_idx["in"]] = True
out_m = np.zeros(len(tall), bool); out_m[wmask_idx["out"]] = True
n_is = np.bincount(x1_full[keep_full & in_m], minlength=S1_full)
n_os = np.bincount(x1_full[keep_full & out_m], minlength=S1_full)
n_out_tot = int(n_os.sum())
cap_blind = float(n_os[(n_is >= 40) & (n_is < 200)].sum()) / n_out_tot
P(f"- 盲点の容量（Z_ALL・在 cnt ∈ [40,200) の状態が覆う 外 の本の割合）= **{100*cap_blind:.2f}%**"
  f"（在 cnt < 40 も含めると {100*float(n_os[n_is<200].sum())/n_out_tot:.2f}%）")
P("")


def pick_states(lo, hi, f_target):
    cand = np.where((n_is >= lo) & (n_is < hi) & (n_os > 0))[0]
    order = cand[np.argsort(-n_os[cand])]
    tgt, acc, sel = f_target * n_out_tot, 0, []
    for s in order:
        if acc >= tgt:
            break
        sel.append(int(s)); acc += int(n_os[s])
    return np.array(sel, np.int64), acc / n_out_tot


def inject(sel, dmult, seed):
    rng = np.random.default_rng(seed)
    sgn = rng.choice([-1.0, 1.0], size=S1_full)
    delta = dmult * cost_bp["out"] / 1e4
    inj = np.zeros(len(tall))
    m = keep_full & np.isin(x1_full, sel)
    inj[m] = sgn[x1_full[m]] * delta
    return yr_all + inj


P("## 1. 盲点への注入 (f, δ) 地図 — c79 の判定式が「閉鎖」を宣言し続ける領域")
P("")
P("| 外 f | δ | 外 注入本 | 正味 (δ−c)×本 [bp] | per-bar 上限 最大 | 足1 | per-bet 上限÷c 最大 | 足2 を破る腕 | **閉鎖宣言** | 経済的 PASS |")
P("|---|---|---|---|---|---|---|---|---|---|")
grid = []
for ftgt in [0.005, 0.010, 0.020]:
    sel, fact = pick_states(40, 200, ftgt)
    n_inj = int(n_os[sel].sum())
    for dm in [1.0, 2.0, 4.0, 8.0]:
        res = criteria(inject(sel, dm, 7902 + int(1000 * ftgt) + int(dm)))
        net = (dm - 1.0) * cost_bp["out"] * n_inj
        grid.append((fact, dm, n_inj, res))
        P(f"| {100*fact:.2f}% | {dm:.0f}·c = {dm*cost_bp['out']:.3f} bp | {n_inj} | {net:+.0f} | "
          f"{res['maxbar']:+.4f} | {'通過' if res['bar_ok'] else '★破れ'} | {res['maxhi']:.3f} | "
          f"{('・'.join(res['bind'][:2]) if res['bind'] else 'なし')} | "
          f"**{'閉（見逃し）' if res['closed'] else '★破れ'}** | {'YES' if res['econ'] else 'NO'} |")
P("")

P("## 2. 対照 — **可視**状態（在 cnt ≥ 200）への同じ注入")
P("")
P("| 外 f | δ | 状態数 | per-bar 上限 最大 | per-bet 上限÷c 最大 | 足2 を破る腕 | 閉鎖宣言 | 経済的 PASS |")
P("|---|---|---|---|---|---|---|---|")
sel_v, fv = pick_states(200, 10 ** 9, 0.010)
for dm in [0.5, 1.0, 2.0]:
    res = criteria(inject(sel_v, dm, 7950 + int(10 * dm)))
    P(f"| {100*fv:.2f}% | {dm:.1f}·c | {len(sel_v)} | {res['maxbar']:+.4f} | {res['maxhi']:.3f} | "
      f"{('・'.join(res['bind'][:2]) if res['bind'] else 'なし')} | "
      f"**{'閉（見逃し）' if res['closed'] else '★破れ'}** | {'YES' if res['econ'] else 'NO'} |")
P("")

P("## 3. ★直し方 — cnt 門 200 → 30 にするだけで同じ注入を掴めるか（Q3/P8）")
P("")
P("| 外 f | δ | cnt 門 | per-bet 上限÷c 最大 | 足2 を破る腕 | 経済的 PASS（下限>c） | 閉鎖宣言 |")
P("|---|---|---|---|---|---|---|")
for ftgt in [0.010, 0.020]:
    sel, fact = pick_states(40, 200, ftgt)
    for dm in [2.0, 4.0]:
        yri = inject(sel, dm, 7980 + int(1000 * ftgt) + int(dm))
        for mc in [200, 30]:
            res = criteria(yri, min_cnt=mc)
            P(f"| {100*fact:.2f}% | {dm:.0f}·c | {mc} | {res['maxhi']:.3f} | "
              f"{('・'.join(res['bind'][:2]) if res['bind'] else 'なし')} | "
              f"{('・'.join(res['econ'][:2]) if res['econ'] else 'NO')} | "
              f"{'閉（見逃し）' if res['closed'] else '★破れ'} |")
P("")

P("## 4. 注入ゼロのプラセボ（同じ本数・同じ手続きで δ=0）— 上の「破れ」が注入由来か確認")
P("")
sel, fact = pick_states(40, 200, 0.020)
for s in range(3):
    res = criteria(inject(sel, 0.0, 9000 + s))
    P(f"- placebo {s}: per-bar 上限 最大 {res['maxbar']:+.4f}・per-bet 上限÷c 最大 {res['maxhi']:.3f}"
      f"・閉鎖宣言 {'閉' if res['closed'] else '★破れ'}・経済的 PASS {'YES' if res['econ'] else 'NO'}")
P("")

P(f"所要 {time.time()-t0:.1f} s")
with open(os.path.join(OUT, "refute_c79_blindspot_map.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n[written] data/refute_c79_blindspot_map.md")
