# -*- coding: utf-8 -*-
"""
[REFUTE cycle99 / part A] 2026-12-10 — 反証レーン（補遺 C: 文章でなくコードで壊す）
標的 = cycle99 の **自己破壊の手続き**（c99b/c99c が裸の |t|<2 で C1 と「門を越えたセル」を取り下げた）。
事前固定 = data/refute_c99_prereg.md（この実行の前に書いた・数字を見る前）。

独立実装: セッション写像は pandas tz_convert ではなく **US DST 規則を自前実装した整数演算**、
解は **標準化 + QR**（c99 は生スケール + np.linalg.inv）。A0 でまず c99 の印字桁を再現する。

A0 再現 / A1 検出力監査（本命） / A2 t 崩壊の分解 / A3 縮みの Hausman 型 bootstrap /
A4 門の範疇の誤り（粗いチャネル単独の門・残差 sd 門） / A5 数値条件 / A6 先読み監査 / A10 spec 多重性。

読取りと分析のみ。既存 npz の後処理のみ。書込は AUREL_RESEARCH/ 配下のみ。seed 20261210。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "refute_c99_power_audit.md")
JS = os.path.join(DATA, "refute_c99_power_cells.json")
NY = "America/New_York"; NFMIN = 100; NWLAG = 5
ELAST = (0.2, 0.6); GATE = 1.0
NBOOT = 2000
rng = np.random.default_rng(20261210)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)

say(f"# [REFUTE c99 / A] 自己破壊の検出力監査 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/refute_c99_power_audit.py)")
say("- 事前固定: `data/refute_c99_prereg.md`／独立実装（自前 DST 規則 + 標準化 QR）")

# ---------------- 独立なセッション写像（自前 DST 規則） ----------------
def nth_weekday_utc(year, month, weekday, n, hour):
    """month の n 番目の weekday(0=Mon) の hour:00 UTC epoch 秒"""
    d = dt.date(year, month, 1)
    off = (weekday - d.weekday()) % 7
    d = d + dt.timedelta(days=off + 7 * (n - 1))
    return int(dt.datetime(d.year, d.month, d.day, hour, tzinfo=dt.timezone.utc).timestamp())

def et_offset_sec(ts):
    """US 東部時間のオフセット秒（自前規則: 3月第2日曜 07:00Z 〜 11月第1日曜 06:00Z は -4h、他は -5h）"""
    yrs = pd.to_datetime(ts, unit="s", utc=True).year.values
    off = np.full(len(ts), -5 * 3600, dtype=np.int64)
    for y in np.unique(yrs):
        a = nth_weekday_utc(int(y), 3, 6, 2, 7)    # 2nd Sunday March 02:00 EST = 07:00Z
        b = nth_weekday_utc(int(y), 11, 6, 1, 6)   # 1st Sunday Nov 02:00 EDT = 06:00Z
        m = (yrs == y) & (ts >= a) & (ts < b)
        off[m] = -4 * 3600
    return off

# ---------------- 標準化 + QR の OLS/NW ----------------
def fit_nw(y, X, lag=NWLAG, want_cond=False):
    y = np.asarray(y, float); X = np.asarray(X, float); n = len(y)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Xs = (X - X.mean(axis=0)) / sc
    Z = np.column_stack([np.ones(n), Xs])
    Q, R = np.linalg.qr(Z)
    b = np.linalg.solve(R, Q.T @ y)
    u = y - Z @ b
    Rinv = np.linalg.inv(R); G = Rinv @ Rinv.T
    W = Z * u[:, None]
    S = W.T @ W
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        C = W[l:].T @ W[:-l]; S = S + w * (C + C.T)
    V = G @ S @ G
    se = np.sqrt(np.diag(V))
    b_raw = b.copy(); se_raw = se.copy()
    b_raw[1:] = b[1:] / sc; se_raw[1:] = se[1:] / sc
    r2 = 1 - (u ** 2).sum() / ((y - y.mean()) ** 2).sum()
    cond = np.linalg.cond(np.column_stack([np.ones(n), X])) if want_cond else np.nan
    return b_raw, se_raw, u, r2, cond

def ols_last(y, X):
    n = len(y)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Xs = (X - X.mean(axis=0)) / sc
    Z = np.column_stack([np.ones(n), Xs])
    b = np.linalg.lstsq(Z, y, rcond=None)[0]
    return b[-1] / sc[-1]

def partial_r2(target, X):
    """target を X（+定数）に回した R²"""
    n = len(target)
    sc = X.std(axis=0, ddof=0).copy(); sc[sc == 0] = 1.0
    Z = np.column_stack([np.ones(n), (X - X.mean(axis=0)) / sc])
    b = np.linalg.lstsq(Z, target, rcond=None)[0]
    u = target - Z @ b
    return 1 - (u ** 2).sum() / ((target - target.mean()) ** 2).sum(), u

# ---------------- 日次表 ----------------
def daily_table(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc); flat = r == 0.0
    # --- 独立実装 ---
    off = et_offset_sec(ts)
    sord_mine = ((ts + off + 6 * 3600) // 86400) + dt.date(1970, 1, 1).toordinal()
    # --- c99 の実装 ---
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord_c99 = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    agree = float((sord_mine == sord_c99).mean())
    say(f"- {sym}: npz {len(ts)} 本・セッション写像 自前 DST 規則 vs c99 pandas 一致率 **{agree:.6f}**"
        + ("" if agree == 1.0 else f"（不一致 {int((sord_mine!=sord_c99).sum())} 本）"))
    sord = sord_mine
    keep = ~flat
    rr2 = r[keep] ** 2; up = (r[keep] > 0).astype(float)
    df = pd.DataFrame({"o": sord[keep], "lc": lc[keep], "ts": ts[keep],
                       "r2": rr2, "r2p": rr2 * up, "r2m": rr2 * (1 - up)})
    g = df.groupby("o", sort=True)
    D = pd.DataFrame({"lc_last": g["lc"].last(), "lc_max": g["lc"].max(), "lc_min": g["lc"].min(),
                      "rv": g["r2"].sum(), "rsp": g["r2p"].sum(), "rsm": g["r2m"].sum(),
                      "nf": g["r2"].size(), "ts_min": g["ts"].min(), "ts_max": g["ts"].max()})
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index])
    D["wd"] = D["date"].dt.weekday
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    D["lrv"] = np.log(D["rv"]); D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["lrng"] = np.log((D["lc_max"] - D["lc_min"]).clip(lower=1e-8))
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["gap"] = np.r_[np.nan, np.diff(D["o"].to_numpy())]
    D["lrv5"] = D["lrv"].rolling(5).mean(); D["lrng5"] = D["lrng"].rolling(5).mean()
    D["year"] = D["date"].dt.year
    return D

def build(D, target):
    """target: 'rv' or 'rng'. lag 構造は c99b/c99c と同一"""
    if target == "rv":
        y = D["lrv"].to_numpy()[1:]; p1 = D["lrv"].to_numpy()[:-1]; p5 = D["lrv5"].to_numpy()[:-1]
        y2 = D["lrv"].to_numpy()[2:]
    else:
        y = D["lrng"].to_numpy()[1:]; p1 = D["lrng"].to_numpy()[:-1]; p5 = D["lrng5"].to_numpy()[:-1]
        y2 = D["lrng"].to_numpy()[2:]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]; year = D["year"].to_numpy()[:-1]
    o = D["o"].to_numpy()[:-1]
    y2 = np.r_[y2, np.nan]
    ok = np.isfinite(y) & np.isfinite(p1) & np.isfinite(p5) & np.isfinite(r) & np.isfinite(rsj)
    return dict(y=y[ok], y2=y2[ok], p1=p1[ok], p5=p5[ok], r=r[ok], rsj=rsj[ok], year=year[ok], o=o[ok])

def designs(W):
    """c99b/c99c と同一の spec A/B/C/D の統制行列（RSJ を除く）"""
    base = [W["p1"], W["p5"], np.abs(W["r"]), W["r"]]
    sg = np.sign(W["r"]); rq = W["r"] ** 2
    q = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8])
    dmy = [(W["r"] > t_).astype(float) for t_ in q]
    return {"A": np.column_stack(base),
            "B": np.column_stack(base + [sg, rq]),
            "C": np.column_stack(base + [sg, rq] + dmy),
            "D": np.column_stack([W["p1"], W["p5"], np.abs(W["r"])])}

def gate_pct(c, sd, target):
    """±1sd の予測子変化 → implied 相対 stop 幅 %（弾性 0.2/0.6）"""
    p = c * sd / 2.0 if target == "rv" else c * sd
    dv = (math.exp(p) - 1.0) * 100.0
    return dv, dv * ELAST[0], dv * ELAST[1]

def cstar_gate(sd, target):
    """門 1%（弾性 0.6）に相当する係数"""
    k = math.log(1.0 + GATE / 100.0 / ELAST[1])
    return (2.0 * k / sd) if target == "rv" else (k / sd)

WIN = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026), "REC": (2024, 2026)},
       "US500": {"IS": (2014, 2020), "OOS": (2021, 2026), "H1": (2014, 2017), "H2": (2018, 2020),
                 "H3": (2021, 2023), "H4": (2024, 2026)}}

TAB = {sym: daily_table(sym) for sym in ("XAU", "US500")}
CELLS = {}

# ======================= A6 先読み監査 =======================
say("")
say("## A6 先読み監査（RSJ_d の足と RV_{d+1} の足の時刻重なり）")
for sym, D in TAB.items():
    tmax = D["ts_max"].to_numpy()[:-1]; tmin = D["ts_min"].to_numpy()[1:]
    bad = int((tmax >= tmin).sum())
    gaps = (tmin - tmax) / 60.0
    say(f"- {sym}: 連続セッション対 {len(tmax)} 本・**重なり {bad} 本**"
        f"・間隔 中位 {np.median(gaps):.0f} 分（最小 {gaps.min():.0f} 分・最大 {gaps.max():.0f} 分）")
    CELLS.setdefault(sym, {})["lookahead_overlap"] = bad
    CELLS[sym]["gap_min_min"] = float(gaps.min())

# ======================= A0 / A1 / A2 / A5 / A10 =======================
say("")
say("## A0 再現 ＋ A1 検出力監査 ＋ A2 分解 ＋ A5 数値条件（spec A/B/C/D）")
say("")
say("| sym | 目的変数 | 窓 | n | sd(RSJ) | cA | tA | cB | tB | cC | tC | cD | tD | se_A | se_C | se膨張 | 縮み |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
ROWS = {}
for sym in ("XAU", "US500"):
    D = TAB[sym]
    for target in ("rv", "rng"):
        S = build(D, target)
        for wname, (y0, y1) in WIN[sym].items():
            m = (S["year"] >= y0) & (S["year"] <= y1)
            W = {k: v[m] for k, v in S.items()}
            n = len(W["y"]); sd = W["rsj"].std(ddof=1)
            dz = designs(W)
            res = {}
            for k in ("A", "B", "C", "D"):
                b, se, u, r2, cond = fit_nw(W["y"], np.column_stack([dz[k], W["rsj"]]),
                                            want_cond=(k == "C"))
                res[k] = dict(c=b[-1], se=se[-1], t=b[-1] / se[-1], r2=r2, cond=cond)
            se_infl = res["C"]["se"] / res["A"]["se"]
            shrink = abs(res["C"]["c"]) / max(abs(res["A"]["c"]), 1e-12)
            say(f"| {sym} | {target} | {wname} {y0}-{y1} | {n} | {sd:.4f} | "
                + " | ".join(f"{res[k]['c']:+.4f} | {res[k]['t']:+.3f}" for k in ("A", "B", "C", "D"))
                + f" | {res['A']['se']:.4f} | {res['C']['se']:.4f} | ×{se_infl:.3f} | ×{shrink:.3f} |")
            ROWS[(sym, target, wname)] = dict(n=n, sd=float(sd), cond_C=float(res["C"]["cond"]),
                                              **{f"{k}_{f}": float(res[k][f]) for k in "ABCD" for f in ("c", "se", "t")})

say("")
say("- **A5 数値条件**: " + " / ".join(
    f"{s} {tg} {w}: cond(Z_raw spec C) {ROWS[(s,tg,w)]['cond_C']:.3e}"
    for s, tg, w in [("US500", "rv", "IS"), ("US500", "rng", "IS"), ("XAU", "rv", "IS")]))

# ---- A1 本命: spec (C) の検出力 ----
say("")
say("## A1（本命）自己破壊に使った spec (B)(C) の検出力監査")
say("")
say("c99 は本体 §1-1 で spec (A) に**陽性対照を注入**して検出力を示した（`tinj` 行）。")
say("`c99b.py` / `c99c.py` の破壊条件は **裸の `|t|<2`** で、注入も MDE も一度も当てていない。")
say("")
say("| sym | 目的変数 | 窓 | spec | se | MDE=2se（門換算 stop%） | c\\*（門1%相当） | t_inj(c\\*) | t_inj(cA) | 力比 MDE/|cA| |")
say("|---|---|---|---|---|---|---|---|---|---|")
POW = {}
FOCUS = [("US500", "rv", "IS"), ("US500", "rv", "OOS"), ("US500", "rng", "IS"), ("US500", "rng", "OOS"),
         ("XAU", "rv", "IS"), ("XAU", "rv", "OOS")]
for sym, target, wname in FOCUS:
    D = TAB[sym]; S = build(D, target)
    y0, y1 = WIN[sym][wname]
    m = (S["year"] >= y0) & (S["year"] <= y1)
    W = {k: v[m] for k, v in S.items()}
    sd = W["rsj"].std(ddof=1); dz = designs(W)
    cA = ROWS[(sym, target, wname)]["A_c"]
    cs = cstar_gate(sd, target)
    for k in ("A", "B", "C"):
        X = np.column_stack([dz[k], W["rsj"]])
        b, se, *_ = fit_nw(W["y"], X)
        s_ = se[-1]
        mde = 2 * s_
        _, g1, g2 = gate_pct(mde, sd, target)
        bi, sei, *_ = fit_nw(W["y"] + cs * W["rsj"], X); t_cs = bi[-1] / sei[-1]
        bj, sej, *_ = fit_nw(W["y"] + abs(cA) * W["rsj"], X); t_ca = bj[-1] / sej[-1]
        ratio = mde / max(abs(cA), 1e-12)
        say(f"| {sym} | {target} | {wname} | ({k}) | {s_:.4f} | {mde:.4f}（{abs(g1):.2f}〜{abs(g2):.2f}%） | "
            f"{cs:+.4f} | **{t_cs:+.3f}** | **{t_ca:+.3f}** | {ratio:.3f} |")
        POW[f"{sym}|{target}|{wname}|{k}"] = dict(se=float(s_), mde=float(mde), mde_stop_hi=float(abs(g2)),
                                                  cstar=float(cs), t_inj_cstar=float(t_cs),
                                                  t_inj_cA=float(t_ca), power_ratio=float(ratio))

say("")
say("- 注: `t_inj(c*)` = 門 1%（弾性 0.6）相当の効果を y に**注入**したときの t。2 未満なら spec は門に無力。")
say("- 注: `t_inj(cA)` = spec (A) の点推定と同じ大きさの効果を注入したときの t。2 未満なら「(C) で消えた」は検出力不足と区別できない。")

# ======================= A3 Hausman 型 bootstrap =======================
say("")
say("## A3 縮み d = |cA| − |cC| のブロック bootstrap（B=%d・5 営業日／21 営業日ブロック）" % NBOOT)
say("")
say("| sym | 目的 | 窓 | ブロック | cA 95%CI | cC 95%CI | d 中位 | d 95%CI | P(d≤0) | P(\\|tC\\|≥2) | 吸収シェア 95%CI |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
BOOT = {}
for sym, target, wname in [("US500", "rv", "IS"), ("US500", "rng", "IS"), ("US500", "rng", "OOS")]:
    D = TAB[sym]; S = build(D, target)
    y0, y1 = WIN[sym][wname]
    m = (S["year"] >= y0) & (S["year"] <= y1)
    W = {k: v[m] for k, v in S.items()}
    n = len(W["y"])
    for bl in (5, 21):
        nb = n // bl
        idx = [np.arange(i * bl, (i + 1) * bl) for i in range(nb)]
        rest = np.arange(nb * bl, n)
        cAs = []; cCs = []; cDs = []; tCs = []
        for _ in range(NBOOT):
            pick = rng.integers(0, nb, size=nb)
            ii = np.concatenate([idx[p] for p in pick] + ([rest] if len(rest) else []))
            Wb = {k: v[ii] for k, v in W.items()}
            dzb = designs(Wb)
            try:
                cAs.append(ols_last(Wb["y"], np.column_stack([dzb["A"], Wb["rsj"]])))
                cCs.append(ols_last(Wb["y"], np.column_stack([dzb["C"], Wb["rsj"]])))
                cDs.append(ols_last(Wb["y"], np.column_stack([dzb["D"], Wb["rsj"]])))
                b, se, *_ = fit_nw(Wb["y"], np.column_stack([dzb["C"], Wb["rsj"]]))
                tCs.append(b[-1] / se[-1])
            except np.linalg.LinAlgError:
                pass
        cAs = np.array(cAs); cCs = np.array(cCs); cDs = np.array(cDs); tCs = np.array(tCs)
        d = np.abs(cAs) - np.abs(cCs)
        ab = 1.0 - np.abs(cAs) / np.maximum(np.abs(cDs), 1e-12)
        qa = np.quantile(cAs, [0.025, 0.975]); qc = np.quantile(cCs, [0.025, 0.975])
        qd = np.quantile(d, [0.025, 0.975]); qab = np.quantile(ab, [0.025, 0.975]) * 100
        say(f"| {sym} | {target} | {wname} | {bl}d | [{qa[0]:+.4f}, {qa[1]:+.4f}] | [{qc[0]:+.4f}, {qc[1]:+.4f}] | "
            f"{np.median(d):+.4f} | [{qd[0]:+.4f}, {qd[1]:+.4f}] | {np.mean(d<=0):.3f} | "
            f"**{np.mean(np.abs(tCs)>=2):.3f}** | [{qab[0]:.1f}, {qab[1]:.1f}] pp |")
        BOOT[f"{sym}|{target}|{wname}|{bl}"] = dict(
            ciA=[float(x) for x in qa], ciC=[float(x) for x in qc], d_med=float(np.median(d)),
            ciD=[float(x) for x in qd], p_d_le0=float(np.mean(d <= 0)),
            p_tC_sig=float(np.mean(np.abs(tCs) >= 2)), ci_absorb=[float(x) for x in qab], nb=int(nb))

# ======================= A4 門の範疇の誤り =======================
say("")
say("## A4 門の論理: 「r_d の再パッケージ」は門を閉じない（r_d も同時刻に観測できる）")
say("")
say("c99 は『RSJ は粗い符号チャネルの再パッケージ』を理由に**門を越えた主張を取り下げた**が、")
say("門は「設計に使える量か」を問う述語で、情報の新規性とは別。粗いチャネル**自身**の門を測る。")
say("")
say("| sym | 目的 | 窓 | r_d 柔軟項の fitted レンジ幅（Q1→Q5） | implied stop 幅 | 門 | 残差 sd(RSJ) | 生sd門 | 残差sd門 |")
say("|---|---|---|---|---|---|---|---|---|")
A4 = {}
for sym, target, wname in FOCUS:
    D = TAB[sym]; S = build(D, target)
    y0, y1 = WIN[sym][wname]
    m = (S["year"] >= y0) & (S["year"] <= y1)
    W = {k: v[m] for k, v in S.items()}
    n = len(W["y"]); sd = W["rsj"].std(ddof=1); dz = designs(W)
    # 粗いチャネル単独（RSJ 無し）: spec C の統制だけで回し、r_d 関連項の fitted 寄与の五分位幅
    Xc = dz["C"]
    b, se, u, r2, _ = fit_nw(W["y"], Xc)
    # r_d 関連列 = index 2(|r|),3(r),4(sign),5(r^2),6..9(dummy) ; |r| は「大きさ」なので符号チャネルは 3,4,5..9 のうち符号つきのみ
    sgn_cols = [3, 4] + list(range(6, Xc.shape[1]))     # r, sign(r), 五分位ダミー（= 符号つき）
    contrib = Xc[:, sgn_cols] @ b[1:][sgn_cols]
    q = np.quantile(W["r"], [0.1, 0.9])
    lo = contrib[W["r"] <= q[0]].mean(); hi = contrib[W["r"] >= q[1]].mean()
    spread = hi - lo
    p = spread / 2.0 if target == "rv" else spread
    dv = (math.exp(abs(p)) - 1) * 100.0
    g2 = dv * ELAST[1]; g1 = dv * ELAST[0]
    # 残差 sd(RSJ) と門の整合
    r2p, ures = partial_r2(W["rsj"], Xc)
    sd_res = ures.std(ddof=1)
    cC = ROWS[(sym, target, wname)]["C_c"]
    _, _, graw = gate_pct(cC, sd, target)
    _, _, gres = gate_pct(cC, sd_res, target)
    say(f"| {sym} | {target} | {wname} | {spread:+.4f} | {g1:.2f}〜**{g2:.2f}%** | "
        f"**{'OPEN' if abs(g2)>=GATE else 'CLOSED'}** | {sd_res:.4f}（R² {r2p:.3f}） | {graw:+.3f}% | {gres:+.3f}% |")
    A4[f"{sym}|{target}|{wname}"] = dict(coarse_spread=float(spread), coarse_stop_lo=float(g1),
                                         coarse_stop_hi=float(g2), coarse_open=bool(abs(g2) >= GATE),
                                         sd_resid=float(sd_res), r2_rsj_on_C=float(r2p),
                                         gate_rawsd=float(graw), gate_ressd=float(gres))

# ======================= A10 spec 多重性 =======================
say("")
say("## A10 破壊の spec 依存（(B) で |t|≥2 のセルがあるか）")
bt = [(k, ROWS[k]["B_t"], ROWS[k]["C_t"], ROWS[k]["A_t"]) for k in ROWS]
sig_b = [(k, b) for k, b, c, a in bt if abs(b) >= 2]
say(f"- spec (B) で |t| ≥ 2 のセル: **{len(sig_b)} / {len(bt)}** " +
    ("— " + ", ".join(f"{k[0]}/{k[1]}/{k[2]} t {b:+.2f}" for k, b in sig_b) if sig_b else "（無し）"))
sig_c = [(k, c) for k, b, c, a in bt if abs(c) >= 2]
say(f"- spec (C) で |t| ≥ 2 のセル: **{len(sig_c)} / {len(bt)}** " +
    ("— " + ", ".join(f"{k[0]}/{k[1]}/{k[2]} t {c:+.2f}" for k, c in sig_c) if sig_c else "（無し）"))
sig_a = [(k, a) for k, b, c, a in bt if abs(a) >= 2]
say(f"- spec (A) で |t| ≥ 2 のセル: **{len(sig_a)} / {len(bt)}** " +
    ("— " + ", ".join(f"{k[0]}/{k[1]}/{k[2]} t {a:+.2f}" for k, a in sig_a) if sig_a else "（無し）"))

# ======================= A6b 1 日ずらし（劣化すべき） =======================
say("")
say("## A6b 目的変数を d+2 にずらす（真の 1 日先予測なら劣化するべき）")
for sym, target, wname in [("US500", "rv", "IS"), ("US500", "rng", "IS")]:
    D = TAB[sym]; S = build(D, target)
    y0, y1 = WIN[sym][wname]
    m = (S["year"] >= y0) & (S["year"] <= y1) & np.isfinite(S["y2"])
    W = {k: v[m] for k, v in S.items()}
    dz = designs(W)
    b1, s1, *_ = fit_nw(W["y"], np.column_stack([dz["A"], W["rsj"]]))
    b2, s2, *_ = fit_nw(W["y2"], np.column_stack([dz["A"], W["rsj"]]))
    say(f"- {sym} {target} {wname}: d+1 t {b1[-1]/s1[-1]:+.3f} → **d+2 t {b2[-1]/s2[-1]:+.3f}**（n {len(W['y'])}）")
    CELLS.setdefault(sym, {})[f"t_d2_{target}_{wname}"] = float(b2[-1] / s2[-1])

CELLS["_rows"] = {f"{a}|{b}|{c}": v for (a, b, c), v in ROWS.items()}
CELLS["_power"] = POW; CELLS["_boot"] = BOOT; CELLS["_a4"] = A4
CELLS["_meta"] = dict(part="refute_c99_A", seed=20261210, nboot=NBOOT, secs=round(time.time() - T0, 1))
with open(JS, "w", encoding="utf-8") as f: json.dump(CELLS, f, ensure_ascii=False, indent=1)
say("")
say(f"- 所要 {time.time()-T0:.1f} s")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
