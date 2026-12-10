# -*- coding: utf-8 -*-
"""
[cycle99 研究レーン 2026-12-10] 【探索】符号つき半分散（realized semivariance RS± / relative signed jump variation RSJ）は、
c41 の粗い符号チャネル（日次リターン r_d の符号）が見なかった情報を持つか。
事前固定は data/c99_prereg.md（この実行の前に書いた・数字を見る前）。規約は c41 を完全再利用。
既存キャッシュのみ・新規 scan ゼロ・MT5 無し・外部通信無し・書込は AUREL_RESEARCH/ 配下のみ。seed 20261210。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c99_signed_semivariance_result.md")
JS = os.path.join(DATA, "c99_cells.json")
NY = "America/New_York"
rng = np.random.default_rng(20261210)
NFMIN = 100; NPERM = 2000; NSHIFT = 500; NWLAG = 5
ELAST = (0.2, 0.6)   # c37: 壁幅のボラ弾性
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

say(f"# [cycle99] 符号つき半分散 RS±/RSJ は粗い符号チャネルが見ない情報を持つか — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c99_signed_semivariance.py)")
say(f"- 事前固定: data/c99_prereg.md / 規約: c41 と同一（セッション日 = ET+6h・有効日 = 月〜金 ∧ 非flat足≥{NFMIN}）")

# ---------- NFP calendar (c24 nfp_dates_v2) ----------
def nfp_dates_v2(y0=2009, y1=2026):
    out = []
    for y in range(y0, y1 + 1):
        for mth in range(1, 13):
            d12 = pd.Timestamp(year=y, month=mth, day=12)
            sat = d12 + pd.Timedelta(days=(5 - d12.weekday()) % 7)
            rel = sat + pd.Timedelta(days=20)
            if rel.month == 1 and rel.day == 1: rel += pd.Timedelta(days=7)
            if rel.month == 7 and rel.day == 4: rel -= pd.Timedelta(days=1)
            out.append(rel)
    return pd.DatetimeIndex(out)
NFP = {d.date().toordinal() for d in nfp_dates_v2()}

# ---------- stats ----------
def nw_ols(y, X, lag=NWLAG):
    y = np.asarray(y, float); X = np.asarray(X, float)
    n = len(y); Z = np.column_stack([np.ones(n), X]); XtX_inv = np.linalg.inv(Z.T @ Z)
    b = XtX_inv @ Z.T @ y; u = y - Z @ b
    Sm = (Z * u[:, None]).T @ (Z * u[:, None])
    V_hc = XtX_inv @ Sm @ XtX_inv * n / (n - Z.shape[1])
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        G = (Z[l:] * u[l:, None]).T @ (Z[:-l] * u[:-l, None]); Sm += w * (G + G.T)
    V = XtX_inv @ Sm @ XtX_inv
    r2 = 1 - (u ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return b, np.sqrt(np.diag(V)), np.sqrt(np.diag(V_hc)), u, r2

def coef_last(y, X):
    n = len(y); Z = np.column_stack([np.ones(n), X])
    b, *_ = np.linalg.lstsq(Z, y, rcond=None); return b[-1]

# ---------- session daily table (c41 規約 + RS±) ----------
def daily_table(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc); flat = r == 0.0
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    say(f"- {sym}: npz {len(ts)} 本 {pd.to_datetime(ts[0], unit='s').date()}〜{pd.to_datetime(ts[-1], unit='s').date()} UTC・flat 全体 {flat.mean()*100:.1f}%")
    keep = ~flat
    r2 = r[keep] ** 2
    up = (r[keep] > 0).astype(float)
    df = pd.DataFrame({"o": sord[keep], "lc": lc[keep], "r2": r2, "r2p": r2 * up, "r2m": r2 * (1 - up)})
    g = df.groupby("o", sort=True)
    D = pd.DataFrame({"lc_last": g["lc"].last(), "rv": g["r2"].sum(), "rsp": g["r2p"].sum(),
                      "rsm": g["r2m"].sum(), "nf": g["r2"].size()})
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index])
    D["wd"] = D["date"].dt.weekday
    allbd = D[D.wd <= 4]
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    bd_grid = pd.bdate_range(D.date.min(), D.date.max())
    have = set(allbd.index.tolist())
    miss = [d for d in bd_grid if d.toordinal() not in have]
    my = pd.Series([d.year for d in miss]).value_counts().sort_index()
    say(f"- {sym}: 有効セッション日 {len(D)}（平日で nf<{NFMIN} は {len(allbd)-len(D)} 日）・平日で足が無い日 {len(miss)}"
        + ("（年別: " + ", ".join(f"{y} {c}" for y, c in my.items()) + "）" if len(miss) else ""))
    D["lrv"] = np.log(D["rv"])
    D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["sharep"] = D["rsp"] / D["rv"]
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["gap"] = np.r_[np.nan, np.diff(D["o"].to_numpy())]
    D["lrv5"] = D["lrv"].rolling(5).mean()
    D["year"] = D["date"].dt.year
    D["nfp"] = D["o"].isin(NFP)
    return D

def build_xy(D):
    y = D["lrv"].to_numpy()[1:]
    lrv = D["lrv"].to_numpy()[:-1]; lrv5 = D["lrv5"].to_numpy()[:-1]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]
    ynext = D["r"].to_numpy()[1:]
    brk = D["gap"].to_numpy()[1:] > 1
    nfp = D["nfp"].to_numpy()[1:] | D["nfp"].to_numpy()[:-1]
    year = D["year"].to_numpy()[:-1]
    ok = np.isfinite(y) & np.isfinite(lrv) & np.isfinite(lrv5) & np.isfinite(r) & np.isfinite(rsj) & np.isfinite(ynext)
    return dict(y=y[ok], lrv=lrv[ok], lrv5=lrv5[ok], r=r[ok], rsj=rsj[ok], ynext=ynext[ok],
                brk=brk[ok], nfp=nfp[ok], year=year[ok])

WIN = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026), "REC": (2024, 2026)},
       "US500": {"IS": (2014, 2020), "OOS": (2021, 2026), "REC": (2024, 2026)}}

def sel(S, yr0, yr1, mask=None):
    m = (S["year"] >= yr0) & (S["year"] <= yr1)
    if mask is not None: m = m & mask
    return {k: v[m] for k, v in S.items()}

def main_reg(W, drop_r=False, drop_rsj=False):
    """returns (b, se_nw, se_hc, r2) with RSJ last (unless drop_rsj)"""
    cols = [W["lrv"], W["lrv5"], np.abs(W["r"])]
    names = ["lrv", "lrv5", "|r|"]
    if not drop_r: cols.append(W["r"]); names.append("r")
    if not drop_rsj: cols.append(W["rsj"]); names.append("RSJ")
    X = np.column_stack(cols)
    b, se, sehc, u, r2 = nw_ols(W["y"], X)
    return b, se, sehc, r2, names, X

def gate(c, sd):
    dv = (math.exp(c * sd / 2.0) - 1.0) * 100.0
    return dv, dv * ELAST[0], dv * ELAST[1]

CELLS = {}
TAB = {}
for sym in ("XAU", "US500"):
    say("")
    say(f"## {sym}")
    D = daily_table(sym)
    S = build_xy(D)
    TAB[sym] = (D, S)
    # 記述
    say(f"- 記述: E[RS+/RV] 全期間 {D['sharep'].mean():.4f}（中位 {D['sharep'].median():.4f}）・"
        f"sd(RSJ) {D['rsj'].std(ddof=1):.4f}・RSJ 自己相関 lag1 {D['rsj'].autocorr(1):+.4f}・"
        f"ρ(RSJ, r_d) {D[['rsj','r']].corr().iloc[0,1]:+.4f}（Spearman {D[['rsj','r']].corr(method='spearman').iloc[0,1]:+.4f}）")
    yb = D.groupby("year")["sharep"].mean()
    say("- 年別 E[RS+/RV]: " + " ".join(f"{int(y)} {v:.3f}" for y, v in yb.items()))
    cells = {}
    for wname, (y0, y1) in WIN[sym].items():
        W = sel(S, y0, y1)
        n = len(W["y"]); sd = W["rsj"].std(ddof=1)
        b, se, sehc, r2, names, X = main_reg(W)
        ic = names.index("RSJ") + 1
        c = b[ic]; sc = se[ic]; t = c / sc; thc = c / sehc[ic]
        mde = 2 * sc
        dv, e1, e2 = gate(c, sd); mdv, me1, me2 = gate(mde, sd)
        # c41 再現（RSJ 抜き）と RSJ 単独（r_d 抜き）
        b0, se0, _, r20, nm0, _ = main_reg(W, drop_rsj=True)
        g41 = b0[nm0.index("r") + 1]; tg41 = g41 / se0[nm0.index("r") + 1]
        b1, se1, _, r21, nm1, _ = main_reg(W, drop_r=True)
        c_nor = b1[nm1.index("RSJ") + 1]; t_nor = c_nor / se1[nm1.index("RSJ") + 1]
        # PL1 符号反転置換
        cnt = 0
        base = np.column_stack([W["lrv"], W["lrv5"], np.abs(W["r"]), W["r"]])
        for _ in range(NPERM):
            s = rng.choice([-1.0, 1.0], size=n)
            cp = coef_last(W["y"], np.column_stack([base, W["rsj"] * s]))
            if abs(cp) >= abs(c): cnt += 1
        p1 = (cnt + 1) / (NPERM + 1)
        # PL2 週循環シフト（5 営業日単位）
        ts_ = []
        for k in range(1, NSHIFT + 1):
            sh = (k * 5) % n
            if sh == 0: continue
            rs = np.roll(W["rsj"], sh)
            bb, ss, _, _, _ = nw_ols(W["y"], np.column_stack([base, rs]))
            ts_.append(bb[-1] / ss[-1])
        ts_ = np.array(ts_)
        p2 = (np.sum(np.abs(ts_) >= abs(t)) + 1) / (len(ts_) + 1)
        # PL3 残差化 RSJ
        Zr = np.column_stack([np.ones(n), np.abs(W["r"]), W["lrv"]])
        br, *_ = np.linalg.lstsq(Zr, W["rsj"], rcond=None)
        rsj_res = W["rsj"] - Zr @ br
        bb3, ss3, _, _, _ = nw_ols(W["y"], np.column_stack([base, rsj_res]))
        c3 = bb3[-1]; t3 = c3 / ss3[-1]
        # 陽性対照（門 1% 相当の注入）
        cstar = 2.0 * math.log(1.0 + 0.01 / ELAST[1]) / sd   # implied stop 幅 1%（弾性 0.6）
        binj, sinj, _, _, _ = nw_ols(W["y"] + cstar * W["rsj"], np.column_stack([base, W["rsj"]]))
        tinj = binj[-1] / sinj[-1]
        # 頑健
        rob = {}
        for rname, mask in (("ex_brk", ~W["brk"]), ("ex_nfp", ~W["nfp"])):
            Wm = {k: v[mask] for k, v in W.items()}
            bm, sm, _, _, nmm, _ = main_reg(Wm)
            rob[rname] = (bm[nmm.index("RSJ") + 1], bm[nmm.index("RSJ") + 1] / sm[nmm.index("RSJ") + 1], int(mask.sum()))
        lo, hi = np.quantile(W["rsj"], [0.01, 0.99])
        Ww = dict(W); Ww["rsj"] = np.clip(W["rsj"], lo, hi)
        bw, sw, _, _, nmw, _ = main_reg(Ww)
        rob["winsor"] = (bw[nmw.index("RSJ") + 1], bw[nmw.index("RSJ") + 1] / sw[nmw.index("RSJ") + 1], n)
        # C3 方向
        Xd = np.column_stack([W["lrv"], np.abs(W["r"]), W["r"], W["rsj"]])
        bd, sd_, _, _, r2d = nw_ols(W["ynext"], Xd)
        bdir = bd[-1]; tdir = bdir / sd_[-1]
        eff_bp = bdir * sd
        say(f"- **{wname} {y0}-{y1}**: n {n}・sd(RSJ) {sd:.4f} | **c(RSJ) {c:+.4f}**・NW t **{t:+.3f}**・HC1 t {thc:+.3f}"
            f"・MDE(2se) {mde:.4f}・R² {r2:.4f}")
        say(f"    - 門: ±1sd RSJ → 翌日ボラ **{dv:+.2f}%** ⇒ implied 相対 stop 幅 **{e1:+.2f}〜{e2:+.2f}%**"
            f"（MDE 換算 ボラ {mdv:.2f}%・stop 幅 {me1:.2f}〜{me2:.2f}%・門 = 1%）")
        say(f"    - PL1 符号反転置換 p {p1:.4f}（{NPERM} 回）・PL2 週循環シフト p {p2:.4f}（t 帰無 mean {ts_.mean():+.2f} sd {ts_.std(ddof=1):.2f}・{len(ts_)} 本）"
            f"・PL3 残差化 RSJ c {c3:+.4f} t {t3:+.3f}・陽性対照注入 c* {cstar:+.4f} → t {tinj:+.2f}")
        say(f"    - c41 再現（RSJ 抜き・γ on r_d）{g41:+.5f} t {tg41:+.3f} ／ RSJ 単独（r_d 抜き）c {c_nor:+.4f} t {t_nor:+.3f}"
            f" ／ 頑健 " + " ".join(f"{k} c {v[0]:+.4f} t {v[1]:+.2f} (n {v[2]})" for k, v in rob.items()))
        say(f"    - C3 方向: b(RSJ → r_{{d+1}}[bp]) {bdir:+.3f}・NW t {tdir:+.3f}・±1sd 効果 **{eff_bp:+.3f} bp**（往復コスト ≈0.4 bp）")
        cells[wname] = dict(n=n, sd_rsj=float(sd), c=float(c), se_nw=float(sc), t=float(t), t_hc=float(thc),
                            mde=float(mde), r2=float(r2), dvol_pct=float(dv), stop_lo=float(e1), stop_hi=float(e2),
                            mde_vol=float(mdv), mde_stop_lo=float(me1), mde_stop_hi=float(me2),
                            p_pl1=float(p1), p_pl2=float(p2), c_pl3=float(c3), t_pl3=float(t3),
                            c_inject=float(cstar), t_inject=float(tinj),
                            gamma_c41=float(g41), t_gamma_c41=float(tg41), c_no_r=float(c_nor), t_no_r=float(t_nor),
                            rob={k: [float(v[0]), float(v[1]), int(v[2])] for k, v in rob.items()},
                            b_dir=float(bdir), t_dir=float(tdir), eff_bp=float(eff_bp))
    # 年別 c（HC1）
    yrs = sorted(set(S["year"].tolist()))
    ylines = []
    for yy in yrs:
        W = sel(S, yy, yy)
        if len(W["y"]) < 120: continue
        b, se, sehc, r2, names, X = main_reg(W)
        ic = names.index("RSJ") + 1
        ylines.append((yy, b[ic], b[ic] / sehc[ic], len(W["y"])))
    say("- 年別 c(RSJ)（HC1 t）: " + " ".join(f"{y} {c:+.3f}({t:+.1f})" for y, c, t, _ in ylines))
    cells["by_year"] = [[int(y), float(c), float(t), int(n)] for y, c, t, n in ylines]
    cells["desc"] = dict(sharep_mean=float(D["sharep"].mean()), sharep_med=float(D["sharep"].median()),
                         sd_rsj=float(D["rsj"].std(ddof=1)), ac1=float(D["rsj"].autocorr(1)),
                         rho_rsj_r=float(D[["rsj", "r"]].corr().iloc[0, 1]),
                         spear_rsj_r=float(D[["rsj", "r"]].corr(method="spearman").iloc[0, 1]),
                         sharep_by_year={int(y): float(v) for y, v in yb.items()})
    CELLS[sym] = cells

# ---------- 判定 ----------
say("")
say("## 判定（事前固定 §3）")
u5 = CELLS["US500"]["IS"]; c1 = (u5["c"] < 0) and (u5["t"] <= -2) and (u5["p_pl1"] < 0.025)
say(f"- **C1（陽性対照 US500 在）**: c {u5['c']:+.4f}・t {u5['t']:+.3f}・PL1 p {u5['p_pl1']:.4f} ⇒ **{'PASS' if c1 else 'FAIL'}**"
    f"{'' if c1 else '（⇒ XAU は記述のみ・void）'}")
xi = CELLS["XAU"]["IS"]; xo = CELLS["XAU"]["OOS"]
h_inv = (xi["c"] > 0) and (xi["t"] >= 2) and (xi["p_pl1"] < 0.025) and (xo["c"] > 0) and (xo["t"] >= 1.5)
h_eq = (xi["c"] < 0) and (xi["t"] <= -2) and (xi["p_pl1"] < 0.025) and (xo["c"] < 0) and (xo["t"] <= -1.5)
verdict = "H_INV PASS" if h_inv else ("H_EQ PASS" if h_eq else "null")
say(f"- **C2（XAU）**: 在 c {xi['c']:+.4f} t {xi['t']:+.3f} p {xi['p_pl1']:.4f}／外 c {xo['c']:+.4f} t {xo['t']:+.3f} p {xo['p_pl1']:.4f}"
    f" ⇒ **{verdict}**（在 MDE 換算 stop 幅 {xi['mde_stop_lo']:.2f}〜{xi['mde_stop_hi']:.2f}%・外 {xo['mde_stop_lo']:.2f}〜{xo['mde_stop_hi']:.2f}%）")
gate_open = max(abs(xi["stop_hi"]), abs(xo["stop_hi"])) >= 1.0
say(f"- **門（§4・implied |Δ stop 幅| ≥1%）**: XAU 在 {xi['stop_lo']:+.2f}〜{xi['stop_hi']:+.2f}%・外 {xo['stop_lo']:+.2f}〜{xo['stop_hi']:+.2f}%"
    f" ⇒ **{'OPEN' if gate_open else 'CLOSED（設計に関連しない）'}**")
c3x = abs(xi["t_dir"]) >= 2 or abs(xo["t_dir"]) >= 2
say(f"- **C3（方向・c78 の閉じた族）**: XAU 在 t {xi['t_dir']:+.3f}（{xi['eff_bp']:+.3f} bp）／外 t {xo['t_dir']:+.3f}（{xo['eff_bp']:+.3f} bp）"
    f" ⇒ **{'矛盾として登記' if c3x else '|t|<2（c78 と整合）'}**")
say(f"- 事前予想の的中: P1 {'的中' if c1 else '外れ'}／P2 {'的中' if verdict=='null' else '外れ'}／"
    f"P3 ρ(RSJ,r) XAU {CELLS['XAU']['desc']['rho_rsj_r']:+.3f} {'的中' if 0.6 <= CELLS['XAU']['desc']['rho_rsj_r'] <= 0.8 else '外れ'}／"
    f"P4 {'的中' if not c3x else '外れ'}／P5 {'的中' if not gate_open else '外れ'}／"
    f"P6 US500 {CELLS['US500']['desc']['sharep_mean']:.3f} XAU {CELLS['XAU']['desc']['sharep_mean']:.3f} "
    f"{'的中' if (CELLS['US500']['desc']['sharep_mean'] < 0.5 and abs(CELLS['XAU']['desc']['sharep_mean']-0.5) <= 0.01) else '外れ'}")

CELLS["_meta"] = dict(cycle=99, seed=20261210, nperm=NPERM, nshift=NSHIFT, nwlag=NWLAG,
                      verdict_C1=bool(c1), verdict_C2=verdict, gate_open=bool(gate_open), c3_contradiction=bool(c3x),
                      secs=round(time.time() - T0, 1))
with open(JS, "w", encoding="utf-8") as f: json.dump(CELLS, f, ensure_ascii=False, indent=1)
say("")
say(f"- 所要 {time.time()-T0:.1f} s・出力 {os.path.basename(OUT)} / {os.path.basename(JS)}")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
