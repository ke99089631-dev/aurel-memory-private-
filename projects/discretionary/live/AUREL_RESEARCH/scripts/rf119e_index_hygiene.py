# -*- coding: utf-8 -*-
"""
[rf119e 反証レーン] 2026-12-17 — c119 §4 の支持柱「3 資産で同方向（US500 +0.153 / US100 +0.169）」を、
DATA_MAP §（恒久警告・最重要）で本レーンが自分に出している警告で叩く:
  「指数 npz は 2020 年より前は日曜・夜間を配信していない。`Δ==0` 率は 2020-01-01 を境に 1.5 倍動く。
    本レーン標準の IS/OOS 分割は、指数については衛生境界と完全に一致している
    ⇒ 指数で IS/OOS 断層を見たら、まず flat 率で層別すること（backlog H117-A）。金は安定なので直撃を受けない。」
c119 はこの層別をせずに指数の時代勾配を「支持」として数えた。やるべきことは:
  E1 UTC 時別の配信カバレッジを時代別に出し、両時代に共通して存在する時間帯を特定
  E2 その共通時間帯に限って κ の IS/OOS 勾配を引き直す（金も同じ手術をして対照にする）
読取り専用・発注ゼロ・新規 scan ゼロ・書込は AUREL_RESEARCH 配下のみ。
出力: data/rf119e_index_hygiene_result.md / .json
"""
import os, json, time, calendar
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; T_SPLIT = 1577836800; N = 128


def kap(k, n):
    return float(np.var(k, ddof=1)) / (0.25 / n)


def raw(sym):
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    return ts[1:], np.diff(np.log(cl))


def windows(sym, n, hour_mask=None):
    """c119g と同じ窓割り。hour_mask を渡すと、零足除去の前にその時間帯の足だけを残す（＝衛生そろえ）。"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= GAP]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    live = ~zero
    if hour_mask is not None:
        hr = ((td // 3600) % 24).astype(int)
        live &= hour_mask[hr]
    idx = np.flatnonzero(live); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    return d[sel].reshape(W, n), td[sel].reshape(W, n)


say(f"# [rf119e] 指数の時代勾配は「衛生境界」か — DATA_MAP 恒久警告の適用 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

# ---------- E1 ----------
say("## E1. UTC 時別の配信カバレッジ（`Δ!=0` の足が何%あるか）を時代別に")
say("")
cov = {}
for sym in ("XAU", "US500", "US100"):
    td, d = raw(sym)
    hr = ((td // 3600) % 24).astype(int)
    o = td >= T_SPLIT
    a = np.array([float((d[(hr == h) & ~o] != 0).mean()) for h in range(24)])
    b = np.array([float((d[(hr == h) & o] != 0).mean()) for h in range(24)])
    cov[sym] = dict(IS=a.tolist(), OOS=b.tolist())
    say(f"**{sym}** 在 2010-19: " + " ".join(f"{v:.2f}" for v in a))
    say(f"**{sym}** 外 2020-26: " + " ".join(f"{v:.2f}" for v in b))
    say("")
say("（左から UTC 0 時〜23 時。`Δ!=0` 率 ＝ その時間帯に実質的な配信があったか）")
say("")
# 両時代で >=0.5 の時間帯（3 資産すべてで成立するもの）
good = np.ones(24, bool)
for sym in ("XAU", "US500", "US100"):
    good &= (np.array(cov[sym]["IS"]) >= 0.5) & (np.array(cov[sym]["OOS"]) >= 0.5)
say(f"**3 資産・両時代で `Δ!=0` 率 ≥ 0.5 を満たす UTC 時 = {np.flatnonzero(good).tolist()}"
    f"（{int(good.sum())} / 24 時間）**")
OUT["E1_coverage"] = cov; OUT["E1_good_hours"] = np.flatnonzero(good).tolist()
say("")

# ---------- E2 ----------
say("## E2. その共通時間帯だけで κ の時代勾配を引き直す（金も同じ手術＝対照）")
say("")
say("| 資産 | κ IS（無手術） | κ OOS（無手術） | Δ（無手術） | κ IS（衛生そろえ） | κ OOS（衛生そろえ） | Δ（衛生そろえ） | 勾配の残存 | W |")
say("|---|---|---|---|---|---|---|---|---|")
E2 = {}
for sym in ("XAU", "US500", "US100"):
    X0, T0 = windows(sym, N)
    k0 = (X0 > 0).mean(axis=1); o0 = T0[:, 0] >= T_SPLIT
    g0 = kap(k0[o0], N) - kap(k0[~o0], N)
    X1, T1 = windows(sym, N, hour_mask=good)
    k1 = (X1 > 0).mean(axis=1); o1 = T1[:, 0] >= T_SPLIT
    g1 = kap(k1[o1], N) - kap(k1[~o1], N)
    E2[sym] = dict(IS0=kap(k0[~o0], N), OOS0=kap(k0[o0], N), gap0=g0,
                   IS1=kap(k1[~o1], N), OOS1=kap(k1[o1], N), gap1=g1,
                   W0=int(len(k0)), W1=int(len(k1)), resid=100 * g1 / g0)
    a = E2[sym]
    say(f"| {sym} | {a['IS0']:.4f} | {a['OOS0']:.4f} | **{g0:+.4f}** | {a['IS1']:.4f} | {a['OOS1']:.4f} | "
        f"**{g1:+.4f}** | **{100*g1/g0:.1f}%** | {a['W0']:,} → {a['W1']:,} |")
OUT["E2"] = E2
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・読取り専用。")
open(os.path.join(DATA, "rf119e_index_hygiene_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf119e_index_hygiene.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf119e_index_hygiene_result.md")
