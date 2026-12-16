# -*- coding: utf-8 -*-
"""
[c117 研究レーン・純探索] 2026-12-17
H117 = 「金の M5 path は同じ増分の無ドリフト歩行より記録（running max 更新）を作りにくい」
事前固定 = data/c117_prereg.md（本スクリプトを書く前に保存済み）
既存キャッシュの読みのみ。MT5 非接続・外部通信なし・発注なし。R 不使用（補遺 D2 / S6）。
出力: data/c117_records_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}
rng = np.random.default_rng(11700)

say(f"# [c117] 記録統計（Sparre Andersen 普遍則）による path 構造テスト — {time.strftime('%Y-%m-%d %H:%M')}")
say("事前固定: `data/c117_prereg.md`（コードを書く前に保存）。純探索・本レーン未踏分野。")
say("")

NS = [32, 64, 128, 256, 512]
GAP = 12                      # Δ==0 が 12 本(=1h)以上続いたらセッション境界
T_SPLIT = 1577836800          # 2020-01-01 UTC
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}

# ---------------------------------------------------------------- (S1) 理論値の検算
def sa_records(n):
    """E[R_n] = Σ_{k=1..n} C(2k,k) 4^-k （Sparre Andersen・増分分布に非依存）"""
    k = np.arange(1, n + 1, dtype=float)
    lp = (np.vectorize(math.lgamma)(2 * k + 1) - 2 * np.vectorize(math.lgamma)(k + 1) - 2 * k * math.log(2.0))
    return float(np.exp(lp).sum())
def sa_q(n):
    """P(n 歩で記録ゼロ) = C(2n,n) 4^-n"""
    return float(math.exp(math.lgamma(2*n+1) - 2*math.lgamma(n+1) - 2*n*math.log(2.0)))

def rec_count(X):
    """X: (W,n) の増分。厳密上側記録数（S_0=0 を起点）を返す (W,)"""
    S = np.cumsum(X, axis=1)
    A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

say("## (S1) 解析 Sparre Andersen 値 vs ガウス iid モンテカルロ（記録を 1 本も数える前に）")
th = {n: sa_records(n) for n in NS}
mc_n, mc = 300000, {}
for ch in range(15):
    G = rng.standard_normal((mc_n // 15, max(NS)))
    S = np.cumsum(G, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]; np.maximum(prev, 0.0, out=prev)
    cr = np.cumsum((S > prev), axis=1)
    for n in NS: mc.setdefault(n, []).append(cr[:, n-1])
say("| n | 解析 ⟨R_n⟩ | 2√(n/π) | ガウス MC (n=30,000) | 相対差 |")
say("|---|---|---|---|---|")
ok_s1 = True
for n in NS:
    m = float(np.concatenate(mc[n]).mean()); rel = (m - th[n]) / th[n]
    ok_s1 &= abs(rel) < 0.005
    say(f"| {n} | {th[n]:.4f} | {2*math.sqrt(n/math.pi):.4f} | {m:.4f} | {rel:+.4%} |")
R["s1_theory"] = {str(n): th[n] for n in NS}
R["s1_mc"] = {str(n): float(np.concatenate(mc[n]).mean()) for n in NS}
R["s1_pass"] = bool(ok_s1)
say(f"\n**(S1) {'PASS' if ok_s1 else 'FAIL'}** — 解析値と MC の相対差は全 n で {'<0.5%' if ok_s1 else '≥0.5%（以降の判定を出さない）'}。")
del G, S, A, prev, cr, mc
say("")

# ---------------------------------------------------------------- データと窓
def load(a):
    z = np.load(os.path.join(MAC, ASSETS[a]))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]
    zero = (d == 0.0)
    # Δ==0 の run を RLE
    f = np.concatenate(([0], zero.astype(np.int8), [0]))
    e = np.flatnonzero(np.diff(f) != 0)
    rs, re = e[0::2], e[1::2]
    brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    return dict(ts=ts, d=d, td=td, zero=zero, grp=grp, n_brk=len(brk))

def windows(D, n, compress=True):
    """セッション内の非重複窓。compress=True なら Δ==0 を落とした「有効な手」で n 個。"""
    idx = np.flatnonzero(~D["zero"]) if compress else np.arange(len(D["d"]))
    g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]      # 群内での開始順位
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel) // n
    X = D["d"][sel].reshape(W, n)
    T = D["td"][sel].reshape(W, n)
    gg = g[keep].reshape(W, n)
    bad_span = int((gg[:, 0] != gg[:, -1]).sum())
    bad_zero = int((X == 0.0).sum()) if compress else -1
    raw_bars = (T[:, -1] - T[:, 0]) // 300 + 1
    return dict(X=X, t0=T[:, 0], W=W, bad_span=bad_span, bad_zero=bad_zero, raw_bars=raw_bars)

say("## (S2) 衛生診断（比を印字する前に: `Δ==0` 率・セッション・窓あたり生 bar 数）")
say("| 資産 | bar 数 | `Δ==0` 率 | セッション境界(≥1h flat) | 窓/n=128 (IS) | (OOS) | 窓あたり生 bar 中央値 (n=128) |")
say("|---|---|---|---|---|---|---|")
DD = {}
for a in ASSETS:
    D = load(a); DD[a] = D
    w = windows(D, 128)
    m_is = w["t0"] < T_SPLIT; m_oos = ~m_is
    say(f"| {a} | {len(D['d']):,} | {D['zero'].mean():.4f} | {D['n_brk']:,} | "
        f"{int(m_is.sum()):,} | {int(m_oos.sum()):,} | {int(np.median(w['raw_bars'])):,} |")
    R.setdefault("hygiene", {})[a] = dict(bars=int(len(D["d"])), zero_rate=float(D["zero"].mean()),
        n_sessions=int(D["n_brk"]), w_is=int(m_is.sum()), w_oos=int(m_oos.sum()),
        raw_bars_med=float(np.median(w["raw_bars"])), bad_span=w["bad_span"], bad_zero=w["bad_zero"])
say("")
say("**(S5) 窓構成 assert**: " + " / ".join(
    f"{a} セッション跨ぎ {R['hygiene'][a]['bad_span']} 本・窓内 Δ==0 {R['hygiene'][a]['bad_zero']} 個" for a in ASSETS))
say("")

# ---------------------------------------------------------------- 本体
def yrblock_boot(v, yr, B=1000):
    """年ブロック bootstrap（窓は時間的に相関するので naive SE を信じない）"""
    uy = np.unique(yr); out = np.empty(B)
    parts = {y: v[yr == y] for y in uy}
    for b in range(B):
        pick = rng.choice(uy, size=len(uy), replace=True)
        out[b] = np.concatenate([parts[y] for y in pick]).mean()
    return float(np.percentile(out, 5)), float(np.percentile(out, 95))

def analyse(a, n, compress=True, B_null=20):
    w = windows(DD[a], n, compress)
    if w is None: return None
    X = w["X"]; yr = (w["t0"] // 31557600) + 1970
    m = {"IS": w["t0"] < T_SPLIT, "OOS": w["t0"] >= T_SPLIT}
    r_obs = rec_count(X).astype(float)
    out = {}
    for k, mk in m.items():
        if mk.sum() < 10: continue
        v = r_obs[mk]
        lo, hi = yrblock_boot(v, yr[mk])
        o = dict(W=int(mk.sum()), R=float(v.mean()), rho=float(v.mean()/th[n]),
                 rho_lo=lo/th[n], rho_hi=hi/th[n], q=float((v == 0).mean()), q_th=sa_q(n))
        if B_null:
            n1 = np.empty(B_null); n2 = np.empty(B_null)
            Xm = X[mk]; absX = np.abs(Xm)
            for b in range(B_null):
                sg = rng.integers(0, 2, Xm.shape) * 2 - 1
                n1[b] = rec_count(absX * sg).mean()
                P = rng.random(Xm.shape).argsort(axis=1)
                n2[b] = rec_count(np.take_along_axis(Xm, P, axis=1)).mean()
            o["n1_rho"] = float(n1.mean()/th[n]); o["n1_sd"] = float(n1.std()/th[n])
            o["n2_rho"] = float(n2.mean()/th[n]); o["n2_sd"] = float(n2.std()/th[n])
        out[k] = o
    return out

say("## 1. 主結果 — `ρ_R(n) = R̄_obs(n) / ⟨R_n⟩_SA`（圧縮版＝非ゼロ増分のみ）")
say("")
MAIN = {}
for a in ASSETS:
    say(f"### {a}")
    say("| n | ⟨R_n⟩_SA | 窓数 IS | ρ_R (IS) | 90%CI(年ブロック) | 窓数 OOS | ρ_R (OOS) | 90%CI | N1 符号乱 ρ (IS) | N2 置換 ρ (IS) |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    for n in NS:
        o = analyse(a, n)
        MAIN[f"{a}|{n}"] = o
        if not o: say(f"| {n} | {th[n]:.3f} | 0 | n/a — 有効窓なし | | | | | | |"); continue
        i, s = o.get("IS"), o.get("OOS")
        cell = lambda d: (f"{d['W']:,} | **{d['rho']:.4f}** | [{d['rho_lo']:.4f}, {d['rho_hi']:.4f}]"
                          if d else "<10 | n/a | n/a")
        nul = (f"{i['n1_rho']:.4f} ±{i['n1_sd']:.4f} | {i['n2_rho']:.4f} ±{i['n2_sd']:.4f}"
               if i and "n1_rho" in i else "n/a | n/a")
        say(f"| {n} | {th[n]:.3f} | {cell(i)} | {cell(s)} | {nul} |")
    say("")
R["main"] = MAIN

say("## 2. 存続確率 `q(n)` = 窓内で記録ゼロの割合（副統計・同じ普遍則）")
say("| 資産 | n | q_th = C(2n,n)4^-n | q_obs IS | q_obs OOS |")
say("|---|---|---|---|---|")
for a in ASSETS:
    for n in NS:
        o = MAIN.get(f"{a}|{n}")
        if not o or "IS" not in o: continue
        say(f"| {a} | {n} | {o['IS']['q_th']:.4f} | {o['IS']['q']:.4f} | "
            f"{o['OOS']['q']:.4f} |" if "OOS" in o else
            f"| {a} | {n} | {o['IS']['q_th']:.4f} | {o['IS']['q']:.4f} | n/a |")
say("")

say("## 2b. IS/OOS の比較可能性 — セッションあたり「有効な手」の数（n=512 の OOS が消えた理由）")
say("| 資産 | 時代 | セッション数 | 有効手/セッション 中央値 | ≥256 の割合 | ≥512 の割合 |")
say("|---|---|---|---|---|---|")
for a in ASSETS:
    D = DD[a]; idx = np.flatnonzero(~D["zero"]); g = D["grp"][idx]
    cnt = np.bincount(g, minlength=D["grp"][-1]+1)
    # 各群の代表時刻 = 最初の非ゼロ増分の時刻
    first_t = np.full(len(cnt), -1, dtype=np.int64)
    uniq, pos = np.unique(g, return_index=True); first_t[uniq] = D["td"][idx[pos]]
    for era, mk in [("IS", (first_t > 0) & (first_t < T_SPLIT)), ("OOS", first_t >= T_SPLIT)]:
        c = cnt[mk]
        say(f"| {a} | {era} | {len(c):,} | {int(np.median(c)):,} | {(c>=256).mean():.3f} | {(c>=512).mean():.3f} |")
        R.setdefault("session_len", {})[f"{a}|{era}"] = dict(
            n=int(len(c)), med=float(np.median(c)), ge256=float((c>=256).mean()), ge512=float((c>=512).mean()))
say("")

say("## 3. (F3) 同点人工物の感度 — 生 bar 版（Δ==0 を落とさない）・XAU")
say("| n | ρ_R 圧縮 (IS) | ρ_R 生bar (IS) | 差 | ρ_R 圧縮 (OOS) | ρ_R 生bar (OOS) | 差 |")
say("|---|---|---|---|---|---|---|")
RAW = {}
for n in NS:
    o = analyse("XAU", n, compress=False, B_null=0)
    RAW[str(n)] = o
    c = MAIN[f"XAU|{n}"]
    row = [str(n)]
    for w in ["IS", "OOS"]:
        if o and c and o.get(w) and c.get(w):
            row += [f"{c[w]['rho']:.4f}", f"{o[w]['rho']:.4f}", f"{o[w]['rho']-c[w]['rho']:+.4f}"]
        else:
            row += ["n/a", "n/a", "n/a"]
    say("| " + " | ".join(row) + " |")
R["raw_bar"] = RAW
say("")

# ---------------------------------------------------------------- 事前固定の判定
say("## 4. 事前固定の判定（c117_prereg.md §4・§5 を数字が出た後に書き換えない）")
X = lambda n, w="IS", a="XAU": (MAIN.get(f"{a}|{n}") or {}).get(w)
AV = [n for n in NS if X(n) and X(n, "OOS")]      # 両窓で測れた n（測れない n は (F4) により判定外）
say(f"**測定可能だった n = {AV}**（残りは有効窓数不足 ⇒ (F4) により当該 n の verdict を名乗らない）")
say("")
p1 = all(X(n)["rho"] < 1.0 for n in AV)
p2 = sum(abs(X(n, "OOS")["rho"] - 1) < abs(X(n)["rho"] - 1) for n in AV)
p3 = all(abs(X(n)["n1_rho"] - 1) <= 0.02 for n in AV)
p4 = len(set(np.sign((X(128, "IS", a) or {"rho": 1})["rho"] - 1) for a in ASSETS)) == 1
dev = [abs(X(n)["rho"] - 1) for n in AV]
p5 = all(dev[i] >= dev[i+1] for i in range(len(dev)-1))
f1 = all(X(n)["rho"] >= 1.0 and X(n, "OOS")["rho"] >= 1.0 for n in AV if n >= 128)
f2 = any((np.sign(X(n)["n1_rho"]-1) == np.sign(X(n)["rho"]-1)) and
         (abs(X(n)["n1_rho"]-1) >= 0.5*abs(X(n)["rho"]-1)) for n in AV)
f3 = any(RAW.get(str(n)) and RAW[str(n)].get("IS") and
         abs(RAW[str(n)]["IS"]["rho"] - X(n)["rho"]) > abs(X(n)["rho"] - 1) for n in AV)
f4 = (X(128)["W"] < 200) or (X(128, "OOS")["W"] < 200)
for k, v, d in [("P1", p1, f"XAU IS で ρ_R<1 が {sum(X(n)['rho']<1 for n in AV)}/{len(AV)}"),
                ("P2", p2 >= 4, f"OOS のほうが 1 に近い点数 = {p2}/{len(AV)}"),
                ("P3", p3, "N1 の ρ が全 n で 1±0.02"), ("P4", p4, "IS n=128 で 3 資産同符号"),
                ("P5", p5, "|ρ−1| が n について単調減少")]:
    say(f"- **{k} = {'HIT' if v else 'MISS'}** — {d}")
say("")
for k, v, d in [("F1", f1, "n≥128 で IS・OOS 両方 ρ_R≥1"), ("F2", f2, "N1 の乖離が観測の 50% 以上・同符号"),
                ("F3", f3, "生bar−圧縮 の差が観測の乖離より大"), ("F4", f4, "有効窓数 <200")]:
    say(f"- **{k} = {'FIRED' if v else 'not fired'}** — {d}")
verdict = "H117 = FALSE（反証条項 TRIGGERED）" if (f1 or f2 or f3 or f4) else "H117 = 反証条項は 1 つも発火せず"
say(f"\n**判定: {verdict}**")
R["prereg"] = dict(P1=bool(p1), P2=int(p2), P3=bool(p3), P4=bool(p4), P5=bool(p5),
                   F1=bool(f1), F2=bool(f2), F3=bool(f3), F4=bool(f4), verdict=verdict)

say(f"\n---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用。")
open(os.path.join(DATA, "c117_records_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c117_records_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
