# -*- coding: utf-8 -*-
"""
[REFUTE cycle99 / part C] 2026-12-10 — **自分の B2 を自分で殴る**
B2 は粗い符号チャネルの門を `sd(fitted)` で測った。だが 6 本の自由係数の fitted の sd は
**帰無のもとでも** ≈ sqrt(k/n)·sd(y) だけ膨らむ。つまり B2 の「XAU でも門 OPEN」は
私が c99 を責めた水増しと同じ病気かもしれない。コードで確かめる。

C1 符号反転の置換帰無（|r_d| を保ったまま r_d の符号だけ乱す）で sd(fitted) の帰無分布を出す。
C2 帰無補正した有効 sd で門を引き直す。
C3 在→外に**移送**した符号つき寄与（推定ノイズを含まない）の sd で門を引き直す。
C4 符号つきブロックの増分 F 検定。
C5 spec (C) の cC の 95% 区間が「門が開く大きさ」を含むか（＝取り下げが成立するか）。

読取りと分析のみ。既存 npz の後処理のみ。seed 20261210。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c99_coarse_gate_selfcheck.md")
JS = os.path.join(DATA, "refute_c99_coarse_gate_cells.json")
NY = "America/New_York"; NFMIN = 100; NWLAG = 5
ELAST = (0.2, 0.6); GATE = 1.0; NPERM = 500
rng = np.random.default_rng(20261210)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [REFUTE c99 / C] 自分の B2 の自己点検（fitted の sd は帰無でも膨らむ） — {time.strftime('%Y-%m-%d %H:%M')}")

def fit_nw(y, X, lag=NWLAG):
    y = np.asarray(y, float); X = np.asarray(X, float); n = len(y)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Z = np.column_stack([np.ones(n), (X - X.mean(axis=0)) / sc])
    Q, R = np.linalg.qr(Z); b = np.linalg.solve(R, Q.T @ y); u = y - Z @ b
    Ri = np.linalg.inv(R); G = Ri @ Ri.T
    W = Z * u[:, None]; S = W.T @ W
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1); C = W[l:].T @ W[:-l]; S = S + w * (C + C.T)
    se = np.sqrt(np.diag(G @ S @ G))
    b2 = b.copy(); s2 = se.copy(); b2[1:] = b[1:] / sc; s2[1:] = se[1:] / sc
    return b2, s2, u, b, Z, sc

def daily_table(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc); flat = r == 0.0
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    keep = ~flat; rr2 = r[keep] ** 2; up = (r[keep] > 0).astype(float)
    df = pd.DataFrame({"o": sord[keep], "lc": lc[keep], "r2": rr2, "r2p": rr2 * up, "r2m": rr2 * (1 - up)})
    g = df.groupby("o", sort=True)
    D = pd.DataFrame({"lc_last": g["lc"].last(), "lc_max": g["lc"].max(), "lc_min": g["lc"].min(),
                      "rv": g["r2"].sum(), "rsp": g["r2p"].sum(), "rsm": g["r2m"].sum(), "nf": g["r2"].size()})
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index]); D["wd"] = D["date"].dt.weekday
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    D["lrv"] = np.log(D["rv"]); D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["lrng"] = np.log((D["lc_max"] - D["lc_min"]).clip(lower=1e-8))
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["lrv5"] = D["lrv"].rolling(5).mean(); D["lrng5"] = D["lrng"].rolling(5).mean()
    D["year"] = D["date"].dt.year
    return D

def build(D, target):
    if target == "rv":
        y = D["lrv"].to_numpy()[1:]; p1 = D["lrv"].to_numpy()[:-1]; p5 = D["lrv5"].to_numpy()[:-1]
    else:
        y = D["lrng"].to_numpy()[1:]; p1 = D["lrng"].to_numpy()[:-1]; p5 = D["lrng5"].to_numpy()[:-1]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]; year = D["year"].to_numpy()[:-1]
    ok = np.isfinite(y) & np.isfinite(p1) & np.isfinite(p5) & np.isfinite(r) & np.isfinite(rsj)
    return dict(y=y[ok], p1=p1[ok], p5=p5[ok], r=r[ok], rsj=rsj[ok], year=year[ok])

def signed_cols(r, qs):
    """符号つき列のみ（r, sign(r), 五分位ダミー 4 本）= 6 本"""
    return np.column_stack([r, np.sign(r)] + [(r > t_).astype(float) for t_ in qs])

def mag_cols(W):
    """大きさ・持続のみ（|r|, r², lag）"""
    return np.column_stack([W["p1"], W["p5"], np.abs(W["r"]), W["r"] ** 2])

def to_pct(x, target):
    p = x / 2.0 if target == "rv" else x
    return (math.exp(abs(p)) - 1) * 100.0

WIN = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026)}, "US500": {"IS": (2014, 2020), "OOS": (2021, 2026)}}
TAB = {s: daily_table(s) for s in ("XAU", "US500")}
C = {}

say("")
say("## C1-C2 置換帰無（|r_d| 固定・符号のみ乱す）で sd(fitted 符号つき寄与) を補正")
say("")
say("| sym | 目的 | 窓 | n | sd(fitted) 観測 | 帰無 中位 | 帰無 95% | 置換 p | 帰無補正 有効 sd | 補正後 stop 幅 | 門 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
for sym in ("XAU", "US500"):
    D = TAB[sym]
    for target in ("rv", "rng"):
        S = build(D, target)
        for wname, (y0, y1) in WIN[sym].items():
            m = (S["year"] >= y0) & (S["year"] <= y1)
            W = {k: v[m] for k, v in S.items()}
            n = len(W["y"]); M = mag_cols(W)
            qs = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8])
            SG = signed_cols(W["r"], qs)
            X = np.column_stack([M, SG])
            b, se, u, bs, Z, sc = fit_nw(W["y"], X)
            k0 = M.shape[1]
            fit_obs = (SG - SG.mean(axis=0)) @ b[1:][k0:]
            sd_obs = fit_obs.std(ddof=1)
            nulls = []
            for _ in range(NPERM):
                s = rng.choice([-1.0, 1.0], size=n)
                rp = np.abs(W["r"]) * s
                qp = np.quantile(rp, [0.2, 0.4, 0.6, 0.8])
                SGp = signed_cols(rp, qp)
                Xp = np.column_stack([M, SGp])
                try:
                    bp, *_ = fit_nw(W["y"], Xp)
                except np.linalg.LinAlgError:
                    continue
                nulls.append(((SGp - SGp.mean(axis=0)) @ bp[1:][k0:]).std(ddof=1))
            nulls = np.array(nulls)
            med = np.median(nulls); q95 = np.quantile(nulls, 0.95)
            p = (np.sum(nulls >= sd_obs) + 1) / (len(nulls) + 1)
            eff = math.sqrt(max(0.0, sd_obs ** 2 - med ** 2))
            dv = to_pct(eff, target)
            say(f"| {sym} | {target} | {wname} | {n} | {sd_obs:.4f} | {med:.4f} | {q95:.4f} | **{p:.4f}** | "
                f"**{eff:.4f}** | {dv*ELAST[0]:.2f}〜**{dv*ELAST[1]:.2f}%** | "
                f"**{'OPEN' if dv*ELAST[1]>=GATE else 'CLOSED'}** |")
            C[f"C12|{sym}|{target}|{wname}"] = dict(n=n, sd_obs=float(sd_obs), null_med=float(med),
                                                    null_q95=float(q95), p_perm=float(p), sd_eff=float(eff),
                                                    stop_lo=float(dv * ELAST[0]), stop_hi=float(dv * ELAST[1]),
                                                    open=bool(dv * ELAST[1] >= GATE))

say("")
say("## C3 在→外に**移送**した符号つき寄与（推定ノイズを含まない・最も厳しい測り方）")
say("")
say("| sym | 目的 | 在で推定 → 外で適用: sd | 外の stop 幅 | 門 | 外で推定した場合の sd（参考） |")
say("|---|---|---|---|---|---|")
for sym in ("XAU", "US500"):
    D = TAB[sym]
    for target in ("rv", "rng"):
        S = build(D, target)
        mi = (S["year"] >= WIN[sym]["IS"][0]) & (S["year"] <= WIN[sym]["IS"][1])
        mo = (S["year"] >= WIN[sym]["OOS"][0]) & (S["year"] <= WIN[sym]["OOS"][1])
        Wi = {k: v[mi] for k, v in S.items()}; Wo = {k: v[mo] for k, v in S.items()}
        qs = np.quantile(Wi["r"], [0.2, 0.4, 0.6, 0.8])
        Mi = mag_cols(Wi); SGi = signed_cols(Wi["r"], qs)
        b, *_ = fit_nw(Wi["y"], np.column_stack([Mi, SGi]))
        k0 = Mi.shape[1]; beta = b[1:][k0:]
        SGo = signed_cols(Wo["r"], qs)      # 在の切り方をそのまま外へ
        fo = (SGo - SGo.mean(axis=0)) @ beta
        sdo = fo.std(ddof=1); dv = to_pct(sdo, target)
        Mo = mag_cols(Wo); SGo2 = signed_cols(Wo["r"], np.quantile(Wo["r"], [0.2, 0.4, 0.6, 0.8]))
        bo, *_ = fit_nw(Wo["y"], np.column_stack([Mo, SGo2]))
        sdo2 = ((SGo2 - SGo2.mean(axis=0)) @ bo[1:][k0:]).std(ddof=1)
        say(f"| {sym} | {target} | {sdo:.4f} | {dv*ELAST[0]:.2f}〜**{dv*ELAST[1]:.2f}%** | "
            f"**{'OPEN' if dv*ELAST[1]>=GATE else 'CLOSED'}** | {sdo2:.4f} |")
        C[f"C3|{sym}|{target}"] = dict(sd_transport=float(sdo), stop_hi=float(dv * ELAST[1]),
                                       open=bool(dv * ELAST[1] >= GATE), sd_oos_insample=float(sdo2))

say("")
say("## C5 spec (C) の cC の 95% 区間は「門が開く大きさ」を含むか（＝取り下げは成立するか）")
say("")
say("| sym | 目的 | 窓 | cC | se_C | cC の 95% 区間 | 門が開く \\|c\\|（弾性0.6） | 区間は門を含む？ | 弾性0.2 の門 \\|c\\| | 含む？ |")
say("|---|---|---|---|---|---|---|---|---|---|")
for sym, target, wnames in (("US500", "rng", ("IS", "OOS")), ("US500", "rv", ("IS",)), ("XAU", "rv", ("IS", "OOS"))):
    D = TAB[sym]; S = build(D, target)
    for wname in wnames:
        y0, y1 = WIN[sym][wname]
        m = (S["year"] >= y0) & (S["year"] <= y1)
        W = {k: v[m] for k, v in S.items()}
        sd = W["rsj"].std(ddof=1)
        qs = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8])
        X = np.column_stack([W["p1"], W["p5"], np.abs(W["r"]), W["r"], np.sign(W["r"]), W["r"] ** 2]
                            + [(W["r"] > t_).astype(float) for t_ in qs] + [W["rsj"]])
        b, se, *_ = fit_nw(W["y"], X)
        cC = b[-1]; s_ = se[-1]
        lo, hi = cC - 1.96 * s_, cC + 1.96 * s_
        k6 = (2.0 if target == "rv" else 1.0) * math.log(1 + GATE / 100 / 0.6) / sd
        k2 = (2.0 if target == "rv" else 1.0) * math.log(1 + GATE / 100 / 0.2) / sd
        in6 = (lo <= -k6 <= hi) or (lo <= k6 <= hi)
        in2 = (lo <= -k2 <= hi) or (lo <= k2 <= hi)
        say(f"| {sym} | {target} | {wname} | {cC:+.4f} | {s_:.4f} | [{lo:+.4f}, {hi:+.4f}] | {k6:.4f} | "
            f"**{'含む ⇒ 門を閉じられない' if in6 else '含まない ⇒ 閉じられる'}** | {k2:.4f} | "
            f"{'含む' if in2 else '含まない'} |")
        C[f"C5|{sym}|{target}|{wname}"] = dict(cC=float(cC), se=float(s_), ci=[float(lo), float(hi)],
                                               k_gate_e06=float(k6), k_gate_e02=float(k2),
                                               ci_contains_gate_e06=bool(in6), ci_contains_gate_e02=bool(in2))

C["_meta"] = dict(part="refute_c99_C", seed=20261210, nperm=NPERM, secs=round(time.time() - T0, 1))
with open(JS, "w", encoding="utf-8") as f: json.dump(C, f, ensure_ascii=False, indent=1)
say("")
say(f"- 所要 {time.time()-T0:.1f} s")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
