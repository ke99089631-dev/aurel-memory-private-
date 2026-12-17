# -*- coding: utf-8 -*-
"""
[rf121a 反証レーン] 2026-12-18 — A1 / A2 / A6
事前固定 = data/rf121_prereg.md（本スクリプトより先に保存済み）。

標的 = c121 の T2「κ の時代勾配は tier 交絡で説明されない（残存 85.6%）」と、
その土台である T3「共通サポート（seq2-10 を落とす）」。

主張: c121 の共通サポートは **tier** で揃えたが **セッション長** で揃えていない。
OOS はほぼ全セッションが 2 窓、IS は 1〜11 窓。したがって IS の seq0 は
「2 窓セッションの 1 本目」と「11 窓セッションの 1 本目」の混合であり、
seq2-10 を落としても母集団は一致しない。

読取りと分析のみ。既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / 本番ファイル無変更。
出力: data/rf121a_session_length_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(20261218)
GAP = 12; N = 128; T_SPLIT = 1577836800   # 2020-01-01（c119/c120/c121d と同一）


def build(sym, n=N, gap=GAP):
    """c121d の build() と 1 bit 同一 + セッション id（gg）を返す。"""
    z = np.load(os.path.join(MAC, f"{sym}_m5_close.npz"))
    ts = z["ts"].astype(np.int64); cl = z["close"].astype(float)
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


def boot_ci(S, B=800, q=(5, 95)):
    if S.shape[0] < 30: return (float("nan"), float("nan"))
    W = S.shape[0]
    v = np.array([kap(S[rng.integers(0, W, W)]) for _ in range(B)])
    return float(np.percentile(v, q[0])), float(np.percentile(v, q[1]))


say(f"# [rf121a] A1 セッション長の共通サポート / A2 時刻の層内一致 / A6 κ-Oaxaca の残差 — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/rf121_prereg.md`（本スクリプトより先に保存）。**合否は固定済み。**")
say("")

ALL = {}
for sym in ["XAU", "US500", "US100"]:
    B = build(sym)
    S = np.where(B["d"] > 0, 1.0, -1.0)
    seq = B["seq"]; sess = B["sess"]; t0w = B["ts"][:, 0]
    hm = np.array([int(time.strftime("%H", time.gmtime(t))) for t in B["ts"][:, N // 2]])
    oos = t0w >= T_SPLIT
    # セッションあたり窓数
    uniq, inv, cnts = np.unique(sess, return_inverse=True, return_counts=True)
    slen = cnts[inv]                      # 各窓が属するセッションの窓数
    k_is, k_oo = kap(S[~oos]), kap(S[oos])
    dk = k_oo - k_is
    com = np.isin(seq, [0, 1])            # c121d の共通サポート（tier 0/1）
    dk_com = kap(S[com & oos]) - kap(S[com & ~oos])

    say(f"## {sym} — W={B['W']:,}（IS {int((~oos).sum()):,} / OOS {int(oos.sum()):,}）"
        f"・無条件 Δκ **{dk:+.4f}**・c121d の共通サポート(tier0/1) Δκ **{dk_com:+.4f}**")
    say("")

    # ---------- A1-0: セッション長の分布（c121 が揃えていない軸） ----------
    say("**A1-0 セッション長の分布（窓数/セッション）— IS と OOS で別母集団か**")
    say("")
    say("| セッション長 | セッション数 IS | セッション数 OOS | 窓数 IS | 窓数 OOS | 窓シェア IS | 窓シェア OOS | κ_IS | κ_OOS |")
    say("|---|---|---|---|---|---|---|---|---|")
    lens = sorted(set(slen.tolist()))
    lrows = []
    for Lw in lens:
        m = slen == Lw
        a, b = m & ~oos, m & oos
        if m.sum() < 30: continue
        ka, kb = kap(S[a]), kap(S[b])
        lrows.append(dict(slen=int(Lw), W_is=int(a.sum()), W_oos=int(b.sum()),
                          sess_is=int(a.sum() // Lw), sess_oos=int(b.sum() // Lw),
                          k_is=ka, k_oos=kb))
        say(f"| {Lw} | {a.sum()//Lw:,} | {b.sum()//Lw:,} | {a.sum():,} | {b.sum():,} | "
            f"{a.sum()/(~oos).sum():.3f} | {b.sum()/oos.sum():.3f} | "
            f"{'—' if not np.isfinite(ka) else f'{ka:.4f}'} | {'—' if not np.isfinite(kb) else f'{kb:.4f}'} |")
    say("")

    # ---------- A1: ちょうど 2 窓のセッションだけに両時代を制限 ----------
    m2 = slen == 2
    k2_is, k2_oo = kap(S[m2 & ~oos]), kap(S[m2 & oos])
    dk2 = k2_oo - k2_is
    ret2 = dk2 / dk_com if dk_com else float("nan")
    ci_is = boot_ci(S[m2 & ~oos]); ci_oo = boot_ci(S[m2 & oos])
    say(f"**A1 ★長さ一致（ちょうど 2 窓のセッションのみ）**: "
        f"IS {int((m2&~oos).sum()):,} 窓 / OOS {int((m2&oos).sum()):,} 窓"
        f"（IS の {(m2&~oos).sum()/(~oos).sum()*100:.1f}% / OOS の {(m2&oos).sum()/oos.sum()*100:.1f}%）")
    say(f"κ_IS **{k2_is:.4f}** [{ci_is[0]:.4f}, {ci_is[1]:.4f}] → κ_OOS **{k2_oo:.4f}** [{ci_oo[0]:.4f}, {ci_oo[1]:.4f}] "
        f"＝ **Δκ = {dk2:+.4f}**（共通サポート {dk_com:+.4f} の **{ret2*100:.1f}%**／無条件 {dk:+.4f} の {dk2/dk*100:.1f}%）")
    verdict_a1 = "破れ（c121 の共通サポートは不十分）" if ret2 <= 0.70 else "T2 生存"
    say(f"**事前固定の判定（≤70% で破れ）: 残存 {ret2*100:.1f}% ⇒ 「{verdict_a1}」**")
    say("")

    # 参考: 長さ 2 の seq0/seq1 別 κ（T1 の tier 差を長さ一致内で見る）
    r2 = {}
    for s in (0, 1):
        mm = m2 & (seq == s)
        r2[s] = dict(k_all=kap(S[mm]), k_is=kap(S[mm & ~oos]), k_oos=kap(S[mm & oos]),
                     W=int(mm.sum()))
    say(f"長さ 2 内の tier 差: seq0 κ {r2[0]['k_all']:.4f}（W={r2[0]['W']:,}） vs "
        f"seq1 κ {r2[1]['k_all']:.4f}（W={r2[1]['W']:,}） ⇒ Δκ_tier = **{r2[1]['k_all']-r2[0]['k_all']:+.4f}**")
    say("")

    # ---------- A2: 共通 tier 内での時刻（窓中央 UTC 時）の層内一致 ----------
    say("**A2 時刻（窓中央 UTC 時）での共通サポート＋ IS 構成比の再加重（共通 tier 0/1 内）**")
    say("")
    cells = []
    for s in (0, 1):
        for h in range(24):
            a = com & (seq == s) & (hm == h) & ~oos
            b = com & (seq == s) & (hm == h) & oos
            if a.sum() >= 60 and b.sum() >= 60:
                cells.append(dict(seq=s, hour=h, W_is=int(a.sum()), W_oos=int(b.sum()),
                                  k_is=kap(S[a]), k_oos=kap(S[b])))
    if cells:
        wi = np.array([c["W_is"] for c in cells], float); wi_n = wi / wi.sum()
        dkc = np.array([c["k_oos"] - c["k_is"] for c in cells])
        within_h = float(np.sum(wi_n * dkc))
        cov_is = wi.sum() / (com & ~oos).sum(); cov_oos = sum(c["W_oos"] for c in cells) / (com & oos).sum()
        say("| seq | hour | W_IS | W_OOS | κ_IS | κ_OOS | Δκ |")
        say("|---|---|---|---|---|---|---|")
        for c in cells:
            say(f"| {c['seq']} | {c['hour']:02d} | {c['W_is']:,} | {c['W_oos']:,} | "
                f"{c['k_is']:.4f} | {c['k_oos']:.4f} | {c['k_oos']-c['k_is']:+.4f} |")
        ret_h = within_h / dk_com if dk_com else float("nan")
        say("")
        say(f"(seq,hour) の共通サポート = 共通 tier の IS {cov_is*100:.1f}% / OOS {cov_oos*100:.1f}% を覆う。"
            f" IS 加重の層内 Δκ = **{within_h:+.4f}**（共通サポート Δκ の **{ret_h*100:.1f}%**）")
        say(f"**事前固定の判定（≤70% で破れ）: 「{'破れ' if ret_h <= 0.70 else 'T2 生存'}」**")
    else:
        within_h = float("nan"); ret_h = float("nan"); cov_is = cov_oos = float("nan")
        say("(seq,hour) セルで両時代 60 本以上のものが無い ⇒ 層内一致は検定不能。")
    say("")

    # ---------- A6: κ に Oaxaca を当てたときの未記載残差（between 成分） ----------
    # κ_pool = [ Σ w_i Var_i + Σ w_i (μ_i-μ)^2 ] / (0.25/n)  （母分散ベース）
    def decomp(mask):
        p = (S[mask] > 0).mean(axis=1)
        mu = p.mean(); tot = p.var()
        parts_w, parts_v, parts_m = [], [], []
        for s in (0, 1):
            mm = mask & (seq == s)
            pp = (S[mm] > 0).mean(axis=1)
            parts_w.append(mm.sum() / mask.sum()); parts_v.append(pp.var()); parts_m.append(pp.mean())
        w = np.array(parts_w); v = np.array(parts_v); m = np.array(parts_m)
        within_v = float(np.sum(w * v)); between_v = float(np.sum(w * (m - mu) ** 2))
        c = 0.25 / N
        return dict(kappa_pool=tot / c, within=within_v / c, between=between_v / c,
                    mu=float(mu), mus=m.tolist(), w=w.tolist())
    dA = decomp(com & ~oos); dB = decomp(com & oos)
    d_between = dB["between"] - dA["between"]
    say(f"**A6 κ に Oaxaca を当てたときの未記載残差（層間の平均符号の散らばり）**")
    say("")
    say(f"IS: κ_pool {dA['kappa_pool']:.4f} = within {dA['within']:.4f} + between **{dA['between']:.4f}**"
        f"（tier 平均符号 {dA['mus'][0]:.4f} / {dA['mus'][1]:.4f}）")
    say(f"OOS: κ_pool {dB['kappa_pool']:.4f} = within {dB['within']:.4f} + between **{dB['between']:.4f}**"
        f"（tier 平均符号 {dB['mus'][0]:.4f} / {dB['mus'][1]:.4f}）")
    say(f"Δbetween = **{d_between:+.5f}** ＝ 共通サポート Δκ({dk_com:+.4f}) の **{abs(d_between/dk_com)*100:.2f}%**"
        f" ⇒ 事前固定（≥10% で「分解は近似」）: **{'近似（残差大）' if abs(d_between/dk_com) >= 0.10 else '実用上妥当'}**")
    say("")

    ALL[sym] = dict(dk=dk, dk_common=dk_com, k_is=k_is, k_oos=k_oo,
                    len_rows=lrows,
                    a1=dict(W_is=int((m2 & ~oos).sum()), W_oos=int((m2 & oos).sum()),
                            k_is=k2_is, k_oos=k2_oo, dk=dk2, retain=ret2,
                            ci_is=list(ci_is), ci_oos=list(ci_oo), verdict=verdict_a1,
                            tier=dict((str(k), v) for k, v in r2.items())),
                    a2=dict(cells=cells, within=within_h, retain=ret_h,
                            cover_is=cov_is, cover_oos=cov_oos),
                    a6=dict(IS=dA, OOS=dB, d_between=d_between,
                            frac_of_dk=abs(d_between / dk_com) if dk_com else None))

OUT["by_symbol"] = ALL
say("## まとめ")
say("")
say("| 資産 | 無条件 Δκ | c121 共通サポート Δκ | **A1 長さ一致 Δκ** | A1 残存率 | A1 判定 | A2 時刻層内 Δκ | A2 残存率 | A6 Δbetween |")
say("|---|---|---|---|---|---|---|---|---|")
for sym, v in ALL.items():
    say(f"| {sym} | {v['dk']:+.4f} | {v['dk_common']:+.4f} | **{v['a1']['dk']:+.4f}** | "
        f"**{v['a1']['retain']*100:.1f}%** | {v['a1']['verdict']} | "
        f"{v['a2']['within']:+.4f} | {v['a2']['retain']*100:.1f}% | {v['a6']['d_between']:+.5f} |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・本番ファイル無変更・読取りのみ。")
open(os.path.join(DATA, "rf121a_session_length_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "rf121a_session_length.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/rf121a_session_length_result.md")
