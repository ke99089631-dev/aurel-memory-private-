# -*- coding: utf-8 -*-
# refute_c69b_* 共通のデータ構築（refute_c69_thinday_b.py と同一構成）。exec() で読み込まれる。
zz = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = zz["ts"].astype(np.int64); cl = zz["close"].astype(float)
r = np.zeros(len(cl)); r[1:] = np.diff(np.log(cl)) * 1e4

def epoch_et(dates, hour, minute):
    naive = pd.DatetimeIndex(dates) + pd.Timedelta(hours=hour, minutes=minute)
    loc = naive.tz_localize(NY, nonexistent="NaT", ambiguous="NaT")
    utc = loc.tz_convert("UTC").tz_localize(None)
    return np.asarray((utc - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1), dtype=float)
def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19*a + b - d - g + 15) % 30; i = c // 4; k = c % 4; l = (32 + 2*e + 2*i - h - k) % 7
    m = (a + 11*h + 22*l) // 451; month = (h + l - 7*m + 114) // 31; day = ((h + l - 7*m + 114) % 31) + 1
    return dt.date(y, month, day)
def nth_weekday(y, m, wd, n):
    d = dt.date(y, m, 1); return d + dt.timedelta(days=(wd - d.weekday()) % 7 + 7*(n-1))
def last_weekday(y, m, wd):
    d = dt.date(y, 12, 31) if m == 12 else dt.date(y, m+1, 1) - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - wd) % 7)
def observed(d, sat_to_fri=True):
    if d.weekday() == 5: return d - dt.timedelta(days=1) if sat_to_fri else None
    if d.weekday() == 6: return d + dt.timedelta(days=1)
    return d
THIN, FULL, BOND, HALF = {}, set(), set(), set()
for y in range(2010, 2027):
    THIN[nth_weekday(y,1,0,3)] = "MLK"; THIN[nth_weekday(y,2,0,3)] = "Presidents"; THIN[last_weekday(y,5,0)] = "Memorial"
    if y >= 2022: THIN[observed(dt.date(y,6,19))] = "Juneteenth"
    THIN[observed(dt.date(y,7,4))] = "July4"; THIN[nth_weekday(y,9,0,1)] = "Labor"; THIN[nth_weekday(y,11,3,4)] = "Thanksgiving"
    for h in (observed(dt.date(y,1,1), sat_to_fri=False), easter(y) - dt.timedelta(days=2), observed(dt.date(y,12,25))):
        if h is not None: FULL.add(h)
    BOND.add(nth_weekday(y,10,0,2)); BOND.add(observed(dt.date(y,11,11)))
    HALF.add(nth_weekday(y,11,3,4) + dt.timedelta(days=1))
    for d in (dt.date(y,7,3), dt.date(y,12,24)):
        if d.weekday() < 5 and d not in FULL and d not in THIN: HALF.add(d)
HOL_ALL = set(THIN) | FULL | BOND | HALF
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1+1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7); rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1: rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4: rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)
EV = (set(d.date() for d in nfp_dates_v2())
      | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "FOMC_dates.csv")).date).dt.date)
      | set(pd.to_datetime(pd.read_csv(os.path.join(MAC, "CPI_dates.csv")).date).dt.date))

dates = pd.date_range("2010-01-04", "2026-06-30", freq="D"); dates = dates[dates.weekday <= 4]
N = len(dates); ddate = np.array([d.date() for d in dates]); yr = dates.year.to_numpy(); wdy = dates.weekday.to_numpy()
T8 = epoch_et(dates, 8, 0); M = np.full((N, 60), np.nan); PX = np.full(N, np.nan)
ok = np.isfinite(T8); i0 = np.clip(np.searchsorted(ts, T8[ok].astype(np.int64)), 0, len(ts)-60)
good = (ts[i0] == T8[ok].astype(np.int64)) & (ts[i0+59] == T8[ok].astype(np.int64) + 59*300)
rows = np.where(ok)[0][good]
M[rows] = r[i0[good][:, None] + np.arange(60)[None, :]]; PX[rows] = cl[i0[good]]
is_thin = np.array([d in THIN for d in ddate]); is_hol = np.array([d in HOL_ALL for d in ddate])
is_ev = np.array([d in EV for d in ddate])
full_row = np.isfinite(M).all(1); nfw = np.where(full_row, np.mean(M != 0, axis=1), np.nan)
elig = full_row & (nfw >= 0.5) & ~is_ev; norm = elig & ~is_hol
WINS = [("在 2010-20", (yr >= 2010) & (yr <= 2020)), ("外 2021-26H1", yr >= 2021), ("近年 2024-26H1", yr >= 2024)]

a_d = np.nansum(M[:, 1:]*M[:, :-1], 1); b_d = np.nansum(M[:, 1:]**2, 1)
V_all = np.nansum(b_d[norm]) / max((np.isfinite(b_d) & norm).sum()*59, 1)
rho_all = np.nansum(a_d[norm])/np.nansum(b_d[norm]); sig_u2 = max(-rho_all*V_all, 1e-9)
HS = [1, 3, 6]
NUM = {}; DEN = {}
for h in HS:
    k = 60 // h; X = np.nan_to_num(M[:, :k*h]).reshape(N, k, h).sum(2)
    NUM[h] = (X[:, 1:]*X[:, :-1]).sum(1); DEN[h] = (X[:, 1:]**2).sum(1)
    NUM[h][~full_row] = 0.0; DEN[h][~full_row] = 0.0
def rho_of(idx, h):
    d = DEN[h][idx].sum(); return (NUM[h][idx].sum()/d) if d > 0 else np.nan
lv = np.where(elig & (b_d > 0), np.log(np.maximum(np.nansum(M**2, 1), 1e-12)), np.nan)
CELLS = []
for gname in ("Q1", "THIN"):
    for nm, wm in WINS:
        if gname == "Q1":
            ixw = np.where(norm & wm & np.isfinite(lv))[0]
            q = np.quantile(lv[ixw], .2); mk = np.zeros(N, bool); mk[ixw[lv[ixw] <= q]] = True
        else:
            mk = is_thin & elig & wm
        CELLS.append((f"{gname} {nm}", gname, nm, wm, np.where(mk)[0]))
CMAP = {k: idx for k, g, nm, wm, idx in CELLS}

def sim_rhos(idx, phi, nsim, rng, su2=None, prop_a=None):
    """pooled rho at h=1,3,6. su2=定数ノイズ分散（B2 式）／prop_a=a（日別 V_d に比例・総分散を V_d に固定）"""
    nd = len(idx); V = b_d[idx]/59.0
    if prop_a is not None:
        s2u = prop_a*V; se2 = np.maximum(V*(1 - 2*prop_a*(1-phi)), 1e-12)
    else:
        s2u = np.full(nd, su2); se2 = np.maximum(V - 2*su2, 1e-9)
    sd_e = np.sqrt(se2)[None, :, None]; sd_u = np.sqrt(s2u)[None, :, None]
    out = np.empty((nsim, 3)); step = max(1, int(3.0e6 // max(nd*61, 1))); done = 0
    while done < nsim:
        c = min(step, nsim - done)
        eff = rng.standard_normal((c, nd, 60)) * sd_e
        if phi <= 0:
            u = rng.standard_normal((c, nd, 61)) * sd_u
        else:
            eps = rng.standard_normal((c, nd, 61)) * sd_u * math.sqrt(1-phi**2)
            u = np.empty((c, nd, 61)); u[:, :, 0] = rng.standard_normal((c, nd))*sd_u[0, :, 0]
            for j in range(1, 61): u[:, :, j] = phi*u[:, :, j-1] + eps[:, :, j]
        Ms = eff + np.diff(u, axis=2)
        for t, h in enumerate(HS):
            k = 60//h; X = Ms[:, :, :k*h].reshape(c, nd, k, h).sum(3)
            out[done:done+c, t] = (X[:, :, 1:]*X[:, :, :-1]).sum((1, 2)) / (X[:, :, 1:]**2).sum((1, 2))
        done += c
    return out
