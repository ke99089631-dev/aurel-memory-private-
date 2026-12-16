# -*- coding: utf-8 -*-
"""
[rf116 反証レーン] 2026-12-16
標的 = cycle116 §9 唯一の生存主張「閉場 49h 窓の XAU-指数 相関は、長さ・時計・地平線を
揃えた取引窓より 0.48 相関単位 負側」。看板 = Fisher z 差 -0.3935 / z=-4.96 / Bonf(4) p=1.4e-6。
破壊基準 = data/rf116_prereg.md（本スクリプトを書く前に保存済み・A1〜A10 を OR で判定）。
既存キャッシュの読みのみ。MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2 / S6）。
出力: data/rf116a_break_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf116a_break_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}; VERD = {}
rng = np.random.default_rng(11601)

say(f"# [rf116a] cycle116 の唯一の生存主張を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say("破壊基準: `data/rf116_prereg.md`（コードを書く前に保存・A1〜A10 は **OR** で判定／供.C 368）。")

# ============================================================ データ（c116a/b を逐語再利用）
FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}
D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    D[a] = dict(ts=z["ts"].astype(np.int64), cl=z["close"].astype(float))
    D[a]["wd"] = ((D[a]["ts"] // 86400) + 3) % 7
    D[a]["n"] = len(D[a]["ts"])
say(f"- ロード {time.time()-t0:.1f}s / " + " / ".join(f"{a}:{D[a]['n']:,}" for a in ASSETS))

def pear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan"), int(m.sum())
    return float(np.corrcoef(x[m], y[m])[0,1]), int(m.sum())
def fz(r): return np.arctanh(np.clip(np.asarray(r, float), -0.999999, 0.999999))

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
    for s_, sat_ in zip(sid, sat12): m.setdefault(s_, ts[sat_] // 86400)
    wid = np.array([m[r] for r in ridx], dtype=np.int64)
    return dict(wid=wid, i_f=i_f, i_o=i_o, ts_f=ts[i_f], ts_o=ts[i_o])
CL = {a: closures(a) for a in ASSETS}

def px_at(a, t):
    ts = D[a]["ts"]; cl = D[a]["cl"]; t = np.asarray(t)
    j = np.searchsorted(ts, t, side="right") - 1
    out = np.where(j >= 0, cl[np.clip(j, 0, len(ts)-1)], np.nan)
    return np.where(t > ts[-1], np.nan, out)

common = np.intersect1d(np.intersect1d(CL["XAU"]["wid"], CL["US500"]["wid"]), CL["US100"]["wid"])
ax = np.searchsorted(CL["XAU"]["wid"], common)
t_f = CL["XAU"]["ts_f"][ax].astype(np.int64); t_o = CL["XAU"]["ts_o"][ax].astype(np.int64)
satts = common * 86400
yr = np.array([dt.datetime.fromtimestamp(int(t), dt.timezone.utc).year for t in satts])
m_is  = (satts >= WIN["IS"][0]) & (satts < WIN["IS"][1])
m_oos = (satts >= WIN["OOS"][0]) & (satts < WIN["OOS"][1])

def seg(a, t1, t2):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.log(px_at(a, t2) / px_at(a, t1))

SEGB = {"pre_3": (t_f-3*86400, t_f-2*86400), "pre_2": (t_f-2*86400, t_f-86400),
        "pre_1": (t_f-86400, t_f), "clo": (t_f, t_o),
        "post_1": (t_o, t_o+86400), "post_2": (t_o+86400, t_o+2*86400),
        "post_3": (t_o+2*86400, t_o+3*86400),
        # c116b の B1 と逐語同一（時計・長さ一致の週中偽閉場）＝ 主張の文言が名指す比較対象
        "plac_same": (t_f-3*86400, t_o-3*86400), "plac_next": (t_f+4*86400, t_o+4*86400)}
RET = {s: {a: seg(a, *b) for a in ASSETS} for s, b in SEGB.items()}
SEGS7 = ["pre_3","pre_2","pre_1","clo","post_1","post_2","post_3"]

# ============================================================ (S1) 再現ゲート
say("\n## (S1) 再現ゲート — 新統計を 1 つも作る前に c116 の看板 4 数字を自前コードで再現")
gx = RET["clo"]["XAU"]; gy = RET["clo"]["US500"]
hx = RET["post_1"]["XAU"]; hy = RET["post_1"]["US500"]
c_clo, n_clo = pear(gx[m_oos], gy[m_oos]); c_po, n_po = pear(hx[m_oos], hy[m_oos])
dz_obs = float(fz(c_clo) - fz(c_po))
se_analytic = float(np.sqrt(1.0/(n_clo-3) + 1.0/(n_po-3)))
tgt = [("corr(clo) OOS", c_clo, -0.2207, n_clo, 321), ("corr(post_1) OOS", c_po, 0.1675, n_po, 321),
       ("Fisher z 差", dz_obs, -0.3935, n_clo, 321), ("解析 SE", se_analytic, 0.0793, n_clo, 321)]
say("| 項目 | c116 の値 | rf116 再現 | n (期待) | 差 | 判定 |")
say("|---|---|---|---|---|---|")
gate = True
for k, v, t, nh, ne in tgt:
    d = v - t; ok = abs(d) < 5e-4 and nh == ne; gate &= bool(ok)
    say(f"| {k} | {t:+.4f} | **{v:+.4f}** | {nh} ({ne}) | {d:+.5f} | {'PASS' if ok else 'FAIL'} |")
say(f"\n- **再現ゲート = {'PASS' if gate else 'FAIL'}** ⇒ 以下は c116 と同じ対象を測っている。")
R["gate"] = {"pass": bool(gate), "corr_clo": round(c_clo,4), "corr_post1": round(c_po,4),
             "dz": round(dz_obs,4), "se_analytic": round(se_analytic,4), "n": int(n_clo)}

# ============================================================ (S2) 欠陥診断を相関より先に
say("\n## (S2) 欠陥診断（相関の新統計より先・供.C 373）— 端点の陳腐化と `r==0`")
ts5 = D["US500"]["ts"]
j_f = np.searchsorted(ts5, t_f, "right") - 1      # US500 の金曜端点が実際に取られた時刻
j_o = np.searchsorted(ts5, t_o, "right") - 1      # US500 の再開端点が実際に取られた時刻
stale_f = (t_f - ts5[np.clip(j_f,0,len(ts5)-1)]).astype(float)
stale_o = (t_o - ts5[np.clip(j_o,0,len(ts5)-1)]).astype(float)
n_inside = (np.searchsorted(ts5, t_o, "right") - np.searchsorted(ts5, t_f, "right")).astype(float)
say("| 窓 | US500 金曜端点の陳腐化 中央値/p90 (分) | 再開端点の陳腐化 中央値/p90 (分) | 閉場内側の US500 プリント数 中央値 | clo の US500 r==0 率 |")
say("|---|---|---|---|---|")
S2 = {}
for wk, mm in (("IS", m_is), ("OOS", m_oos)):
    z0 = float(np.mean(RET["clo"]["US500"][mm & np.isfinite(RET["clo"]["US500"])] == 0.0))
    S2[wk] = {"stale_f_med_min": float(np.median(stale_f[mm]))/60, "stale_f_p90_min": float(np.percentile(stale_f[mm],90))/60,
              "stale_o_med_min": float(np.median(stale_o[mm]))/60, "stale_o_p90_min": float(np.percentile(stale_o[mm],90))/60,
              "n_inside_med": float(np.median(n_inside[mm])), "zero_rate_clo_US500": round(z0,4)}
    s = S2[wk]
    say(f"| {wk} | {s['stale_f_med_min']:.0f} / {s['stale_f_p90_min']:.0f} | "
        f"{s['stale_o_med_min']:.0f} / {s['stale_o_p90_min']:.0f} | {s['n_inside_med']:.0f} | {z0:.3f} |")
R["S2"] = S2

# ============================================================ 共通: ペア bootstrap / 置換
def corr_rows(A, B_):
    A = A - A.mean(1, keepdims=True); B_ = B_ - B_.mean(1, keepdims=True)
    num = (A*B_).sum(1); den = np.sqrt((A*A).sum(1) * (B_*B_).sum(1))
    with np.errstate(divide="ignore", invalid="ignore"):
        return num/den

def rank_rows(A):
    o = np.argsort(A, axis=1, kind="mergesort")
    r = np.empty_like(A)
    np.put_along_axis(r, o, np.broadcast_to(np.arange(A.shape[1], dtype=float), A.shape).copy(), axis=1)
    return r

def paired_boot(x1, y1, x2, y2, B=20000, chunk=2500, spearman=False, seed=1):
    """同じ週末を一緒に再抽出して Δz（= fz(r1)-fz(r2)）の標本分布を作る。"""
    m = np.isfinite(x1)&np.isfinite(y1)&np.isfinite(x2)&np.isfinite(y2)
    a,b,c,d = x1[m], y1[m], x2[m], y2[m]; n = len(a)
    g = np.random.default_rng(seed); out = np.empty(B)
    for s in range(0, B, chunk):
        k = min(chunk, B-s); I = g.integers(0, n, size=(k, n))
        A,Bb,C,Dd = a[I], b[I], c[I], d[I]
        if spearman: A,Bb,C,Dd = rank_rows(A), rank_rows(Bb), rank_rows(C), rank_rows(Dd)
        out[s:s+k] = fz(corr_rows(A,Bb)) - fz(corr_rows(C,Dd))
    return out, n

def perm_null(x1, y1, x2, y2, B=5000, blocks=None, seed=2):
    """構造ゼロ帰無: 指数側の週末ラベルを全 segment 同時に置換（週末内の結合は保つ）。"""
    m = np.isfinite(x1)&np.isfinite(y1)&np.isfinite(x2)&np.isfinite(y2)
    a,b,c,d = x1[m], y1[m], x2[m], y2[m]; n = len(a)
    bl = None if blocks is None else blocks[m]
    g = np.random.default_rng(seed); out = np.empty(B)
    for i in range(B):
        if bl is None: p = g.permutation(n)
        else:
            p = np.arange(n)
            for u in np.unique(bl):
                idx = np.flatnonzero(bl == u); p[idx] = g.permutation(idx)
        out[i] = fz(np.corrcoef(a, b[p])[0,1]) - fz(np.corrcoef(c, d[p])[0,1])
    return out, n

# ============================================================ A1 看板 p 値の分布仮定
say("\n## A1 — 看板「z = −4.96 / Bonf(4) p = 1.4e-6」は分布仮定に乗っているか")
say("c116 の `z_p1_paired` は変数名に paired と書いてあるが、使われた SE は **2 標本独立**の公式"
    " `sqrt(1/(n1−3)+1/(n2−3))` であり、さらに Fisher z の分散 1/(n−3) は**二変量正規**を仮定する。"
    "4 通りの SE を並べて、食い違いの原因が「従属」か「裾」かを切る。")
bt, nb = paired_boot(gx[m_oos], gy[m_oos], hx[m_oos], hy[m_oos], B=20000, seed=11)
se_boot = float(np.std(bt, ddof=1)); ci_boot = (float(np.percentile(bt,5)), float(np.percentile(bt,95)))
p_boot_1s = float(np.mean(bt >= 0.0))
# Steiger（従属・正規を仮定した補正）
mm4 = m_oos & np.isfinite(gx)&np.isfinite(gy)&np.isfinite(hx)&np.isfinite(hy)
A_,B_,C_,D_ = gx[mm4], gy[mm4], hx[mm4], hy[mm4]; nS = len(A_)
rab = np.corrcoef(A_,B_)[0,1]; rcd = np.corrcoef(C_,D_)[0,1]
rac = np.corrcoef(A_,C_)[0,1]; rad = np.corrcoef(A_,D_)[0,1]
rbc = np.corrcoef(B_,C_)[0,1]; rbd = np.corrcoef(B_,D_)[0,1]
psi = 0.5*((rac - rab*rbc)*(rbd - rbc*rcd) + (rad - rac*rcd)*(rbc - rab*rac)
         + (rac - rad*rcd)*(rbd - rab*rad) + (rad - rab*rbd)*(rbc - rbd*rcd))
rho_z = psi/((1-rab**2)*(1-rcd**2))
se_steiger = float(np.sqrt(max((2 - 2*rho_z)/(nS-3), 1e-12)))
# 影響関数ベースのロバスト SE（従属も裾も同時に扱う・正規仮定なし）
def ifz(x, y):
    u = (x - x.mean())/x.std(ddof=0); v = (y - y.mean())/y.std(ddof=0)
    r = float(np.mean(u*v))
    return (u*v - 0.5*r*(u*u + v*v))/(1 - r**2)
se_robust = float(np.std(ifz(A_,B_) - ifz(C_,D_), ddof=1)/np.sqrt(nS))
from math import erfc, sqrt as _sq
def p2(z): return float(erfc(abs(z)/_sq(2)))
rows = [("解析・独立仮定（c116 の看板）", se_analytic), ("Steiger（従属を補正・正規は維持）", se_steiger),
        ("影響関数ロバスト（従属＋裾）", se_robust), ("ペア bootstrap B=20000（標準偏差）", se_boot)]
say("\n| SE の種類 | SE | 含意 z | 両側 p | Bonferroni(4) 後 p |")
say("|---|---|---|---|---|")
for k, s in rows:
    z = dz_obs/s; say(f"| {k} | {s:.4f} | {z:+.2f} | {p2(z):.3e} | {min(1.0,p2(z)*4):.3e} |")
ratio = se_boot/se_analytic
A1 = bool(ratio >= 1.5)
say(f"\n- bootstrap SE / 解析 SE = **{ratio:.2f}×**（破壊条件 ≥1.5×）")
say(f"- bootstrap 90% CI = [{ci_boot[0]:+.4f}, {ci_boot[1]:+.4f}]・片側 p(Δz≥0) = **{p_boot_1s:.4f}**")
say(f"- **Steiger と解析の差 = {abs(se_steiger-se_analytic):.4f}**（従属の寄与）／"
    f"**ロバストと解析の差 = {abs(se_robust-se_analytic):.4f}**（裾の寄与）")
say(f"- **A1 = {'BROKEN（看板の p 値）' if A1 else 'SURVIVED'}**")
VERD["A1"] = "BROKEN" if A1 else "SURVIVED"
R["A1"] = {"se_analytic": round(se_analytic,4), "se_steiger": round(se_steiger,4),
           "se_robust": round(se_robust,4), "se_boot": round(se_boot,4), "ratio": round(ratio,3),
           "ci90_boot": [round(ci_boot[0],4), round(ci_boot[1],4)], "p_boot_one_sided": p_boot_1s,
           "p2_analytic": p2(dz_obs/se_analytic), "p2_boot": p2(dz_obs/se_boot),
           "cross_corrs": {"rac": round(float(rac),4), "rad": round(float(rad),4),
                           "rbc": round(float(rbc),4), "rbd": round(float(rbd),4)},
           "broken": A1}

# ============================================================ A2 比較対象の選択
say("\n## A2 — 「取引窓より負側」は比較対象の選択に依存するか（6 比較対象＋時計一致 placebo 2 本）")
say("主張の**文言**は「長さ・時計・地平線を揃えた取引窓」＝ c116 の B1 placebo（49.08 h）だが、"
    "看板 z を作っているのは **24 h の post_1**。両方に同じペア bootstrap を当てる。")
say("\n| 比較対象 | 暦長 h | corr OOS | Δz(clo − 当該) | 90% CI (ペア boot) | 片側 p | 0 を含む? |")
say("|---|---|---|---|---|---|---|")
A2tab = {}
for s in ["pre_3","pre_2","pre_1","post_1","post_2","post_3","plac_same","plac_next"]:
    xx = RET[s]["XAU"]; yy = RET[s]["US500"]
    cs, ns = pear(xx[m_oos], yy[m_oos])
    b2, nn = paired_boot(gx[m_oos], gy[m_oos], xx[m_oos], yy[m_oos], B=8000, seed=hash(s) % 9999)
    lo, hi = float(np.percentile(b2,5)), float(np.percentile(b2,95))
    pp = float(np.mean(b2 >= 0.0)); inc0 = bool(lo <= 0 <= hi)
    t1_, t2_ = SEGB[s]; hl = float(np.median((t2_-t1_)/3600.0))
    A2tab[s] = {"hours": hl, "corr_OOS": round(cs,4), "dz": round(float(fz(c_clo)-fz(cs)),4),
                "ci90": [round(lo,4), round(hi,4)], "p_one_sided": pp, "includes_0": inc0, "n": nn}
    mark = "**" if s in ("pre_1","post_1") else ""
    say(f"| {mark}{s}{mark} | {hl:.2f} | {cs:+.4f} | {fz(c_clo)-fz(cs):+.4f} | "
        f"[{lo:+.4f}, {hi:+.4f}] | {pp:.4f} | {'**YES**' if inc0 else 'NO'} |")
A2 = bool(A2tab["pre_1"]["includes_0"] or A2tab["post_1"]["includes_0"])
say(f"\n- 隣接 2 窓: pre_1 の CI {'は 0 を含む' if A2tab['pre_1']['includes_0'] else 'は 0 を含まない'}"
    f" / post_1 の CI {'は 0 を含む' if A2tab['post_1']['includes_0'] else 'は 0 を含まない'}")
say(f"- **A2 = {'BROKEN' if A2 else 'SURVIVED'}**")
VERD["A2"] = "BROKEN" if A2 else "SURVIVED"
R["A2"] = A2tab; R["A2_broken"] = A2

# ============================================================ A3 順位空間
say("\n## A3 — 裾依存（順位空間で同じ差が出るか）")
bs, _ = paired_boot(gx[m_oos], gy[m_oos], hx[m_oos], hy[m_oos], B=8000, spearman=True, seed=33)
sp_clo = float(np.corrcoef(np.argsort(np.argsort(A_)), np.argsort(np.argsort(B_)))[0,1])
sp_po  = float(np.corrcoef(np.argsort(np.argsort(C_)), np.argsort(np.argsort(D_)))[0,1])
dz_sp = float(fz(sp_clo) - fz(sp_po))
lo_s, hi_s = float(np.percentile(bs,5)), float(np.percentile(bs,95))
frac = abs(dz_sp)/abs(dz_obs)
A3 = bool((frac < 0.50) or (lo_s <= 0 <= hi_s))
say(f"- Spearman: corr(clo) = {sp_clo:+.4f} / corr(post_1) = {sp_po:+.4f} ⇒ Δz_spearman = **{dz_sp:+.4f}**")
say(f"- Pearson Δz に対する比 = **{frac:.2f}**（破壊条件 <0.50）・90% CI [{lo_s:+.4f}, {hi_s:+.4f}]"
    f"（0 を含む? {'YES' if lo_s<=0<=hi_s else 'NO'}）・片側 p = {np.mean(bs>=0):.4f}")
say(f"- **A3 = {'BROKEN' if A3 else 'SURVIVED'}**")
VERD["A3"] = "BROKEN" if A3 else "SURVIVED"
R["A3"] = {"spear_clo": round(sp_clo,4), "spear_post1": round(sp_po,4), "dz_spear": round(dz_sp,4),
           "frac_of_pearson": round(frac,3), "ci90": [round(lo_s,4), round(hi_s,4)],
           "p_one_sided": float(np.mean(bs>=0)), "broken": A3}

# ============================================================ A4 影響点
say("\n## A4 — 影響点（321 週末のうち何本落とせば壊れるか）")
nn = len(A_)
loo_clo = np.empty(nn); loo_dz = np.empty(nn)
for i in range(nn):
    k = np.ones(nn, bool); k[i] = False
    rc = np.corrcoef(A_[k], B_[k])[0,1]; rp = np.corrcoef(C_[k], D_[k])[0,1]
    loo_clo[i] = rc; loo_dz[i] = fz(rc) - fz(rp)
# 標的を弱める方向 = corr(clo) を上げる / Δz を 0 へ近づける
ord_clo = np.argsort(-(loo_clo - c_clo))       # 落とすと corr(clo) が最も上がる順
ord_dz  = np.argsort(-(loo_dz - dz_obs))       # 落とすと Δz が最も上がる順
say("| k 本除去 | corr(clo) | Δz | Δz 90% CI (ペア boot) | 0 を含む? |")
say("|---|---|---|---|---|")
A4 = False; A4tab = {}; k_kill_corr = None; k_kill_ci = None
for k in (0,1,2,3,5,10):
    keep = np.ones(nn, bool)
    if k: keep[ord_dz[:k]] = False
    rc = float(np.corrcoef(A_[keep], B_[keep])[0,1]); rp = float(np.corrcoef(C_[keep], D_[keep])[0,1])
    dzk = float(fz(rc) - fz(rp))
    bk, _ = paired_boot(A_[keep], B_[keep], C_[keep], D_[keep], B=4000, seed=400+k)
    lo, hi = float(np.percentile(bk,5)), float(np.percentile(bk,95)); inc = bool(lo <= 0 <= hi)
    # corr(clo) 側は corr を最も上げる順で別途
    keep2 = np.ones(nn, bool)
    if k: keep2[ord_clo[:k]] = False
    rc2 = float(np.corrcoef(A_[keep2], B_[keep2])[0,1])
    A4tab[k] = {"corr_clo_drop_dz": round(rc,4), "corr_clo_best_case": round(rc2,4),
                "dz": round(dzk,4), "ci90": [round(lo,4), round(hi,4)], "includes_0": inc}
    if k <= 3:
        if rc2 > -0.10 and k_kill_corr is None and k > 0: k_kill_corr = k
        if inc and k_kill_ci is None and k > 0: k_kill_ci = k
    say(f"| {k} | {rc:+.4f} (最良 {rc2:+.4f}) | {dzk:+.4f} | [{lo:+.4f}, {hi:+.4f}] | {'**YES**' if inc else 'NO'} |")
A4 = bool(k_kill_corr is not None or k_kill_ci is not None)
say(f"\n- 最大影響 1 本が corr(clo) に与える動き = {loo_clo.max()-c_clo:+.4f}（{ord_clo[0]} 番目の週末）")
say(f"- **A4 = {'BROKEN' if A4 else 'SURVIVED'}**（≤3 本で corr(clo)>−0.10: "
    f"{k_kill_corr} ／ ≤3 本で CI が 0 を含む: {k_kill_ci}）")
VERD["A4"] = "BROKEN" if A4 else "SURVIVED"
R["A4"] = {"table": A4tab, "max_single_shift_corr": round(float(loo_clo.max()-c_clo),4),
           "k_kill_corr": k_kill_corr, "k_kill_ci": k_kill_ci, "broken": A4}

# ============================================================ A5 プラセボ
say("\n## A5 — プラセボ（構造ゼロ帰無・指数側の週末ラベルを全 segment 同時に置換）")
pn, _ = perm_null(gx[m_oos], gy[m_oos], hx[m_oos], hy[m_oos], B=5000, seed=55)
pn_y, _ = perm_null(gx[m_oos], gy[m_oos], hx[m_oos], hy[m_oos], B=5000, blocks=yr[m_oos], seed=56)
p_perm = float(np.mean(pn <= dz_obs)); p_perm_y = float(np.mean(pn_y <= dz_obs))
# lag-1 プラセボ: XAU の週末 i と指数の週末 i+1 を組む
sh = np.flatnonzero(m_oos)
ix = sh[:-1]; iy = sh[1:]
c_lag, n_lag = pear(gx[ix], gy[iy]); c_lagp, _ = pear(hx[ix], hy[iy])
dz_lag = float(fz(c_lag) - fz(c_lagp))
A5 = bool((p_perm >= 0.05) or (p_perm_y >= 0.05) or (dz_lag < 0.5*dz_obs))
say(f"- 全体置換 B=5000: 帰無 90% 帯 [{np.percentile(pn,5):+.4f}, {np.percentile(pn,95):+.4f}]"
    f"・観測 {dz_obs:+.4f} 以下の割合 = **{p_perm:.4f}**")
say(f"- 年内置換 B=5000: 帰無 90% 帯 [{np.percentile(pn_y,5):+.4f}, {np.percentile(pn_y,95):+.4f}]"
    f"・p = **{p_perm_y:.4f}**")
say(f"- lag-1 プラセボ（n={n_lag}）: corr(clo)={c_lag:+.4f} / corr(post_1)={c_lagp:+.4f} ⇒ Δz = **{dz_lag:+.4f}**"
    f"（観測の {dz_lag/dz_obs*100:.0f}%・破壊条件 <50% より負）")
say(f"- **A5 = {'BROKEN' if A5 else 'SURVIVED'}**")
VERD["A5"] = "BROKEN" if A5 else "SURVIVED"
R["A5"] = {"p_perm_global": p_perm, "p_perm_within_year": p_perm_y,
           "null_band_global": [round(float(np.percentile(pn,5)),4), round(float(np.percentile(pn,95)),4)],
           "lag1": {"corr_clo": round(c_lag,4), "corr_post1": round(c_lagp,4), "dz": round(dz_lag,4), "n": n_lag},
           "broken": A5}

# ============================================================ A10 端点整合
say("\n## A10 — 端点の整合監査（US500 の再開端点が陳腐化している週末を除く）")
bad = m_oos & (stale_o > 3600)
frac_bad = float(bad.sum())/float(m_oos.sum())
keepm = m_oos & (stale_o <= 3600)
c_k, n_k = pear(gx[keepm], gy[keepm]); c_kp, _ = pear(hx[keepm], hy[keepm])
bk, _ = paired_boot(gx[keepm], gy[keepm], hx[keepm], hy[keepm], B=8000, seed=1010)
lo_k, hi_k = float(np.percentile(bk,5)), float(np.percentile(bk,95))
A10 = bool((frac_bad >= 0.20) and (lo_k <= 0 <= hi_k))
say(f"- 再開端点の陳腐化 >60 分 の週末 = {int(bad.sum())}/{int(m_oos.sum())} = **{frac_bad:.3f}**")
say(f"- 除去後 (n={n_k}): corr(clo)={c_k:+.4f} / corr(post_1)={c_kp:+.4f} ⇒ Δz = {fz(c_k)-fz(c_kp):+.4f}"
    f"・90% CI [{lo_k:+.4f}, {hi_k:+.4f}]（0 を含む? {'YES' if lo_k<=0<=hi_k else 'NO'}）")
say(f"- **A10 = {'BROKEN' if A10 else 'SURVIVED'}**")
VERD["A10"] = "BROKEN" if A10 else "SURVIVED"
R["A10"] = {"frac_stale_gt_60min": round(frac_bad,4), "n_kept": n_k, "corr_clo": round(c_k,4),
            "corr_post1": round(c_kp,4), "dz": round(float(fz(c_k)-fz(c_kp)),4),
            "ci90": [round(lo_k,4), round(hi_k,4)], "broken": A10}

# ============================================================ まとめ
say("\n## rf116a 時点の判定")
say("| 攻撃 | 判定 |"); say("|---|---|")
for k in ("A1","A2","A3","A4","A5","A10"): say(f"| {k} | **{VERD[k]}** |")
R["verdicts_a"] = VERD
say(f"\n---\n実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・"
    "外部通信なし・発注ゼロ。R（平均R/勝率/優位の大きさ）一切不使用（補遺 D2 / S6）。台帳未読。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md",".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
# 後続スクリプト用に最小キャッシュ（AUREL_RESEARCH 配下）
np.savez_compressed(os.path.join(DATA, "rf116_seg_cache.npz"),
                    satts=satts, yr=yr, m_is=m_is, m_oos=m_oos, t_f=t_f, t_o=t_o,
                    stale_o=stale_o, stale_f=stale_f,
                    **{f"{s}__{a}": RET[s][a] for s in SEGB for a in ASSETS})
print(f"\n[written] {OUT}")
