# -*- coding: utf-8 -*-
"""
[rf116 反証レーン・第 2 波] 2026-12-16
A6（真の OOS の不在）/ A7（レーン規模の多重検定）/ A8（気配幅コスト 1x/2x/4x）/
A9（レジーム部分集合）/ A11（低周波 artifact か）/ A12（A4 の自己検査）。
破壊基準 = data/rf116_prereg.md ＋ data/rf116_prereg_b.md（どちらも数字を見る前に保存）。
入力 = data/rf116_seg_cache.npz（rf116a が保存）＋ 既存キャッシュの読み。
MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2 / S6）。
出力: data/rf116b_result.md / .json
"""
import os, json, time, glob, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf116b_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}; VERD = {}

say(f"# [rf116b] A6 / A7 / A8 / A9 / A11 / A12 — {time.strftime('%Y-%m-%d %H:%M')}")
say("破壊基準: `data/rf116_prereg.md`（A6〜A9）＋ `data/rf116_prereg_b.md`（A11/A12・**事後に立てた攻撃**と開示済み）。")

Z = np.load(os.path.join(DATA, "rf116_seg_cache.npz"))
m_oos = Z["m_oos"]; m_is = Z["m_is"]; yr = Z["yr"]; t_f = Z["t_f"]; satts = Z["satts"]
def S(seg, a): return Z[f"{seg}__{a}"]
gx, gy = S("clo","XAU"), S("clo","US500")
hx, hy = S("post_1","XAU"), S("post_1","US500")

def fz(r): return np.arctanh(np.clip(np.asarray(r, float), -0.999999, 0.999999))
def pear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 8: return float("nan"), int(m.sum())
    return float(np.corrcoef(x[m], y[m])[0,1]), int(m.sum())
def corr_rows(A, B_):
    A = A - A.mean(1, keepdims=True); B_ = B_ - B_.mean(1, keepdims=True)
    num = (A*B_).sum(1); den = np.sqrt((A*A).sum(1)*(B_*B_).sum(1))
    with np.errstate(divide="ignore", invalid="ignore"): return num/den
def paired_boot(x1,y1,x2,y2,B=8000,chunk=2000,seed=1):
    m = np.isfinite(x1)&np.isfinite(y1)&np.isfinite(x2)&np.isfinite(y2)
    a,b,c,d = x1[m],y1[m],x2[m],y2[m]; n=len(a)
    g = np.random.default_rng(seed); out = np.empty(B)
    for s in range(0,B,chunk):
        k=min(chunk,B-s); I=g.integers(0,n,size=(k,n))
        out[s:s+k] = fz(corr_rows(a[I],b[I])) - fz(corr_rows(c[I],d[I]))
    return out, n
def ci_p(b):
    return float(np.percentile(b,5)), float(np.percentile(b,95)), float(np.mean(b>=0.0))

OBS_CLO, n_obs = pear(gx[m_oos], gy[m_oos]); OBS_PO, _ = pear(hx[m_oos], hy[m_oos])
DZ = float(fz(OBS_CLO)-fz(OBS_PO))
say(f"\n- 標的の再掲: corr(clo)={OBS_CLO:+.4f} / corr(post_1)={OBS_PO:+.4f} / Δz={DZ:+.4f} / n={n_obs}")
say("- rf116a の確定: **A1 BROKEN**（正しい SE は 0.166 ＝ 解析の 2.09×・Bonf(4) 後 両側 p=0.071）・"
    "**A4 BROKEN**・**A5 BROKEN**（lag-1 が 57%）／A2・A3・A10 SURVIVED。")

# =====================================================================  A6
say("\n## A6 — 「OOS 2020-2026 を判定窓とした」は保留窓か、再ラベルか（look-ahead / data snooping）")
files = {"c115_prereg.md": "c115 事前固定", "c115a_closure_crossasset_result.md": "c115 本体の出力",
         "rf115_prereg.md": "rf115 事前固定", "rf115a_sign_break_result.md": "rf115 の対比 A2（Δz）",
         "c116_prereg.md": "**c116 事前固定（ここで OOS を判定窓と宣言）**",
         "c116a_boundary_profile_result.md": "c116 本体の出力"}
say("| 成果物 | 役割 | mtime | c116 prereg より前? |")
say("|---|---|---|---|")
tm = {}
for f, role in files.items():
    p = os.path.join(DATA, f)
    tm[f] = os.path.getmtime(p) if os.path.exists(p) else float("nan")
ref = tm["c116_prereg.md"]
for f, role in files.items():
    s = dt.datetime.fromtimestamp(tm[f]).strftime("%H:%M:%S")
    say(f"| `{f}` | {role} | {s} | {'**YES**' if tm[f] < ref else 'no (= 基準)' if f=='c116_prereg.md' else 'no'} |")
# c116 自身がどの数字を「rf115 の値」として引用したか
pg = open(os.path.join(DATA, "c116a_boundary_profile_result.md"), encoding="utf-8").read()
quoted = ("-0.2574" in pg) or ("−0.2574" in pg)
PRE_SRC = "rf115b_contrast_split_tails_result.md"
rf = open(os.path.join(DATA, PRE_SRC), encoding="utf-8").read()
pre_contrast = ("0.00781" in rf) and ("OOS" in rf)
tm[PRE_SRC] = os.path.getmtime(os.path.join(DATA, PRE_SRC))
say(f"- 追加証拠 `{PRE_SRC}` (mtime "
    f"{dt.datetime.fromtimestamp(tm[PRE_SRC]).strftime('%H:%M:%S')}) は **OOS 限定の閉場 vs 対照 Δz "
    "= −0.5755 / −0.5737 / −0.4699（7/7・完全順列 p=0.00781）を既に印字済み**。")
say(f"\n- c116a の (S1) 再現ゲートが **OOS 値 −0.2574 を「rf115 (S1) の値」として引用している**: "
    f"**{'YES' if quoted else 'NO'}** ⇒ OOS の当該統計は c116 の prereg 以前に印字済み。")
say(f"- rf115a が **閉場 vs 対照の Δz を OOS 限定（A2b/A2c-OOS・7/7・完全順列 p=0.00781）で既に計算**: "
    f"**{'YES' if pre_contrast else 'NO'}** ⇒ c116 の P1（段差）は**新しい予測ではなく再測定**。")
A6 = bool(quoted and pre_contrast and tm[PRE_SRC] < ref)
say(f"\n- **A6 = {'BROKEN（「OOS 通過」という格付け。統計量ではない）' if A6 else 'SURVIVED'}**")
say("- 補足: **この主張に対して本環境に未使用の保留窓は存在しない**。指数キャッシュは US500 2012-01-01〜2026-06-09 / "
    "US100 〜2026-06-30 で、2012-13 は c115 が「日曜未配信で汚染」と判定した区間、2026-06-10 以降は US500 が無い。")
VERD["A6"] = "BROKEN" if A6 else "SURVIVED"
R["A6"] = {"mtimes": {k: dt.datetime.fromtimestamp(v).isoformat() for k,v in tm.items()},
           "c116_quotes_oos_value": bool(quoted), "rf115_precomputed_contrast": bool(pre_contrast),
           "broken": A6}

# =====================================================================  A7
say("\n## A7 — レーン規模の多重検定（本レーンがこの主張のために実際に見たセル数を機械的に数える）")
def count_cells(obj, path=""):
    n = 0
    if isinstance(obj, dict):
        for k, v in obj.items(): n += count_cells(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj): n += count_cells(v, f"{path}[{i}]")
    else:
        kl = path.lower()
        if any(s in kl for s in ("corr","rho","spear","dz","pear")) and not any(
               s in kl for s in ("ci90","ci_","_n","n_","pass","broken","fired","inside","includes")):
            if isinstance(obj,(int,float)) and np.isfinite(obj): n += 1
    return n
fam = {}
for f in sorted(glob.glob(os.path.join(DATA, "c115*_result.json")) +
                glob.glob(os.path.join(DATA, "rf115*_result.json")) +
                glob.glob(os.path.join(DATA, "c116*_result.json"))):
    try: fam[os.path.basename(f)] = count_cells(json.load(open(f, encoding="utf-8")))
    except Exception as e: fam[os.path.basename(f)] = 0
say("| 成果物 JSON | 相関的セル数 |"); say("|---|---|")
for k, v in fam.items(): say(f"| `{k}` | {v} |")
M = int(sum(fam.values()))
say(f"\n- **この主張の系譜（c115 → rf115 → c116）で印字された相関的セル = {M}**"
    "（c115 §9 が自己申告した 99 セルと同じ桁）。")
p_boot_2s = 0.01776; p_boot_1s = 0.00500   # rf116a の確定値
say("\n| 補正 | 家族サイズ | 両側 p (正しい SE) | 片側 p | 5% で有意? |")
say("|---|---|---|---|---|")
for nm, k in (("c116 の Bonferroni", 4), ("本サイクル系譜", M), ("c115 自己申告", 99)):
    a2 = min(1.0, p_boot_2s*k); a1 = min(1.0, p_boot_1s*k)
    say(f"| {nm} | {k} | {a2:.4f} | {a1:.4f} | 両側 {'YES' if a2<0.05 else '**NO**'} / 片側 {'YES' if a1<0.05 else '**NO**'} |")
A7 = bool(min(1.0, p_boot_1s*M) >= 0.05)
say(f"\n- **A7 = {'BROKEN' if A7 else 'SURVIVED'}**（片側でもレーン規模の Holm/Bonferroni で 5% を超えるか）")
VERD["A7"] = "BROKEN" if A7 else "SURVIVED"
R["A7"] = {"family": fam, "M": M, "p_boot_2s": p_boot_2s, "p_boot_1s": p_boot_1s,
           "bonf_M_1s": min(1.0, p_boot_1s*M), "broken": A7}

# =====================================================================  A8
say("\n## A8 — 気配幅コスト 1× / 2× / 4×（**減衰方向＝標的を強める側に出ると事前固定に明記済み**）")
zs = np.load(os.path.join(MAC, "US100_m5_spread.npz"))
ts_s = zs["ts"].astype(np.int64); sp = zs["sp_med"].astype(float)
z1 = np.load(os.path.join(MAC, "US100_m5_close.npz")); ts1 = z1["ts"].astype(np.int64); cl1 = z1["close"].astype(float)
def sp_at(t):
    j = np.searchsorted(ts_s, t, "right")-1
    return np.where(j>=0, sp[np.clip(j,0,len(sp)-1)], np.nan)
def px1(t):
    j = np.searchsorted(ts1, t, "right")-1
    return np.where(j>=0, cl1[np.clip(j,0,len(cl1)-1)], np.nan)
mm_sp = m_oos & (satts >= dt.datetime(2022,1,1,tzinfo=dt.timezone.utc).timestamp())
rel = sp_at(t_f[mm_sp]) / px1(t_f[mm_sp])
rel = rel[np.isfinite(rel)]
half_idx = float(np.nanmedian(rel))/2.0
say(f"- **実測**（`US100_m5_spread.npz`・2022+・n={len(rel)}）: 金曜終端バーの sp_med 中央値 / 価格 = "
    f"**{np.nanmedian(rel)*1e4:.2f} bp**（半値 {half_idx*1e4:.2f} bp）。XAU の気配幅キャッシュは無いので "
    "rf115 A10 と同じ ±0.35 USD（≈1.7 bp @2000）を採用。")
g = np.random.default_rng(118)
mfin = m_oos & np.isfinite(gx)&np.isfinite(gy)&np.isfinite(hx)&np.isfinite(hy)
a_,b_,c_,d_ = gx[mfin],gy[mfin],hx[mfin],hy[mfin]; nsp = len(a_)
say("\n| 倍率 | XAU 片側 (bp) | 指数 片側 (bp) | corr(clo) 中央値 | Δz 中央値 | Δz<0 の割合 |")
say("|---|---|---|---|---|---|")
A8rows = {}
for k in (1,2,4):
    sx = k*1.7e-4; sy = k*half_idx
    B = 1000; dzs = np.empty(B); ccs = np.empty(B)
    for i in range(B):
        # 各区間の両端点に独立な気配ノイズ（log 近似）
        na = a_ + g.normal(0,sx,nsp)*np.sqrt(2); nb = b_ + g.normal(0,sy,nsp)*np.sqrt(2)
        nc = c_ + g.normal(0,sx,nsp)*np.sqrt(2); nd = d_ + g.normal(0,sy,nsp)*np.sqrt(2)
        rc = np.corrcoef(na,nb)[0,1]; rp = np.corrcoef(nc,nd)[0,1]
        ccs[i] = rc; dzs[i] = fz(rc)-fz(rp)
    A8rows[k] = {"sd_x_bp": sx*1e4, "sd_y_bp": sy*1e4, "corr_clo_med": round(float(np.median(ccs)),4),
                 "dz_med": round(float(np.median(dzs)),4), "frac_dz_neg": float(np.mean(dzs<0))}
    say(f"| {k}× | {sx*1e4:.2f} | {sy*1e4:.2f} | {np.median(ccs):+.4f} | {np.median(dzs):+.4f} | {np.mean(dzs<0):.3f} |")
A8 = bool(any(v["dz_med"] >= 0 for v in A8rows.values()))
say(f"\n- **A8 = {'BROKEN' if A8 else 'SURVIVED（予想どおり減衰のみ＝標的を強める側）'}**")
VERD["A8"] = "BROKEN" if A8 else "SURVIVED"
R["A8"] = {"measured_index_spread_bp": float(np.nanmedian(rel)*1e4), "rows": A8rows, "broken": A8}

# =====================================================================  A9
say("\n## A9 — レジーム部分集合（VIX 三分位・週末ギャップ絶対値 三分位・年ブロック）")
vx = {}
for ln in open(os.path.join(MAC, "VIXCLS.csv"), encoding="utf-8").read().splitlines()[1:]:
    p = ln.split(",")
    if len(p) >= 2 and p[1] not in ("", "."):
        try: vx[p[0]] = float(p[1])
        except ValueError: pass
vdates = sorted(vx); vts = np.array([dt.datetime.strptime(d,"%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() for d in vdates])
vval = np.array([vx[d] for d in vdates])
jv = np.searchsorted(vts, t_f.astype(float), "right")-1
vix_w = np.where(jv>=0, vval[np.clip(jv,0,len(vval)-1)], np.nan)
def blocks_report(name, key, mask):
    rows = {}
    kk = key[mask]; fin = np.isfinite(kk)
    q = np.nanpercentile(kk[fin], [100/3, 200/3])
    lab = np.digitize(kk, q)
    say(f"\n**{name}**（境界 {q[0]:.3f} / {q[1]:.3f}）")
    say("| ブロック | n | corr(clo) | corr(post_1) | Δz | 90% CI | 0 を含む? |")
    say("|---|---|---|---|---|---|---|")
    idx = np.flatnonzero(mask)
    for t in (0,1,2):
        sel = np.zeros(len(key), bool); sel[idx[lab==t]] = True
        rc, nn = pear(gx[sel], gy[sel]); rp, _ = pear(hx[sel], hy[sel])
        bb, _ = paired_boot(gx[sel],gy[sel],hx[sel],hy[sel],B=4000,seed=900+t)
        lo,hi,pp = ci_p(bb)
        rows[t] = {"n": nn, "corr_clo": round(rc,4), "corr_post1": round(rp,4),
                   "dz": round(float(fz(rc)-fz(rp)),4), "ci90": [round(lo,4), round(hi,4)],
                   "includes_0": bool(lo<=0<=hi)}
        say(f"| T{t+1} | {nn} | {rc:+.4f} | {rp:+.4f} | {fz(rc)-fz(rp):+.4f} | [{lo:+.4f}, {hi:+.4f}] | "
            f"{'**YES**' if lo<=0<=hi else 'NO'} |")
    return rows
A9 = {}
A9["vix"] = blocks_report("VIX 三分位（金曜終端時点）", vix_w, m_oos)
A9["gap"] = blocks_report("XAU 週末ギャップ絶対値 三分位", np.abs(np.nan_to_num(gx, nan=0.0)), m_oos)
A9["era"] = blocks_report("年ブロック（前半 / 中 / 後半）", yr.astype(float), m_oos)
flip = sum(1 for g_ in A9.values() for v in g_.values() if v["dz"] >= 0)
nzero = sum(1 for g_ in A9.values() for v in g_.values() if v["includes_0"])
one_block = any(sum(1 for v in g_.values() if v["includes_0"]) >= 2 for g_ in A9.values())
A9b = bool(flip >= 2 or one_block)
say(f"\n- 符号反転したブロック = {flip}/9 ／ CI が 0 を含むブロック = {nzero}/9 ／"
    f" 「1 ブロックだけが全体を作っている」（同一分割で 2 ブロック以上が 0 を含む）= {one_block}")
say(f"- **A9 = {'BROKEN' if A9b else 'SURVIVED'}**")
VERD["A9"] = "BROKEN" if A9b else "SURVIVED"
R["A9"] = {"blocks": A9, "n_flip": flip, "n_includes0": nzero, "one_block_dominates": one_block, "broken": A9b}

# =====================================================================  A11
say("\n## A11（★ 本波の本命・事後に立てた攻撃）— 負相関は「週末固有の同時性」か「低周波のレジーム共変」か")
say("rf116a: ランダム全体置換は p=0.0000 で壊れるのに、**lag-1 プラセボは corr(clo) の 88% を再現**した。"
    "両立するのは、負相関が**隣接週末では保たれ全体置換では壊れる成分＝低周波**に宿っている場合だけである。")
io = np.flatnonzero(m_oos)
GX, GY, HX, HY = gx[io], gy[io], hx[io], hy[io]
fin = np.isfinite(GX)&np.isfinite(GY)&np.isfinite(HX)&np.isfinite(HY)
GX,GY,HX,HY = GX[fin],GY[fin],HX[fin],HY[fin]; N = len(GX)

say("\n**A11-a lag-k プラセボ族**（XAU の週末 i × 指数の週末 i+k・同時性を壊す）")
say("| lag k | n | corr(clo) | 観測の何 % | corr(post_1) | Δz |")
say("|---|---|---|---|---|---|")
A11a = {}; hits = 0; nonzero = 0
for k in (-5,-4,-3,-2,-1,1,2,3,4,5):
    if k > 0: xi, yi = np.arange(N-k), np.arange(k, N)
    else:     xi, yi = np.arange(-k, N), np.arange(N+k)
    rc = float(np.corrcoef(GX[xi], GY[yi])[0,1]); rp = float(np.corrcoef(HX[xi], HY[yi])[0,1])
    frac = rc/OBS_CLO
    A11a[k] = {"n": len(xi), "corr_clo": round(rc,4), "frac_of_obs": round(float(frac),3),
               "corr_post1": round(rp,4), "dz": round(float(fz(rc)-fz(rp)),4)}
    nonzero += 1
    if frac >= 0.60: hits += 1
    say(f"| {k:+d} | {len(xi)} | {rc:+.4f} | {frac*100:+.0f}% | {rp:+.4f} | {fz(rc)-fz(rp):+.4f} |")
A11a_br = bool(hits >= 6)
say(f"\n- 非ゼロ lag のうち corr(clo) の **≥60%** を再現したもの = **{hits}/10**（破壊条件 ≥6）"
    f" ⇒ **A11-a = {'BROKEN' if A11a_br else 'SURVIVED'}**")

say("\n**A11-b / A11-c 周波数分解**（各系列から中心移動平均 W 週末を引く = 高域／移動平均同士 = 低域）")
def centered_ma(x, W):
    pad = W//2
    xp = np.concatenate([np.full(pad, np.nan), x, np.full(pad, np.nan)])
    out = np.empty(len(x))
    for i in range(len(x)):
        seg = xp[i:i+W]; out[i] = np.nanmean(seg)
    return out
say("| W (週末) | 高域 corr(clo) | 高域 corr(post_1) | 高域 Δz | 高域 Δz 90% CI | 0 を含む? | 低域 corr(clo) |")
say("|---|---|---|---|---|---|---|")
A11b = {}; b_fire = False; c_fire = False
for W in (9, 13, 25):
    lx, ly = centered_ma(GX, W), centered_ma(GY, W)
    lhx, lhy = centered_ma(HX, W), centered_ma(HY, W)
    hxs, hys = GX-lx, GY-ly; hhx, hhy = HX-lhx, HY-lhy
    rc, nn = pear(hxs, hys); rp, _ = pear(hhx, hhy)
    bb, _ = paired_boot(hxs, hys, hhx, hhy, B=8000, seed=1100+W)
    lo,hi,pp = ci_p(bb)
    rlo, _ = pear(lx, ly)
    A11b[W] = {"hi_corr_clo": round(rc,4), "hi_corr_post1": round(rp,4),
               "hi_dz": round(float(fz(rc)-fz(rp)),4), "ci90": [round(lo,4), round(hi,4)],
               "includes_0": bool(lo<=0<=hi), "lo_corr_clo": round(rlo,4), "n": nn}
    if lo <= 0 <= hi: b_fire = True
    if (rlo <= -0.30) and (rc > -0.10): c_fire = True
    say(f"| {W} | {rc:+.4f} | {rp:+.4f} | {fz(rc)-fz(rp):+.4f} | [{lo:+.4f}, {hi:+.4f}] | "
        f"{'**YES**' if lo<=0<=hi else 'NO'} | {rlo:+.4f} |")
say(f"\n- **A11-b = {'BROKEN' if b_fire else 'SURVIVED'}** ／ **A11-c = {'BROKEN' if c_fire else 'SURVIVED'}**")
A11 = bool(A11a_br or b_fire or c_fire)
say(f"- **A11 総合 = {'BROKEN' if A11 else 'SURVIVED'}**")
VERD["A11"] = "BROKEN" if A11 else "SURVIVED"
R["A11"] = {"lag_family": A11a, "lag_hits_ge60pct": hits, "A11a_broken": A11a_br,
            "freq": A11b, "A11b_broken": b_fire, "A11c_broken": c_fire, "broken": A11}

# =====================================================================  A12
say("\n## A12（★ 自分の攻撃を自分で検査）— A4「3/321 本で壊れる」は標的固有か、ρ=−0.22・n=321 なら誰でもか")
def frag_frac(sampler, B=2000, seed=7):
    g = np.random.default_rng(seed); cnt_corr = 0; cnt = 0
    for _ in range(B):
        x, y = sampler(g)
        n = len(x); r0 = np.corrcoef(x,y)[0,1]
        # LOO 影響（弱める方向 = r を上げる方向）
        loo = np.empty(n)
        sx=x-x.mean(); sy=y-y.mean()
        for i in range(n):
            k = np.ones(n,bool); k[i]=False
            loo[i] = np.corrcoef(x[k],y[k])[0,1]
        drop = np.argsort(-(loo-r0))[:3]
        k = np.ones(n,bool); k[drop]=False
        if np.corrcoef(x[k],y[k])[0,1] > -0.10: cnt_corr += 1
        cnt += 1
    return cnt_corr/cnt
rho = OBS_CLO
def norm_s(g):
    z1_ = g.standard_normal(n_obs); z2_ = g.standard_normal(n_obs)
    return z1_, rho*z1_ + np.sqrt(1-rho**2)*z2_
# 裾を合わせた二変量 t（自由度は標本の超過尖度から）
kx = float(((GX-GX.mean())**4).mean()/((GX-GX.mean())**2).mean()**2)
ky = float(((GY-GY.mean())**4).mean()/((GY-GY.mean())**2).mean()**2)
kbar = (kx+ky)/2.0
nu = max(4.5, 4.0 + 6.0/max(kbar-3.0, 1e-6))
def t_s(g):
    z1_ = g.standard_normal(n_obs); z2_ = g.standard_normal(n_obs)
    w = np.sqrt(nu/g.chisquare(nu, n_obs))
    return z1_*w, (rho*z1_ + np.sqrt(1-rho**2)*z2_)*w
say(f"- 標本の尖度: XAU(clo) = {kx:.2f} / US500(clo) = {ky:.2f} ⇒ 合わせた t の自由度 ν ≈ **{nu:.1f}**"
    "（正規は 3.00）")
f_n = frag_frac(norm_s, B=1200, seed=71); f_t = frag_frac(t_s, B=1200, seed=72)
say(f"\n| 母集団 | 「最影響 3 本除去後に r > −0.10」の割合 |")
say("|---|---|")
say(f"| 二変量正規（ρ={rho:+.4f}, n={n_obs}） | **{f_n:.3f}** |")
say(f"| 二変量 t（ν={nu:.1f}・同 ρ/n） | **{f_t:.3f}** |")
if max(f_n,f_t) >= 0.50: A12 = "A4_RETRACTED"
elif max(f_n,f_t) >= 0.20: A12 = "A4_INCONCLUSIVE"
else: A12 = "A4_UPHELD"
say(f"\n- **A12 判定 = {A12}**（≥50% ⇒ A4 取り下げ／20〜50% ⇒ A4 を INCONCLUSIVE へ格下げ／<20% ⇒ A4 維持）")
VERD["A12"] = A12
R["A12"] = {"kurt_x": round(kx,3), "kurt_y": round(ky,3), "nu": round(nu,2),
            "frac_normal": f_n, "frac_t": f_t, "verdict": A12}

# ===================================================================== まとめ
say("\n## rf116b 判定")
say("| 攻撃 | 判定 |"); say("|---|---|")
for k in ("A6","A7","A8","A9","A11","A12"): say(f"| {k} | **{VERD[k]}** |")
R["verdicts_b"] = VERD
say(f"\n---\n実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・"
    "発注ゼロ。R 一切不使用（補遺 D2 / S6）。台帳未読。")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md",".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print(f"\n[written] {OUT}")
