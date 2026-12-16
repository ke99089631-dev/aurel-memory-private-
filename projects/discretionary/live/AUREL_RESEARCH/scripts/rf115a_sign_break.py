# -*- coding: utf-8 -*-
"""
[rf115 反証レーン] 2026-12-16 — cycle115 §1-4（T1「安全資産の符号は閉場でだけ生き残る」）を壊しに行く。
事前固定 = data/rf115_prereg.md（本スクリプトを書く前に保存済み）。
攻撃 A1 情報量 / A2 本来の対比の順列検定 / A3 窓の非同期 / A4 レジーム傾き / A5 プラセボ / A6 多重検定。
既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用（補遺 D2）。
出力: data/rf115a_sign_break_result.md / .json
"""
import os, json, time, collections, datetime as dt
import numpy as np
from math import comb, erf, sqrt, log, atanh, tanh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
OUT = os.path.join(DATA, "rf115a_sign_break_result.md")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}

say(f"# [rf115a] cycle115 §1-4（符号の持続）を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定 = `data/rf115_prereg.md`（実行前に保存）。読取のみ・発注ゼロ・R 不使用。")

FILES = {"XAU": "XAU_m5_ohlc.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
ASSETS = ["XAU", "US500", "US100"]
WIN = {"IS": (dt.datetime(2014,1,1,tzinfo=dt.timezone.utc).timestamp(),
              dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp()),
       "OOS": (dt.datetime(2020,1,1,tzinfo=dt.timezone.utc).timestamp(),
               dt.datetime(2026,6,10,tzinfo=dt.timezone.utc).timestamp())}
YEARS = list(range(2014, 2027))

D = {}
for a, f in FILES.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    wd = ((ts // 86400) + 3) % 7
    for k in (0, len(ts)//3, len(ts)//2, len(ts)-1):        # (S2)
        assert dt.datetime.fromtimestamp(int(ts[k]), dt.timezone.utc).weekday() == int(wd[k])
    D[a] = dict(ts=ts, cl=cl, wd=wd, n=len(ts))
say(f"- 曜日 assert PASS（3 資産 × 4 点）。")

# ---------- c115a と同一の閉場検出（再現のため逐語で写す） ----------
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
    return dict(wid=wid, P_f=cl[i_f], P_o=cl[i_o], ts_f=ts[i_f], ts_o=ts[i_o],
                H=(ts[i_o] - ts[i_f]) / 3600.0)
CL = {a: closures(a) for a in ASSETS}

wmap = {a: dict(zip(CL[a]["wid"].tolist(), np.log(CL[a]["P_o"]/CL[a]["P_f"]).tolist())) for a in ASSETS}
tfmap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["ts_f"].tolist())) for a in ASSETS}
tomap = {a: dict(zip(CL[a]["wid"].tolist(), CL[a]["ts_o"].tolist())) for a in ASSETS}
common = sorted(set(wmap["XAU"]) & set(wmap["US500"]) & set(wmap["US100"]))

def pear(x, y): return float(np.corrcoef(x, y)[0, 1])
def spear(x, y):
    rx = np.argsort(np.argsort(np.asarray(x, float))).astype(float)
    ry = np.argsort(np.argsort(np.asarray(y, float))).astype(float)
    return pear(rx, ry)
def yr_of(wid): return dt.datetime.fromtimestamp(int(wid)*86400, dt.timezone.utc).year

def ids_year(y):
    return [i for i in common if yr_of(i) == y and
            (WIN["OOS"][1] > tfmap["XAU"][i] >= WIN["IS"][0])]

# ---------- (S1)(S3) 基礎数字の再現 ----------
say("\n## (S1)(S3) まず c115 の基礎数字を自前コードで再現する（再現できない攻撃は報告しない）")
X = np.array([wmap["XAU"][i] for i in common]); S = np.array([wmap["US500"][i] for i in common])
N1 = np.array([wmap["US100"][i] for i in common])
rep = dict(n_common=len(common), pool_xau_us500=pear(X, S), pool_xau_us100=pear(X, N1),
           pool_us500_us100=pear(S, N1), sp_xau_us500=spear(X, S))
say(f"| 量 | c115 の値 | 本レーンの再現 | 一致 |")
say("|---|---|---|---|")
chk = [("共通週末 n", 732, rep["n_common"], lambda a,b: a==b),
       ("プール Pearson XAU–US500", -0.2257, rep["pool_xau_us500"], lambda a,b: abs(a-b)<5e-4),
       ("プール Pearson XAU–US100", -0.2549, rep["pool_xau_us100"], lambda a,b: abs(a-b)<5e-4),
       ("プール Pearson US500–US100", 0.9397, rep["pool_us500_us100"], lambda a,b: abs(a-b)<5e-4),
       ("プール Spearman XAU–US500", -0.1594, rep["sp_xau_us500"], lambda a,b: abs(a-b)<5e-4)]
ok_all = True
for lab, ref, got, f in chk:
    good = f(ref, got); ok_all &= good
    say(f"| {lab} | {ref} | {got if isinstance(got,int) else round(got,4)} | {'OK' if good else '**NG**'} |")
R["reproduce"] = {k: (v if isinstance(v, int) else round(float(v), 5)) for k, v in rep.items()}
R["reproduce_ok"] = bool(ok_all)
say(f"\n- **再現 = {'PASS（以下の攻撃は c115 と同じ対象を叩いている）' if ok_all else '**FAIL** ⇒ 以下は報告しない'}**")

# ---------- 年別の閉場相関と対照相関（c115b B4 の再現） ----------
def control_idx(a, t0_, t1_, Lb):
    ts, cl, wd, n = D[a]["ts"], D[a]["cl"], D[a]["wd"], D[a]["n"]
    cs = np.concatenate(([0], np.cumsum(wd >= 5)))
    i = np.arange(0, n - Lb - 1)
    i = i[(ts[i] >= t0_) & (ts[i] < t1_) & (wd[i] <= 3)]
    ok = (ts[i + Lb] - ts[i] == Lb * 300) & ((cs[i + Lb] - cs[i]) == 0)
    i = i[ok]; out = []; last = -10**9
    for k in i:
        if k >= last + Lb: out.append(k); last = k
    return np.array(out, dtype=np.int64)

def common_ctrl(t0_, t1_, Lb=588):
    ts0 = D["XAU"]["ts"]; rows = []
    for k in control_idx("XAU", t0_, t1_, Lb):
        ta, tb = int(ts0[k]), int(ts0[k]) + Lb * 300; rr = []
        for a in ASSETS:
            ts, cl = D[a]["ts"], D[a]["cl"]
            ia = np.searchsorted(ts, ta); ib = np.searchsorted(ts, tb)
            if ia >= len(ts) or ib >= len(ts) or ts[ia] != ta or ts[ib] != tb:
                rr = None; break
            rr.append(np.log(cl[ib] / cl[ia]))
        if rr: rows.append(rr)
    return np.array(rows) if rows else np.zeros((0, 3))

say("\n## 年別（c115b B4 の再現 ＋ 本レーンの追加列）")
say("| 年 | n(閉場) | corr(閉場) | n(対照) | corr(対照) | Fisher z 閉場 | Fisher z 対照 | 差 z |")
say("|---|---|---|---|---|---|---|---|")
YRW, YRC, YN, YLAB = [], [], [], []
for y in YEARS:
    ids = ids_year(y)
    if len(ids) < 20: continue
    x = np.array([wmap["XAU"][i] for i in ids]); v = np.array([wmap["US500"][i] for i in ids])
    cw = pear(x, v)
    ta = dt.datetime(y,1,1,tzinfo=dt.timezone.utc).timestamp()
    tb = dt.datetime(y+1,1,1,tzinfo=dt.timezone.utc).timestamp() if y < 2026 else WIN["OOS"][1]
    cm = common_ctrl(ta, tb)
    cc = pear(cm[:, 0], cm[:, 1]) if len(cm) > 5 else float("nan")
    YRW.append(cw); YRC.append(cc); YN.append(len(ids)); YLAB.append(y)
    say(f"| {y} | {len(ids)} | **{cw:+.4f}** | {len(cm)} | {cc:+.4f} | {atanh(cw):+.4f} | "
        f"{atanh(cc) if np.isfinite(cc) else float('nan'):+.4f} | {atanh(cw)-atanh(cc):+.4f} |")
YRW = np.array(YRW); YRC = np.array(YRC); YN = np.array(YN); YLAB = np.array(YLAB)
k_neg = int((YRW < 0).sum()); nyr = len(YRW)
def binom_p(k, n):  # 片側（負が k 以上）・帰無 p=0.5
    return sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n
say(f"\n- 再現: 閉場で負だった年 = **{k_neg}/{nyr}**（片側二項 p={binom_p(k_neg,nyr):.4f}）/ "
    f"対照で負 = **{int((YRC<0).sum())}/{nyr}**")
R["yearly"] = dict(years=YLAB.tolist(), corr_closure=[round(x,5) for x in YRW],
                   corr_control=[round(float(x),5) for x in YRC], n=YN.tolist(),
                   k_neg_closure=k_neg, k_neg_control=int((YRC<0).sum()),
                   p_binom_naive=binom_p(k_neg, nyr))

# =====================================================================
# A1 — 「12/13」の情報量
# =====================================================================
say("\n## A1 — 「12/13・p=0.0017」は何の証拠か（帰無 = プール相関だけが真・年構造ゼロ）")
rng = np.random.default_rng(11501)
_win_ids = [i for i in common if WIN["IS"][0] <= tfmap["XAU"][i] < WIN["OOS"][1]]
pool = np.column_stack([np.array([wmap["XAU"][i] for i in _win_ids]),
                        np.array([wmap["US500"][i] for i in _win_ids])])
say(f"- 帰無に使うプール = 窓内（2014+）の **{len(pool)}** 組・プール corr "
    f"{pear(pool[:,0], pool[:,1]):+.4f}（c115d の n=732 は窓外 {len(common)-len(pool)} 本を含む ⇒ A11）")
B = 4000
cnt = np.empty(B, dtype=int)
for b in range(B):
    kneg = 0
    for n_ in YN:
        s = pool[rng.integers(0, len(pool), int(n_))]
        kneg += int(np.corrcoef(s[:, 0], s[:, 1])[0, 1] < 0)
    cnt[b] = kneg
p_ge12_np = float(np.mean(cnt >= k_neg))
# 正規近似（Poisson-binomial）
rho = pear(pool[:, 0], pool[:, 1]); zr = atanh(rho)
# 標本 Fisher z ~ N(zr, 1/(n-3)) ⇒ P(r<0) = P(z<0) = Φ(-zr*sqrt(n-3))
pneg = [0.5 * (1.0 + erf((-zr * sqrt(max(1, n_ - 3))) / sqrt(2.0))) for n_ in YN]
# Poisson-binomial PMF
pmf = np.zeros(len(YN) + 1); pmf[0] = 1.0
for p_ in pneg:
    pmf[1:] = pmf[1:] * (1 - p_) + pmf[:-1] * p_
    pmf[0] *= (1 - p_)
p_ge12_par = float(pmf[k_neg:].sum())
say(f"- 年別 n = {YN.tolist()}（合計 {int(YN.sum())}）")
say(f"- 帰無の下での P(年別の負 = {k_neg} 以上):")
say(f"  - **ノンパラ（プール標本から year 構造を壊して再抽出・B={B}）= {p_ge12_np:.3f}**")
say(f"  - 正規近似（Fisher z・Poisson-binomial・プール ρ={rho:+.4f} のみ仮定）= **{p_ge12_par:.3f}**")
say(f"  - 平均の P(その年が負) = {np.mean(pneg):.3f}（最小 {min(pneg):.3f} / 最大 {max(pneg):.3f}）")
a1_broken = (p_ge12_np >= 0.20) or (p_ge12_par >= 0.20)
say(f"\n- **A1 判定 = {'**BROKEN**' if a1_broken else '外れ（標的強化）'}** "
    f"（破壊条件: 帰無で ≥ {k_neg}/{nyr} が確率 ≥ 0.20）")
if a1_broken:
    say(f"  ⇒ **「13 年中 12 年で負（p=0.0017）」は、プール相関 {rho:+.3f} が負であることの決定的帰結にすぎない。** "
        f"帰無二項 p=0.5 は、年別相関の母数が 0 であることを仮定しているが、母数はプール相関そのものなので "
        f"この検定は「プール相関は負か」を回りくどく言い直しているだけで、**「符号が 13 年安定している＝レジーム非依存」の証拠ではない。**")
R["A1"] = dict(p_ge_nonparam=p_ge12_np, p_ge_parametric=p_ge12_par,
               mean_p_neg_year=float(np.mean(pneg)), broken=bool(a1_broken))

# =====================================================================
# A2 — 本来の対比（閉場 vs 対照）の順列検定
# =====================================================================
say("\n## A2 — T1 が本当に主張しているのは「対比」である（年内ラベル入替の完全順列・2^13）")
dz = np.array([atanh(w) - atanh(c) for w, c in zip(YRW, YRC)])
obs = float(dz.mean())
nperm = 2 ** nyr
means = np.empty(nperm)
for m in range(nperm):
    sgn = np.array([1.0 if (m >> j) & 1 == 0 else -1.0 for j in range(nyr)])
    means[m] = float((dz * sgn).mean())
p_perm_one = float(np.mean(means <= obs))      # 片側: 閉場のほうが負（差 z が負）
p_perm_two = float(np.mean(np.abs(means) >= abs(obs)))
say(f"- 年別差 z（閉場 − 対照）= {[round(float(x),3) for x in dz]}")
say(f"- 平均差 z = **{obs:+.4f}**（相関に戻すと {tanh(obs):+.4f} 相当）・負の年 {int((dz<0).sum())}/{nyr}")
say(f"- 完全順列（{nperm} 通り）: **片側 p = {p_perm_one:.5f}** / 両側 p = {p_perm_two:.5f}")
a2_broken = p_perm_one >= 0.05
say(f"- **A2 判定 = {'**BROKEN**（対比そのものが有意でない）' if a2_broken else '外れ ⇒ 対比は生き残り（これが T1 の本体）'}**")
R["A2"] = dict(mean_dz=obs, p_perm_one=p_perm_one, p_perm_two=p_perm_two,
               n_neg_dz=int((dz<0).sum()), broken=bool(a2_broken))

# =====================================================================
# A3 — 窓の非同期（c115 1-5 の欠陥を、c115 が適用しなかった符号カウントに適用）
# =====================================================================
say("\n## A3 — 共通区間で測り直す（c115 は ρ を OOS に限定したのに、符号カウントは 13 年使い続けた）")
def price_at(a, t):
    ts, cl = D[a]["ts"], D[a]["cl"]
    j = np.searchsorted(ts, t, side="right") - 1
    return float(cl[max(0, min(j, len(cl)-1))])

def sync_returns(mode):
    """mode='union' -> [min(ts_f), max(ts_o)] / 'inter' -> [max(ts_f), min(ts_o)]"""
    rows = {}
    for i in common:
        tf = (min if mode == "union" else max)(tfmap["XAU"][i], tfmap["US500"][i])
        to = (max if mode == "union" else min)(tomap["XAU"][i], tomap["US500"][i])
        if to <= tf: continue
        rx = log(price_at("XAU", to) / price_at("XAU", tf))
        rs = log(price_at("US500", to) / price_at("US500", tf))
        rows[i] = (rx, rs, (to - tf) / 3600.0)
    return rows

say("| 版 | 窓 | n | corr | 負の年 | 片側二項 p | 指数 r==0 率 | median 区間長 (h) |")
say("|---|---|---|---|---|---|---|---|")
A3 = {}
for mode in ("union", "inter"):
    rows = sync_returns(mode)
    for wlab, (ta, tb) in [("全 13 年", (WIN["IS"][0], WIN["OOS"][1])), ("IS", WIN["IS"]), ("OOS", WIN["OOS"])]:
        ids = [i for i in rows if ta <= tfmap["XAU"][i] < tb]
        if len(ids) < 20: continue
        x = np.array([rows[i][0] for i in ids]); v = np.array([rows[i][1] for i in ids])
        hh = np.array([rows[i][2] for i in ids])
        kn = 0; ny = 0
        for y in YEARS:
            jj = [i for i in ids if yr_of(i) == y]
            if len(jj) < 20: continue
            xx = np.array([rows[i][0] for i in jj]); vv = np.array([rows[i][1] for i in jj])
            if np.std(vv) == 0 or np.std(xx) == 0: ny += 1; continue
            kn += int(pear(xx, vv) < 0); ny += 1
        A3[(mode, wlab)] = dict(n=len(ids), corr=pear(x, v), kneg=kn, nyr=ny,
                                p=binom_p(kn, ny), zero=float(np.mean(v == 0.0)),
                                H=float(np.median(hh)))
        say(f"| {mode} | {wlab} | {len(ids)} | **{pear(x,v):+.4f}** | **{kn}/{ny}** | "
            f"{binom_p(kn,ny):.4f} | {float(np.mean(v==0.0)):.3f} | {float(np.median(hh)):.2f} |")
u = A3[("union", "全 13 年")]
a3_broken = u["kneg"] <= 9
a3_inc = False
if ("inter", "全 13 年") in A3:
    it = A3[("inter", "全 13 年")]
    if (it["kneg"] <= 9) != a3_broken: a3_inc = True
say(f"\n- **A3 判定 = {'INCONCLUSIVE（union と intersection が食い違う）' if a3_inc else ('**BROKEN**' if a3_broken else '外れ（同期させても符号は残る ⇒ 標的強化）')}** "
    f"（破壊条件: union 版の負の年 ≤ 9/13）")
R["A3"] = {f"{m}|{w}": {k: (round(float(v),5) if not isinstance(v,int) else v) for k,v in d.items()}
           for (m, w), d in A3.items()}
R["A3_broken"] = bool(a3_broken); R["A3_inconclusive"] = bool(a3_inc)

# =====================================================================
# A4 — 閉場も遅れて反転しているのでは
# =====================================================================
say("\n## A4 — 「閉場では反転していない」か、「閉場では遅れて反転する」か")
zz = np.array([atanh(x) for x in YRW]); yy = YLAB.astype(float)
slope = float(np.polyfit(yy, zz, 1)[0])
sp = spear(yy, zz)
# 傾きの片側 p（年ラベルの順列・B=5000）
rngp = np.random.default_rng(11502); B2 = 5000; cntp = 0
for b in range(B2):
    perm = rngp.permutation(zz)
    if float(np.polyfit(yy, perm, 1)[0]) >= slope: cntp += 1
p_slope = cntp / B2
last3 = [i for i in common if yr_of(i) >= 2024]
x3 = np.array([wmap["XAU"][i] for i in last3]); v3 = np.array([wmap["US500"][i] for i in last3])
c_last3 = pear(x3, v3)
# 対照の直近3年
cm3 = common_ctrl(dt.datetime(2024,1,1,tzinfo=dt.timezone.utc).timestamp(), WIN["OOS"][1])
cc3 = pear(cm3[:, 0], cm3[:, 1]) if len(cm3) > 5 else float("nan")
say(f"- 年別 Fisher z への OLS 傾き = **{slope:+.5f} /年**（片側順列 p = {p_slope:.4f}・B={B2}）・Spearman(年, z) = {sp:+.3f}")
say(f"- 直近 3 年（2024-2026H1・n={len(last3)}）プール閉場相関 = **{c_last3:+.4f}** / 同期間の対照 = {cc3:+.4f}（n={len(cm3)}）")
def pool_corr(lo, hi):
    ii = [i for i in common if lo <= tfmap["XAU"][i] < hi]
    return pear(np.array([wmap["XAU"][i] for i in ii]), np.array([wmap["US500"][i] for i in ii])), len(ii)
cis, nis = pool_corr(WIN["IS"][0], WIN["IS"][1]); coos, noos = pool_corr(WIN["IS"][1], WIN["OOS"][1])
say(f"- 参考: IS プール {cis:+.4f}（n={nis}・c115 −0.4892 / n=311）→ OOS プール {coos:+.4f}（n={noos}・c115 −0.2574 / n=321）")

# ---------- A11 — c115d のプール n=732 は自分の窓規則（2014 起点）を破っている ----------
pre = [i for i in common if tfmap["XAU"][i] < WIN["IS"][0]]
c14, n14 = pool_corr(WIN["IS"][0], WIN["OOS"][1])
say(f"\n### A11（おまけ・c115d の内部矛盾）")
say(f"- 共通週末 **732** のうち **{len(pre)} 本が 2014-01-01 より前**"
    f"（最古 {dt.datetime.fromtimestamp(int(min(common))*86400, dt.timezone.utc):%Y-%m-%d}）。")
say(f"- c115 §1 は「2014 起点」を**走る前に固定**した（rf113 の『XAU 2010-2012 は日曜 00:00 UTC 合成プリント』が理由）。"
    f"にもかかわらず `c115d_pair_check.md` の「プール Pearson (n=732)」は**その窓外の {len(pre)} 本を含んでいる**。")
say(f"- 窓規則どおり 2014+ に限ると プール Pearson = **{c14:+.4f}**（n={n14}）対 c115d の −0.2257（n=732）。")
R["A11"] = dict(n_pre2014=len(pre), pool_all=rep["pool_xau_us500"], pool_2014plus=c14, n_2014plus=n14)
a4_broken = (slope > 0) and (p_slope < 0.10) and (c_last3 > -0.10)
say(f"- **A4 判定 = {'**BROKEN**（閉場も反転へ向かっている・レジーム非依存は言えない）' if a4_broken else '外れ（傾き or 直近 3 年が条件を満たさない）'}**")
R["A4"] = dict(slope=slope, p_slope=p_slope, spearman=sp, corr_last3=c_last3,
               corr_last3_control=float(cc3), n_last3=len(last3), broken=bool(a4_broken))

# =====================================================================
# A5 — プラセボ
# =====================================================================
say("\n## A5 — プラセボ（同時性を壊す）")
cw = sorted(common)
lagx = []; lagv = []; lagyr = []
for k in range(len(cw) - 1):
    lagx.append(wmap["XAU"][cw[k]]); lagv.append(wmap["US500"][cw[k + 1]]); lagyr.append(yr_of(cw[k]))
lagx = np.array(lagx); lagv = np.array(lagv); lagyr = np.array(lagyr)
kl = 0; nl = 0
for y in YEARS:
    s = lagyr == y
    if s.sum() < 20: continue
    kl += int(pear(lagx[s], lagv[s]) < 0); nl += 1
say(f"- (i) lag-1 ずらし（金の週末 w × 指数の週末 w+1）: プール corr = **{pear(lagx,lagv):+.4f}** / "
    f"負の年 = **{kl}/{nl}**（片側二項 p={binom_p(kl,nl):.4f}）")
rng2 = np.random.default_rng(11503); B3 = 2000; kk = np.empty(B3, dtype=int)
yr_arr = np.array([yr_of(i) for i in common])
for b in range(B3):
    tot = 0
    for y in YEARS:
        s = yr_arr == y
        if s.sum() < 20: continue
        xx = X[s]; vv = S[s][rng2.permutation(int(s.sum()))]
        tot += int(np.corrcoef(xx, vv)[0, 1] < 0)
    kk[b] = tot
say(f"- (ii) 年内ランダム置換（B={B3}）: 負の年の中央値 = **{int(np.median(kk))}/{nl}** / "
    f"P(≥{k_neg}) = **{float(np.mean(kk>=k_neg)):.4f}** / 90% 帯 [{int(np.quantile(kk,.05))}, {int(np.quantile(kk,.95))}]")
a5_broken = kl >= 10
say(f"- **A5 判定 = {'**BROKEN**（同時性を壊しても ≥10/13）' if a5_broken else '外れ（プラセボは符号を再現しない ⇒ 標的強化）'}**")
R["A5"] = dict(lag1_pool=pear(lagx, lagv), lag1_kneg=kl, lag1_n=nl,
               perm_median=int(np.median(kk)), perm_p=float(np.mean(kk >= k_neg)), broken=bool(a5_broken))

# =====================================================================
# A6 — 多重検定
# =====================================================================
say("\n## A6 — 多重検定（開示義務）")
fam = {"二項 XAU–US500 閉場 12/13": 0.0017, "二項 XAU–US100 閉場 12/13": 0.0017,
       "Spearman 年次 11/13": 0.0112, "5% トリム 12/13": 0.0017,
       "A2 対比 順列（片側）": p_perm_one}
ks = sorted(fam, key=lambda k: fam[k]); mfam = len(fam)
say(f"| 検定 | 生 p | Holm（族 = この主張で実際に走らせた {mfam} 本） | Holm（族 = c115 B5 開示の 99 セル） |")
say("|---|---|---|---|")
for r_, k in enumerate(ks):
    holm_s = min(1.0, fam[k] * (mfam - r_)); holm_b = min(1.0, fam[k] * (99 - r_))
    say(f"| {k} | {fam[k]:.4f} | {holm_s:.4f}{' **>0.05**' if holm_s>0.05 else ''} | "
        f"{holm_b:.4f}{' **>0.05**' if holm_b>0.05 else ''} |")
say(f"\n- c115 B5 は「評価セル 99 個」を自分で開示している。**最小 p = {min(fam.values()):.4f} に 99 セルの Holm を当てると "
    f"{min(1.0, min(fam.values())*99):.3f}** ⇒ 5% では有意でない。")
say("- ただし A1 が発火している場合、この 4 本の二項 p はそもそも互いに独立でなく（同じプール相関の言い換え）、**族の大きさを数える以前に統計量の設計が問題**である。")
R["A6"] = {k: dict(raw=v, holm_small=min(1.0, v*(mfam - ks.index(k))),
                   holm_99=min(1.0, v*(99 - ks.index(k)))) for k, v in fam.items()}

say(f"\n**実行 {time.time()-t0:.1f} 秒。既存キャッシュの読みのみ・新規 scan なし・MT5 非接続・外部通信なし・発注なし・R 不使用。**")
open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(R, open(OUT.replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("\nwrote", OUT)
