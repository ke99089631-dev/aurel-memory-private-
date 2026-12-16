# -*- coding: utf-8 -*-
"""
[cycle116 研究レーン・深化] 2026-12-16
閉場の XAU-株価指数 負相関は「閉場」の性質か、「地平線(horizon)」の性質か。
事前固定 = data/c116_prereg.md（本スクリプトを書く前に保存済み）。
既存キャッシュのみ: data/macro/{XAU_m5_ohlc,US500_m5_close,US100_m5_close}.npz
新規 scan なし・MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2・S8）。
出力: data/c116a_boundary_profile_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "c116a_boundary_profile_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(116)

say(f"# [cycle116a] 閉場の負相関は閉場の性質か horizon の性質か — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定: `data/c116_prereg.md`（実行前に保存）。使用データ = 既存キャッシュの読みのみ。")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}

D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    wd = ((ts // 86400) + 3) % 7
    for k in (0, len(ts)//3, len(ts)//2, len(ts)-1):
        assert dt.datetime.fromtimestamp(int(ts[k]), dt.timezone.utc).weekday() == int(wd[k]), f"weekday broken {a}"
    D[a] = dict(ts=ts, cl=cl, wd=wd, n=len(ts))
    say(f"- `{f}`: {len(ts):,} 本 / "
        f"{dt.datetime.fromtimestamp(int(ts[0]),dt.timezone.utc):%Y-%m-%d}〜"
        f"{dt.datetime.fromtimestamp(int(ts[-1]),dt.timezone.utc):%Y-%m-%d}・曜日 assert PASS")
say("- 窓: IS 2014-01-01〜2019-12-31（**参考のみ**・指数の日曜未配信で汚染／S3）"
    " / **OOS 2020-01-01〜2026-06-09（判定窓）**")

# ---------- 共通ユーティリティ ----------
def rank(x):
    o = np.argsort(x, kind="mergesort"); r = np.empty(len(x), float); r[o] = np.arange(len(x), dtype=float)
    # 同値は平均順位に（簡易）
    xs = x[o]; i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[j+1] == xs[i]: j += 1
        if j > i: r[o[i:j+1]] = (i + j) / 2.0
        i = j + 1
    return r

def pear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan"), int(m.sum())
    return float(np.corrcoef(x[m], y[m])[0,1]), int(m.sum())

def spear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan")
    return float(np.corrcoef(rank(x[m]), rank(y[m]))[0,1])

def fz(r): return float(np.arctanh(np.clip(r, -0.999999, 0.999999)))

def boot_ci(x, y, B=2000, lo=5, hi=95):
    m = np.isfinite(x) & np.isfinite(y); xx = x[m]; yy = y[m]; n = len(xx)
    if n < 10: return (float("nan"), float("nan"))
    idx = rng.integers(0, n, size=(B, n))
    out = np.empty(B)
    for b in range(B):
        i = idx[b]; out[b] = np.corrcoef(xx[i], yy[i])[0,1]
    return (float(np.nanpercentile(out, lo)), float(np.nanpercentile(out, hi)))

# ---------------- 閉場区間の同定（c115a の検出器を逐語再利用） ----------------
def closures(a):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    chg = np.flatnonzero(np.diff(cl) != 0.0)
    run_s = np.concatenate(([0], chg + 1)); run_e = np.concatenate((chg, [n - 1]))
    sat12 = np.flatnonzero((wd == 5) & (ts % 86400 == 12 * 3600))
    ridx = np.unique(np.searchsorted(run_s, sat12, side="right") - 1)
    ridx = ridx[run_e[ridx] + 1 < n]
    i_f = run_s[ridx]; i_o = run_e[ridx] + 1
    sid = np.searchsorted(run_s, sat12, side="right") - 1
    m = {}
    for s_, sat_ in zip(sid, sat12):
        m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    return dict(wid=wid, P_f=cl[i_f], P_o=cl[i_o],
                ts_f=ts[i_f], ts_o=ts[i_o], H=(ts[i_o] - ts[i_f]) / 3600.0)

CL = {a: closures(a) for a in ASSETS}

def px_at(a, t):
    """その時刻以前の最後のプリント（事前固定 §5）。キャッシュ範囲外は NaN。"""
    ts = D[a]["ts"]; cl = D[a]["cl"]
    t = np.asarray(t)
    j = np.searchsorted(ts, t, side="right") - 1
    out = np.where(j >= 0, cl[np.clip(j, 0, len(ts)-1)], np.nan)
    return np.where(t > ts[-1], np.nan, out)

def nprints(a, t1, t2):
    ts = D[a]["ts"]
    return np.searchsorted(ts, t2, "right") - np.searchsorted(ts, t1, "right")

# ================= (S1) 再現ゲート =================
say("\n## (S1) 再現ゲート — c115/rf115 のプール数字を自前コードで再現（落ちたら (F5) 発火）")
W = {}; Rt = {}
for a in ASSETS:
    W[a] = CL[a]["wid"]; Rt[a] = np.log(CL[a]["P_o"] / CL[a]["P_f"])
common = np.intersect1d(np.intersect1d(W["XAU"], W["US500"]), W["US100"])
IDX = {a: np.searchsorted(W[a], common) for a in ASSETS}
rX = Rt["XAU"][IDX["XAU"]]; r5 = Rt["US500"][IDX["US500"]]; r1 = Rt["US100"][IDX["US100"]]
satts = common * 86400
yr = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in satts])
m_is  = (satts >= WIN["IS"][0]) & (satts < WIN["IS"][1])
m_oos = (satts >= WIN["OOS"][0]) & (satts < WIN["OOS"][1])

rep = {}
rep["pool_XAU_US500"], n_pool = pear(rX, r5)
rep["pool_US500_US100"], _ = pear(r5, r1)
rep["IS_XAU_US500"], n_is = pear(rX[m_is], r5[m_is])
rep["OOS_XAU_US500"], n_oos = pear(rX[m_oos], r5[m_oos])
tgt = {"pool_XAU_US500": (-0.2257, n_pool, 732), "pool_US500_US100": (0.9397, n_pool, 732),
       "IS_XAU_US500": (-0.4892, n_is, 311), "OOS_XAU_US500": (-0.2574, n_oos, 321)}
say("| 項目 | rf115 (S1) の値 | 本サイクル再現 | n (期待) | 差 | 判定 |")
say("|---|---|---|---|---|---|")
gate_ok = True
for k, (v, n_here, n_exp) in tgt.items():
    d = rep[k] - v; ok = (abs(d) < 5e-4) and (n_here == n_exp)
    gate_ok &= bool(ok)
    say(f"| {k} | {v:+.4f} | **{rep[k]:+.4f}** | {n_here} ({n_exp}) | {d:+.5f} | {'PASS' if ok else 'FAIL'} |")
say(f"\n- **再現ゲート = {'PASS（以下は c115/rf115 と同じ対象を測っている）' if gate_ok else 'FAIL ⇒ (F5) 発火'}**")
R["reproduce"] = {k: round(v, 5) for k, v in rep.items()}
R["reproduce_n"] = {"pool": int(n_pool), "IS": int(n_is), "OOS": int(n_oos)}
R["reproduce_gate_pass"] = bool(gate_ok)

# ================= 区間の構成（同位相 24 暦時間・共通アンカー = XAU の run 端） =================
cx = CL["XAU"]; ax = np.searchsorted(cx["wid"], common)
t_f = cx["ts_f"][ax].astype(np.int64); t_o = cx["ts_o"][ax].astype(np.int64)
H = (t_o - t_f) / 3600.0
hour_f = collections.Counter(((t_f % 86400)//3600).tolist()).most_common(3)
hour_o = collections.Counter(((t_o % 86400)//3600).tolist()).most_common(3)
say(f"\n- 共通アンカー = XAU の run 端（両資産に同じ窓を当てる＝ rf115 A3 の同期窓の作法）。"
    f"金曜終端 UTC 時 最頻 {hour_f} / 再開 UTC 時 最頻 {hour_o} / H 中央値 {np.median(H):.2f} h")
R["anchor"] = {"hour_f_mode": hour_f, "hour_o_mode": hour_o, "H_median": float(np.median(H))}

SEGS = ["pre_3", "pre_2", "pre_1", "clo", "post_1", "post_2", "post_3"]
def seg_bounds(name):
    if name == "clo": return t_f, t_o
    k = int(name[-1])
    if name.startswith("pre"):  return t_f - k*86400, t_f - (k-1)*86400
    return t_o + (k-1)*86400, t_o + k*86400

SEGR = {}; SEGN = {}
for s in SEGS:
    t1, t2 = seg_bounds(s)
    SEGR[s] = {}; SEGN[s] = {}
    for a in ("XAU", "US500", "US100"):
        p1 = px_at(a, t1); p2 = px_at(a, t2)
        with np.errstate(divide="ignore", invalid="ignore"):
            SEGR[s][a] = np.log(p2 / p1)
        SEGN[s][a] = nprints(a, t1, t2)

# ================= (S2) 欠陥診断（相関を 1 つも印字する前に） =================
say("\n## (S2) 欠陥診断 — 区間 × 資産ごとの `r==0` 率とプリント数（相関より先・供.C 364/370）")
say("| 区間 | 暦長 h | XAU r==0 IS/OOS | US500 r==0 IS/OOS | XAU プリント数 中央値 OOS | US500 プリント数 中央値 OOS |")
say("|---|---|---|---|---|---|")
S2 = {}
for s in SEGS:
    t1, t2 = seg_bounds(s); hl = float(np.median((t2 - t1)/3600.0))
    row = [s, f"{hl:.1f}"]; S2[s] = {"hours": hl}
    for a in ("XAU", "US500"):
        r = SEGR[s][a]
        fi_is = m_is & np.isfinite(r); fi_oo = m_oos & np.isfinite(r)
        z_is = float(np.mean(r[fi_is] == 0.0)) if fi_is.sum() else float("nan")
        z_oo = float(np.mean(r[fi_oo] == 0.0)) if fi_oo.sum() else float("nan")
        row.append(f"{z_is:.3f} / {z_oo:.3f}")
        S2[s][a] = {"zero_IS": round(z_is,4), "zero_OOS": round(z_oo,4)}
    for a in ("XAU", "US500"):
        npm = float(np.median(SEGN[s][a][m_oos])); row.append(f"{npm:.0f}")
        S2[s][a]["nprints_med_OOS"] = npm
    say("| " + " | ".join(row) + " |")
R["S2_diag"] = S2
say("\n- **読み**: `clo` は定義上プリント 1 本 ＝ 事前固定 §6 の最重大反証そのもの（プリント密度を揃えた反事実は本環境に無い）。")

# ================= P1 / P2: 境界プロファイル =================
say("\n## P1 / P2 — 境界プロファイル（XAU–US500・同位相 24 暦時間・**OOS が判定窓**）")
say("| 区間 | corr IS (n) | **corr OOS (n)** | OOS 90% CI | Spearman OOS | cov OOS ×1e6 (S6) | σ_XAU | σ_US500 |")
say("|---|---|---|---|---|---|---|---|")
PROF = {}
for s in SEGS:
    x = SEGR[s]["XAU"]; y = SEGR[s]["US500"]
    c_is, n1 = pear(x[m_is], y[m_is]); c_oo, n2 = pear(x[m_oos], y[m_oos])
    sp = spear(x[m_oos], y[m_oos])
    mm = m_oos & np.isfinite(x) & np.isfinite(y)
    cv = float(np.cov(x[mm], y[mm])[0,1]) if mm.sum() > 8 else float("nan")
    sx = float(np.std(x[mm], ddof=1)); sy = float(np.std(y[mm], ddof=1))
    ci = boot_ci(x[m_oos], y[m_oos])
    PROF[s] = {"corr_IS": round(c_is,4), "n_IS": n1, "corr_OOS": round(c_oo,4), "n_OOS": n2,
               "ci90_OOS": [round(ci[0],4), round(ci[1],4)], "spearman_OOS": round(sp,4),
               "cov_OOS": cv, "sd_XAU": sx, "sd_US500": sy}
    mark = "**" if s == "clo" else ""
    say(f"| {mark}{s}{mark} | {c_is:+.4f} ({n1}) | {mark}{c_oo:+.4f}{mark} ({n2}) | "
        f"[{ci[0]:+.3f}, {ci[1]:+.3f}] | {sp:+.4f} | {cv*1e6:+.2f} | {sx:.5f} | {sy:.5f} |")
R["profile"] = PROF

c_clo = PROF["clo"]["corr_OOS"]; c_post1 = PROF["post_1"]["corr_OOS"]; c_pre1 = PROF["pre_1"]["corr_OOS"]
P1 = bool((c_clo < c_post1) and (c_clo < c_pre1))
pre_vals = [PROF[f"pre_{k}"]["corr_OOS"] for k in (1,2,3)]
P2_band = (max(pre_vals) - min(pre_vals)) <= 0.15
P2_mono = (pre_vals[2] > pre_vals[1] > pre_vals[0])   # pre_3 > pre_2 > pre_1 なら閉場へ向かうランプ
P2 = bool(P2_band and not P2_mono)
say(f"\n- **P1（段差）**: corr(clo)={c_clo:+.4f} < corr(post_1)={c_post1:+.4f} ? "
    f"{'YES' if c_clo < c_post1 else 'NO'} ／ < corr(pre_1)={c_pre1:+.4f} ? {'YES' if c_clo < c_pre1 else 'NO'}"
    f" ⇒ **P1 = {'HIT' if P1 else 'MISS'}**"
    f"{'　⇒ **(F1) 発火**' if c_clo >= c_post1 else ''}")
say(f"- **P2（ランプでない）**: pre_1/2/3 = {pre_vals[0]:+.4f} / {pre_vals[1]:+.4f} / {pre_vals[2]:+.4f}"
    f"・幅 {max(pre_vals)-min(pre_vals):.4f}（≤0.15 ? {'YES' if P2_band else 'NO'}）"
    f"・単調接近 {'YES' if P2_mono else 'NO'} ⇒ **P2 = {'HIT' if P2 else 'MISS'}**")
R["P1"] = P1; R["P2"] = P2; R["F1_fired"] = bool(c_clo >= c_post1)

# Fisher z の差（隣接比較のみを判定に使う・S10）
nq = PROF["clo"]["n_OOS"]; npo = PROF["post_1"]["n_OOS"]
dz = fz(c_clo) - fz(c_post1)
se = np.sqrt(1.0/max(nq-3,1) + 1.0/max(npo-3,1))
say(f"- Fisher z 差（clo − post_1・OOS）= {dz:+.4f} ± {se:.4f} (SE) ⇒ z = {dz/se:+.2f}")
R["dz_clo_post1_OOS"] = {"dz": round(dz,4), "se": round(float(se),4), "z": round(float(dz/se),3)}

# ================= P5 / (F4): 平日 horizon 曲線 =================
say("\n## P5 / (F4) — 平日のみの horizon 曲線（週末を一切跨がない・重複なし）")
say("対立仮説 H116-alt の識別: corr が horizon とともに負へ向かうなら、閉場は「長い地平線の 1 標本」にすぎない。")
# 週末区間（XAU の全閉場）を除外帯として使う
all_f = CL["XAU"]["ts_f"].astype(np.int64); all_o = CL["XAU"]["ts_o"].astype(np.int64)
def overlaps_closure(t1, t2):
    j = np.searchsorted(all_f, t2, "right") - 1
    j = np.clip(j, 0, len(all_f)-1)
    return (all_o[j] > t1) & (all_f[j] < t2)

HORIZ = [1, 2, 4, 8, 12, 24, 48, 72]
say("| horizon h | n OOS | **corr OOS** | 90% CI | corr IS | Spearman OOS | σ_XAU |")
say("|---|---|---|---|---|---|---|")
HC = {}
for h in HORIZ:
    step = h * 3600
    for wkey, (w0, w1) in WIN.items():
        pass
    anchors_all = {}
    for wkey, (w0, w1) in WIN.items():
        a0 = int(w0) - (int(w0) % step)
        t1 = np.arange(a0, int(w1) - step, step, dtype=np.int64)
        t2 = t1 + step
        keep = ~overlaps_closure(t1, t2)
        t1 = t1[keep]; t2 = t2[keep]
        px = px_at("XAU", t1); qx = px_at("XAU", t2)
        p5 = px_at("US500", t1); q5 = px_at("US500", t2)
        with np.errstate(divide="ignore", invalid="ignore"):
            ux = np.log(qx/px); u5 = np.log(q5/p5)
        anchors_all[wkey] = (ux, u5)
    ux_o, u5_o = anchors_all["OOS"]; ux_i, u5_i = anchors_all["IS"]
    c_o, n_o = pear(ux_o, u5_o); c_i, _ = pear(ux_i, u5_i)
    sp = spear(ux_o, u5_o); ci = boot_ci(ux_o, u5_o, B=600)
    mo = np.isfinite(ux_o) & np.isfinite(u5_o)
    HC[h] = {"n_OOS": n_o, "corr_OOS": round(c_o,4), "ci90": [round(ci[0],4), round(ci[1],4)],
             "corr_IS": round(c_i,4), "spearman_OOS": round(sp,4), "sd_XAU": float(np.std(ux_o[mo], ddof=1))}
    say(f"| {h} h | {n_o} | **{c_o:+.4f}** | [{ci[0]:+.3f}, {ci[1]:+.3f}] | {c_i:+.4f} | {sp:+.4f} | {np.std(ux_o[mo],ddof=1):.5f} |")
R["horizon_curve"] = HC
c48 = HC[48]["corr_OOS"]
P5 = bool(c48 > c_clo + 0.15); F4 = bool(c48 <= c_clo)
say(f"\n- **P5**: corr(平日 48h, OOS) = {c48:+.4f} > corr(clo) + 0.15 = {c_clo+0.15:+.4f} ? "
    f"⇒ **P5 = {'HIT' if P5 else 'MISS'}**")
say(f"- **(F4)**: corr(48h) ≤ corr(clo) ? ⇒ **{'発火（H116-alt の勝ち）' if F4 else '不発'}**")
R["P5"] = P5; R["F4_fired"] = F4

# ================= P3: union 窓の分解 =================
say("\n## P3 — union 窓（pre_1 + clo + post_1）の共分散分解（希薄化は分子か分母か）")
comp = ["pre_1", "clo", "post_1"]
xs = {c: SEGR[c]["XAU"] for c in comp}; ys = {c: SEGR[c]["US500"] for c in comp}
mu = m_oos.copy()
for c in comp: mu &= np.isfinite(xs[c]) & np.isfinite(ys[c])
xu = sum(xs[c][mu] for c in comp); yu = sum(ys[c][mu] for c in comp)
cu = float(np.cov(xu, yu)[0,1]); ru = float(np.corrcoef(xu, yu)[0,1])
say(f"- union 窓 OOS: n={int(mu.sum())}・**corr = {ru:+.4f}**（対して corr(clo) = {c_clo:+.4f}）"
    f"・cov = {cu*1e6:+.2f}e-6")
say("\n| cov(x_i, y_j) ×1e6 | y=pre_1 | y=clo | y=post_1 |")
say("|---|---|---|---|")
TERMS = {}
for ci_ in comp:
    row = [f"**x={ci_}**"]
    for cj in comp:
        v = float(np.cov(xs[ci_][mu], ys[cj][mu])[0,1]); TERMS[f"{ci_}|{cj}"] = v
        row.append(f"{v*1e6:+.2f}")
    say("| " + " | ".join(row) + " |")
diag_clo = TERMS["clo|clo"]
share = diag_clo / cu if cu != 0 else float("nan")
cross = sum(v for k, v in TERMS.items() if k.split("|")[0] != k.split("|")[1])
say(f"\n- **閉場の対角項 / union 全共分散 = {diag_clo*1e6:+.2f} / {cu*1e6:+.2f} = {share:+.3f}"
    f"（{share*100:+.1f}%）**")
say(f"- 非対角（クロス）項の合計 = {cross*1e6:+.2f}e-6（全体の {cross/cu*100 if cu else float('nan'):+.1f}%）")
sdu_x = float(np.std(xu, ddof=1)); sdc_x = float(np.std(xs['clo'][mu], ddof=1))
say(f"- 分母の増加: σ_XAU {sdc_x:.5f}（clo）→ {sdu_x:.5f}（union）= {sdu_x/sdc_x:.2f}×")
P3 = bool(np.isfinite(share) and share >= 0.50)
F3 = bool(np.isfinite(share) and share < 0.25)
say(f"- **P3**: 対角項 ≥ 50% ? ⇒ **{'HIT' if P3 else 'MISS'}** ／ **(F3)**: < 25% ? ⇒ "
    f"**{'発火' if F3 else '不発'}**")
R["union"] = {"n": int(mu.sum()), "corr_union_OOS": round(ru,4), "cov_union": cu,
              "terms": {k: v for k, v in TERMS.items()}, "clo_diag_share": round(float(share),4),
              "cross_share": round(float(cross/cu),4) if cu else None,
              "sd_ratio_XAU": round(sdu_x/sdc_x,3)}
R["P3"] = P3; R["F3_fired"] = F3

say(f"\n---\n実行 {time.time()-t0:.1f} 秒。新規 scan なし・MT5 非接続・外部通信なし・発注ゼロ。"
    "R（平均R/勝率/優位の大きさ）一切不使用（S8）。台帳未読。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
