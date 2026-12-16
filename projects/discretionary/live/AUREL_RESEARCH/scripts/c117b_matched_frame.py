# -*- coding: utf-8 -*-
"""
[c117b 研究レーン] 2026-12-17 — c117 の最重大反証を自分で測りに行く
(1) 正しい帰無は N0（理論）ではなく N1（符号ランダム化＝分散 path 保存）だった（P3 MISS）。
    obs/N1 の比に書き換える。
(2) c117 §2b が出した標本枠の時代差（セッションあたり有効手の ≥512 份 0.178 → 0.000）が
    IS/OOS 断層の正体ではないかを、**セッション長を揃えた対照**で切る。
既存キャッシュの読みのみ。発注なし。R 不使用（補遺 D2）。
出力: data/c117b_matched_frame_result.md / .json
"""
import os, json, time, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
R = {}; rng = np.random.default_rng(11701)

GAP = 12; T_SPLIT = 1577836800
ASSETS = {"XAU": "XAU_m5_close.npz", "US500": "US500_m5_close.npz", "US100": "US100_m5_close.npz"}
NS = [64, 128]
BAND = (200, 400)          # OOS の中央値 275 を含む帯。IS/OOS 双方に同じ帯を当てる（S3）

def sa_records(n):
    k = np.arange(1, n + 1, dtype=float)
    lp = np.vectorize(math.lgamma)(2*k+1) - 2*np.vectorize(math.lgamma)(k+1) - 2*k*math.log(2.0)
    return float(np.exp(lp).sum())
TH = {n: sa_records(n) for n in NS}

def rec_count(X):
    S = np.cumsum(X, axis=1); A = np.maximum.accumulate(S, axis=1)
    prev = np.empty_like(S); prev[:, 0] = 0.0; prev[:, 1:] = A[:, :-1]
    np.maximum(prev, 0.0, out=prev)
    return (S > prev).sum(axis=1)

say(f"# [c117b] 正しい帰無 (N1) への書き換え ＋ セッション長を揃えた対照 — {time.strftime('%Y-%m-%d %H:%M')}")
say("c117 の自己反証。事前固定 `data/c117_prereg.md` の (S3)「IS と OOS に同じ衛生規則」を枠にも当てる。")
say("")

D = {}
for a, f in ASSETS.items():
    z = np.load(os.path.join(MAC, f))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    fl = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(fl) != 0)
    rs, re = e[0::2], e[1::2]; brk = rs[(re - rs) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1]+1)
    first_t = np.full(len(cnt), -1, dtype=np.int64)
    uq, po = np.unique(g, return_index=True); first_t[uq] = td[idx[po]]
    D[a] = dict(d=d, td=td, idx=idx, g=g, cnt=cnt, first_t=first_t)
say(f"- ロード {time.time()-t0:.1f}s")

def wins(a, n, band=None):
    P = D[a]; idx, g, cnt = P["idx"], P["g"], P["cnt"]
    if band is not None:
        keep0 = (cnt[g] >= band[0]) & (cnt[g] <= band[1])
        idx, g = idx[keep0], g[keep0]
    c2 = np.bincount(g, minlength=len(cnt))
    first = np.concatenate(([0], np.cumsum(c2)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (c2[g] // n) * n
    sel = idx[keep]
    if len(sel) < n: return None
    W = len(sel)//n
    return dict(X=P["d"][sel].reshape(W, n), t0=P["td"][sel].reshape(W, n)[:, 0])

def meas(a, n, band, B=20):
    w = wins(a, n, band)
    if w is None: return {}
    X = w["X"]; out = {}
    for k, mk in [("IS", w["t0"] < T_SPLIT), ("OOS", w["t0"] >= T_SPLIT)]:
        if mk.sum() < 100: continue
        Xm = X[mk]; obs = rec_count(Xm).mean(); absX = np.abs(Xm)
        n1 = np.empty(B)
        for b in range(B):
            n1[b] = rec_count(absX * (rng.integers(0, 2, Xm.shape)*2 - 1)).mean()
        # 年ブロック bootstrap（obs/N1 の比に対して。N1 は窓ごとの平均で割る）
        v = rec_count(Xm).astype(float); yr = (w["t0"][mk] // 31557600) + 1970
        uy = np.unique(yr); parts = {y: v[yr == y] for y in uy}; bs = np.empty(400)
        for b in range(400):
            pick = rng.choice(uy, size=len(uy), replace=True)
            bs[b] = np.concatenate([parts[y] for y in pick]).mean()
        out[k] = dict(W=int(mk.sum()), rho=float(obs/TH[n]), n1=float(n1.mean()/TH[n]),
                      ratio=float(obs/n1.mean()), n1_sd=float(n1.std()/TH[n]),
                      r_lo=float(np.percentile(bs, 5)/n1.mean()), r_hi=float(np.percentile(bs, 95)/n1.mean()))
    return out

say("## 1. 正しい帰無 N1（分散 path を保存して符号だけ壊す）で測り直した記録比 `obs/N1`")
say("c117 の P3 は MISS だった ⇒ 理論値 N0 は実データの帰無として不適格（ボラのクラスタリングが記録を動かす）。")
say("")
say("| 資産 | n | 窓 | 時代 | ρ_R=obs/N0 | N1/N0 | **obs/N1** | 90%CI(年ブロック) |")
say("|---|---|---|---|---|---|---|---|")
FULL = {}
for a in ASSETS:
    for n in NS:
        m = meas(a, n, None); FULL[f"{a}|{n}"] = m
        for k, o in m.items():
            say(f"| {a} | {n} | {o['W']:,} | {k} | {o['rho']:.4f} | {o['n1']:.4f} ±{o['n1_sd']:.4f} | "
                f"**{o['ratio']:.4f}** | [{o['r_lo']:.4f}, {o['r_hi']:.4f}] |")
R["full"] = FULL
say("")

say(f"## 2. 標本枠を揃えた対照 — セッションの有効手が {BAND[0]}〜{BAND[1]} の窓だけ（IS・OOS 同じ帯）")
say("c117 §2b: `≥512 の割合` は XAU で IS 0.178 → OOS **0.000**・US500 で 0.049 → **0.000**。")
say("枠が時代で違うなら IS/OOS 断層は市場でなく**標本枠**の差になる。同じ帯に揃えて断層が残るかを見る。")
say("")
say("| 資産 | n | 時代 | 窓 | ρ_R=obs/N0 | **obs/N1** | 90%CI | 全体との差 (obs/N1) |")
say("|---|---|---|---|---|---|---|---|")
BANDR = {}
for a in ASSETS:
    for n in NS:
        m = meas(a, n, BAND); BANDR[f"{a}|{n}"] = m
        for k, o in m.items():
            base = FULL[f"{a}|{n}"].get(k, {}).get("ratio")
            dlt = f"{o['ratio']-base:+.4f}" if base else "—"
            say(f"| {a} | {n} | {k} | {o['W']:,} | {o['rho']:.4f} | **{o['ratio']:.4f}** | "
                f"[{o['r_lo']:.4f}, {o['r_hi']:.4f}] | {dlt} |")
R["band"] = BANDR
say("")

say("## 3. 断層の大きさ（obs/N1 の OOS − IS）が枠を揃えても残るか")
say("| 資産 | n | 全体 Δ(OOS−IS) | 枠を揃えた Δ(OOS−IS) | 生存率 |")
say("|---|---|---|---|---|")
SURV = {}
for a in ASSETS:
    for n in NS:
        f_, b_ = FULL[f"{a}|{n}"], BANDR[f"{a}|{n}"]
        if not ({"IS","OOS"} <= set(f_)) or not ({"IS","OOS"} <= set(b_)): continue
        df = f_["OOS"]["ratio"] - f_["IS"]["ratio"]; db = b_["OOS"]["ratio"] - b_["IS"]["ratio"]
        SURV[f"{a}|{n}"] = dict(full=df, band=db, surv=db/df if df else None)
        say(f"| {a} | {n} | {df:+.4f} | {db:+.4f} | {db/df:.2f}× |" if df else f"| {a} | {n} | 0 | {db:+.4f} | — |")
R["surv"] = SURV
say("")
say(f"---\n経過 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・既存キャッシュの読みのみ・R 不使用。")
open(os.path.join(DATA, "c117b_matched_frame_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(R, open(os.path.join(DATA, "c117b_matched_frame_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
