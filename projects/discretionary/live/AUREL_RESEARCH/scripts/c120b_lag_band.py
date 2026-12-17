# -*- coding: utf-8 -*-
"""
[c120b 研究レーン] 2026-12-17 — c120 の「excess は多ラグ」を**ラグ帯に分解**して、
時代勾配 Δκ(OOS−IS) がどの帯（h=1 / 2-8 / 9-32 / 33-127）に乗っているかを特定する。
これは c120 §5 の自分への最重大反証（「excess は新次元ではなく同じ自己相関関数の h≥2 を読んだだけ」）の
具体化でもある。帯ごとの寄与を iid プラセボの帯寄与（既知の揺れ）と並べる。
既存キャッシュの読みのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用。
出力: data/c120b_lag_band_result.md / .json
"""
import os, json, time, calendar
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
spec = importlib.util.spec_from_file_location("c120", os.path.join(HERE, "c120_lag_profile.py"))
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202218)
GAP = 12; T_SPLIT = 1577836800
YB = np.array([calendar.timegm((y, 1, 1, 0, 0, 0)) for y in range(2008, 2031)])
BANDS = [(1, 1), (2, 8), (9, 32), (33, 127)]


def build(sym, N):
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


def rho_profile(S):
    W, n = S.shape
    C = S - S.mean(); den = float((C * C).mean())
    r = np.empty(n); r[0] = 1.0
    for h in range(1, n):
        r[h] = float((C[:, :n - h] * C[:, h:]).mean()) / den
    return r, den


def band_contrib(r, den, n):
    """各帯の κ への寄与 = den·2Σ_{h∈band}(1−h/n)ρ_h"""
    out = {}
    for a, b in BANDS:
        h = np.arange(a, min(b, n - 1) + 1)
        out[f"{a}-{b}"] = den * 2.0 * float(np.sum((1.0 - h / n) * r[a:min(b, n - 1) + 1]))
    return out


say(f"# [c120b] 時代勾配はラグ空間のどこに乗っているか — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("κ = den·[1 + 2Σ(1−h/n)ρ_h] を帯に分解（den = Var(s) ≈ 1）。寄与は負ほど κ を 1 から押し下げる。")
say("")

X, T = build("XAU", 128); n = 128
S = np.where(X > 0, 1.0, -1.0)
oos = T[:, 0] >= T_SPLIT
sets = {"ALL": S, "IS(<2020)": S[~oos], "OOS(2020+)": S[oos]}
rows = {}
for lab, Ss in sets.items():
    r, den = rho_profile(Ss)
    rows[lab] = dict(den=den, bands=band_contrib(r, den, n), kappa=float(np.var((Ss > 0).mean(axis=1), ddof=1)) / (0.25 / n))

say("## 1. XAU n=128 — 帯別の κ 寄与")
say("")
say("| 窓集合 | den(1+…) 基底 | h=1 | h=2-8 | h=9-32 | h=33-127 | 合計寄与 | κ |")
say("|---|---|---|---|---|---|---|---|")
for lab, v in rows.items():
    b = v["bands"]; tot = sum(b.values())
    say(f"| {lab} | {v['den']:.5f} | {b['1-1']:+.4f} | {b['2-8']:+.4f} | {b['9-32']:+.4f} | {b['33-127']:+.4f} | "
        f"{tot:+.4f} | {v['kappa']:.4f} |")
say("")
d_b = {k: rows["OOS(2020+)"]["bands"][k] - rows["IS(<2020)"]["bands"][k] for k in rows["ALL"]["bands"]}
dk = rows["OOS(2020+)"]["kappa"] - rows["IS(<2020)"]["kappa"]
d_den = rows["OOS(2020+)"]["den"] - rows["IS(<2020)"]["den"]
say("## 2. ★時代勾配 Δκ(OOS−IS) のラグ帯への帰属")
say("")
say("| 成分 | Δ寄与 | Δκ に占める割合 |")
say("|---|---|---|")
for k2 in ["1-1", "2-8", "9-32", "33-127"]:
    say(f"| h={k2} | {d_b[k2]:+.4f} | {d_b[k2]/dk*100:+.1f}% |")
say(f"| den(≈ドリフト) | {d_den:+.4f} | {d_den/dk*100:+.1f}% |")
say(f"| **合計** | **{sum(d_b.values())+d_den:+.4f}** | — |")
say(f"| 実測 Δκ | **{dk:+.4f}** | 100% |")
say("")
OUT["xau128"] = dict(rows={k: dict(den=v["den"], bands=v["bands"], kappa=v["kappa"]) for k, v in rows.items()},
                     delta_bands=d_b, delta_den=d_den, delta_kappa=dk)

# ---- プラセボ: iid 符号で同じ W・n の帯寄与の揺れ ----
say("## 3. プラセボ（iid 公平コイン・同じ W/n を 30 本）— 帯寄与の揺れ")
say("")
pl = {f"{a}-{b}": [] for a, b in BANDS}
W_is = int((~oos).sum())
for _ in range(30):
    Sp = np.where(rng.random((W_is, n)) < 0.5, 1.0, -1.0)
    r, den = rho_profile(Sp)
    bc = band_contrib(r, den, n)
    for k2 in pl: pl[k2].append(bc[k2])
say("| 帯 | プラセボ平均 | プラセボ sd | 実測 IS | 実測 IS / sd |")
say("|---|---|---|---|---|")
for k2 in ["1-1", "2-8", "9-32", "33-127"]:
    a_ = float(np.mean(pl[k2])); s_ = float(np.std(pl[k2], ddof=1))
    o_ = rows["IS(<2020)"]["bands"][k2]
    say(f"| h={k2} | {a_:+.5f} | {s_:.5f} | {o_:+.4f} | {(o_-a_)/s_:+.1f} |")
OUT["placebo"] = {k2: dict(mean=float(np.mean(v)), sd=float(np.std(v, ddof=1))) for k2, v in pl.items()}
say("")

# ---- 他資産でも同じ帯構造か ----
say("## 4. 他資産 n=128 — 帯別寄与（IS / OOS）")
say("")
say("| 資産 | 窓集合 | h=1 | h=2-8 | h=9-32 | h=33-127 | κ |")
say("|---|---|---|---|---|---|---|")
OUT["others"] = {}
for sym in ["US500", "US100"]:
    Xg, Tg = build(sym, 128)
    Sg = np.where(Xg > 0, 1.0, -1.0)
    og = Tg[:, 0] >= T_SPLIT
    OUT["others"][sym] = {}
    for lab, Ss in [("IS", Sg[~og]), ("OOS", Sg[og])]:
        r, den = rho_profile(Ss)
        b = band_contrib(r, den, 128)
        kk = float(np.var((Ss > 0).mean(axis=1), ddof=1)) / (0.25 / 128)
        OUT["others"][sym][lab] = dict(bands=b, kappa=kk, den=den)
        say(f"| {sym} | {lab} | {b['1-1']:+.4f} | {b['2-8']:+.4f} | {b['9-32']:+.4f} | {b['33-127']:+.4f} | {kk:.4f} |")
say("")
say("| 資産 | Δh=1 | Δh=2-8 | Δh=9-32 | Δh=33-127 | Δκ |")
say("|---|---|---|---|---|---|")
for sym in ["US500", "US100"]:
    a = OUT["others"][sym]["IS"]["bands"]; b = OUT["others"][sym]["OOS"]["bands"]
    dkk = OUT["others"][sym]["OOS"]["kappa"] - OUT["others"][sym]["IS"]["kappa"]
    say(f"| {sym} | {b['1-1']-a['1-1']:+.4f} | {b['2-8']-a['2-8']:+.4f} | {b['9-32']-a['9-32']:+.4f} | "
        f"{b['33-127']-a['33-127']:+.4f} | {dkk:+.4f} |")
say(f"| XAU | {d_b['1-1']:+.4f} | {d_b['2-8']:+.4f} | {d_b['9-32']:+.4f} | {d_b['33-127']:+.4f} | {dk:+.4f} |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "c120b_lag_band_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c120b_lag_band.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c120b_lag_band_result.md")
