# -*- coding: utf-8 -*-
"""
[c121d 研究レーン] 2026-12-18 — H121-B: **κ の時代勾配は「セッション内 tier」の交絡か。**
事前固定 = data/c121_prereg.md 追補 A（本スクリプトより先に保存済み）。
c121c が US100 で「tier で κ が 0.9154 vs 1.0460 と 0.13 動く」ことを見つけた。
本レーンの中心的主張（XAU Δκ = +0.1733）は、DATA_MAP が 3 サイクル開けたままにしていた
この軸（H118-A・時刻帯）で切ると残るのか。Oaxaca 型で「構成比の変化」と「tier 内の変化」に分ける。
既存キャッシュのみ。新規 scan ゼロ / MT5 非接続 / 発注ゼロ / R 不使用 / 本番ファイル無変更。
出力: data/c121d_tier_vs_era_result.md / .json
"""
import os, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); MAC = os.path.join(DATA, "macro")
t0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
OUT = {}
rng = np.random.default_rng(1202303)
GAP = 12; N = 128; T_SPLIT = 1577836800   # 2020-01-01（c119/c120 と同一）


def build(sym, n=N):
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
    keep = pos < (cnt[g] // n) * n
    sel = idx[keep]; W = len(sel) // n
    gg = grp[sel][::n]
    seq = np.zeros(W, dtype=int)
    for i in range(1, W):
        seq[i] = seq[i - 1] + 1 if gg[i] == gg[i - 1] else 0
    return dict(W=W, d=d[sel].reshape(W, n), ts=td[sel].reshape(W, n),
                dp=np.abs(np.diff(cl))[sel].reshape(W, n), seq=seq)


def kap(S):
    if S.shape[0] < 30: return float("nan")
    return float(np.var((S > 0).mean(axis=1), ddof=1)) / (0.25 / S.shape[1])


def boot_kappa_ci(S, B=800):
    W = S.shape[0]
    v = np.array([kap(S[rng.integers(0, W, W)]) for _ in range(B)])
    return float(np.percentile(v, 5)), float(np.percentile(v, 95))


say(f"# [c121d] H121-B: κ の時代勾配は「セッション内 tier」の交絡か — {time.strftime('%Y-%m-%d %H:%M')}")
say("")
say("事前固定 `data/c121_prereg.md` 追補 A（本スクリプトより先に保存）。"
    "**合否は固定済み: 層内 Δκ 残存 ≤30% ⇒ 交絡で説明／≥70% ⇒ 交絡は説明しない。**")
say("")

ALL = {}
for sym in ["XAU", "US500", "US100"]:
    B = build(sym)
    S = np.where(B["d"] > 0, 1.0, -1.0)
    seq = B["seq"]; t0w = B["ts"][:, 0]
    hm = np.array([int(time.strftime("%H", time.gmtime(t))) for t in B["ts"][:, N // 2]])
    oos = t0w >= T_SPLIT
    dpm = np.median(B["dp"], axis=1)
    k_is, k_oo = kap(S[~oos]), kap(S[oos])
    dk = k_oo - k_is
    tiers = [s for s in sorted(set(seq.tolist())) if (seq == s).sum() >= 100]
    say(f"## {sym} — n=128・W = {B['W']:,}（IS {int((~oos).sum()):,} / OOS {int(oos.sum()):,}）"
        f"・無条件 κ_IS {k_is:.4f} → κ_OOS {k_oo:.4f}（**Δκ = {dk:+.4f}**）")
    say("")
    say("| tier(seq) | W_IS | W_OOS | 構成比 IS | 構成比 OOS | κ_IS | κ_OOS | **Δκ(層内)** | 中央\\|ΔP\\| IS→OOS | 窓中央 UTC 時（最頻） |")
    say("|---|---|---|---|---|---|---|---|---|---|")
    rows = []
    for s in tiers:
        m = seq == s
        a, b = m & ~oos, m & oos
        ka, kb = kap(S[a]), kap(S[b])
        hh = np.bincount(hm[m], minlength=24).argmax()
        rows.append(dict(seq=int(s), W_is=int(a.sum()), W_oos=int(b.sum()),
                         share_is=float(a.sum() / (~oos).sum()), share_oos=float(b.sum() / oos.sum()),
                         k_is=ka, k_oos=kb, dk=kb - ka, hour=int(hh),
                         dp_is=float(np.median(dpm[a])), dp_oos=float(np.median(dpm[b]))))
        say(f"| {s} | {a.sum():,} | {b.sum():,} | {a.sum()/(~oos).sum():.3f} | {b.sum()/oos.sum():.3f} | "
            f"{ka:.4f} | {kb:.4f} | **{kb-ka:+.4f}** | {np.median(dpm[a]):.3f}→{np.median(dpm[b]):.3f} | {hh:02d} |")
    # ★共通サポート（両時代に 100 本以上ある tier）に制限して引き直す
    com = [r for r in rows if r["W_is"] >= 100 and r["W_oos"] >= 100]
    cset = {r["seq"] for r in com}
    cm = np.isin(seq, list(cset))
    k_is_c, k_oo_c = kap(S[cm & ~oos]), kap(S[cm & oos])
    dk_c = k_oo_c - k_is_c
    share_is_c = float((cm & ~oos).sum() / (~oos).sum()); share_oos_c = float((cm & oos).sum() / oos.sum())
    say("")
    say(f"**★共通サポート制限**: 両時代に 100 本以上ある tier = {sorted(cset)} ／ "
        f"IS の **{share_is_c*100:.1f}%** / OOS の **{share_oos_c*100:.1f}%** しか覆わない"
        f"（＝ IS 窓の {100-share_is_c*100:.1f}% は **OOS に対応物が存在しない tier**）。")
    say(f"制限後: κ_IS **{k_is_c:.4f}** → κ_OOS **{k_oo_c:.4f}** ＝ **Δκ = {dk_c:+.4f}**"
        f"（無条件 {dk:+.4f} の **{dk_c/dk*100:.1f}%**）")
    # 層内加重 Δκ（共通サポート内・IS の構成比で加重＝Oaxaca の within 成分）
    wi = np.array([r["W_is"] for r in com], float); wi = wi / wi.sum()
    wo = np.array([r["W_oos"] for r in com], float); wo = wo / wo.sum()
    kis = np.array([r["k_is"] for r in com]); koo = np.array([r["k_oos"] for r in com])
    within = float(np.sum(wi * (koo - kis)))
    mix = float(np.sum((wo - wi) * kis))
    inter = float(np.sum((wo - wi) * (koo - kis)))
    retain = within / dk if dk else float("nan")
    say("")
    say(f"**Oaxaca**: within（tier 内の κ 変化）= **{within:+.4f}**（{within/dk*100:+.1f}%）／"
        f"mix（構成比の変化）= {mix:+.4f}（{mix/dk*100:+.1f}%）／interaction = {inter:+.4f}（{inter/dk*100:+.1f}%）"
        f"／合計 {within+mix+inter:+.4f} vs 無条件 Δκ {dk:+.4f}")
    verdict = "交絡で説明（BROKEN 側）" if retain <= 0.30 else ("交絡は説明しない（看板維持）" if retain >= 0.70 else "部分説明")
    say(f"**残存率 = {retain*100:.1f}% ⇒ 事前固定の判定 = 「{verdict}」**")
    say("")
    # tier 間の κ 差は本物か（90%CI）
    if len(rows) >= 2:
        s0, s1 = tiers[0], tiers[1]
        c0 = boot_kappa_ci(S[seq == s0]); c1 = boot_kappa_ci(S[seq == s1])
        say(f"tier 間差の確かめ（全期間・窓ブート 800 本・90%CI）: "
            f"seq{s0} κ {kap(S[seq==s0]):.4f} [{c0[0]:.4f}, {c0[1]:.4f}] vs "
            f"seq{s1} κ {kap(S[seq==s1]):.4f} [{c1[0]:.4f}, {c1[1]:.4f}] ⇒ "
            f"**CI は{'重ならない（差は本物）' if (c0[1] < c1[0] or c1[1] < c0[0]) else '重なる（差は未解像）'}**")
        OUT.setdefault("tier_ci", {})[sym] = dict(s0=int(s0), s1=int(s1), ci0=list(c0), ci1=list(c1),
                                                  k0=kap(S[seq == s0]), k1=kap(S[seq == s1]))
    say("")
    ALL[sym] = dict(W=int(B["W"]), k_is=k_is, k_oos=k_oo, dk=dk, rows=rows,
                    within=within, mix=mix, interaction=inter, retain=retain, verdict=verdict,
                    common_tiers=sorted(cset), share_is_common=share_is_c, share_oos_common=share_oos_c,
                    k_is_common=k_is_c, k_oos_common=k_oo_c, dk_common=dk_c, dk_common_frac=dk_c / dk)
OUT["by_symbol"] = ALL

say("## まとめ（3 資産）")
say("")
say("| 資産 | 無条件 Δκ | 共通サポート Δκ | 共通が覆う IS 割合 | 層内 within | 構成比 mix | **残存率** | 事前固定の判定 |")
say("|---|---|---|---|---|---|---|---|")
for sym, v in ALL.items():
    say(f"| {sym} | {v['dk']:+.4f} | {v['dk_common']:+.4f} ({v['dk_common_frac']*100:.0f}%) | "
        f"{v['share_is_common']*100:.1f}% | {v['within']:+.4f} | {v['mix']:+.4f} | "
        f"**{v['retain']*100:.1f}%** | {v['verdict']} |")
say("")
say(f"所要 {time.time()-t0:.1f}s / 発注ゼロ・MT5 非接続・新規 scan ゼロ・R 不使用・本番ファイル無変更。")
open(os.path.join(DATA, "c121d_tier_vs_era_result.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(OUT, open(os.path.join(DATA, "c121d_tier_vs_era.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=float)
print("WROTE data/c121d_tier_vs_era_result.md")
