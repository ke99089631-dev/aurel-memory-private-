# -*- coding: utf-8 -*-
"""
REFUTE lane (2026-12-04 15:30) 標的 = cycle84（12-04 12:51）
====================================================================
cycle84 は優位をゼロ主張したので、壊しに行くのは **構造の言明と道具** の方。

事前固定（走る前に確定・結果を見てからの変更は新仮説）
--------------------------------------------------------------------
X1  **A3 は恒等式である。** ρ = 1.96·se/(c/w) = 1.96·sd_R·w/(c·√n_b) で、
    非重複チェーンは n_b = n_valid/E[T] を満たすから
        a3 ≡ 1 + a_sd + a1/2
    （a1 = log E[T] vs log w の傾き・a_sd = log sd_R の傾き）。
    予測: |a3_実測 − (1 + a_sd + a1/2)| ≤ 0.05 を 3 窓すべてで。
    成立すれば「A3 PASS（事前閾値 [1.6,2.4]）」は A1+A2 の算術で、独立の情報を 1 ビットも持たない。
    → 見出し「分解能の法則は払い出しの形に依らない」の主たる根拠が証拠として無効。
    私の負け条件: どれか 1 窓で |Δ| > 0.05（＝恒等式でない項がある）。

X2  **A3 の事前帯 [1.6,2.4] は非拘束だった。** 恒等式を使うと、この帯に入らないために必要な a1 は
        a1 < 2(0.6 − a_sd) または a1 > 2(1.4 − a_sd)
    予測: 許容される a1 の幅が A1 自身の事前帯 [1.75,2.25]（幅 0.5）より広い（＝A1 が落ちても A3 は通る）。
    実際 A1 は 3/3 FAIL で A3 は 3/3 PASS。これが整合することを数値で示す。

X3  **naked の「h 則」(ρ ∝ h) も同じ恒等式。** ブロック化すると
        ρ_nak(h) = [1.96·σ1·h/(c_bp·√(n_w−1))] · √(VR(h)·φ(h))
    VR(h) = var(R_h)/(h·σ1²)（分散比）・φ(h) = (n_w−1)/(h·nb) ≥ 1（床の補正）。
    予測: 実測 ρ / 括弧内 = √(VR·φ) が ≤0.5% で一致（算術）かつ VR(h) ∈ [0.90,1.10] が 18 セル中 ≥16。
    成立すれば「h 則の 3 度目の独立確認」（c84 §1.2）は確認でなく、**1 つの実測量 VR≈1 の着替え**。

X4  **gain の「水準の式」も恒等式＋2 つの代入。** 厳密には
        gain = (sd_Rh_usd/(sd_R·w))·√(n_b/nb)      ← 仮定ゼロ
    ここに (i) RW 代入 sd_Rh = σ1√h (ii) タイル数 代入 を入れると √ratio/sd_R·√coverage。
    予測: 厳密式が ≤1e-9 で一致し、c84d の「±10% 12/12」の残差が
    **√VR(h) × 補間誤差** の積で ≤2% 再現される。
    → 「12/12 PASS」は式の検定ではなく VR≈1 の再測定。

X5  ★**最大の攻撃: 時間の単位が混ざっている。** 本番 scan キャッシュの `bars` は **1728576（完全格子）**、
    `hold` もその格子本数（MAX_HOLD=288 = 1 日）。一方 σ1・n_valid・naked の h 表は
    **有効本 1165690**（c78 規約）。c84d の D4 は
        ratio = T_grid/(w/σ1_valid)² ／ cov = n·T_grid/n_valid ／ ρ_nak を h=T_grid で補間
    の 3 箇所で格子本数を有効本として使っている。有効本は 1 本あたり close 不変（＝リターン 0）を
    落としたものなので、**分散の時計は有効本**。
    予測: 各トレードの保持区間に含まれる有効本の実測平均 T_valid/T_grid = k ∈ [0.60,0.85]、
    その結果 **補正後 gain ≤ 1.05（在・外とも）**。
    成立すれば c84 §1.5/§9 の「gain 1.28〜1.30（c81 の ~2 倍は 1.5 倍の過大）」は
    **過大の程度でなく符号の問題**になり、DATA_MAP に入れる訂正値が変わる。
    私の負け条件: 補正後 gain > 1.05 がどちらかの窓で残る。

X6  **実験 A（c84 §8・§5 の留保の決着）を先に走らせる。** TIME 決着（872）と hold==288（873）を抜いて
    ratio・coverage・gain を再計算。予測（敵対的）: ratio は 10% 以上下がり、補正後 gain ≤ 1.00。

X7  **1.28 は規約依存。** 門は mean(0.26/risk)（調和平均）・ratio は median(risk) を使っており不整合。
    (a) median (b) 調和平均 (c) USD 単位（x=R·risk・門 0.26 USD/本）の 3 規約で gain を印字。
    予測: 3 規約の最大/最小 ≥ 1.10。

X8  **落とした足のバリア盲点。** 有効本フィルタ（close 不変を落とす）はバリア先着判定からも
    その足の高安を外す。落とした足 562885 本中 8915 本は range>0（最大 10.37 USD）。
    予測（敵対的）: w=2 の賭けのうち **≥5%** は落とした足の中に真の先着がある。
    私の負け条件: <1%（＝c84 の幾何は無傷）。

X9  **唯一 BH を通ったセル（外 w=34 腕C・t −3.31）の頑健性。** 符号ランダム化 2000 回で
    14 セル族の family-wise max|t| 分布を作る。予測: P(max|t| ≥ 3.31) ≥ 0.10。
    あわせて TIME 畳み（端数 y）の寄与を抜いた |t| を印字。予測: 30% 以上動く。
    さらに **コスト倍（0.16→0.32 USD）** で CLOSED/UNDECIDED の境界 w を印字（単調性の方向テスト・候補220）。

安全: 読取りと分析のみ。既存キャッシュ（XAU_m5_ohlc.npz・refute_c4_scan_paths json）だけ。
発注なし・本番非編集・執行機/8793/schtask 非接触・プロップ非接触・秘密非参照。
書込は AUREL_RESEARCH/{scripts,data,findings} のみ。
"""
import os, json, time
import numpy as np
from datetime import datetime, timezone

T0 = time.time()
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPZ = os.path.join(BASE, "data", "macro", "XAU_m5_ohlc.npz")
SCAN = os.path.join(BASE, "data", "refute_c4_scan_paths_2010_2026.json")
OUT = os.path.join(BASE, "data", "refute_c84_identity_and_timeunit.md")

C_FIX = 0.16
C_DBL = 0.32
OVERHEAD = 0.26
HMAX = 1440
W_GRID = [34.0, 21.0, 13.0, 8.0, 5.0, 3.0, 2.0]
H_GRID = [1, 3, 6, 12, 24, 48, 96, 144, 288]
MOM_L = 12


def epoch(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())


WINDOWS = [("IS 2010-2020", epoch(2010, 1, 1), epoch(2021, 1, 1)),
           ("OOS 2021-26H1", epoch(2021, 1, 1), epoch(2026, 7, 1)),
           ("recent 2024-26H1", epoch(2024, 1, 1), epoch(2026, 7, 1))]

L = []


def say(s=""):
    print(s, flush=True)
    L.append(s)


def slope(xs, ys):
    xs = np.log(np.asarray(xs, float)); ys = np.log(np.asarray(ys, float))
    A = np.vstack([xs, np.ones_like(xs)]).T
    b, a = np.linalg.lstsq(A, ys, rcond=None)[0]
    pred = A @ np.array([b, a])
    ss = float(((ys - pred) ** 2).sum()); tot = float(((ys - ys.mean()) ** 2).sum())
    return float(b), (1 - ss / tot if tot > 0 else float("nan"))


def ses(x, day):
    x = np.asarray(x, float); n = len(x); mu = x.mean()
    iid = x.std(ddof=1) / np.sqrt(n)
    u, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=x - mu)
    clu = float(np.sqrt((g ** 2).sum()) / n)
    return float(iid), clu, len(u)


# ---------------- 0. 母数（c84 と同一規約） ----------------
z = np.load(NPZ)
ts_all = z["ts"].astype(np.int64)
hi_a, lo_a, cl_a = (z[k].astype(np.float64) for k in ("high", "low", "close"))
N_GRID = len(ts_all)
keep = np.zeros(N_GRID, dtype=bool)
keep[1:] = (np.diff(ts_all) == 300) & (np.diff(cl_a) != 0.0)
idx = np.flatnonzero(keep)
TS = ts_all[idx]; HI = hi_a[idx]; LO = lo_a[idx]; CL = cl_a[idx]
R1 = np.diff(CL, prepend=CL[0])
cum = np.concatenate(([0.0], np.cumsum(R1)))
VCUM = np.concatenate(([0], np.cumsum(keep)))   # VCUM[i] = 位置 i 未満の有効本数

say("# REFUTE 2026-12-04 15:30 — 標的 cycle84（賭けの幾何と分解能）")
say("")
say("生成 %s ／ 事前固定はスクリプト冒頭 docstring（走る前に確定）" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
say("")
say("## 0. 母数の同一性確認")
say("")
say("- 格子本 **%d** ／ 有効本 **%d**（c84 報告 1165690 と %s）"
    % (N_GRID, len(idx), "一致" if len(idx) == 1165690 else "**不一致**"))
rng_all = hi_a - lo_a
drop = ~keep; drop[0] = False
say("- 落とした足 %d 本 ／ そのうち range>0 は **%d 本**（平均 %.4f・最大 %.3f USD）"
    % (drop.sum(), int((rng_all[drop] > 0).sum()), float(rng_all[drop].mean()), float(rng_all[drop].max())))
say("")

# ---------------- 1. チェーン（c84 と同一コード） ----------------
def chain(w, hmax=HMAX):
    n = len(CL)
    ent = np.empty(n // 2 + 2, dtype=np.int64)
    ext = np.empty_like(ent)
    yy = np.empty(len(ent), dtype=np.float64)
    tiem = np.zeros(len(ent), dtype=bool)
    tiefl = np.zeros(len(ent), dtype=bool)
    k = 0; i = 0
    chunks = (16, 64, 256, 1024)
    while i < n - 1:
        p = CL[i]; up = p + w; dn = p - w
        end = min(i + 1 + hmax, n)
        j = i + 1; hit = -1; yv = 0.0; ci = 0; tf = False
        while j < end:
            step = chunks[min(ci, 3)]; ci += 1
            kk = min(j + step, end)
            bu = HI[j:kk] >= up; bl = LO[j:kk] <= dn
            bb = bu | bl
            if bb.any():
                t = int(bb.argmax()); hit = j + t
                if bu[t] and bl[t]:
                    tf = True; yv = -1.0
                elif bu[t]:
                    yv = 1.0
                else:
                    yv = -1.0
                break
            j = kk
        istime = False
        if hit < 0:
            hit = end - 1
            yv = (CL[hit] - p) / w
            istime = True
        ent[k] = i; ext[k] = hit; yy[k] = yv
        tiem[k] = istime; tiefl[k] = tf
        k += 1
        i = hit
        if i >= n - 1:
            break
    return ent[:k], ext[:k], yy[:k], tiem[:k], tiefl[:k]


CH = {}
for w in W_GRID:
    t1 = time.time()
    CH[w] = chain(w)
    say("- w=%5.1f: 賭け %d 本 / 平均保持 %.2f 有効本 / tie %d / TIME %d / %.1f s"
        % (w, len(CH[w][0]), float((CH[w][1] - CH[w][0]).mean()),
           int(CH[w][4].sum()), int(CH[w][3].sum()), time.time() - t1))
say("")

ARMS = ("N", "C", "M")
geo = {}; res = {}
for w in W_GRID:
    ent, ext, y, istime, tiefl = CH[w]
    hold = (ext - ent).astype(np.float64)
    s = {"N": np.ones(len(ent)),
         "C": -np.sign(R1[ent]),
         "M": np.sign(cum[ent + 1] - cum[np.maximum(ent + 1 - MOM_L, 0)])}
    for nm, a, b in WINDOWS:
        m = (TS[ent] >= a) & (TS[ent] < b)
        if m.sum() < 30:
            continue
        geo[(w, nm)] = dict(n=int(m.sum()), ET=float(hold[m].mean()),
                            tie=int(tiefl[m].sum()), ntime=int(istime[m].sum()),
                            medp=float(np.median(CL[ent[m]])))
        day = TS[ent[m]] // 86400
        for ar in ARMS:
            x = s[ar][m] * y[m]
            iid, clu, nd = ses(x, day)
            res[(w, nm, ar)] = dict(n=int(m.sum()), mu=float(x.mean()),
                                    sd=float(x.std(ddof=1)), se=iid, se_cl=clu, nd=nd,
                                    x=x, mask=m, day=day)

# ---------------- X1 / X2 ----------------
say("## X1. A3（ρ ∝ w^1.8）は A1+A2 の恒等式か")
say("")
say("> 恒等式の主張: a3 = 1 + a_sd + a1/2 （n_b = n_valid/E[T] ＝ 非重複タイル）")
say("")
say("| 窓 | a1 (E[T]) | a_sd | a3 実測 | 1+a_sd+a1/2 | Δ | 事前閾 \\|Δ\\|≤0.05 |")
say("|---|---|---|---|---|---|---|")
X1 = {}
for nm, a, b in WINDOWS:
    ws = [w for w in W_GRID if (w, nm) in geo]
    ET = [geo[(w, nm)]["ET"] for w in ws]
    sdC = [res[(w, nm, "C")]["sd"] for w in ws]
    rho = [1.96 * res[(w, nm, "C")]["se_cl"] / (C_FIX / w) for w in ws]
    a1, _ = slope(ws, ET); asd, _ = slope(ws, sdC); a3, r23 = slope(ws, rho)
    pred = 1.0 + asd + a1 / 2.0
    X1[nm] = (a1, asd, a3, pred)
    say("| %s | %+.3f | %+.3f | **%+.3f** | **%+.3f** | %+.3f | %s |"
        % (nm, a1, asd, a3, pred, a3 - pred, "PASS（恒等式）" if abs(a3 - pred) <= 0.05 else "**FAIL**"))
say("")
say("## X2. A3 の事前帯 [1.6,2.4] は拘束していたか")
say("")
say("| 窓 | a_sd | A3 を落とすのに必要な a1 | A1 自身の事前帯 | 帯幅の比 |")
say("|---|---|---|---|---|")
for nm in X1:
    a1, asd, a3, pred = X1[nm]
    lo_a1 = 2 * (1.6 - 1.0 - asd); hi_a1 = 2 * (2.4 - 1.0 - asd)
    say("| %s | %+.3f | a1 < %.3f または a1 > %.3f（許容幅 **%.2f**） | [1.75,2.25]（幅 0.50） | **%.1f 倍** |"
        % (nm, asd, lo_a1, hi_a1, hi_a1 - lo_a1, (hi_a1 - lo_a1) / 0.5))
say("")

# ---------------- X3. naked の h 則 = VR ----------------
say("## X3. naked の「ρ ∝ h」も同じ恒等式（中身は分散比 VR(h)）")
say("")
NAK = {}
vr_in = vr_tot = 0
max_dev = 0.0
for nm, a, b in WINDOWS[:2]:
    m = (TS >= a) & (TS < b); ii = np.flatnonzero(m)
    P = CL[ii]; r = R1[ii]; tsw = TS[ii]
    medp = float(np.median(P)); c_bp = 1e4 * C_FIX / medp
    rb = 1e4 * r / np.maximum(P, 1e-9)
    cb = np.concatenate(([0.0], np.cumsum(rb)))
    sig1 = float(rb[1:].std(ddof=1))
    nw = len(ii)
    NAK[(nm, "meta")] = (c_bp, sig1, medp, nw)
    say("**naked %s**（σ1 %.4f bp・門 %.4f bp・n_w %d）" % (nm, sig1, c_bp, nw))
    say("")
    say("| h | nb | VR(h) | φ(h) | ρ 実測(iid) | 1.96σ1h/(c√(n-1)) | 実測/括弧 | √(VR·φ) | 差 |")
    say("|---|---|---|---|---|---|---|---|---|")
    for h in H_GRID:
        nb = (nw - 1) // h
        if nb < 30:
            continue
        s0 = np.arange(nb) * h
        Rh = cb[s0 + h] - cb[s0]
        iid, clu, nd = ses(Rh, tsw[s0] // 86400)
        NAK[(nm, h)] = (iid, clu, float(Rh.std(ddof=1)), nb)
        VR = float(Rh.var(ddof=1)) / (h * sig1 ** 2)
        phi = (nw - 1) / (h * nb)
        rho = 1.96 * iid / c_bp
        base = 1.96 * sig1 * h / (c_bp * np.sqrt(nw - 1))
        say("| %d | %d | **%.4f** | %.4f | %.4f | %.4f | %.5f | %.5f | %.2e |"
            % (h, nb, VR, phi, rho, base, rho / base, np.sqrt(VR * phi), rho / base - np.sqrt(VR * phi)))
        vr_tot += 1; vr_in += (0.90 <= VR <= 1.10)
        max_dev = max(max_dev, abs(rho / base - np.sqrt(VR * phi)))
    say("")
say("- **X3 判定: 恒等式の最大ずれ %.2e（閾 0.005）／VR(h) ∈ [0.90,1.10] は %d/%d セル**"
    % (max_dev, vr_in, vr_tot))
say("")


def rho_nak_exact(nm, h, which=0):
    """h は整数・既測なら再利用、なければその場でブロック化（補間なし）"""
    c_bp, sig1, medp, nw = NAK[(nm, "meta")]
    h = int(max(1, round(h)))
    m = (TS >= [w for w in WINDOWS if w[0] == nm][0][1]) & (TS < [w for w in WINDOWS if w[0] == nm][0][2])
    ii = np.flatnonzero(m)
    P = CL[ii]; r = R1[ii]; tsw = TS[ii]
    rb = 1e4 * r / np.maximum(P, 1e-9)
    cb = np.concatenate(([0.0], np.cumsum(rb)))
    nb = (len(ii) - 1) // h
    s0 = np.arange(nb) * h
    Rh = cb[s0 + h] - cb[s0]
    iid, clu, nd = ses(Rh, tsw[s0] // 86400)
    sdh = float(Rh.std(ddof=1))
    VR = float(Rh.var(ddof=1)) / (h * sig1 ** 2)
    return dict(h=h, nb=nb, iid=iid, clu=clu, sdh=sdh, VR=VR,
                rho_iid=1.96 * iid / c_bp, rho_cl=1.96 * clu / c_bp, c_bp=c_bp,
                sig1=sig1, medp=medp, nw=len(ii))


def logint(nm, h, which):
    hs = sorted([k[1] for k in NAK if k[0] == nm and k[1] != "meta"])
    xs = np.log(np.array(hs, float))
    ys = np.log(np.array([NAK[(nm, k)][which] for k in hs]))
    return float(np.exp(np.interp(np.log(h), xs, ys)))


# ---------------- X4. gain の式の分解 ----------------
say("## X4. 「水準の式 gain = (√ratio/sd_R)√coverage」は恒等式 + 2 代入")
say("")
say("> 厳密: gain = (sd_Rh_usd/(sd_R·w))·√(n_b/nb)（仮定ゼロ）。")
say("> 代入 (i) sd_Rh = σ1√h（RW）(ii) タイル数 → √ratio/sd_R·√cov。残差 = √(VR·n_w/(nb·E[T]))。")
say("")
say("| 窓 | w | E[T] | h=round | gain 厳密 | 厳密式 | 差 | 式 √r/sd·√cov | 残差 実測 | 残差 予測 √(VR·c) | 差 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
id_max = 0.0; res_max = 0.0; nX4 = 0
for nm, a, b in WINDOWS[:2]:
    for w in W_GRID:
        if (w, nm) not in geo:
            continue
        ET = geo[(w, nm)]["ET"]; n_b = geo[(w, nm)]["n"]
        d = res[(w, nm, "C")]
        sd_R = d["sd"]
        nk = rho_nak_exact(nm, ET)
        sig_usd = nk["sig1"] * nk["medp"] / 1e4
        sdh_usd = nk["sdh"] * nk["medp"] / 1e4
        rho_bar = 1.96 * d["se"] / (C_FIX / w)
        gain = nk["rho_iid"] / rho_bar
        exact = (sdh_usd / (sd_R * w)) * np.sqrt(n_b / nk["nb"])
        ratio_h = nk["h"] * sig_usd ** 2 / w ** 2
        cov = n_b * ET / nk["nw"]
        form = np.sqrt(ratio_h) / sd_R * np.sqrt(cov)
        resid = gain / form
        resid_pred = np.sqrt(nk["VR"] * nk["nw"] / (nk["nb"] * ET))
        id_max = max(id_max, abs(gain / exact - 1)); res_max = max(res_max, abs(resid / resid_pred - 1))
        nX4 += 1
        say("| %s | %g | %.1f | %d | %.4f | %.4f | %.1e | %.4f | %.4f | %.4f | %.1e |"
            % (nm, w, ET, nk["h"], gain, exact, gain - exact, form, resid, resid_pred,
               resid - resid_pred))
say("")
say("- **X4 判定: 厳密式の最大相対差 %.2e（閾 1e-9）／残差の分解の最大相対差 %.2e（閾 0.02）・%d セル**"
    % (id_max, res_max, nX4))
say("")

# ---------------- X5/X6/X7. 本番 scan の時間単位 ----------------
say("## X5. ★本番 scan の `hold` は格子本数・σ1 と naked の h は有効本（単位の混在）")
say("")
dj = json.load(open(SCAN, "r", encoding="utf-8"))
tr = dj["trades"]
Rv = np.array([t["R"] for t in tr], float)
risk = np.array([t["risk"] for t in tr], float)
et = np.array([t["entry_time"] for t in tr], np.int64)
hold = np.array([t["hold"] for t in tr], float)
exitk = np.array([t["exit"] for t in tr])
pos = np.searchsorted(ts_all, et)
assert np.all(ts_all[pos] == et), "entry_time が格子に無い"
hh = hold.astype(np.int64)
jj = np.minimum(pos + hh, N_GRID - 1)
nvalid_in = (VCUM[jj + 1] - VCUM[pos + 1]).astype(float)   # 建玉足の次〜決済足
say("- json の `bars` = **%d**（= 格子本数 %d と %s）／ `frozen.MAX_HOLD` = %s"
    % (dj["bars"], N_GRID, "一致", dj["frozen"]["MAX_HOLD"]))
say("- 建玉足が有効本である割合 %.4f ／ hold 平均 **%.3f 格子本** vs 区間内 有効本 平均 **%.3f**（k = **%.4f**）"
    % (keep[pos].mean(), hold.mean(), nvalid_in.mean(), nvalid_in.mean() / hold.mean()))
say("- k の分位（5/25/50/75/95%%）= %s"
    % ", ".join("%.3f" % v for v in np.percentile(nvalid_in / np.maximum(hold, 1), [5, 25, 50, 75, 95])))
say("")

SUBS = [("全トレード", np.ones(len(Rv), bool)),
        ("TIME 除外", exitk != "TIME"),
        ("TIME ∧ hold=288 除外", (exitk != "TIME") & (hold < 288))]

say("### gain の再採点（3 部分集合 × 時間単位 2 通り × 門規約 3 通り）")
say("")
say("| 部分集合 | 窓 | n | T_grid | T_valid | sd_R | 門 g | ρ_scan iid | ρ_nak(h=T_grid) | gain c84 規約 | ρ_nak(h=T_valid) | **gain 補正** | ratio c84 | **ratio 補正** | cov c84 | **cov 補正** |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
GAINS = {}
for sname, smask in SUBS:
    for nm, a, b in WINDOWS[:2]:
        m = smask & (et >= a) & (et < b)
        if m.sum() < 30:
            continue
        c_bp, sig1, medp, nw = NAK[(nm, "meta")]
        sig_usd = sig1 * medp / 1e4
        x = Rv[m]; day = et[m] // 86400
        iid, clu, nd = ses(x, day)
        g = float(np.mean(OVERHEAD / risk[m]))
        Tg = float(hold[m].mean()); Tv = float(nvalid_in[m].mean())
        wbar = float(np.median(risk[m]))
        gb = c_bp * (OVERHEAD / C_FIX)
        rho_scan = 1.96 * iid / g
        nk_g = rho_nak_exact(nm, Tg); nk_v = rho_nak_exact(nm, Tv)
        rn_g = 1.96 * nk_g["iid"] / gb; rn_v = 1.96 * nk_v["iid"] / gb
        ratio_g = Tg / (wbar / sig_usd) ** 2
        ratio_v = Tv / (wbar / sig_usd) ** 2
        cov_g = m.sum() * Tg / nw
        cov_v = m.sum() * Tv / nw
        GAINS[(sname, nm)] = dict(gain_c84=rn_g / rho_scan, gain_fix=rn_v / rho_scan,
                                  ratio_g=ratio_g, ratio_v=ratio_v, cov_g=cov_g, cov_v=cov_v,
                                  sd=float(x.std(ddof=1)), g=g, rho_scan=rho_scan, n=int(m.sum()),
                                  Tg=Tg, Tv=Tv, wbar=wbar, sig_usd=sig_usd, nw=nw,
                                  risk=risk[m], x=x, day=day)
        say("| %s | %s | %d | %.1f | %.1f | %.4f | %.4f | %.3f | %.3f | **%.3f** | %.3f | **%.3f** | %.3f | **%.3f** | %.3f | **%.3f** |"
            % (sname, nm, m.sum(), Tg, Tv, x.std(ddof=1), g, rho_scan, rn_g, rn_g / rho_scan,
               rn_v, rn_v / rho_scan, ratio_g, ratio_v, cov_g, cov_v))
say("")
say("> c84 の報告値（在 1.28 / 外 1.28〜1.30・ratio 2.666/3.810・cov 0.751/0.688）との突合は上表 1-2 行目。")
say("")

say("## X6. 実験 A（TIME 決着を抜く）— c84 §5 の留保の決着")
say("")
for nm, a, b in WINDOWS[:2]:
    r0 = GAINS[("全トレード", nm)]; r1 = GAINS[("TIME ∧ hold=288 除外", nm)]
    say("- **%s**: ratio 補正 %.3f → **%.3f**（%.0f%%）／gain 補正 %.3f → **%.3f**／n %d → %d"
        % (nm, r0["ratio_v"], r1["ratio_v"], 100 * (r1["ratio_v"] / r0["ratio_v"] - 1),
           r0["gain_fix"], r1["gain_fix"], r0["n"], r1["n"]))
say("")

say("## X7. 門と壁幅の規約依存（median / 調和平均 / USD 単位）")
say("")
say("| 窓 | median risk | 調和平均 risk | 算術平均 risk | gain(median) | gain(調和) | gain(USD 単位) | 最大/最小 |")
say("|---|---|---|---|---|---|---|---|")
for nm, a, b in WINDOWS[:2]:
    d0 = GAINS[("全トレード", nm)]
    rk = d0["risk"]; x = d0["x"]
    harm = 1.0 / float(np.mean(1.0 / rk)); med = float(np.median(rk)); ari = float(rk.mean())
    nk_v = rho_nak_exact(nm, d0["Tv"])
    gb = d0  # placeholder
    c_bp, sig1, medp, nw = NAK[(nm, "meta")]
    gbar = c_bp * (OVERHEAD / C_FIX)
    rn_v = 1.96 * nk_v["iid"] / gbar
    # (a) median, (b) harmonic : ratio だけ変わる → gain 実測は不変。式の予測で比較する
    sd = d0["sd"]
    pr_med = np.sqrt(d0["Tv"] * d0["sig_usd"] ** 2 / med ** 2) / sd * np.sqrt(d0["cov_v"])
    pr_har = np.sqrt(d0["Tv"] * d0["sig_usd"] ** 2 / harm ** 2) / sd * np.sqrt(d0["cov_v"])
    # (c) USD 単位: x_usd = R*risk・門 0.26 USD/本
    xu = x * rk
    iidu, cluu, ndu = ses(xu, d0["day"])
    rho_usd = 1.96 * iidu / OVERHEAD
    gain_usd = rn_v / rho_usd
    vals = [d0["gain_fix"], pr_har / pr_med * d0["gain_fix"], gain_usd]
    say("| %s | %.3f | %.3f | %.3f | %.3f | %.3f | **%.3f** | **%.3f** |"
        % (nm, med, harm, ari, vals[0], vals[1], vals[2], max(vals) / min(vals)))
say("")

# ---------------- X8. 落とした足のバリア盲点 ----------------
say("## X8. 落とした足（close 不変）のバリア盲点 — 幾何は壊れるか")
say("")
hi_d = np.where(drop, hi_a, -np.inf)
lo_d = np.where(drop, lo_a, np.inf)
say("| w | 賭け n | 真の先着が落とした足にあった賭け | 割合 | y が反転し得る件数 |")
say("|---|---|---|---|---|")
X8 = {}
for w in W_GRID:
    ent, ext, y, istime, tiefl = CH[w]
    f_ent = idx[ent]
    starts = np.minimum(f_ent + 1, N_GRID - 1)
    if len(starts) < 3:
        continue
    mh = np.maximum.reduceat(hi_d, starts)
    ml = np.minimum.reduceat(lo_d, starts)
    emptyseg = np.zeros(len(starts), bool)
    emptyseg[:-1] = np.diff(starts) <= 0
    mh[emptyseg] = -np.inf; ml[emptyseg] = np.inf
    p = CL[ent]
    hitup = mh >= p + w
    hitdn = ml <= p - w
    miss = hitup | hitdn
    flip = (hitup & (y < 0)) | (hitdn & (y > 0))
    X8[w] = (int(miss.sum()), len(ent), int(flip.sum()))
    say("| %g | %d | %d | **%.4f%%** | %d |"
        % (w, len(ent), miss.sum(), 100.0 * miss.sum() / len(ent), flip.sum()))
say("")
wmin = min(X8)
say("- **X8 判定（w=%g）: %.4f%%（事前予測 ≥5%% で勝ち・<1%% で私の負け）**"
    % (wmin, 100.0 * X8[wmin][0] / X8[wmin][1]))
say("")

# ---------------- X9. BH を通った 1 セルの頑健性 + コスト倍 ----------------
say("## X9. 唯一 BH を通ったセル（外 w=34 腕C）+ コスト倍")
say("")
nmo = "OOS 2021-26H1"
d = res[(34.0, nmo, "C")]
t_obs = d["mu"] / d["se_cl"]
say("- 外 w=34 腕C: n %d・粗 mean %+.6f・se_cl %.6f・**t %+.3f**（c84 報告 −3.31）"
    % (d["n"], d["mu"], d["se_cl"], t_obs))
ent, ext, y, istime, tiefl = CH[34.0]
m = d["mask"]
yv = y[m]; itm = istime[m]; tfl = tiefl[m]
sgn = -np.sign(R1[ent[m]])
say("- そのセルの TIME 畳み（端数 y）%d 本（%.2f%%）・tie %d 本（%.2f%%）"
    % (itm.sum(), 100.0 * itm.mean(), tfl.sum(), 100.0 * tfl.mean()))
for lbl, keepm in [("TIME 除外", ~itm), ("tie 除外", ~tfl), ("TIME∧tie 除外", ~itm & ~tfl)]:
    x2 = (sgn * yv)[keepm]
    iid2, clu2, _ = ses(x2, d["day"][keepm])
    say("  - %s: n %d・mean %+.6f・t **%+.3f**（元から %+.1f%%）"
        % (lbl, len(x2), x2.mean(), x2.mean() / clu2, 100.0 * (abs(x2.mean() / clu2) / abs(t_obs) - 1)))
# 符号ランダム化（14 セル族の family-wise max|t|）
rng = np.random.default_rng(20261204)
NDRAW = 2000
cells = []
for w in W_GRID:
    for ar in ("C", "M"):
        for nm2 in ("IS 2010-2020", nmo):
            if nm2 == nmo and (w, nm2, ar) in res:
                cells.append((w, nm2, ar))
cells = [c for c in cells if c[1] == nmo]
maxt = np.zeros(NDRAW)
for (w, nm2, ar) in cells:
    dd = res[(w, nm2, ar)]
    e2, x2, y2, it2, tf2 = CH[w]
    mm = dd["mask"]
    yy2 = y2[mm]
    n2 = len(yy2)
    B = min(NDRAW, 2000)
    sgn_r = rng.choice([-1.0, 1.0], size=(B, n2))
    xs = sgn_r * yy2
    mu = xs.mean(axis=1)
    sd = xs.std(axis=1, ddof=1)
    tt = np.abs(mu / (sd / np.sqrt(n2)))
    maxt = np.maximum(maxt, tt)
    del sgn_r, xs
say("")
say("- 符号ランダム化 %d 回・信号腕 %d セル（外のみ）の family-wise max|t| 分布: "
    "中央値 %.2f・90%% %.2f・95%% %.2f・99%% %.2f → **P(max|t| ≥ %.2f) = %.4f**"
    % (NDRAW, len(cells), np.median(maxt), np.percentile(maxt, 90), np.percentile(maxt, 95),
       np.percentile(maxt, 99), abs(t_obs), float((maxt >= abs(t_obs)).mean())))
say("")
say("### コスト倍（門 0.16 → 0.32 USD）の方向テスト（候補 220）")
say("")
say("| 窓 | ρ=1 の境界 w（門 0.16） | 境界 w（門 0.32） | 方向 |")
say("|---|---|---|---|")
for nm, a, b in WINDOWS:
    ws = [w for w in W_GRID if (w, nm) in geo]
    rr = np.array([1.96 * res[(w, nm, "C")]["se_cl"] / (C_FIX / w) for w in ws])
    rr2 = rr * (C_FIX / C_DBL)
    def boundary(rv):
        lw = np.log(ws); lr = np.log(rv)
        o = np.argsort(lr)
        if lr.min() > 0 or lr.max() < 0:
            return float("nan")
        return float(np.exp(np.interp(0.0, lr[o], lw[o])))
    say("| %s | %.2f | %.2f | %s |" % (nm, boundary(rr), boundary(rr2),
                                       "内側（コスト↑で分解能↓）" if boundary(rr2) > boundary(rr) else "**逆**"))
say("")
say("経過 %.1f s" % (time.time() - T0))
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("WROTE", OUT)
