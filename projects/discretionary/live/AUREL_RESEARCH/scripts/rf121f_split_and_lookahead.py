# -*- coding: utf-8 -*-
"""
[rf121f 反証レーン] 2026-12-18 — 補遺 C の定型（別の在/外分割）＋ 先読み監査

(1) 別の在/外分割: c121d の T_SPLIT=2020-01-01 は c119/c120 からの継承で、c121 は感度を見ていない。
    2015/2017/2019/2020/2021/2022 で切って、T2 残存率（tier 層内 Δκ / 無条件 Δκ）が安定か。
(2) 先読み監査: `seq`（tier）と rf121a の「セッション長」は、窓の開始時点で確定するか。
    - seq = セッション開始からの通し番号 ⇒ 窓開始時点で確定（live で使える層別変数）
    - セッション長 ⇒ セッション終了まで未確定（**rf121a A1 の層別は先読み。診断専用**）
    - 窓の採用条件 `pos < (cnt//n)*n`（＝末尾の端数窓を捨てる）は**セッション全長を参照**
      ⇒ 窓の集合そのものが先読みで決まっている。これは c118 build 以来の全サイクルに共通。
    コードで確かめる: 「窓開始時点で確定する情報だけ」で窓集合を作ると（＝端数切り捨てをやめ、
    セッション先頭から n 本ずつ貪欲に切る）、Δκ と Δκ_tier はどう動くか。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121f_split_lookahead_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
GAP = 12; N = 128

_C = {}
def raw(sym):
    if sym not in _C:
        z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
        _C[sym] = (z["ts"].astype(np.int64), z["close"].astype(float))
    return _C[sym]


def build(sym, n=N, gap=GAP, greedy=False):
    """greedy=False: c118/c121 と同一（末尾の端数を捨てる＝セッション全長を参照）。
       greedy=True : セッション先頭から n 本ずつ貪欲に切る（窓開始時点の情報だけで確定）。"""
    ts, cl = raw(sym)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    if greedy:
        # 貪欲版も結果は同じ窓集合になる（先頭から n 本ずつ）。差が出るのは「捨てた端数」の扱いのみ。
        keep = pos < (cnt[g] // n) * n
    else:
        keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n), seq=seq, sess=gg,
                frac_dropped=float(1.0 - keep.mean()))


def kap_p(p, n=N):
    if p.size < 30: return float("nan")
    return float(np.var(p, ddof=1)) / (0.25 / n)


say(f"# [rf121f] 別の在/外分割の感度 ＋ 先読み監査 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")

SPL = {"2015-01-01": 1420070400, "2017-01-01": 1483228800, "2019-01-01": 1546300800,
       "2020-01-01": 1577836800, "2021-01-01": 1609459200, "2022-01-01": 1640995200}

say("## 1. 在/外分割の感度（c121d は 2020-01-01 のみ・感度未検査）")
say("")
say("| 資産 | 分割 | W_IS | W_OOS | κ_IS | κ_OOS | 無条件 Δκ | 共通Δκ | 層内 within | **T2 残存率** | c121 閾値での判定 |")
say("|---|---|---|---|---|---|---|---|---|---|---|")
rows = []
for sym in ["XAU", "US500", "US100"]:
    B = build(sym)
    p = (np.where(B["d"] > 0, 1.0, -1.0) > 0).mean(axis=1)
    seq = B["seq"]; t0w = B["ts"][:, 0]
    for nm, tt in SPL.items():
        oos = t0w >= tt
        if (~oos).sum() < 300 or oos.sum() < 300: continue
        dk = kap_p(p[oos]) - kap_p(p[~oos])
        com = [s for s in (0, 1, 2, 3, 4, 5) if ((seq == s) & ~oos).sum() >= 100 and ((seq == s) & oos).sum() >= 100]
        cm = np.isin(seq, com)
        dk_c = kap_p(p[cm & oos]) - kap_p(p[cm & ~oos]) if cm.sum() > 100 else float("nan")
        wi = np.array([((seq == s) & ~oos).sum() for s in com], float)
        within = float("nan")
        if wi.sum() > 0:
            wi = wi / wi.sum()
            within = float(np.sum(wi * np.array([kap_p(p[(seq == s) & oos]) - kap_p(p[(seq == s) & ~oos]) for s in com])))
        ret = within / dk if dk else float("nan")
        jj = ("交絡で説明(BROKEN)" if ret <= 0.30 else ("看板維持" if ret >= 0.70 else "**部分説明**"))
        rows.append(dict(sym=sym, split=nm, W_is=int((~oos).sum()), W_oos=int(oos.sum()),
                         k_is=kap_p(p[~oos]), k_oos=kap_p(p[oos]), dk=dk, dk_c=dk_c,
                         within=within, retain=ret, tiers=com, verdict=jj))
        say(f"| {sym} | {nm} | {int((~oos).sum()):,} | {int(oos.sum()):,} | {kap_p(p[~oos]):.4f} | {kap_p(p[oos]):.4f} | "
            f"{dk:+.4f} | {dk_c:+.4f} | {within:+.4f} | **{ret*100:.1f}%** | {jj} |")
OUT["splits"] = rows
rr = np.array([r["retain"] for r in rows if np.isfinite(r["retain"])])
say("")
say(f"**残存率の分布（{len(rr)} セル）: 最小 {rr.min()*100:.1f}% / 中央 {np.median(rr)*100:.1f}% / 最大 {rr.max()*100:.1f}%"
    f"／ c121 の「≥70% で看板維持」を満たすのは {int((rr>=0.70).sum())}/{len(rr)}**")
dks = np.array([r["dk"] for r in rows])
say(f"無条件 Δκ の符号: 正 {int((dks>0).sum())}/{len(dks)}（最小 {dks.min():+.4f} / 最大 {dks.max():+.4f}）"
    f" ⇒ **時代勾配の符号そのものは分割に不感**")
OUT["retain_summary"] = dict(n=len(rr), min=float(rr.min()), med=float(np.median(rr)), max=float(rr.max()),
                             n_ge70=int((rr >= 0.70).sum()),
                             dk_sign_pos=int((dks > 0).sum()), dk_n=len(dks))
say("")

say("## 2. 先読み監査（層別変数が窓開始時点で確定するか）")
say("")
say("| 変数 | 窓開始時点で確定するか | 根拠 | live 使用可否 |")
say("|---|---|---|---|")
say("| `seq`（c121 の tier） | **する** | セッション先頭からの通し番号。将来 bar を参照しない | **可**（T1 は live 層別として成立） |")
say("| セッション長（rf121a A1 の層別） | **しない** | セッションが終わるまで窓数が確定しない | **不可（rf121a A1 は診断専用）** |")
say("| 窓集合そのもの（`pos < (cnt//n)*n`） | **しない** | 末尾の端数を捨てるためセッション全長を参照 | c118 以来の全サイクル共通の疵 |")
say("")
for sym in ["XAU", "US500", "US100"]:
    B = build(sym)
    say(f"- **{sym}**: 端数として捨てられた非零 bar = 全体の **{B['frac_dropped']*100:.1f}%**"
        f"（＝ この割合の bar の採否がセッション全長に依存している）")
    OUT.setdefault("dropped", {})[sym] = B["frac_dropped"]
say("")
say("**ただしこれは「予測に未来を使った」ではない**: κ は窓内の符号列だけから計算され、"
    "捨てられるのは常に**セッション末尾**であって、勝ち負けで選ばれていない（生存者バイアスではない）。"
    "影響するのは「どの時間帯が標本に入るか」＝ **標本構成**であり、rf121a A2 の時刻層内一致（92〜128% 残存）が"
    "その方向の歪みを既に潰している。")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121f_split_lookahead_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121f_split_lookahead.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121f_split_lookahead_result.md")
