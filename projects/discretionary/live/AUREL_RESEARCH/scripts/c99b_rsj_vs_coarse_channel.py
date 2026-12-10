# -*- coding: utf-8 -*-
"""
[cycle99b 研究レーン 2026-12-10] c99 の §6「最重大反証」をコードで実行する（補遺 C）。
主張 = 「RSJ は r_d の非線形な代理にすぎない」。c99 本体は r_d を線形で統制しただけなので、
**柔軟な r_d 統制**（sign(r_d)・r_d²・r_d の五分位ダミー）を入れて c(RSJ) が生き残るかを見る。
併せて (a) 力の分解（r_d を落とすと c が何 % 膨らむか）(b) US500 在窓の半分割の安定性
(c) 設計に直結する被説明変数＝翌日の**実現レンジ**（壁幅が追う量）での引き直し。
既存キャッシュのみ・新規 scan ゼロ・外部通信無し。事前固定 = c99_prereg.md §6（走る前に書いてある）。
破壊条件（走る前に宣言）: 柔軟統制後に US500 在の |t(RSJ)| < 2 なら「文献の RSJ 結果は、この格子では
粗い符号チャネルの再パッケージ」として c99 の C1 PASS を**自分で格下げ**する。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c99b_rsj_vs_coarse_result.md")
JS = os.path.join(DATA, "c99b_cells.json")
NY = "America/New_York"; NFMIN = 100; NWLAG = 5
ELAST = (0.2, 0.6)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [cycle99b] 最重大反証の実行: RSJ は r_d の非線形代理か — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c99b_rsj_vs_coarse_channel.py)")

def nw_ols(y, X, lag=NWLAG):
    y = np.asarray(y, float); X = np.asarray(X, float)
    n = len(y); Z = np.column_stack([np.ones(n), X]); XtX_inv = np.linalg.inv(Z.T @ Z)
    b = XtX_inv @ Z.T @ y; u = y - Z @ b
    Sm = (Z * u[:, None]).T @ (Z * u[:, None])
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        G = (Z[l:] * u[l:, None]).T @ (Z[:-l] * u[:-l, None]); Sm += w * (G + G.T)
    V = XtX_inv @ Sm @ XtX_inv
    r2 = 1 - (u ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return b, np.sqrt(np.diag(V)), r2

def daily_table(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); C = z["close"].astype(float)
    lc = np.log(C); r = np.zeros(len(C)); r[1:] = np.diff(lc); flat = r == 0.0
    dt_ny = pd.to_datetime(ts, unit="s", utc=True).tz_convert(NY)
    sess = (dt_ny + pd.Timedelta(hours=6)).tz_localize(None).values.astype("datetime64[D]")
    sord = sess.astype("int64") + dt.date(1970, 1, 1).toordinal()
    keep = ~flat; r2 = r[keep] ** 2; up = (r[keep] > 0).astype(float)
    df = pd.DataFrame({"o": sord[keep], "lc": lc[keep], "r2": r2, "r2p": r2 * up, "r2m": r2 * (1 - up)})
    g = df.groupby("o", sort=True)
    D = pd.DataFrame({"lc_last": g["lc"].last(), "lc_max": g["lc"].max(), "lc_min": g["lc"].min(),
                      "rv": g["r2"].sum(), "rsp": g["r2p"].sum(), "rsm": g["r2m"].sum(), "nf": g["r2"].size()})
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index])
    D["wd"] = D["date"].dt.weekday
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    D["lrv"] = np.log(D["rv"]); D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["lrng"] = np.log((D["lc_max"] - D["lc_min"]).clip(lower=1e-8))   # 実現レンジ（log・壁幅が追う量）
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["lrv5"] = D["lrv"].rolling(5).mean(); D["lrng5"] = D["lrng"].rolling(5).mean()
    D["year"] = D["date"].dt.year
    return D

WIN = {"XAU": {"IS": (2010, 2020), "OOS": (2021, 2026)}, "US500": {"IS": (2014, 2020), "OOS": (2021, 2026)}}
CELLS = {}
for sym in ("XAU", "US500"):
    D = daily_table(sym)
    y = D["lrv"].to_numpy()[1:]; yr_ = D["lrng"].to_numpy()[1:]
    lrv = D["lrv"].to_numpy()[:-1]; lrv5 = D["lrv5"].to_numpy()[:-1]
    lrng = D["lrng"].to_numpy()[:-1]; lrng5 = D["lrng5"].to_numpy()[:-1]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]; year = D["year"].to_numpy()[:-1]
    ok = np.isfinite(y) & np.isfinite(lrv) & np.isfinite(lrv5) & np.isfinite(r) & np.isfinite(rsj) \
         & np.isfinite(yr_) & np.isfinite(lrng) & np.isfinite(lrng5)
    S = dict(y=y[ok], yr=yr_[ok], lrv=lrv[ok], lrv5=lrv5[ok], lrng=lrng[ok], lrng5=lrng5[ok],
             r=r[ok], rsj=rsj[ok], year=year[ok])
    say(""); say(f"## {sym}")
    cells = {}
    for wname, (y0, y1) in WIN[sym].items():
        m = (S["year"] >= y0) & (S["year"] <= y1)
        W = {k: v[m] for k, v in S.items()}
        n = len(W["y"]); sd = W["rsj"].std(ddof=1)
        base = [W["lrv"], W["lrv5"], np.abs(W["r"]), W["r"]]
        # (A) 線形統制（c99 再現）
        b, se, r2 = nw_ols(W["y"], np.column_stack(base + [W["rsj"]]))
        cA, tA = b[-1], b[-1] / se[-1]
        # (B) 柔軟統制: + sign(r), r²
        sg = np.sign(W["r"]); r2c = W["r"] ** 2
        flex = base + [sg, r2c]
        b, se, _ = nw_ols(W["y"], np.column_stack(flex + [W["rsj"]]))
        cB, tB = b[-1], b[-1] / se[-1]
        # (C) 柔軟統制: + r_d の五分位ダミー（4 本）
        q = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8])
        dmy = [(W["r"] > t_).astype(float) for t_ in q]
        flex2 = base + [sg, r2c] + dmy
        b, se, _ = nw_ols(W["y"], np.column_stack(flex2 + [W["rsj"]]))
        cC, tC = b[-1], b[-1] / se[-1]
        # (D) r_d を落とした版（力の分解）
        b, se, _ = nw_ols(W["y"], np.column_stack([W["lrv"], W["lrv5"], np.abs(W["r"]), W["rsj"]]))
        cD, tD = b[-1], b[-1] / se[-1]
        share = 1.0 - abs(cA) / abs(cD) if abs(cD) > 1e-12 else float("nan")
        # R²(RSJ ~ r_d, |r|, lrv)
        Z = np.column_stack([np.ones(n), W["r"], np.abs(W["r"]), W["lrv"]])
        bb, *_ = np.linalg.lstsq(Z, W["rsj"], rcond=None); u = W["rsj"] - Z @ bb
        r2_proxy = 1 - (u ** 2).sum() / ((W["rsj"] - W["rsj"].mean()) ** 2).sum()
        # (E) 設計に直結する被説明変数 = 翌日実現レンジ
        b, se, _ = nw_ols(W["yr"], np.column_stack([W["lrng"], W["lrng5"], np.abs(W["r"]), W["r"], W["rsj"]]))
        cE, tE = b[-1], b[-1] / se[-1]
        dstop = (math.exp(cE * sd) - 1) * 100.0   # レンジは vol と同次（1 乗）
        mde_stop = (math.exp(2 * se[-1] * sd) - 1) * 100.0
        say(f"- **{wname} {y0}-{y1}** n {n}・sd(RSJ) {sd:.4f}・R²(RSJ ~ r_d,|r_d|,logRV) **{r2_proxy:.4f}**")
        say(f"    - (A) 線形統制 c {cA:+.4f} t {tA:+.3f} ／ (B) +sign(r),r² c {cB:+.4f} t **{tB:+.3f}** ／ "
            f"(C) +五分位ダミー c {cC:+.4f} t **{tC:+.3f}**")
        say(f"    - (D) r_d 無し c {cD:+.4f} t {tD:+.3f} ⇒ **r_d が吸収する力 {share*100:.1f}%**")
        say(f"    - (E) 翌日実現レンジ（壁幅が追う量）: c {cE:+.4f} t {tE:+.3f} ⇒ ±1sd で **{dstop:+.2f}%**"
            f"（弾性込み {dstop*ELAST[0]:+.2f}〜{dstop*ELAST[1]:+.2f}%・MDE {mde_stop:.2f}%・門 1%）")
        cells[wname] = dict(n=n, sd=float(sd), r2_proxy=float(r2_proxy), cA=float(cA), tA=float(tA),
                            cB=float(cB), tB=float(tB), cC=float(cC), tC=float(tC), cD=float(cD), tD=float(tD),
                            share_absorbed=float(share), cE=float(cE), tE=float(tE),
                            dstop_pct=float(dstop), mde_stop_pct=float(mde_stop))
    # US500 在窓の半分割（安定性）
    if sym == "US500":
        for h0, h1 in ((2014, 2017), (2018, 2020)):
            m = (S["year"] >= h0) & (S["year"] <= h1)
            W = {k: v[m] for k, v in S.items()}
            b, se, _ = nw_ols(W["y"], np.column_stack([W["lrv"], W["lrv5"], np.abs(W["r"]), W["r"], W["rsj"]]))
            say(f"- 在窓 半分割 {h0}-{h1}: n {len(W['y'])}・c {b[-1]:+.4f}・t {b[-1]/se[-1]:+.3f}")
            cells[f"half_{h0}_{h1}"] = dict(n=int(len(W["y"])), c=float(b[-1]), t=float(b[-1] / se[-1]))
    CELLS[sym] = cells

u = CELLS["US500"]["IS"]
broken = abs(u["tC"]) < 2 or abs(u["tB"]) < 2
say("")
say("## 判定（事前固定の破壊条件）")
say(f"- US500 在: 柔軟統制 (B) t {u['tB']:+.3f}・(C) t {u['tC']:+.3f} ⇒ "
    f"**{'C1 を自分で格下げ（RSJ は粗い符号チャネルの再パッケージ）' if broken else 'C1 は柔軟統制に生存（RSJ は真に細かい計測器）'}**")
CELLS["_meta"] = dict(cycle=99, part="b", broken_C1=bool(broken), secs=round(time.time() - T0, 1))
with open(JS, "w", encoding="utf-8") as f: json.dump(CELLS, f, ensure_ascii=False, indent=1)
say(f"- 所要 {time.time()-T0:.1f} s")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
