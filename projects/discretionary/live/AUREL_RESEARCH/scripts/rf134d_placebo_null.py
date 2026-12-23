# -*- coding: utf-8 -*-
"""
[rf134d] 2026-12-23 反証レーン — RF4 の拡張（事後・選択コスト未払いを明記）＋ 独立分割。

rf134c の RF4 は 5 ドローで「平均 −0.021」だったが **sd 0.152・1 ドローが +0.223** だった。
事前固定の BROKEN 条件を「平均」で書いたのは私の設計ミス（分散を見ない条件）。
ここでは**プラセボを 40 ドロー**に増やし、c134 の帰無（月次残差の置換）と**同じ役割の帰無**として
片側 p と 90/95 パーセンタイルを出す。これは**事後の追加**であり主判定の上書きには使わない
—— ただし「どちらの帰無が正しいか」は事前固定と無関係な実装事実なので、そこは論じる。

追加（課題文「別の在外分割」）: 198 か月を**重複しない 3 分割（66 か月 × 3）**にして A を測る。

関数の出典（方法論 448）:
  load / windows / Ntot = scripts/rf133_common.py L18-56（= c133c L28-51 とビット単位同一）
  ac / trend_ma / stat_resid_ac1 / null_ma13 / monthly = scripts/c134_monthly_state.py L58-117
出力: data/rf134d_placebo_null.json / .md
既存 npz のみ・新規 scan ゼロ・MT5 非接続・R 不使用・発注ゼロ。
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
sys.path.insert(0, HERE)
from rf133_common import load, windows, Ntot

T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)

MA = 13; MIN_W = 20; B_PERM = 40; N_WIN = 128; B_NULL = 2000
CLAIM = 0.232; T2020 = 1577836800
DRAWS = 40
RES = {}


def ac(v, k=1):
    v = np.asarray(v, float)
    if len(v) < k + 8: return np.nan
    a, b = v[:-k], v[k:]
    if a.std() == 0 or b.std() == 0: return np.nan
    return float(((a - a.mean()) * (b - b.mean())).mean() / (a.std() * b.std()))


def trend_ma(ser, w=MA):
    n = len(ser); h = w // 2; out = np.empty(n)
    for i in range(n):
        lo, hi = max(0, i - h), min(n, i + h + 1)
        out[i] = ser[lo:hi].mean()
    return out


def stat_resid_ac1(ser):
    return ac(ser - trend_ma(ser), 1)


def null_ma13(ser, B=B_NULL, seed=7771):
    rg = np.random.default_rng(seed)
    tr = trend_ma(ser); res = ser - tr
    out = np.empty(B)
    for b in range(B):
        sur = tr + rg.permutation(res)
        out[b] = ac(sur - trend_ma(sur), 1)
    return out


def monthly_mean(delta, mo, mask, min_w=MIN_W):
    um = np.unique(mo[mask]); ser = []; keys = []
    for k in um:
        s = mask & (mo == k)
        if int(s.sum()) >= min_w:
            ser.append(float(delta[s].mean())); keys.append(int(k))
    return np.asarray(ser), np.asarray(keys)


def p_right(obs, nl):
    nl = np.asarray(nl, float); nl = nl[~np.isnan(nl)]
    return float((1 + (nl >= obs).sum()) / (len(nl) + 1))


say("# [rf134d] プラセボ帰無 40 ドロー（**事後**）＋ 重複しない 3 分割 — " + time.strftime('%Y-%m-%d %H:%M'))
say("")
say("標的: c134 §6 `XAU OOS 2020-2026H1 A=+0.232`。**本スクリプトは事後の追加**（事前固定 RF4 の条件は rf134c で既に判定済み・不発火）。")
say("")

D = load("XAU"); w = windows(D, n=N_WIN)
X = w["X"]; mo = np.asarray(w["t0"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
m_oos = (w["t0"] >= T2020); m_is = ~m_oos; m_all = np.ones(len(w["t0"]), bool)
say(f"- 窓 {w['W']:,} 本（c134 と同一構成）/ 在 {int(m_is.sum()):,} ・外 {int(m_oos.sum()):,}")
say("")


def one_delta(X0, rg, B=B_PERM):
    acc = np.zeros(X0.shape[0])
    for _ in range(B):
        P = rg.random(X0.shape).argsort(axis=1)
        acc += Ntot(np.take_along_axis(X0, P, axis=1))
    return Ntot(X0) - acc / B


# ---------- 実データ（基準） ----------
rg0 = np.random.default_rng(20261223)
d_real = one_delta(X, rg0)
s_oos, k_oos = monthly_mean(d_real, mo, m_oos)
s_is, k_is = monthly_mean(d_real, mo, m_is)
s_all, k_all = monthly_mean(d_real, mo, m_all)
A_oos = stat_resid_ac1(s_oos); A_is = stat_resid_ac1(s_is)
say(f"- 実データ: 外 `A` = **{A_oos:+.3f}**（{len(s_oos)} か月）/ 在 `A` = **{A_is:+.3f}**（{len(s_is)} か月）")
say("")

# ---------- プラセボ 40 ドロー ----------
say(f"## プラセボ帰無（{DRAWS} ドロー）— 観測側 = 窓内置換 1 ドロー。順序情報が構成的にゼロ、他は全同一")
say("")
PL_oos = []; PL_is = []; pl66 = {0: [], 1: [], 2: []}
for k in range(DRAWS):
    rg = np.random.default_rng(31400 + k)
    X0 = np.take_along_axis(X, rg.random(X.shape).argsort(axis=1), axis=1)
    d_pl = one_delta(X0, rg)
    sp, _ = monthly_mean(d_pl, mo, m_oos); PL_oos.append(stat_resid_ac1(sp))
    si, _ = monthly_mean(d_pl, mo, m_is); PL_is.append(stat_resid_ac1(si))
    sa, _ = monthly_mean(d_pl, mo, m_all)                 # 3 分割用（同じドローを再利用）
    for j in range(3):
        pl66[j].append(stat_resid_ac1(sa[j * 66:(j + 1) * 66]))
po = np.array(PL_oos, float); pi = np.array(PL_is, float)
nl_perm = null_ma13(s_oos)

say("| 帰無の種類 | n | 平均 | sd | p90 | **p95** | p99 | max | **片側 p(+0.232)** |")
say("|---|---|---|---|---|---|---|---|---|")
say(f"| c134 原型: 月次残差の置換 | {B_NULL} | {nl_perm.mean():+.4f} | {nl_perm.std(ddof=1):.4f} | "
    f"{np.percentile(nl_perm,90):+.3f} | **{np.percentile(nl_perm,95):+.3f}** | {np.percentile(nl_perm,99):+.3f} | "
    f"{nl_perm.max():+.3f} | **{p_right(CLAIM, nl_perm):.4f}** |")
say(f"| **プラセボ: 全パイプライン** | {DRAWS} | {po.mean():+.4f} | **{po.std(ddof=1):.4f}** | "
    f"{np.percentile(po,90):+.3f} | **{np.percentile(po,95):+.3f}** | {np.percentile(po,99):+.3f} | "
    f"{po.max():+.3f} | **{p_right(CLAIM, po):.4f}** |")
say("")
say(f"- プラセボ sd / 置換帰無 sd = **{po.std(ddof=1)/nl_perm.std(ddof=1):.2f} 倍**")
say(f"- プラセボが `A >= +0.232` を出した回数: **{int((po>=CLAIM).sum())} / {DRAWS}**")
say(f"- 在マスクのプラセボ: 平均 {pi.mean():+.4f} / sd {pi.std(ddof=1):.4f} / p95 {np.percentile(pi,95):+.3f} "
    f"（実データ 在 +{A_is:.3f} の片側 p = {p_right(A_is, pi):.3f}）")
RES["placebo"] = dict(draws=DRAWS,
                      oos=dict(vals=[float(x) for x in po], mean=float(po.mean()), sd=float(po.std(ddof=1)),
                               p90=float(np.percentile(po, 90)), p95=float(np.percentile(po, 95)),
                               p99=float(np.percentile(po, 99)), max=float(po.max()),
                               p_claim=p_right(CLAIM, po), n_ge=int((po >= CLAIM).sum())),
                      is_=dict(vals=[float(x) for x in pi], mean=float(pi.mean()), sd=float(pi.std(ddof=1)),
                               p95=float(np.percentile(pi, 95)), p_obs=p_right(A_is, pi)),
                      perm_null=dict(mean=float(nl_perm.mean()), sd=float(nl_perm.std(ddof=1)),
                                     p95=float(np.percentile(nl_perm, 95)), p_claim=p_right(CLAIM, nl_perm)),
                      sd_ratio=float(po.std(ddof=1) / nl_perm.std(ddof=1)))
say("")

# ---------- 重複しない 3 分割 ----------
say("## 別の在外分割（課題文）— 198 か月を**重複しない 3 分割**（66 か月 × 3）")
say("")
say("| 区間 | 月 | 生 ac1 | **`A`** | プラセボ p95(同月数) | 帯外? |")
say("|---|---|---|---|---|---|")
THIRDS = []   # プラセボ帯（66 か月）は上の同じ 40 ドローから再利用（pl66）
for j in range(3):
    seg = s_all[j * 66:(j + 1) * 66]; kk = k_all[j * 66:(j + 1) * 66]
    lab = f"{1970+kk[0]//12}-{kk[0]%12+1:02d} .. {1970+kk[-1]//12}-{kk[-1]%12+1:02d}"
    arr = np.array(pl66[j], float); q95 = float(np.percentile(arr, 95))
    A = stat_resid_ac1(seg)
    THIRDS.append(dict(seg=lab, months=len(seg), raw=float(ac(seg, 1)), A=float(A),
                       placebo_p95=q95, outside=bool(A > q95), placebo_p=p_right(A, arr)))
    say(f"| {lab} | {len(seg)} | {ac(seg,1):+.3f} | **{A:+.3f}** | {q95:+.3f} | {'YES' if A>q95 else 'no'} |")
RES["thirds"] = THIRDS
say("")
say("- 3 分割は**重複ゼロ**＝ ローリング窓（RF3）と違い独立。プラセボ帯も同じ月数・同じ分割で作った。")
say("")

say(f"---\n経過 {time.time()-T0:.1f}s / 発注ゼロ・MT5 非接続・既存 npz のみ・新規 scan ゼロ・R 不使用。")
open(os.path.join(DATA, "rf134d_placebo_null.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(RES, open(os.path.join(DATA, "rf134d_placebo_null.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
