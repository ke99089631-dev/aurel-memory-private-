# -*- coding: utf-8 -*-
"""
[c136b] cycle136 addendum — 事前固定 C-D の未実行分を閉じ、生き残った所見（hold の日次 ICC）を壊しにいく。
理由: c136_icc.py で `side` が closed `update` 行に無く `'?'` に潰れたため C-D が走らなかった（自己申告）。
追加の反証 C-E（事前固定 §5 の C-D と同じ系統・本サイクル内で追加宣言）:
  「hold の日次クラスタは、その日のボラ（features.atr14）の言い換えにすぎない」
  本レーンの既知（c21: ハザードはボラに追随 ρ 0.7〜0.8）から、**崩れる方が事前の予想**。
台帳のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・読取のみ。
出力: data/c136b_counter.md / .json
"""
import os, sys, json, time, datetime
import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data"); LIVE = os.path.dirname(ROOT)
T0 = time.time(); L = []
def say(s=""):
    print(s, flush=True); L.append(s)
RES = {}
SEED = 20261223
B = 2000


def icc(y, g):
    y = np.asarray(y, float); g = np.asarray(g, int)
    k = g.max() + 1; N = len(y)
    if k < 2 or N <= k:
        return np.nan, np.nan
    n = np.bincount(g, minlength=k).astype(float)
    mi = np.bincount(g, weights=y, minlength=k) / n
    MSB = float((n * (mi - y.mean()) ** 2).sum() / (k - 1))
    MSW = float(((y - mi[g]) ** 2).sum() / (N - k))
    m0 = float((N - (n ** 2).sum() / N) / (k - 1))
    den = MSB + (m0 - 1.0) * MSW
    return (np.nan if den == 0 else (MSB - MSW) / den), m0


def band(y, g, b=B, seed=SEED):
    rng = np.random.default_rng(seed)
    v = np.array([icc(rng.permutation(y), g)[0] for _ in range(b)])
    return float(np.nanpercentile(v, 5)), float(np.nanmedian(v)), float(np.nanpercentile(v, 95))


# ---- 読込: update(closed) ＋ setup を id で結合 ----
upd, setup = {}, {}
with open(os.path.join(LIVE, "setup_ledger.jsonl"), encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("kind") == "setup" and d.get("id"):
            setup[d["id"]] = d
        elif d.get("kind") == "update" and d.get("R") is not None and d.get("exit_reason") and d.get("target"):
            la = d.get("logged_at") or ""
            if d["target"] not in upd or la >= upd[d["target"]][0]:
                upd[d["target"]] = (la, d)

rows = []
for tid, (la, d) in upd.items():
    et = d.get("exit_time")
    if not isinstance(et, (int, float)):
        continue
    s = setup.get(tid, {})
    ft = d.get("features") or s.get("features") or {}
    rows.append(dict(id=tid, R=float(d["R"]),
                     hold=float(d["hold_bars"]) if isinstance(d.get("hold_bars"), (int, float)) else np.nan,
                     mfe=float(d["mfe_R"]) if isinstance(d.get("mfe_R"), (int, float)) else np.nan,
                     mae=float(d["mae_R"]) if isinstance(d.get("mae_R"), (int, float)) else np.nan,
                     side=s.get("side") or s.get("dir") or "?",
                     wall_kind=s.get("wall_kind") or "?",
                     atr=float(ft["atr14"]) if isinstance(ft.get("atr14"), (int, float)) else np.nan,
                     exit_reason=d.get("exit_reason"),
                     day=datetime.datetime.fromtimestamp(int(et), datetime.timezone.utc).strftime("%Y-%m-%d")))
rows.sort(key=lambda r: r["day"])
days = sorted({r["day"] for r in rows})
dmap = {d: i for i, d in enumerate(days)}
g = np.array([dmap[r["day"]] for r in rows])

say("# [c136b] cycle136 addendum — C-D の実行と、生き残った所見への自己攻撃")
say("")
say("事前固定 = `data/c136_prereg.md` §5 の **C-D**（本体で未実行＝ `side` が closed `update` 行に無かった）。"
    "**C-E は本サイクル内の追加宣言**（走る前に予想方向を明記: 既知 c21 より *崩れる* 方が予想）。")
say("")
nside = {}
for r in rows:
    nside[r["side"]] = nside.get(r["side"], 0) + 1
say(f"結合後 N = **{len(rows)}** / 稼働日 {len(days)} ／ `side` 実測 = {nside} ／ "
    f"`atr14` 欠損 = {sum(1 for r in rows if not np.isfinite(r['atr']))}")
RES["join"] = dict(N=len(rows), k=len(days), side_counts=nside,
                   atr_missing=int(sum(1 for r in rows if not np.isfinite(r["atr"]))))
say("")

# ---------- 両側帯（本体で 95% しか出さなかった分の補完） ----------
say("## 補完 — 両側プラセボ帯（本体は 95% のみ印字していた。負の ICC が有意かを見る）")
say("")
say("| metric | ICC | プラセボ 5% | 中央値 | 95% | 判定 |")
say("|---|---|---|---|---|---|")
TWO = {}
for i, m in enumerate(("R", "mfe", "mae", "hold")):
    y = np.array([r[m] for r in rows], float)
    ok = np.isfinite(y)
    ic = icc(y[ok], g[ok])[0]
    lo, md, hi = band(y[ok], g[ok], seed=SEED + 500 + i)
    v = "**上側の外**" if ic > hi else ("**下側の外**" if ic < lo else "帯の中")
    say(f"| `{m}` | **{ic:+.4f}** | {lo:+.4f} | {md:+.4f} | {hi:+.4f} | {v} |")
    TWO[m] = dict(icc=round(float(ic), 6), lo=round(lo, 6), med=round(md, 6), hi=round(hi, 6), verdict=v)
RES["two_sided"] = TWO
say("")

# ---------- C-D: 方向ベータ ----------
say("## C-D（事前固定）— 日次因子は「その日の金の方向」か")
say("")
sides = [s for s in sorted(nside) if s != "?" and nside[s] >= 30]
if len(sides) >= 2:
    s1, s2 = sides[0], sides[1]
    bk = {}
    for r in rows:
        bk.setdefault((r["day"], r["side"]), []).append(r["R"])
    pr = [(np.mean(bk[(d, s1)]), np.mean(bk[(d, s2)])) for d in days if (d, s1) in bk and (d, s2) in bk]
    a = np.array([p[0] for p in pr]); b = np.array([p[1] for p in pr])
    rr = float(np.corrcoef(a, b)[0, 1])
    rs = float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])
    rng = np.random.default_rng(SEED + 601)
    nul = np.array([np.corrcoef(a, rng.permutation(b))[0, 1] for _ in range(B)])
    lo, hi = float(np.percentile(nul, 5)), float(np.percentile(nul, 95))
    se = 1.0 / np.sqrt(max(len(pr) - 3, 1))
    say(f"両側（{s1} / {s2}）がともに建った日 = **{len(pr)} 日** / {len(days)}")
    say("")
    say(f"- `corr(R̄_{s1}, R̄_{s2})` = **{rr:+.4f}**（Spearman {rs:+.4f}）")
    say(f"- 日シャッフル 90% 帯 = [{lo:+.4f}, {hi:+.4f}] ⇒ **{'帯の外' if (rr<lo or rr>hi) else '帯の中'}**")
    say(f"- 検出力: SE(r) ≈ {se:.3f} ⇒ MDE|r|(片側95%) ≈ **{1.645*se:.2f}**")
    say("")
    say(f"**読み**: 負なら「日次因子＝方向ベータ」（同じ値動きが片側を助け片側を殺す）、正なら方向に依らない日の質。"
        f"実測は **{'負' if rr < 0 else '正'}**、ただし帯の{'外' if (rr<lo or rr>hi) else '中'}。")
    RES["CD"] = dict(side1=s1, side2=s2, n_days=len(pr), pearson=round(rr, 6), spearman=round(rs, 6),
                     lo=round(lo, 6), hi=round(hi, 6), mde=round(float(1.645 * se), 4),
                     outside=bool(rr < lo or rr > hi))
    say("")
    say("| side | n | k | ICC(R) | 帯 5%..95% | ICC(hold) | 帯 5%..95% |")
    say("|---|---|---|---|---|---|---|")
    SD = {}
    for i, s in enumerate(sides):
        sel = np.array([r["side"] == s for r in rows])
        yR = np.array([r["R"] for r in rows])[sel]
        yH = np.array([r["hold"] for r in rows])[sel]
        gg = g[sel]
        u, gg2 = np.unique(gg, return_inverse=True)
        iR = icc(yR, gg2)[0]; iH = icc(yH, gg2)[0]
        lR = band(yR, gg2, 800, SEED + 700 + i); lH = band(yH, gg2, 800, SEED + 750 + i)
        say(f"| {s} | {sel.sum()} | {len(u)} | **{iR:+.4f}** | [{lR[0]:+.3f}, {lR[2]:+.3f}] | "
            f"**{iH:+.4f}** | [{lH[0]:+.3f}, {lH[2]:+.3f}] |")
        SD[s] = dict(n=int(sel.sum()), k=int(len(u)), icc_R=round(float(iR), 6), icc_hold=round(float(iH), 6),
                     R_lo=round(lR[0], 6), R_hi=round(lR[2], 6), H_lo=round(lH[0], 6), H_hi=round(lH[2], 6))
    RES["CD_side"] = SD
else:
    say(f"**C-D は実行不能**: 有効な side ラベルが 2 群そろわない（実測 {nside}）。")
    RES["CD"] = dict(status="not_runnable", side_counts=nside)
say("")

# ---------- C-E: hold の日次 ICC は atr14 の言い換えか ----------
say("## C-E（追加宣言・本サイクル内）— 生き残った `hold` の日次 ICC は、その日のボラの言い換えか")
say("")
yH = np.array([r["hold"] for r in rows], float)
at = np.array([r["atr"] for r in rows], float)
ok = np.isfinite(yH) & np.isfinite(at)
say(f"使用 n = {ok.sum()} / {len(rows)}（`atr14` 欠損を除外）")
u, gg = np.unique(g[ok], return_inverse=True)
h, A = yH[ok], at[ok]
ic0 = icc(h, gg)[0]
b0 = band(h, gg, B, SEED + 801)
# 取引単位で atr に回帰 → 残差の ICC（log(atr) も併記）
def resid(y, x):
    X = np.column_stack([np.ones_like(x), x])
    bta = np.linalg.lstsq(X, y, rcond=None)[0]
    return y - X @ bta, bta
r1, b1 = resid(h, A)
r2, b2 = resid(h, np.log(np.maximum(A, 1e-9)))
i1 = icc(r1, gg)[0]; i2 = icc(r2, gg)[0]
bb1 = band(r1, gg, B, SEED + 802); bb2 = band(r2, gg, B, SEED + 803)
# atr 自身の日次 ICC（＝ atr はどれだけ「日の量」か）
iA = icc(A, gg)[0]; bA = band(A, gg, B, SEED + 804)
say("")
say("| 量 | ICC | プラセボ 5%..95% | 帯の外 |")
say("|---|---|---|---|")
for nm, v, bd in (("`hold` 生", ic0, b0), ("`hold` − β·atr14 の残差", i1, bb1),
                  ("`hold` − β·log(atr14) の残差", i2, bb2), ("`atr14` 自身", iA, bA)):
    say(f"| {nm} | **{v:+.4f}** | [{bd[0]:+.4f}, {bd[2]:+.4f}] | {'**yes**' if (v > bd[2] or v < bd[0]) else 'no'} |")
cR = float(np.corrcoef(h, A)[0, 1])
say("")
say(f"取引単位 `corr(hold, atr14)` = **{cR:+.4f}**（β = {b1[1]:+.4f} 足/USD）／ "
    f"`atr14` の日次 ICC = **{iA:+.4f}**")
drop = (ic0 - i2) / ic0 if ic0 != 0 else np.nan
say(f"log 版での ICC 減少 = **{ic0:+.4f} → {i2:+.4f}**（差 {i2-ic0:+.4f}）"
    f"※ 比ではなく差で書く（方法論 450）")
RES["CE"] = dict(n=int(ok.sum()), icc_hold=round(float(ic0), 6), icc_hold_lo=round(b0[0], 6), icc_hold_hi=round(b0[2], 6),
                 icc_resid_atr=round(float(i1), 6), resid_lo=round(bb1[0], 6), resid_hi=round(bb1[2], 6),
                 icc_resid_logatr=round(float(i2), 6), resid_log_lo=round(bb2[0], 6), resid_log_hi=round(bb2[2], 6),
                 icc_atr=round(float(iA), 6), atr_lo=round(bA[0], 6), atr_hi=round(bA[2], 6),
                 corr_hold_atr=round(cR, 6), beta=round(float(b1[1]), 6),
                 diff_log=round(float(i2 - ic0), 6))
say("")

# ---------- exit_reason の構成が日でクラスタするか（hold の機構の内訳） ----------
say("## 機構の内訳（主張しない・次の実験の材料）— `exit_reason` の日次クラスタ")
say("")
ers = {}
for r in rows:
    ers[r["exit_reason"]] = ers.get(r["exit_reason"], 0) + 1
say(f"`exit_reason` 構成 = {sorted(ers.items(), key=lambda x: -x[1])}")
say("")
say("| exit_reason ダミー | 割合 | ICC | 帯 5%..95% | 帯の外 |")
say("|---|---|---|---|---|")
ER = {}
for i, (er, c) in enumerate(sorted(ers.items(), key=lambda x: -x[1])):
    if c < 40:
        continue
    y = np.array([1.0 if r["exit_reason"] == er else 0.0 for r in rows])
    ic = icc(y, g)[0]; bd = band(y, g, 800, SEED + 900 + i)
    say(f"| `{er}` | {c/len(rows):.3f} | **{ic:+.4f}** | [{bd[0]:+.4f}, {bd[2]:+.4f}] | "
        f"{'**yes**' if (ic > bd[2] or ic < bd[0]) else 'no'} |")
    ER[er] = dict(share=round(c / len(rows), 4), icc=round(float(ic), 6),
                  lo=round(bd[0], 6), hi=round(bd[2], 6), outside=bool(ic > bd[2] or ic < bd[0]))
RES["exit_reason_icc"] = ER
say("")
say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・MT5 非接続・新規 scan ゼロ・台帳読取のみ・本番ファイル無改変。")

open(os.path.join(DATA, "c136b_counter.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "c136b_counter.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n[written] data/c136b_counter.md / .json", flush=True)
