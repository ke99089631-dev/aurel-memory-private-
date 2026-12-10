# -*- coding: utf-8 -*-
"""
[cycle99c 研究レーン 2026-12-10] c99b (E) で**唯一 門（±1% 相対 stop 幅）を越えたセル** = US500 の
「翌日実現レンジ」回帰（在 c −0.204 t −3.50／外 −0.207 t −2.34）に、c99b が C1 を壊したのと**同じ攻撃**を当てる。
攻撃 = (B) sign(r),r² 統制／(C) r_d 五分位ダミー統制／半分割／PL1 符号反転置換（2000 回）。
破壊条件（走る前に宣言）: 柔軟統制 (C) で |t| < 2 になるなら、このセルも「粗い符号チャネルの再パッケージ」として
**門を越えたという主張を取り下げる**（c99 の中で肯定が 1 つも残らない）。
既存キャッシュのみ・新規 scan ゼロ・外部通信無し。
"""
import os, time, json, math, datetime as dt
import numpy as np, pandas as pd

T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c99c_range_cell_attack_result.md")
JS = os.path.join(DATA, "c99c_cells.json")
NY = "America/New_York"; NFMIN = 100; NWLAG = 5; NPERM = 2000
ELAST = (0.2, 0.6)
rng = np.random.default_rng(20261210)
L = []
def say(s=""):
    print(s, flush=True); L.append(s)
say(f"# [cycle99c] 門を越えた唯一のセル（US500 翌日レンジ）への同一攻撃 — {time.strftime('%Y-%m-%d %H:%M')} (scripts/c99c_range_cell_attack.py)")

def nw_ols(y, X, lag=NWLAG):
    y = np.asarray(y, float); X = np.asarray(X, float)
    n = len(y); Z = np.column_stack([np.ones(n), X]); XtX_inv = np.linalg.inv(Z.T @ Z)
    b = XtX_inv @ Z.T @ y; u = y - Z @ b
    Sm = (Z * u[:, None]).T @ (Z * u[:, None])
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        G = (Z[l:] * u[l:, None]).T @ (Z[:-l] * u[:-l, None]); Sm += w * (G + G.T)
    V = XtX_inv @ Sm @ XtX_inv
    return b, np.sqrt(np.diag(V))
def coef_last(y, X):
    Z = np.column_stack([np.ones(len(y)), X]); b, *_ = np.linalg.lstsq(Z, y, rcond=None); return b[-1]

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
    D["date"] = pd.to_datetime([dt.date.fromordinal(int(o)) for o in D.index]); D["wd"] = D["date"].dt.weekday
    D = D[(D.wd <= 4) & (D.nf >= NFMIN)].reset_index()
    D["rsj"] = (D["rsp"] - D["rsm"]) / D["rv"]
    D["lrng"] = np.log((D["lc_max"] - D["lc_min"]).clip(lower=1e-8))
    D["r"] = np.r_[np.nan, np.diff(D["lc_last"].to_numpy())] * 1e4
    D["lrng5"] = D["lrng"].rolling(5).mean(); D["year"] = D["date"].dt.year
    return D

CELLS = {}
for sym, wins in (("US500", {"IS": (2014, 2020), "OOS": (2021, 2026), "H1": (2014, 2017), "H2": (2018, 2020),
                             "H3": (2021, 2023), "H4": (2024, 2026)}),
                  ("XAU", {"IS": (2010, 2020), "OOS": (2021, 2026)})):
    D = daily_table(sym)
    y = D["lrng"].to_numpy()[1:]; lrng = D["lrng"].to_numpy()[:-1]; lrng5 = D["lrng5"].to_numpy()[:-1]
    r = D["r"].to_numpy()[:-1]; rsj = D["rsj"].to_numpy()[:-1]; year = D["year"].to_numpy()[:-1]
    ok = np.isfinite(y) & np.isfinite(lrng) & np.isfinite(lrng5) & np.isfinite(r) & np.isfinite(rsj)
    S = dict(y=y[ok], lrng=lrng[ok], lrng5=lrng5[ok], r=r[ok], rsj=rsj[ok], year=year[ok])
    say(""); say(f"## {sym} — 被説明変数 = 翌日 log 実現レンジ")
    cells = {}
    for wname, (y0, y1) in wins.items():
        m = (S["year"] >= y0) & (S["year"] <= y1)
        W = {k: v[m] for k, v in S.items()}
        n = len(W["y"]); sd = W["rsj"].std(ddof=1)
        base = [W["lrng"], W["lrng5"], np.abs(W["r"]), W["r"]]
        b, se = nw_ols(W["y"], np.column_stack(base + [W["rsj"]])); cA, tA = b[-1], b[-1] / se[-1]
        sg = np.sign(W["r"]); rq = W["r"] ** 2
        b, se = nw_ols(W["y"], np.column_stack(base + [sg, rq, W["rsj"]])); cB, tB = b[-1], b[-1] / se[-1]
        q = np.quantile(W["r"], [0.2, 0.4, 0.6, 0.8]); dmy = [(W["r"] > t_).astype(float) for t_ in q]
        b, se = nw_ols(W["y"], np.column_stack(base + [sg, rq] + dmy + [W["rsj"]])); cC, tC = b[-1], b[-1] / se[-1]
        Xb = np.column_stack(base)
        cnt = 0
        for _ in range(NPERM):
            s = rng.choice([-1.0, 1.0], size=n)
            if abs(coef_last(W["y"], np.column_stack([Xb, W["rsj"] * s]))) >= abs(cA): cnt += 1
        p1 = (cnt + 1) / (NPERM + 1)
        d_lin = (math.exp(cA * sd) - 1) * 100.0; d_flex = (math.exp(cC * sd) - 1) * 100.0
        say(f"- **{wname} {y0}-{y1}** n {n}: (A) 線形 c {cA:+.4f} t {tA:+.3f}（±1sd {d_lin:+.2f}% ⇒ stop 幅 {d_lin*ELAST[0]:+.2f}〜{d_lin*ELAST[1]:+.2f}%）"
            f"・PL1 p {p1:.4f}")
        say(f"    - (B) +sign,r² t **{tB:+.3f}** ／ (C) +五分位ダミー c {cC:+.4f} t **{tC:+.3f}**"
            f"（±1sd {d_flex:+.2f}% ⇒ stop 幅 {d_flex*ELAST[0]:+.2f}〜{d_flex*ELAST[1]:+.2f}%・門 1%）")
        cells[wname] = dict(n=n, sd=float(sd), cA=float(cA), tA=float(tA), cB=float(cB), tB=float(tB),
                            cC=float(cC), tC=float(tC), p_pl1=float(p1),
                            dstop_lin=float(d_lin), dstop_flex=float(d_flex))
    CELLS[sym] = cells

u = CELLS["US500"]
broken = abs(u["IS"]["tC"]) < 2 and abs(u["OOS"]["tC"]) < 2
say("")
say("## 判定（事前固定の破壊条件）")
say(f"- US500 レンジセル 柔軟統制 (C): 在 t {u['IS']['tC']:+.3f}／外 t {u['OOS']['tC']:+.3f} ⇒ "
    f"**{'門を越えたという主張を取り下げる（c99 に肯定は 1 つも残らない）' if broken else '柔軟統制に生存'}**")
say(f"- 期間安定性（4 分割 t）: " + " ".join(f"{k} {u[k]['tA']:+.2f}(C {u[k]['tC']:+.2f})" for k in ("H1", "H2", "H3", "H4")))
CELLS["_meta"] = dict(cycle=99, part="c", broken_range_cell=bool(broken), nperm=NPERM, secs=round(time.time() - T0, 1))
with open(JS, "w", encoding="utf-8") as f: json.dump(CELLS, f, ensure_ascii=False, indent=1)
say(f"- 所要 {time.time()-T0:.1f} s")
with open(OUT, "w", encoding="utf-8") as f: f.write("\n".join(L) + "\n")
