# -*- coding: utf-8 -*-
"""
[c119 研究レーン] 2026-12-17 — 純探索: アークサイン則（占有時間 f+ / 最大時刻 t_max）を
本レーンに初めて持ち込み、c117 §1-4 が唯一生き残らせた機構候補「数時間スケールのレンジ束縛」を
記録統計とは独立な第 2 の裾免疫射影で測る。
事前固定 = data/c119_prereg.md（本スクリプトより先に保存済み）。
既存キャッシュ data/macro/*_m5_close.npz の読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/c119_arcsine_result.md / .json
"""
import os, json, time, math, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1190217)
GAP = 12; T_SPLIT = 1577836800; B = 80

# 理論値（Lévy arcsine）
ARC_V = 0.125
ARC_C = (2.0/math.pi) * (math.asin(math.sqrt(0.6)) - math.asin(math.sqrt(0.4)))


def build(sym, N):
    """c118_vol_vs_year.py の build() と 1 bit も変えない衛生"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // N) * N
    sel = idx[keep]; W = len(sel) // N
    return d[sel].reshape(W, N), td[sel].reshape(W, N)


def path_stats(X):
    """窓ごとの占有時間 f+ と 最大時刻 t_max"""
    S = np.cumsum(X, axis=1)
    fp = (S > 0.0).mean(axis=1)
    tm = (np.argmax(S, axis=1) + 1.0) / X.shape[1]
    return fp, tm


def scal(v):
    """窓集合レベルのスカラー 2 つ"""
    return float(np.var(v, ddof=1)), float(((v >= 0.4) & (v <= 0.6)).mean())


def null_mats(X, b=B):
    """N2 = 窓内順序置換。レプリカごとの f+ / t_max 行列（b, W）"""
    W = X.shape[0]
    F = np.empty((b, W)); T = np.empty((b, W))
    for i in range(b):
        Xp = rng.permuted(X, axis=1)
        F[i], T[i] = path_stats(Xp)
    return F, T


def cell(fp, tm, F, T, m):
    """マスク m での obs / N2 比と置換 p 値"""
    if m.sum() < 2:
        return None
    Vo, Co = scal(fp[m]); Vto, Cto = scal(tm[m])
    Vn = np.array([scal(F[i][m])[0] for i in range(F.shape[0])])
    Cn = np.array([scal(F[i][m])[1] for i in range(F.shape[0])])
    Vtn = np.array([scal(T[i][m])[0] for i in range(T.shape[0])])
    Ctn = np.array([scal(T[i][m])[1] for i in range(T.shape[0])])
    return dict(W=int(m.sum()),
                V_obs=Vo, V_n2=float(Vn.mean()), V_ratio=Vo / Vn.mean(),
                V_p=float((Vn <= Vo).mean()), V_n2_sd=float(Vn.std(ddof=1)),
                C_obs=Co, C_n2=float(Cn.mean()), C_ratio=Co / Cn.mean(),
                C_p=float((Cn >= Co).mean()),
                Vt_obs=Vto, Vt_n2=float(Vtn.mean()), Vt_ratio=Vto / Vtn.mean(),
                Vt_p=float((Vtn <= Vto).mean()),
                Ct_obs=Cto, Ct_n2=float(Ctn.mean()), Ct_ratio=Cto / Ctn.mean())


say(f"# [c119] アークサイン則（占有時間・最大時刻）— {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say(f"事前固定 = `data/c119_prereg.md`。衛生 GAP={GAP} / 帰無 N2 = 窓内順序置換 B={B} / 種 1190217 / 分割 2020-01-01。")
say(f"理論（Lévy arcsine）: `Var(f+)` = {ARC_V:.4f} / `P(0.4≤f+≤0.6)` = {ARC_C:.4f}")
say("")

# ---------- (S1) 自己検算: ガウス iid 乱歩 ----------
MC = 50000
g = rng.standard_normal((MC, 128))
fpg, tmg = path_stats(g)
Vg, Cg = scal(fpg); Vtg, Ctg = scal(tmg)
s1_ok = (abs(Vg - ARC_V) < 0.006) and (abs(Cg - ARC_C) < 0.006)
say("## (S1) 自己検算 — ガウス iid 乱歩 50,000 窓 (n=128)")
say("")
say(f"`Var(f+)` = **{Vg:.4f}**（理論 {ARC_V:.4f}・差 {Vg-ARC_V:+.4f}）/ "
    f"`P(0.4≤f+≤0.6)` = **{Cg:.4f}**（理論 {ARC_C:.4f}・差 {Cg-ARC_C:+.4f}）")
say(f"`Var(t_max)` = {Vtg:.4f} / `P(0.4≤t_max≤0.6)` = {Ctg:.4f}  → **(S1) {'PASS' if s1_ok else 'FAIL'}**")
OUT["S1"] = dict(V=Vg, C=Cg, Vt=Vtg, Ct=Ctg, arc_V=ARC_V, arc_C=ARC_C, ok=bool(s1_ok))
say("")
del g

# ---------- 窓を敷く ----------
STORE = {}
for sym in ["XAU", "US500", "US100"]:
    for N in ([32, 64, 128, 256, 512] if sym == "XAU" else [128]):
        X, T = build(sym, N)
        fp, tm = path_stats(X)
        F, TT = null_mats(X)
        oos = T[:, 0] >= T_SPLIT
        pmax = (np.argmax(np.abs(X), axis=1) + 1.0) / N     # rf118 §4 の第 4 の軸
        vol = np.median(np.abs(X), axis=1)
        STORE[(sym, N)] = dict(X=X, fp=fp, tm=tm, F=F, TT=TT, oos=oos, p=pmax, v=vol, W=len(fp))
        say(f"<!-- built {sym} n={N}: W={len(fp)} ({time.time()-t0:.1f}s) -->")

# ---------- (S2) 複製ゲート ----------
w_x128 = STORE[("XAU", 128)]["W"]
s2_ok = (w_x128 == 8500)
say("")
say(f"## (S2) 複製ゲート — XAU n=128 の窓数 `W` = **{w_x128:,}**（期待 8,500）→ **{'PASS' if s2_ok else 'FAIL'}**")
OUT["S2"] = dict(W=int(w_x128), ok=bool(s2_ok))
say("")

# ---------- (S3) 陽性対照 / 較正 ----------
Xr = STORE[("XAU", 128)]["X"]
A = np.abs(Xr); Wr, Nr = Xr.shape
def sign_markov(rho):
    s = np.empty((Wr, Nr))
    s[:, 0] = np.where(rng.random(Wr) < 0.5, 1.0, -1.0)
    flip = rng.random((Wr, Nr)) >= (1.0 + rho) / 2.0
    for k in range(1, Nr):
        s[:, k] = np.where(flip[:, k], -s[:, k-1], s[:, k-1])
    return s
ctl = {}
for nm, rho in [("S3 反持続 rho=-0.2", -0.2), ("S3b iid 符号 rho=0", 0.0), ("S3c 持続 rho=+0.2", 0.2)]:
    Xs = A * sign_markov(rho)
    fps, tms = path_stats(Xs)
    Fs, Ts = null_mats(Xs, b=40)
    c = cell(fps, tms, Fs, Ts, np.ones(Wr, bool))
    ctl[nm] = c
s3_ok = ctl["S3 反持続 rho=-0.2"]["V_ratio"] < 0.98 and abs(ctl["S3b iid 符号 rho=0"]["V_ratio"] - 1.0) < 0.03
say("## (S3) 陽性対照・較正 — 実データの |Δ| 列に人工の符号系列を張った合成 path (XAU n=128, B=40)")
say("")
say("| 合成 | Var(f+) obs | N2 | **V 比** | P(中央) obs | N2 | **C 比** |")
say("|---|---|---|---|---|---|---|")
for nm, c in ctl.items():
    say(f"| {nm} | {c['V_obs']:.4f} | {c['V_n2']:.4f} | **{c['V_ratio']:.4f}** | "
        f"{c['C_obs']:.4f} | {c['C_n2']:.4f} | **{c['C_ratio']:.4f}** |")
say("")
say(f"**(S3) {'PASS' if s3_ok else 'FAIL'}** — 反持続で V 比 < 0.98 かつ iid 符号で V 比 ≈ 1.00（±0.03）")
OUT["S3"] = dict(ctl={k: v for k, v in ctl.items()}, ok=bool(s3_ok))
say("")

if not (s1_ok and s2_ok and s3_ok):
    say("**ゲート FAIL ⇒ 事前固定 §5 により以降の数字は報告しない。**")
    open(os.path.join(DATA, "c119_arcsine_result.md"), "w", encoding="utf-8").write("\n".join(L))
    json.dump(OUT, open(os.path.join(DATA, "c119_arcsine.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=float)
    raise SystemExit(0)

# ---------- 1. 主結果 ----------
say("## 1. 主結果 — `obs/N2`（N2 = 窓内順序置換・`S_n` と増分多重集合を完全保存）")
say("")
say("| 資産/n | 窓 | V(f+) obs | N2 | **V 比** | p(置換) | C(f+) 比 | V(t_max) 比 | 時代 |")
say("|---|---|---|---|---|---|---|---|---|")
OUT["main"] = {}
for (sym, N), S in STORE.items():
    rows = {}
    for lab, m in [("ALL", np.ones(S["W"], bool)), ("IS", ~S["oos"]), ("OOS", S["oos"])]:
        c = cell(S["fp"], S["tm"], S["F"], S["TT"], m)
        if c is None or c["W"] < 50:
            continue
        rows[lab] = c
        say(f"| {sym}/{N} | {c['W']:,} | {c['V_obs']:.4f} | {c['V_n2']:.4f} | **{c['V_ratio']:.4f}** | "
            f"{c['V_p']:.4f} | {c['C_ratio']:.4f} | {c['Vt_ratio']:.4f} | {lab} |")
    OUT["main"][f"{sym}_{N}"] = rows
say("")

# ---------- 2. n 掃引 (P2) ----------
say("## 2. P2 — `|V 比 − 1|` は n とともに深まるか（XAU）")
say("")
say("| n | W(ALL) | V 比 ALL | \\|比−1\\| | V 比 IS | V 比 OOS | Δ(OOS−IS) |")
say("|---|---|---|---|---|---|---|")
sweep = []
for N in [32, 64, 128, 256, 512]:
    r = OUT["main"].get(f"XAU_{N}", {})
    if "ALL" not in r:
        continue
    a = r["ALL"]["V_ratio"]
    vis = r.get("IS", {}).get("V_ratio", float("nan"))
    vo = r.get("OOS", {}).get("V_ratio", float("nan"))
    sweep.append((N, r["ALL"]["W"], a, abs(a - 1), vis, vo))
    say(f"| {N} | {r['ALL']['W']:,} | {a:.4f} | {abs(a-1):.4f} | {vis:.4f} | {vo:.4f} | {vo-vis:+.4f} |")
say("")
dev = [s[3] for s in sweep]
P2 = all(dev[i] < dev[i+1] for i in range(len(dev)-1))
say(f"単調に深まる = **{P2}**")
OUT["sweep"] = [dict(n=s[0], W=s[1], V_all=s[2], dev=s[3], V_IS=s[4], V_OOS=s[5]) for s in sweep]
say("")

# ---------- 3. 判定 ----------
mx = OUT["main"]["XAU_128"]
P1 = mx["IS"]["V_ratio"] < 0.98
P3 = abs(mx["IS"]["V_ratio"] - 1) > abs(mx["OOS"]["V_ratio"] - 1)
P4 = (mx["IS"]["Vt_ratio"] - 1) * (mx["IS"]["V_ratio"] - 1) > 0
P5 = not (OUT["main"]["US500_128"]["ALL"]["V_ratio"] < 0.98 and OUT["main"]["US100_128"]["ALL"]["V_ratio"] < 0.98)
F1 = all(abs(OUT["main"][f"XAU_{N}"][lab]["V_ratio"] - 1) < 0.02
         for N in [32, 64, 128, 256, 512] for lab in ["IS", "OOS"]
         if lab in OUT["main"].get(f"XAU_{N}", {}))
F2 = mx["IS"]["V_p"] >= 0.10
F3 = (mx["IS"]["V_ratio"] - 1) * (mx["IS"]["C_ratio"] - 1) > 0   # 符号が矛盾（両方同符号なら矛盾）
say("## 3. 事前固定の判定（(F4) は c119b で）")
say("")
for nm, val, pc in [("P1 XAU IS で V 比 < 0.98", P1, 60), ("P2 n で単調に深まる", P2, 50),
                    ("P3 IS の乖離 > OOS", P3, 55), ("P4 t_max が f+ と同符号", P4, 65),
                    ("P5 指数は逆向きか無効果", P5, 40)]:
    say(f"- **{nm}**（事前 {pc}%） = {'HIT' if val else 'MISS'}")
say("")
say(f"- (F1) 全 n・両時代で |V 比 −1| < 0.02 ⇒ {'FIRED' if F1 else 'not fired'}")
say(f"- (F2) XAU IS 置換 p = {mx['IS']['V_p']:.4f} ≥ 0.10 ⇒ {'FIRED' if F2 else 'not fired'}")
say(f"- (F3) V 比と C 比の符号が矛盾 ⇒ {'FIRED' if F3 else 'not fired'}"
    f"（V 比 {mx['IS']['V_ratio']:.4f} / C 比 {mx['IS']['C_ratio']:.4f}）")
say("")
verdict = "FALSE" if (F1 or F2 or F3) else "SURVIVED(c119b 待ち)"
say(f"### **H119 = {verdict}**")
OUT["verdict"] = dict(P1=bool(P1), P2=bool(P2), P3=bool(P3), P4=bool(P4), P5=bool(P5),
                      F1=bool(F1), F2=bool(F2), F3=bool(F3), H119=verdict)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")

open(os.path.join(DATA, "c119_arcsine_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c119_arcsine.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
# c119b 用に最小限を保存（再構築不要）
np.savez_compressed(os.path.join(DATA, "c119_xau128_cache.npz"),
                    fp=STORE[("XAU", 128)]["fp"], tm=STORE[("XAU", 128)]["tm"],
                    F=STORE[("XAU", 128)]["F"], TT=STORE[("XAU", 128)]["TT"],
                    oos=STORE[("XAU", 128)]["oos"], p=STORE[("XAU", 128)]["p"],
                    v=STORE[("XAU", 128)]["v"])
print("WROTE data/c119_arcsine_result.md")
