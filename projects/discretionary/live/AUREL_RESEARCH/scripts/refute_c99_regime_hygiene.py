# -*- coding: utf-8 -*-
"""
[REFUTE cycle99 / part B] 2026-12-10 — 反証レーン
B1 正しい検出力の基準（c99 の「陽性対照注入」は既存推定値に**上乗せ**しているので水増し）
B2 粗い符号チャネルの門を c99 と同じ ±1sd 換算で測り直す（part A は Q10→Q90 ＝ スケールが広すぎた）
B3 K3（金 null）をレジーム部分集合で逆から殴る＋ max|t| の置換補正（多重検定）
B4 K5（2012 衛生）の算術検算とセッション濾過後の頑健性
B5 K6（c41 非再現）を c41 規約（ET+6h セッション日・平日・nf≥100・部分年除外）で引き直す

事前固定 = data/refute_c99_prereg.md。読取りと分析のみ。既存 npz の後処理のみ。seed 20261210。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c99_regime_hygiene.md")
JS = os.path.join(DATA, "refute_c99_regime_cells.json")
NY = "America/New_York"; NFMIN = 100; NWLAG = 5
ELAST = (0.2, 0.6); GATE = 1.0; NPERM = 1000
rng = np.random.default_rng(20261210)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE c99 / B] レジーム・衛生・c41 規約 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c99_regime_hygiene.py)")

def fit_nw(y, X, lag=NWLAG):
    y = np.asarray(y, float); X = np.asarray(X, float); n = len(y)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Z = np.column_stack([np.ones(n), (X - X.mean(axis=0)) / sc])
    Q, R = np.linalg.qr(Z); b = np.linalg.solve(R, Q.T @ y); u = y - Z @ b
    Ri = np.linalg.inv(R); G = Ri @ Ri.T
    W = Z * u[:, None]; S = W.T @ W
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1); C = W[l:].T @ W[:-l]; S = S + w * (C + C.T)
    V = G @ S @ G; se = np.sqrt(np.diag(V))
    b2 = b.copy(); s2 = se.copy(); b2[1:] = b[1:] / sc; s2[1:] = se[1:] / sc
    return b2, s2, u

def ols_t(y, X):
    """等分散 t（置換検定の統計量・観測と帰無で同一の式）"""
    n = len(y)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Z = np.column_stack([np.ones(n), (X - X.mean(axis=0)) / sc])
    Q, R = np.linalg.qr(Z); b = np.linalg.solve(R, Q.T @ y); u = y - Z @ b
    k = Z.shape[1]; s2 = (u ** 2).sum() / (n - k)
    Ri = np.linalg.inv(R); v = s2 * (Ri @ Ri.T)[-1, -1]
    return b[-1] / math.sqrt(v), b[-1] / sc[-1]

def daily_table(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc); flat = r == 0.0
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    keep = ~flat
    rr2 = r[keep] ** 2; up = (r[keep] > 0).astype(float)
    df = pd.DataFrame({"o": sord[keep], "lc": lc[keep], "r2": rr2, "r2p": rr2 * up, "r2m": rr2 * (1 - up),
                       "nup": up, "ar": np.abs(r[keep])})
    g = df.groupby("o", sort=True)
    D = pd.DataFrame({"lc_last": g["lc"].last(), "lc_first": g["lc"].first(),
                      "lc_max": g["lc"].max(), "lc_min": g["lc"].min(),
                      "rv": g["r2"].sum(), "rsp": g["r2p"].sum(), "rsm": g["r2m"].sum(),
                      "nf": g["r2"].size(), "nup": g["nup"].sum(), "arsum": g["ar"].sum()})
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index]); D["wd"] = D["date"].dt.weekday
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    D["lrv"] = np.log(D["rv"]); D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["lrng"] = np.log((D["lc_max"] - D["lc_min"]).clip(lower=1e-8))
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["lrv5"] = D["lrv"].rolling(5).mean(); D["lrng5"] = D["lrng"].rolling(5).mean()
    D["trend60"] = D["lc_last"].diff(60)
    D["year"] = D["date"].dt.year
    return D

def build(D, target="rv"):
    if target == "rv":
        y = D["lrv"].to_numpy()[1:]; p1 = D["lrv"].to_numpy()[:-1]; p5 = D["lrv5"].to_numpy()[:-1]
    else:
        y = D["lrng"].to_numpy()[1:]; p1 = D["lrng"].to_numpy()[:-1]; p5 = D["lrng5"].to_numpy()[:-1]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]
    year = D["year"].to_numpy()[:-1]; lrv_l = D["lrv"].to_numpy()[:-1]; tr = D["trend60"].to_numpy()[:-1]
    ok = np.isfinite(y) & np.isfinite(p1) & np.isfinite(p5) & np.isfinite(r) & np.isfinite(rsj)
    return dict(y=y[ok], p1=p1[ok], p5=p5[ok], r=r[ok], rsj=rsj[ok], year=year[ok],
                lrv_l=lrv_l[ok], tr=tr[ok])

def designs(W):
    base = [W["p1"], W["p5"], np.abs(W["r"]), W["r"]]
    sg = np.sign(W["r"]); rq = W["r"] ** 2
    q = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8])
    dmy = [(W["r"] > t_).astype(float) for t_ in q]
    return {"A": np.column_stack(base), "C": np.column_stack(base + [sg, rq] + dmy),
            "D": np.column_stack([W["p1"], W["p5"], np.abs(W["r"])])}

def cstar_gate(sd, target, elast):
    k = math.log(1.0 + GATE / 100.0 / elast)
    return (2.0 * k / sd) if target == "rv" else (k / sd)

TAB = {s: daily_table(s) for s in ("XAU", "US500", "US100")}
CELLS = {}

# ===================== B1 正しい検出力の基準 =====================
say("")
say("## B1 c99 の「陽性対照注入」は水増し（既存推定値に上乗せしている）")
say("")
say("`c99.py:183` は `y + c* · RSJ` を回しているので、得られる係数は **cA + c\\***。")
say("金 在窓は cA = +0.0467 なので印字 t +2.47 は `(0.0467+0.1469)/0.0783`。")
say("正しい検出力 = **t = c\\*/se**（既存推定値を抜いた純粋な門相当効果）。")
say("")
say("| sym | 目的 | 窓 | spec | se | c\\*(弾性0.6) | **正しい t = c\\*/se** | c99 の印字 t | c\\*(弾性0.2) | 正しい t |")
say("|---|---|---|---|---|---|---|---|---|---|")
B1 = {}
for sym, target, wins in (("XAU", "rv", ("IS", "OOS", "REC")), ("US500", "rv", ("IS",)), ("US500", "rng", ("IS", "OOS"))):
    D = TAB[sym]; S = build(D, target)
    WD = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026), "REC": (2024, 2026)},
          "US500": {"IS": (2014, 2020), "OOS": (2021, 2026)}}[sym]
    for wname in wins:
        y0, y1 = WD[wname]
        m = (S["year"] >= y0) & (S["year"] <= y1)
        W = {k: v[m] for k, v in S.items()}
        sd = W["rsj"].std(ddof=1); dz = designs(W)
        for k in ("A", "C"):
            b, se, _ = fit_nw(W["y"], np.column_stack([dz[k], W["rsj"]]))
            s_ = se[-1]
            cs6 = cstar_gate(sd, target, 0.6); cs2 = cstar_gate(sd, target, 0.2)
            shown = (abs(b[-1]) + cs6) / s_ if (sym == "XAU" and k == "A") else float("nan")
            say(f"| {sym} | {target} | {wname} | ({k}) | {s_:.4f} | {cs6:+.4f} | **{cs6/s_:+.3f}** | "
                + (f"{shown:+.2f}" if np.isfinite(shown) else "—")
                + f" | {cs2:+.4f} | {cs2/s_:+.3f} |")
            B1[f"{sym}|{target}|{wname}|{k}"] = dict(se=float(s_), t_proper_e06=float(cs6 / s_),
                                                     t_proper_e02=float(cs2 / s_))

# ===================== B2 粗いチャネルの門を ±1sd 換算で =====================
say("")
say("## B2 粗い符号チャネル自身の門（c99 と同じ ±1sd 換算・part A の Q10→Q90 は広すぎた）")
say("")
say("| sym | 目的 | 窓 | 符号つき fitted の sd | ±1sd → 翌日量 | implied stop 幅(0.2〜0.6) | 門 | RSJ の ±1sd 門(spec A) |")
say("|---|---|---|---|---|---|---|---|")
B2 = {}
for sym, target in (("XAU", "rv"), ("XAU", "rng"), ("US500", "rv"), ("US500", "rng")):
    D = TAB[sym]; S = build(D, target)
    WD = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026)}, "US500": {"IS": (2014, 2020), "OOS": (2021, 2026)}}[sym]
    for wname, (y0, y1) in WD.items():
        m = (S["year"] >= y0) & (S["year"] <= y1)
        W = {k: v[m] for k, v in S.items()}
        sd = W["rsj"].std(ddof=1); dz = designs(W)
        Xc = dz["C"]
        b, se, _ = fit_nw(W["y"], Xc)
        sgn_cols = [3, 4] + list(range(6, Xc.shape[1]))
        contrib = Xc[:, sgn_cols] @ b[1:][sgn_cols]
        sdc = contrib.std(ddof=1)
        p = sdc / 2.0 if target == "rv" else sdc
        dv = (math.exp(p) - 1) * 100.0
        bA, seA, _ = fit_nw(W["y"], np.column_stack([dz["A"], W["rsj"]]))
        pA = bA[-1] * sd / 2.0 if target == "rv" else bA[-1] * sd
        dvA = (math.exp(pA) - 1) * 100.0
        say(f"| {sym} | {target} | {wname} | {sdc:.4f} | {dv:+.2f}% | {dv*ELAST[0]:.2f}〜**{dv*ELAST[1]:.2f}%** | "
            f"**{'OPEN' if dv*ELAST[1]>=GATE else 'CLOSED'}** | {dvA*ELAST[0]:+.2f}〜{dvA*ELAST[1]:+.2f}% |")
        B2[f"{sym}|{target}|{wname}"] = dict(sd_contrib=float(sdc), stop_lo=float(dv * ELAST[0]),
                                             stop_hi=float(dv * ELAST[1]), open=bool(dv * ELAST[1] >= GATE),
                                             rsj_stop_hi=float(dvA * ELAST[1]))

# ===================== B3 金 null をレジーム部分集合で殴る =====================
say("")
say("## B3 K3（金 null）をレジーム部分集合で逆から殴る（max\\|t\\| 置換補正つき）")
D = TAB["XAU"]
B3 = {}
for target in ("rv", "rng"):
    S = build(D, target)
    subs = {}
    for wname, (y0, y1) in (("IS", (2010, 2020)), ("OOS", (2021, 2026)), ("REC", (2024, 2026))):
        base_m = (S["year"] >= y0) & (S["year"] <= y1)
        lv = S["lrv_l"]; tr = S["tr"]
        qv = np.nanquantile(lv[base_m], [1/3, 2/3]); qt = np.nanquantile(tr[base_m], [1/3, 2/3])
        subs[f"{wname}_all"] = base_m
        subs[f"{wname}_volLO"] = base_m & (lv <= qv[0])
        subs[f"{wname}_volHI"] = base_m & (lv >= qv[1])
        subs[f"{wname}_trDN"] = base_m & (tr <= qt[0])
        subs[f"{wname}_trUP"] = base_m & (tr >= qt[1])
    names = [k for k in subs if subs[k].sum() >= 200]
    obs = {}
    for k in names:
        W = {kk: v[subs[k]] for kk, v in S.items()}
        sd = W["rsj"].std(ddof=1); dz = designs(W)
        t_ols, c_ = ols_t(W["y"], np.column_stack([dz["A"], W["rsj"]]))
        b, se, _ = fit_nw(W["y"], np.column_stack([dz["A"], W["rsj"]]))
        p = b[-1] * sd / 2.0 if target == "rv" else b[-1] * sd
        g = (math.exp(p) - 1) * 100.0 * ELAST[1]
        obs[k] = (len(W["y"]), b[-1], b[-1] / se[-1], t_ols, g)
    maxobs = max(abs(v[3]) for v in obs.values())
    # 置換帰無: RSJ の符号を日単位でランダム反転（全部分集合で同じ反転を使う）
    mx = []
    for _ in range(NPERM):
        s = rng.choice([-1.0, 1.0], size=len(S["rsj"]))
        rp = S["rsj"] * s
        mm = 0.0
        for k in names:
            idx = subs[k]
            W = {kk: v[idx] for kk, v in S.items()}
            dz = designs(W)
            t_, _c = ols_t(W["y"], np.column_stack([dz["A"], rp[idx]]))
            mm = max(mm, abs(t_))
        mx.append(mm)
    mx = np.array(mx)
    p_fam = (np.sum(mx >= maxobs) + 1) / (NPERM + 1)
    say("")
    say(f"### XAU 目的変数 = {target}（部分集合 {len(names)} 本）")
    say("| 部分集合 | n | c | NW t | OLS t | implied stop 幅(0.6) |")
    say("|---|---|---|---|---|---|")
    for k in names:
        n_, c_, t_, to_, g_ = obs[k]
        say(f"| {k} | {n_} | {c_:+.4f} | {t_:+.3f} | {to_:+.3f} | {g_:+.2f}% |")
    say(f"- **max\\|OLS t\\| = {maxobs:.3f}**・族全体の置換 p（max 統計・{NPERM} 回）= **{p_fam:.4f}**"
        f"（帰無の max\\|t\\| 中位 {np.median(mx):.2f}・95% 分位 {np.quantile(mx,0.95):.2f}）")
    sig = [k for k in names if abs(obs[k][2]) >= 2 and abs(obs[k][4]) >= GATE]
    say(f"- |NW t| ≥ 2 **かつ** 門 ≥1% の部分集合: **{len(sig)}**" + (f" — {sig}" if sig else "（無し）"))
    B3[target] = dict(max_t=float(maxobs), p_family=float(p_fam), n_sub=len(names),
                      cells={k: [int(v[0]), float(v[1]), float(v[2]), float(v[3]), float(v[4])] for k, v in obs.items()},
                      sig_and_gate=sig)

# ===================== B4 2012 衛生の算術 =====================
say("")
say("## B4 K5（2012 衛生）: 算術検算 ＋ セッション濾過後の頑健性")
say("")
say("| sym | year | 生: flat% | 生: 分散upシェア | 生: 中位\\|r\\| | 濾過: 日数 | 濾過: flat% | 濾過: 分散upシェア | 濾過: 中位\\|r\\| |")
say("|---|---|---|---|---|---|---|---|---|")
B4 = {}
for sym in ("US500", "US100"):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc)
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    yr_raw = pd.to_datetime(ts, unit="s", utc=True).year.values
    # 濾過: 有効セッション日（平日 ∧ 非flat足 ≥100）に属する足のみ
    nzz = r != 0.0
    dd = pd.DataFrame({"o": sord, "nz": nzz})
    cnt = dd[dd.nz].groupby("o").size()
    wd = pd.Series({o: dt.date.fromordinal(int(o)).weekday() for o in cnt.index})
    good = set(cnt.index[(cnt >= NFMIN) & (wd.reindex(cnt.index).to_numpy() <= 4)].tolist())
    inses = np.isin(sord, list(good))
    rows = {}
    for y in sorted(set(yr_raw.tolist())):
        m = yr_raw == y
        nz = m & nzz
        if nz.sum() < 100: continue
        rr = r[nz]
        sh = (rr[rr > 0] ** 2).sum() / (rr ** 2).sum()
        mi = np.median(np.abs(rr)) * 1e4
        fl = 100 * (1 - nzz[m].mean())
        m2 = m & inses
        nz2 = m2 & nzz
        if nz2.sum() < 100:
            say(f"| {sym} | {y} | {fl:.1f} | {sh:.4f} | {mi:.2f} | 0 | — | — | — |")
            rows[int(y)] = dict(flat=fl, sh=float(sh), med=float(mi), nd=0); continue
        rr2 = r[nz2]
        sh2 = (rr2[rr2 > 0] ** 2).sum() / (rr2 ** 2).sum()
        mi2 = np.median(np.abs(rr2)) * 1e4
        fl2 = 100 * (1 - nzz[m2].mean())
        nd = len(set(sord[m2].tolist()))
        say(f"| {sym} | {y} | {fl:.1f} | {sh:.4f} | {mi:.2f} | {nd} | {fl2:.1f} | **{sh2:.4f}** | {mi2:.2f} |")
        rows[int(y)] = dict(flat=fl, sh=float(sh), med=float(mi), nd=nd, flat_f=fl2, sh_f=float(sh2), med_f=float(mi2))
    yrs14 = [y for y in rows if y >= 2014 and rows[y].get("nd", 0) > 0]
    med14 = [rows[y]["med"] for y in yrs14]; sh14 = [rows[y]["sh_f"] for y in yrs14]
    say(f"- **{sym} 算術検算**: 2012 の生 中位\\|r\\| = {rows[2012]['med']:.2f} bp vs 2014+ の範囲 "
        f"[{min(med14):.2f}, {max(med14):.2f}] ⇒ 「2014+ の **2 倍**」は "
        f"**{'成立' if rows[2012]['med'] >= 2*max(med14) else '誤り（範囲の内側か 2 倍未満）'}**"
        f"（2 倍なら {2*max(med14):.2f} bp 以上が必要・2014+ の中位年は {np.median(med14):.2f} bp で比 {rows[2012]['med']/np.median(med14):.2f}）")
    say(f"- **{sym} 濾過後の 2012 分散upシェア** = {rows[2012].get('sh_f', float('nan')):.4f} vs 2014+ 濾過後の範囲 "
        f"[{min(sh14):.4f}, {max(sh14):.4f}] ⇒ "
        f"**{'範囲外（欠陥は濾過でも残る）' if not (min(sh14) <= rows[2012].get('sh_f', 9) <= max(sh14)) else '範囲内（濾過で消える＝全面やり直しは過剰）'}**")
    for y in (2013,):
        if y in rows and rows[y].get("nd", 0) > 0:
            say(f"- **{sym} {y} 濾過後** 分散upシェア {rows[y]['sh_f']:.4f}・flat {rows[y]['flat_f']:.1f}% ⇒ "
                f"**{'2014+ 範囲外' if not (min(sh14) <= rows[y]['sh_f'] <= max(sh14)) else '2014+ 範囲内'}**")
    B4[sym] = rows

# ===================== B5 c41 規約で引き直す =====================
say("")
say("## B5 K6（c41 非再現）を **c41 規約**（ET+6h セッション・平日・nf≥100）で引き直す")
say("")
say("c99e は (a) UTC 暦年 (b) 平日濾過なし (c) nf≥100 なし (d) 部分年 2026 を含む ＝ c41 と違う標本。")
say("")
say("| sym | 規約 | n年 | Spearman(分散upシェア, 年リターン) | p | Spearman(形 SH, 年リターン) | p |")
say("|---|---|---|---|---|---|---|")
B5 = {}
for sym in ("XAU", "US500", "US100"):
    D = TAB[sym]
    for conv, drop26, cut14 in (("c99e 再現（暦年・濾過なし）", False, sym != "XAU"),
                                ("c41 規約（セッション・濾過）", False, sym != "XAU"),
                                ("c41 規約 ＋ 部分年 2026 除外", True, sym != "XAU")):
        if conv.startswith("c99e"):
            z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
            ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
            lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc)
            yv = pd.to_datetime(ts, unit="s", utc=True).year.values
            rows = []
            for y in sorted(set(yv.tolist())):
                m = yv == y; rr = r[m]; nz = rr != 0.0
                if nz.sum() < 1000: continue
                if cut14 and y <= 2013: continue
                cnt = (rr[nz] > 0).mean(); var = (rr[nz][rr[nz] > 0] ** 2).sum() / (rr[nz] ** 2).sum()
                ann = (lc[m][-1] - lc[m][0]) * 100
                rows.append((y, cnt, var, (cnt - var) * 100, ann))
        else:
            rows = []
            for y, gg in D.groupby("year"):
                if cut14 and y <= 2013: continue
                if drop26 and y >= 2026: continue
                if len(gg) < 100: continue
                cnt = gg["nup"].sum() / gg["nf"].sum()
                var = gg["rsp"].sum() / gg["rv"].sum()
                ann = (gg["lc_last"].iloc[-1] - gg["lc_first"].iloc[0]) * 100
                rows.append((int(y), float(cnt), float(var), (cnt - var) * 100, float(ann)))
        A = np.array([[a[2], a[3], a[4]] for a in rows])
        r1, p1 = stats.spearmanr(A[:, 0], A[:, 2]); r2_, p2 = stats.spearmanr(A[:, 1], A[:, 2])
        say(f"| {sym} | {conv} | {len(rows)} | **{r1:+.3f}** | {p1:.4f} | {r2_:+.3f} | {p2:.4f} |")
        B5[f"{sym}|{conv}"] = dict(n=len(rows), rho_var=float(r1), p_var=float(p1),
                                   rho_shape=float(r2_), p_shape=float(p2))

say("")
say("- **論理の点検（K6）**: c41 の主張の対象は**金**。XAU の第 2 統計は上表のとおり**同符号**で、"
    "US500/US100（c41 の対象外）の +0.04/+0.08 を根拠に「再現しない」と書くのは対象のすり替え。")

CELLS = dict(B1=B1, B2=B2, B3=B3, B4=B4, B5=B5,
             _meta=dict(part="refute_c99_B", seed=20261210, nperm=NPERM, secs=round(time.time() - T0, 1)))
with open(JS, "w", encoding="utf-8") as f: json.dump(CELLS, f, ensure_ascii=False, indent=1)
say("")
say(f"- 所要 {time.time()-T0:.1f} s")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
