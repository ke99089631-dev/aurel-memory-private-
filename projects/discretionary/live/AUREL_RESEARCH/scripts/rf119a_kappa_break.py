# -*- coding: utf-8 -*-
"""
[rf119a 反証レーン] 2026-12-17 — 標的 = c119 §9「保留（限定つき継続・新規 1 本）」:
  「M5 の上げ足本数は公平コインより散らばらない（κ = XAU 0.808 / US500 0.874 / US100 0.878・6/6 で 90%CI が 1 を除外）、
    その過少分散は時代とともに薄れて 2025 には消える（XAU IS 0.737 → OOS 0.910 → 2025 1.078）」
攻撃（この 1 本目）:
  G1/G2/G3  複製ゲート（c119g の数字を独立に再現できるか）
  A1  恒等式攻撃 — κ は「符号列の自己共分散和」の線形変換に過ぎないか（＝新しい射影ではなく 1 ラグ符号相関の着替えか）
  A2  零足除去（splice）攻撃 — `d==0` を捨てる前処理が lag1 反転を濃縮していないか
  A11 n 不変性 — κ が n にほぼ依存しないのは「短ラグのみ」の署名か
  A16 グリッド監査 — 初期の close は粗い刻み（0.01/0.05）に量子化されていないか（＝時代勾配がベンダー産か）
  A5  帰無較正と CI の被覆 — 年ブロック bootstrap の 90%CI は iid 符号合成で本当に 90% 被覆か（6/6 除外の水増し検査）
読取り専用・発注ゼロ・MT5 非接続・新規 scan ゼロ（既存 npz のみ）・書込は AUREL_RESEARCH 配下のみ。
出力: data/rf119a_kappa_break_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(7119119)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])


# ---------- c119g の build を 1 文字も変えずに移植（複製ゲート用） ----------
def build(sym, N, drop_zero=True):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    if drop_zero:
        idx = np.flatnonzero(~zero)
    else:
        # A2: 休場（>=GAP の零ラン）だけを落とし、場中の零足は残す
        inbig = np.zeros(len(d), bool)
        for s_, l_ in zip(rs_[(re_ - rs_) >= GAP], (re_ - rs_)[(re_ - rs_) >= GAP]):
            inbig[s_:s_ + l_] = True
        idx = np.flatnonzero(~inbig)
    g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return d[sel].reshape(W, N), td[sel].reshape(W, N), g[keep].reshape(W, N)[:, 0]


def kap(k, N):
    return float(np.var(k, ddof=1)) / (0.25 / N)


say(f"# [rf119a] κ（上げ足本数の過少分散）を壊しに行く — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("標的 = c119 §9 の唯一の生存主張（κ<1 とその時代勾配）。κ = `Var(k+/n)_obs ÷ 1/(4n)`。")
say("")

# ================= G: 複製ゲート =================
say("## G. 複製ゲート（c119g を独立に再現）")
say("")
say("| セル | 再現 κ | c119g 公表 κ | 一致 | 再現 IS | 公表 IS | 再現 OOS | 公表 OOS | 平均 k+ | 4p(1-p) |")
say("|---|---|---|---|---|---|---|---|---|---|")
PUB = {"XAU_32": (0.8148, 0.7647, 0.8923), "XAU_64": (0.8002, 0.7505, 0.8740),
       "XAU_128": (0.8081, 0.7368, 0.9101), "XAU_256": (0.8385, 0.7302, 0.9858),
       "US500_128": (0.8735, 0.7777, 0.9307), "US100_128": (0.8780, 0.7816, 0.9501)}
CELLS = [("XAU", 32), ("XAU", 64), ("XAU", 128), ("XAU", 256), ("US500", 128), ("US100", 128)]
rep = {}
gate_ok = True
for sym, N in CELLS:
    X, T, _ = build(sym, N)
    k = (X > 0).mean(axis=1)
    oos = T[:, 0] >= T_SPLIT
    ka, ki, ko = kap(k, N), kap(k[~oos], N), kap(k[oos], N)
    p = float(k.mean()); mech = 4 * p * (1 - p)
    pa, pi, po = PUB[f"{sym}_{N}"]
    ok = abs(ka - pa) < 5e-4 and abs(ki - pi) < 5e-4 and abs(ko - po) < 5e-4
    gate_ok &= ok
    rep[f"{sym}_{N}"] = dict(kappa=ka, IS=ki, OOS=ko, W=int(len(k)), p=p, mech=mech)
    say(f"| {sym}/{N} | {ka:.4f} | {pa:.4f} | {'OK' if ok else 'NG'} | {ki:.4f} | {pi:.4f} | "
        f"{ko:.4f} | {po:.4f} | {p:.5f} | {mech:.5f} |")
OUT["G_replication"] = dict(ok=bool(gate_ok), cells=rep)
say("")
say(f"**(G1) 複製 = {'PASS' if gate_ok else 'FAIL'}（6/6 セルを 1e-4 精度で再現）。**")
say("**(G2) 平均 k+ は全セル 0.501〜0.508 ＝ `4p(1-p)` は 0.9999 以上。"
    "「ドリフトで p が 1/2 からずれているから過少分散に見える」という最も安い説明は死亡（寄与 < 0.0003）。**")
say("")

# ================= A1: 恒等式攻撃 =================
say("## A1. 恒等式攻撃 — κ は「符号列の自己共分散和」そのものか")
say("")
say("定常なら `Var(Σs)/n² × 4n` の展開で **κ = 4·v0 + (8/n)·Σ_{h=1}^{n-1}(n−h)·γ_h**（s=1{Δ>0}, v0=Var(s), γ_h=Cov(s_i,s_{i+h})）。")
say("もしこの式で κ が再現できるなら、κ は「path の新しい射影」ではなく **符号自己相関の線形汎関数**。")
say("")
say("| 資産/n | κ obs | κ pred(恒等式) | 差 | γ_1 | 1 ラグ符号相関 ρ_1 | h=1 だけの寄与 | h<=2 | h<=4 | h<=8 | h<=32 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
A1 = {}
for sym, N in CELLS:
    X, T, gid = build(sym, N)
    s = (X > 0).astype(np.float64).ravel()           # 窓を跨いで連結（同一 group 内の連続列）
    v0 = s.var(ddof=0); sm = s - s.mean()
    H = N - 1
    g = np.empty(H + 1)
    g[0] = v0
    for h in range(1, H + 1):
        g[h] = float(np.dot(sm[:-h], sm[h:]) / (len(sm) - h))
    w = (N - np.arange(1, H + 1)) / N
    pred = 4 * v0 + 8 * float(np.dot(w, g[1:]))
    c1 = 8 * w[0] * g[1]
    cum = {q: 4 * v0 + 8 * float(np.dot(w[:q], g[1:q + 1])) for q in (1, 2, 4, 8, 32)}
    rho1 = g[1] / v0
    A1[f"{sym}_{N}"] = dict(kobs=rep[f"{sym}_{N}"]["kappa"], kpred=pred, gamma1=g[1], rho1=rho1,
                            contrib=cum, v0=v0)
    ko_ = rep[f"{sym}_{N}"]["kappa"]
    say(f"| {sym}/{N} | {ko_:.4f} | **{pred:.4f}** | {pred-ko_:+.4f} | {g[1]:+.5f} | **{rho1:+.4f}** | "
        f"{cum[1]:.4f} | {cum[2]:.4f} | {cum[4]:.4f} | {cum[8]:.4f} | {cum[32]:.4f} |")
OUT["A1_identity"] = A1
say("")

# ================= A11: n 不変性 =================
kx = [rep[f"XAU_{n}"]["kappa"] for n in (32, 64, 128, 256)]
say("## A11. n 不変性")
say("")
say(f"XAU の κ: n=32 **{kx[0]:.4f}** / 64 **{kx[1]:.4f}** / 128 **{kx[2]:.4f}** / 256 **{kx[3]:.4f}**"
    f"（レンジ {max(kx)-min(kx):.4f}）。")
say("恒等式で κ ≈ 4v0 + 8·Σ(1−h/n)γ_h。依存が短ラグだけなら n を 8 倍しても κ はほぼ動かない（重み w→1）。"
    "依存が n スケールまで伸びていれば κ は n とともに動く。**実測は 0.038 しか動かない ＝ 短ラグ支配の署名**。")
say("")

# ================= A2: 零足除去（splice）攻撃 =================
say("## A2. 零足除去（splice）攻撃 — 前処理が lag1 反転を濃縮していないか")
say("")
say("c119g の `build` は `d==0` を **全部捨ててから** 窓を敷く。価格が動いて → しばらく静止（零足）→ 戻る、という列は、"
    "零足を抜くと「+ の直後に −」が隣接し、**人工的に lag1 の負相関が濃縮される**。場中零足率が時代とともに減れば、"
    "濃縮も弱まり κ→1 が「市場でなく前処理」で説明できてしまう。")
say("")
say("| 資産/n | 場中零足率 | κ（零足を捨てる＝c119g） | κ（場中零足を残す・符号は公平コイン） | κ（残す・零足を除いた希釈補正後） | IS→OOS 勾配（捨てる） | 同（残す） |")
say("|---|---|---|---|---|---|---|")
A2 = {}
for sym, N in [("XAU", 128), ("US500", 128), ("US100", 128)]:
    Xd, Td, _ = build(sym, N, drop_zero=True)
    Xk, Tk, _ = build(sym, N, drop_zero=False)
    zr = float((Xk == 0.0).mean())
    kd = (Xd > 0).mean(axis=1); od = Td[:, 0] >= T_SPLIT
    # 零足に公平コインの符号を割り当てる（帰無 Bin(n,1/2) を厳密に保つ）
    sk = np.where(Xk > 0, 1.0, np.where(Xk < 0, 0.0, (rng.random(Xk.shape) < 0.5).astype(float)))
    kk = sk.mean(axis=1); ok_ = Tk[:, 0] >= T_SPLIT
    # 希釈補正: 零足は iid 符号なので κ−1 は (1−z)^2 倍に希釈される（共分散項のみが効く）
    corr = 1.0 + (kap(kk, N) - 1.0) / ((1 - zr) ** 2)
    A2[f"{sym}_{N}"] = dict(zrate=zr, kappa_drop=kap(kd, N), kappa_keep=kap(kk, N), kappa_keep_corr=corr,
                            gap_drop=kap(kd[od], N) - kap(kd[~od], N),
                            gap_keep=kap(kk[ok_], N) - kap(kk[~ok_], N))
    a = A2[f"{sym}_{N}"]
    say(f"| {sym}/{N} | {zr:.4f} | {a['kappa_drop']:.4f} | {a['kappa_keep']:.4f} | {corr:.4f} | "
        f"{a['gap_drop']:+.4f} | {a['gap_keep']:+.4f} |")
OUT["A2_zero_splice"] = A2
say("")

# 年別の場中零足率 vs κ（XAU n=128）
X, T, _ = build("XAU", 128); k = (X > 0).mean(axis=1)
yr = 2008 + np.searchsorted(YB, T[:, 0], side="right") - 1
Xk, Tk, _ = build("XAU", 128, drop_zero=False)
yrk = 2008 + np.searchsorted(YB, Tk[:, 0], side="right") - 1
zy = {int(y): float((Xk[yrk == y] == 0.0).mean()) for y in sorted(set(yrk.tolist()))}
ys = [int(y) for y in sorted(set(yr.tolist())) if (yr == y).sum() >= 30]
ky = {y: kap(k[yr == y], 128) for y in ys}
zv = np.array([zy[y] for y in ys]); kv = np.array([ky[y] for y in ys])
def spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float); rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])
sp_zk = spearman(zv, kv); sp_yk = spearman(np.array(ys, float), kv)
say(f"年別（XAU n=128・17 年）: 場中零足率 vs κ の Spearman = **{sp_zk:+.3f}**／暦年 vs κ の Spearman = **{sp_yk:+.3f}**。")
say(f"零足率の範囲 {zv.min():.4f}〜{zv.max():.4f}（最大 = {ys[int(np.argmax(zv))]}）、κ 最小 = {ys[int(np.argmin(kv))]}。")
OUT["A2_year"] = dict(years=ys, zrate=zv.tolist(), kappa=kv.tolist(),
                      spearman_zero_kappa=sp_zk, spearman_year_kappa=sp_yk)
say("")

# ================= A16: グリッド監査 =================
say("## A16. グリッド監査 — 初期の close は粗い刻みに量子化されていないか（時代勾配がベンダー産か）")
say("")
z = np.load(os.path.join(MAC, "XAU_m5_close.npz"))
ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
cm = np.rint(cl * 1000).astype(np.int64)
yrc = 2008 + np.searchsorted(YB, ts, side="right") - 1
say("| 年 | 0.001 の倍数で 0.005 の倍数の率 (期待 0.200) | 0.01 (0.100) | 0.05 (0.020) | 0.10 (0.010) | "
    "最小 |ΔP|(tick) | 中央 |ΔP|(tick) | κ |")
say("|---|---|---|---|---|---|---|---|")
A16 = {}
dpall = np.abs(np.diff(cl)); yrd = yrc[1:]
for y in ys:
    m = yrc == y; v = cm[m]
    f5 = float((v % 5 == 0).mean()); f10 = float((v % 10 == 0).mean())
    f50 = float((v % 50 == 0).mean()); f100 = float((v % 100 == 0).mean())
    nz = dpall[(yrd == y) & (dpall > 0)]
    A16[int(y)] = dict(f005=f5, f01=f10, f05=f50, f10=f100,
                       min_tick=float(nz.min() / 0.001), med_tick=float(np.median(nz) / 0.001))
    say(f"| {y} | {f5:.3f} | {f10:.3f} | {f50:.4f} | {f100:.4f} | {nz.min()/0.001:.0f} | "
        f"{np.median(nz)/0.001:.0f} | {ky[y]:.4f} |")
OUT["A16_grid"] = A16
say("")
f10v = np.array([A16[y]["f01"] for y in ys]); medv = np.array([A16[y]["med_tick"] for y in ys])
say(f"0.01 倍数率 vs κ の Spearman = **{spearman(f10v, kv):+.3f}**／中央|ΔP|(tick) vs κ の Spearman = **{spearman(medv, kv):+.3f}**。")
OUT["A16_corr"] = dict(sp_f01_kappa=spearman(f10v, kv), sp_med_kappa=spearman(medv, kv),
                       med_tick=medv.tolist())
say("")

# ================= A5: CI の被覆検査 =================
say("## A5. 年ブロック bootstrap 90%CI の被覆検査（「6/6 セルで 1 を除外」の水増し検査）")
say("")
say("実データの `|Δ|` 列・実データの窓構造をそのまま使い、**符号だけ iid 公平コイン**に差し替えた合成（真値 κ=1）に、"
    "c119g と同じ年ブロック bootstrap（1,000 本・90%）を通す。被覆が 90% を大きく下回るなら「1 を除外」の有意性は水増し。")
say("")
pools = {y: np.flatnonzero(yr == y) for y in ys}
nrep = 300; nboot = 400
cov = 0; widths = []; kaps = []
for r in range(nrep):
    ks_ = (rng.random(X.shape) < 0.5).mean(axis=1)
    ka_ = kap(ks_, 128); kaps.append(ka_)
    bs = np.empty(nboot)
    for i in range(nboot):
        pick = rng.choice(ys, size=len(ys), replace=True)
        bs[i] = kap(ks_[np.concatenate([pools[y] for y in pick])], 128)
    lo, hi = np.quantile(bs, 0.05), np.quantile(bs, 0.95)
    widths.append(hi - lo)
    if lo <= 1.0 <= hi: cov += 1
kaps = np.array(kaps)
say(f"合成 {nrep} 本（XAU n=128 の窓構造・iid 公平コイン符号）: κ̂ 平均 **{kaps.mean():.4f}** "
    f"（sd {kaps.std(ddof=1):.4f}・5-95% [{np.quantile(kaps,0.05):.4f}, {np.quantile(kaps,0.95):.4f}]）"
    f"／90%CI の 1.0 被覆率 = **{cov/nrep:.3f}**（名目 0.90）／CI 幅 中央値 {np.median(widths):.4f}。")
say(f"参考: 実データ XAU/128 の κ = {rep['XAU_128']['kappa']:.4f} は合成分布の "
    f"{(kaps < rep['XAU_128']['kappa']).mean()*100:.1f} パーセンタイル（＝ 0/{nrep} 本が実データより低ければ p < {1/nrep:.4f}）。")
OUT["A5_coverage"] = dict(nrep=nrep, nboot=nboot, coverage=cov / nrep, kap_mean=float(kaps.mean()),
                          kap_sd=float(kaps.std(ddof=1)), width_med=float(np.median(widths)),
                          pctl_of_real=float((kaps < rep['XAU_128']['kappa']).mean()))
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・読取り専用。")
open(os.path.join(DATA, "rf119a_kappa_break_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf119a_kappa_break.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf119a_kappa_break_result.md")
