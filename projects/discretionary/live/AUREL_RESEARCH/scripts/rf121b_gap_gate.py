# -*- coding: utf-8 -*-
"""
[rf121b 反証レーン] 2026-12-18 — A3: ★H121-E（c121 が自分に課して未実施のまま T1 を採択した関門）
事前固定 = data/rf121_prereg.md。

c121 §9: 「新規・採択（道具）: セッション内 tier（seq）による層別。**ただし効果量の主張に使う前に
H121-E（GAP 感度）を通すこと。**」 ⇒ 通していない。本レーンが代わりに通す。

GAP ∈ {6, 12, 24} × N ∈ {64, 128} × 資産 {XAU, US500, US100} = 18 セル。
印字: tier 本数 / OOS のセッション窓数構成 / κ(seq0), κ(seq1) / Δκ_tier / 共通サポート率 / T2 残存率。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121b_gap_gate_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
T_SPLIT = 1577836800

_CACHE = {}
def raw(sym):
    if sym not in _CACHE:
        z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
        _CACHE[sym] = (z["ts"].astype(np.int64), z["close"].astype(float))
    return _CACHE[sym]


def build(sym, n, gap):
    ts, cl = raw(sym)
    d = np.diff(np.log(cl)); td = ts[1:]; zero = (d == 0.0)
    f = np.concatenate(([0], zero.astype(np.int8), [0])); e = np.flatnonzero(np.diff(f) != 0)
    rs_, re_ = e[0::2], e[1::2]; brk = rs_[(re_ - rs_) >= gap]
    grp = np.searchsorted(brk, np.arange(len(d)), side="right")
    idx = np.flatnonzero(~zero); g = grp[idx]
    cnt = np.bincount(g, minlength=grp[-1] + 1)
    first = np.concatenate(([0], np.cumsum(cnt)))[g]
    pos = np.arange(len(idx)) - first
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n), seq=seq, sess=gg, n=n)


def kap(S):
    if S.shape[0] < 30: return float("nan")
    return float(np.var((S > 0).mean(axis=1), ddof=1)) / (0.25 / S.shape[1])


say(f"# [rf121b] A3 = H121-E（GAP 感度の関門）— c121 が未実施のまま T1 を採択した検査 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf121_prereg.md` A3。**合否は固定済み: (1) Δκ_tier の符号が ≥15/18 一致, "
    "(2) 大きさが GAP=12 値の 0.5〜1.5 倍が ≥12/18, (3) 「OOS はセッションあたり 2 窓」が GAP=6/24 でも成立。**")
say("")
say("| 資産 | N | GAP | W | tier本数(≥100) | OOS 2窓セッション率 | OOS 窓/セッション中央 | κ(seq0) | κ(seq1) | **Δκ_tier** | 共通サポート IS率 | 無条件Δκ | 共通Δκ | **T2 残存率** |")
say("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")

rows = []
for sym in ["XAU", "US500", "US100"]:
    for n in [128, 64]:
        for gap in [6, 12, 24]:
            B = build(sym, n, gap)
            if B["W"] < 300:
                rows.append(dict(sym=sym, n=n, gap=gap, W=int(B["W"]), skip=True)); continue
            S = np.where(B["d"] > 0, 1.0, -1.0)
            seq = B["seq"]; sess = B["sess"]; oos = B["ts"][:, 0] >= T_SPLIT
            uniq, inv, cnts = np.unique(sess, return_inverse=True, return_counts=True)
            slen = cnts[inv]
            # OOS のセッション窓数構成
            so = slen[oos]
            ses_oos_len = cnts[np.unique(inv[oos])]
            frac2 = float((ses_oos_len == 2).mean()) if ses_oos_len.size else float("nan")
            med_len = float(np.median(ses_oos_len)) if ses_oos_len.size else float("nan")
            tiers = [s for s in sorted(set(seq.tolist())) if (seq == s).sum() >= 100]
            k0 = kap(S[seq == 0]); k1 = kap(S[seq == 1]) if 1 in tiers else float("nan")
            dkt = k1 - k0
            k_is, k_oo = kap(S[~oos]), kap(S[oos]); dk = k_oo - k_is
            # 共通サポート（両時代 100 本以上の tier）＋ Oaxaca within（c121d と同じ手順）
            com = [s for s in tiers if ((seq == s) & ~oos).sum() >= 100 and ((seq == s) & oos).sum() >= 100]
            cm = np.isin(seq, com)
            dk_c = kap(S[cm & oos]) - kap(S[cm & ~oos]) if cm.sum() > 60 else float("nan")
            wi = np.array([((seq == s) & ~oos).sum() for s in com], float)
            if wi.sum() > 0:
                wi = wi / wi.sum()
                within = float(np.sum(wi * np.array([kap(S[(seq == s) & oos]) - kap(S[(seq == s) & ~oos]) for s in com])))
            else:
                within = float("nan")
            ret = within / dk if dk else float("nan")
            share_is_c = float((cm & ~oos).sum() / max((~oos).sum(), 1))
            rows.append(dict(sym=sym, n=n, gap=gap, W=int(B["W"]), ntier=len(tiers), frac2=frac2,
                             med_len=med_len, k0=k0, k1=k1, dkt=dkt, dk=dk, dk_c=dk_c,
                             within=within, retain=ret, share_is_c=share_is_c, tiers=com, skip=False))
            say(f"| {sym} | {n} | {gap} | {B['W']:,} | {len(tiers)} | {frac2*100:.1f}% | {med_len:.0f} | "
                f"{k0:.4f} | {'—' if not np.isfinite(k1) else f'{k1:.4f}'} | "
                f"**{'—' if not np.isfinite(dkt) else f'{dkt:+.4f}'}** | {share_is_c*100:.1f}% | "
                f"{dk:+.4f} | {'—' if not np.isfinite(dk_c) else f'{dk_c:+.4f}'} | "
                f"**{'—' if not np.isfinite(ret) else f'{ret*100:.1f}%'}** |")
OUT["rows"] = rows
say("")

# ===== 事前固定の採点 =====
base = {(r["sym"], r["n"]): r for r in rows if not r.get("skip") and r["gap"] == 12}
sign_ok = 0; mag_ok = 0; tot = 0
detail = []
for r in rows:
    if r.get("skip") or not np.isfinite(r.get("dkt", np.nan)): continue
    b = base.get((r["sym"], r["n"]))
    if b is None or not np.isfinite(b["dkt"]): continue
    tot += 1
    s_ok = (r["dkt"] > 0)
    ratio = r["dkt"] / b["dkt"] if b["dkt"] else float("nan")
    m_ok = 0.5 <= ratio <= 1.5
    sign_ok += int(s_ok); mag_ok += int(m_ok)
    detail.append(dict(sym=r["sym"], n=r["n"], gap=r["gap"], dkt=r["dkt"], ratio=ratio,
                       sign_ok=bool(s_ok), mag_ok=bool(m_ok)))
say(f"**条件 1（Δκ_tier > 0 ＝ seq1 の方が κ 高い）: {sign_ok}/{tot}** （合格 ≥15/18）")
say(f"**条件 2（GAP=12 同 N の値の 0.5〜1.5 倍）: {mag_ok}/{tot}** （合格 ≥12/18）")
say("")
say("| 資産 | N | GAP | Δκ_tier | 同 N・GAP=12 比 | 符号 | 大きさ |")
say("|---|---|---|---|---|---|---|")
for d in detail:
    say(f"| {d['sym']} | {d['n']} | {d['gap']} | {d['dkt']:+.4f} | {d['ratio']:.2f}x | "
        f"{'OK' if d['sign_ok'] else '**NG**'} | {'OK' if d['mag_ok'] else '**NG**'} |")
say("")
c3 = [r for r in rows if not r.get("skip") and r["n"] == 128]
say("**条件 3（N=128 で「OOS はセッションあたり 2 窓」が GAP=6/24 でも成立するか）**")
say("")
say("| 資産 | GAP=6 の OOS 2窓率 | GAP=12 | GAP=24 |")
say("|---|---|---|---|")
c3_ok = 0; c3_tot = 0
for sym in ["XAU", "US500", "US100"]:
    v = {r["gap"]: r["frac2"] for r in c3 if r["sym"] == sym}
    say(f"| {sym} | {v.get(6, float('nan'))*100:.1f}% | {v.get(12, float('nan'))*100:.1f}% | {v.get(24, float('nan'))*100:.1f}% |")
    for g in (6, 24):
        c3_tot += 1
        if np.isfinite(v.get(g, np.nan)) and v[g] >= 0.70: c3_ok += 1
say("")
say(f"**条件 3: 2 窓率 ≥70% を満たすのは {c3_ok}/{c3_tot}**")
gate = (sign_ok >= 15) and (mag_ok >= 12) and (c3_ok == c3_tot)
say("")
say(f"## ★関門（H121-E）の判定 = **{'通過（T1 は道具として使える）' if gate else '不通過（T1 は GAP=12 固有・効果量の主張に使えない）'}**")
OUT["gate"] = dict(sign_ok=sign_ok, mag_ok=mag_ok, tot=tot, c3_ok=c3_ok, c3_tot=c3_tot, pass_=bool(gate),
                   detail=detail)
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121b_gap_gate_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121b_gap_gate.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121b_gap_gate_result.md")
