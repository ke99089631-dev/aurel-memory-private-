# -*- coding: utf-8 -*-
"""
[c132 研究レーン・探索] 2026-12-22
H152 = 「金の M5 path には、ドリフトでも裾でもない“符号の順序”に由来する上下非対称がある」
事前固定 = data/c132_prereg.md（本スクリプトを書く前に保存済み）
backlog H117-C（記録統計の上側/下側の非対称・実験可未実施）の実行。
既存キャッシュの読みのみ。MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2）。
出力: data/c132_record_asymmetry.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(13200)

NS = [64, 128, 256]
GAP = 12
T2020 = 1577836800
T2023 = 1672531200
B_PERM = 40
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

say(f"# [c132] 記録統計の上下非対称 D（順序由来・裾/尺度/ドリフト免疫）— {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定: `data/c132_prereg.md`（コードを書く前に保存）。探索枠・backlog H117-C。R 不使用。")
say("")

# ----------------------------------------------------------------- 推定量
def rec_count(X):
    """X: (W,n) 増分。厳密上側記録数（S_0=0 起点）。c117 と同一実装。"""
    S = np.cumsum(X, axis=1)
    A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

def asym(X):
    """A(w) = R+(w) - R-(w)。X -> -X で厳密に符号反転する（S0 で assert）。"""
    return rec_count(X).astype(np.float64) - rec_count(-X).astype(np.float64)

def perm_asym(X, B, rg):
    """窓内置換（多重集合＝ドリフト・裾・周辺分布を保存、順序だけ壊す）の A 平均と、
    統計量 mean_w A の置換分布 sd を返す。"""
    W, n = X.shape
    acc = np.zeros(W)
    stat = np.empty(B)
    for b in range(B):
        P = rg.random((W, n)).argsort(axis=1)
        a = asym(np.take_along_axis(X, P, axis=1))
        acc += a; stat[b] = a.mean()
    return acc / B, float(stat.std(ddof=1))

def sign_rand_asym(X, B, rg):
    """N1 対照（|Δ| の並びを保存して符号乱択）。対称化するので E[A]=0。"""
    aX = np.abs(X); acc = np.zeros(X.shape[0])
    for b in range(B):
        sg = rg.integers(0, 2, X.shape) * 2 - 1
        acc += asym(aX * sg)
    return acc / B

# ----------------------------------------------------------------- データ
def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0)
    rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(ts=ts, d=d, td=td, zero=zero, grp=grp, n_brk=len(brk))

def windows(D, n, compress=True):
    idx = np.flatnonzero(~D["zero"]) if compress else np.arange(len(D["d"]))
    g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n)
    T = D["td"][sel].reshape(W, n)
    gg = g[keep].reshape(W, n)
    return dict(X=X, t0=T[:, 0], W=W, bad_span=int((gg[:, 0] != gg[:, -1]).sum()))

def years(ts):
    return np.asarray(ts, dtype="datetime64[s]").astype("datetime64[Y]").astype(int) + 1970

def yrblock_boot(v, yr, B=1000):
    uy = np.unique(yr); out = np.empty(B)
    parts = {y: v[yr == y] for y in uy}
    for b in range(B):
        pick = rng.choice(uy, size=len(uy), replace=True)
        out[b] = np.concatenate([parts[y] for y in pick]).mean()
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))

# ----------------------------------------------------------------- (S0) 恒等式 assert（事前固定 §7）
say("## (S0) 推定量の反対称性 assert（事前固定 §7 で予告した境界効果の検査）")
Z = rng.standard_normal((500, 128)) + 0.002
a1 = asym(Z); a2 = asym(-Z)
ok_anti = bool(np.all(a1 == -a2))
_p1, _ = perm_asym(Z, 8, np.random.default_rng(7)); _p2, _ = perm_asym(-Z, 8, np.random.default_rng(7))
ok_perm_anti = bool(np.allclose(_p1, -_p2))
say(f"- `A(X) == -A(-X)`: **{'PASS' if ok_anti else 'FAIL'}**（500 窓すべて厳密一致）")
say(f"- 置換帰無も反対称 `Ā_perm(X) == -Ā_perm(-X)`（同一 seed）: **{'PASS' if ok_perm_anti else 'FAIL'}**")
say(f"- ⇒ 起点 S_0=0 の境界効果は **D = A_obs − Ā_perm から落ちる**（両項が同じ境界規約を通る）。")
R["s0"] = dict(anti=ok_anti, perm_anti=ok_perm_anti)
say("")

# ----------------------------------------------------------------- (F0) 校正: 合成ドリフトつき iid
say("## (F0) 校正 — ドリフトつきガウス iid（交換可能）に推定量を当てる")
say("| ドリフト μ/σ | 窓数 | A_obs 平均 | Ā_perm 平均 | **D** | 置換 sd(mean) | |D| ≤ 0.05? |")
say("|---|---|---|---|---|---|---|")
cal = {}
ok_f0 = True
for mu in [0.0, 0.02, 0.10]:
    Xc = rng.standard_normal((3000, 128)) + mu
    ap, sdp = perm_asym(Xc, B_PERM, rng)
    ao = asym(Xc)
    Dc = float((ao - ap).mean())
    ok = abs(Dc) <= 0.05
    ok_f0 &= ok
    cal[str(mu)] = dict(A_obs=float(ao.mean()), A_perm=float(ap.mean()), D=Dc, sd=sdp)
    say(f"| {mu:.2f} | 3,000 | {ao.mean():+.4f} | {ap.mean():+.4f} | **{Dc:+.4f}** | {sdp:.4f} | {'YES' if ok else '**NO**'} |")
R["calibration"] = cal; R["F0_pass"] = bool(ok_f0)
say("")
say(f"**(F0) {'PASS' if ok_f0 else 'FAIL'}** — ドリフトは `A_obs` を大きく動かすが（μ/σ=0.10 で {cal['0.1']['A_obs']:+.2f} 記録）、"
    f"置換がそれを完全に再現するので **D はゼロに留まる**。⇒ D はドリフト免疫。")
say("")

# ----------------------------------------------------------------- 本体
DD = {a: load(a) for a in ASSETS}

def eras(a):
    if a == "XAU":
        return [("IS 2010-2019", lambda t: t < T2020), ("OOS 2020-2026H1", lambda t: t >= T2020)]
    return [("IS' 2020-2022", lambda t: (t >= T2020) & (t < T2023)),
            ("OOS' 2023-2026H1", lambda t: t >= T2023)]

def run(a, n, compress=True, B=B_PERM):
    w = windows(DD[a], n, compress)
    if w is None: return {}
    X = w["X"]; yr = years(w["t0"]); out = {}
    for name, f in eras(a):
        m = f(w["t0"])
        if m.sum() < 10: continue
        Xm = X[m]
        ap, sdp = perm_asym(Xm, B, rng)
        ao = asym(Xm)
        d = ao - ap
        lo, hi = yrblock_boot(d, yr[m])
        n1 = sign_rand_asym(Xm, max(8, B // 4), rng)
        # F5: leave-one-year-out
        loo = {}
        for y in np.unique(yr[m]):
            k = yr[m] != y
            if k.sum() > 50: loo[int(y)] = float(d[k].mean())
        out[name] = dict(W=int(m.sum()), A_obs=float(ao.mean()), A_perm=float(ap.mean()),
                         D=float(d.mean()), sd_perm=sdp, lo=lo, hi=hi,
                         z=float(d.mean() / sdp) if sdp > 0 else 0.0,
                         A_n1=float(n1.mean()), bad_span=w["bad_span"],
                         loo_min=float(min(loo.values())) if loo else 0.0,
                         loo_max=float(max(loo.values())) if loo else 0.0)
    return out

say("## 1. 主結果 — `D = mean_w [ A_obs(w) − Ā_perm(w) ]`（単位 = 記録本数／窓）")
say("")
say("`A = R⁺ − R⁻`。置換は窓内（増分の多重集合＝ドリフト・裾・周辺分布を保存）。交換可能なら D = 0（厳密）。")
say("")
MAIN = {}
for a in ASSETS:
    say(f"### {a}")
    say("| n | 窓 | A_obs（素） | Ā_perm | **D** | z=D/sd_perm | 90%CI(年ブロック) | N1 符号乱 A |")
    say("|---|---|---|---|---|---|---|---|")
    for n in NS:
        o = run(a, n)
        MAIN[f"{a}|{n}"] = o
        for name, d in o.items():
            say(f"| {n} ({name}) | {d['W']:,} | {d['A_obs']:+.4f} | {d['A_perm']:+.4f} | "
                f"**{d['D']:+.4f}** | {d['z']:+.2f} | [{d['lo']:+.4f}, {d['hi']:+.4f}] | {d['A_n1']:+.4f} |")
    say("")
R["main"] = MAIN

# ----------------------------------------------------------------- F2: 生 bar 版
say("## 2. (F2) 圧縮規約の感度 — `Δ==0` を落とさない生 bar 版（n=128）")
say("| 資産 | 窓 | D 圧縮 | D 生bar | 符号一致? |")
say("|---|---|---|---|---|")
RAW = {}
for a in ASSETS:
    o = run(a, 128, compress=False, B=20)
    RAW[a] = o
    c = MAIN[f"{a}|128"]
    for name in o:
        if name not in c: continue
        s_ok = (np.sign(o[name]["D"]) == np.sign(c[name]["D"])) or abs(o[name]["D"]) < 1e-3
        say(f"| {a} ({name}) | {o[name]['W']:,} | {c[name]['D']:+.4f} | {o[name]['D']:+.4f} | {'YES' if s_ok else '**NO**'} |")
R["raw_bar"] = RAW
say("")

# ----------------------------------------------------------------- 判定
say("## 3. 事前固定の判定（c132_prereg.md §4・§5 を数字が出た後に書き換えない）")
G = lambda a, n, i: list(MAIN.get(f"{a}|{n}", {}).values())[i] if len(MAIN.get(f"{a}|{n}", {})) > i else None
xi, xo = G("XAU", 128, 0), G("XAU", 128, 1)
p1 = bool(xi and xi["D"] > 0)
p2 = bool(xi and xo and np.sign(xi["D"]) == np.sign(xo["D"]))
p3 = bool(all((G(a, 128, 0) or {"D": 1})["D"] < 0 for a in ["US500", "US100"]))
sgn = [np.sign((G("XAU", n, 0) or {"D": 0})["D"]) for n in NS]
p4 = bool(len(set(sgn)) == 1 and sgn[0] != 0)
p5 = bool(xi and (xi["lo"] > 0 or xi["hi"] < 0))
f1 = bool(xi and xo and np.sign(xi["D"]) != np.sign(xo["D"]))
f2 = bool(RAW.get("XAU") and len(RAW["XAU"]) and
          np.sign(list(RAW["XAU"].values())[0]["D"]) != np.sign(xi["D"]))
f3 = bool((xi and xi["W"] < 200) or (xo and xo["W"] < 200))
f4 = bool(xi and abs(xi["D"]) < 2 * xi["sd_perm"])
f5 = bool(xi and np.sign(xi["loo_min"]) != np.sign(xi["loo_max"]))
hits = 0
for k, v, dsc in [("P1", p1, "XAU IS n=128 で D>0"), ("P2", p2, "XAU OOS が IS と同符号"),
                  ("P3", p3, "指数 2 本の IS' が D<0（金と逆符号）"),
                  ("P4", p4, f"XAU IS の符号が n=64/128/256 で一致 {sgn}"),
                  ("P5", p5, "XAU IS の年ブロック 90%CI が 0 を含まない")]:
    hits += int(v); say(f"- **{k} = {'HIT' if v else 'MISS'}** — {dsc}")
say("")
for k, v, dsc in [("F0", not R["F0_pass"], "校正で |D|>0.05"), ("F1", f1, "XAU の D が IS/OOS で符号反転"),
                  ("F2", f2, "生bar 版で符号反転"), ("F3", f3, "有効窓数 <200"),
                  ("F4", f4, "|D| < 2×置換sd（検出できていない）"),
                  ("F5", f5, "1 年抜きで符号反転（レジーム 1 個の人工物）")]:
    say(f"- **{k} = {'FIRED' if v else 'not fired'}** — {dsc}")
fired = [k for k, v in [("F0", not R["F0_pass"]), ("F1", f1), ("F2", f2), ("F3", f3), ("F4", f4), ("F5", f5)] if v]
verdict = ("H152 = 名乗らない（反証条項 " + ",".join(fired) + " 発火）") if fired else f"H152 = 反証条項ゼロ・HIT {hits}/5"
say("")
say(f"**判定: {verdict}（事前固定 HIT {hits}/5）**")
R["prereg"] = dict(P1=p1, P2=p2, P3=p3, P4=p4, P5=p5, F1=f1, F2=f2, F3=f3, F4=f4, F5=f5,
                   hits=hits, fired=fired, verdict=verdict)

say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz の読みのみ・R 不使用・書込みは AUREL_RESEARCH 配下のみ。")
open(os.path.join(DATA, "c132_record_asymmetry.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c132_record_asymmetry.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
