# -*- coding: utf-8 -*-
"""
[rf136b] 反証レーン 2026-12-23 — 標的 = c136 §5-3「確定（実務）」と §11-6 の定義依存
事前固定: data/rf136_prereg.md（RF5 / RF6）。RF7 は追加だが**走る前に本ヘッダで閾値を宣言**する。

RF5 `n_eff/N = 0.815 ⇒ t 膨張 1.108×・遡及修正不要` を **ICC 経由でなく直接**測る
    （取引単位 iid ブートストラップ vs 日クラスタ・ブートストラップの SE 比）
    BROKEN: 比 >= 1.25 ／ SURVIVED: 比 ∈ [0.95, 1.20]
RF6 日の定義（UTC / ET 取引日 / JST / エントリ日）で `hold`・`R` の判定が変わるか
    BROKEN: `hold` の「C-A 帯の外」が 4 定義のうち 2 つ以上で消える
RF7【追加・走る前の宣言】c136 の P1（在 ICC_R = +0.1042 が帯の外）は**分割の運**か。
    40/32 日のランダム分割を 500 本引き、「どちらかの半分で ICC_R >= +0.1042」になる割合 q を測る。
    BROKEN(P1 は分割の拾い物): q >= 0.25 ／ SURVIVED: q < 0.10 ／ 中間は inconclusive。

台帳は読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ・本番ファイル無改変。
出力: data/rf136b_neff.md / .json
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
RSEED = 20261223 + 7136
FREEZE = "2026-12-23 18:38:00"   # rf136a と同じ凍結（c136 が見られた行のみ）

# ---------- 読込（c136c 規約 + entry_time） ----------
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
            if la >= FREEZE:
                continue
            if d["target"] not in upd or la >= upd[d["target"]][0]:
                upd[d["target"]] = (la, d)
rows = []
for tid, (la, d) in upd.items():
    et = d.get("exit_time")
    if not isinstance(et, (int, float)):
        continue
    s = setup.get(tid, {})
    ent = d.get("entry_time") or s.get("entry_time") or s.get("break_time")
    rows.append(dict(R=float(d["R"]), hold=float(d["hold_bars"]),
                     exit_time=int(et),
                     entry_time=(int(ent) if isinstance(ent, (int, float)) else None),
                     day=datetime.datetime.fromtimestamp(int(et), datetime.timezone.utc).strftime("%Y-%m-%d")))
rows.sort(key=lambda r: r["day"])
days = sorted({r["day"] for r in rows}); dmap = {d: i for i, d in enumerate(days)}
g = np.array([dmap[r["day"]] for r in rows])
h = np.array([r["hold"] for r in rows], float)
Rv = np.array([r["R"] for r in rows], float)
k = len(days); N = len(rows)
ni = np.bincount(g, minlength=k).astype(float)


def icc(y, gg):
    y = np.asarray(y, float); gg = np.asarray(gg, int)
    kk = gg.max() + 1; NN = len(y)
    n = np.bincount(gg, minlength=kk).astype(float)
    ok = n > 0
    mi = np.where(ok, np.bincount(gg, weights=y, minlength=kk) / np.maximum(n, 1), 0.0)
    kk_eff = int(ok.sum())
    MSB = float((n * (mi - y.mean()) ** 2).sum() / (kk_eff - 1))
    MSW = float(((y - mi[gg]) ** 2).sum() / (NN - kk_eff))
    m0 = float((NN - (n ** 2).sum() / NN) / (kk_eff - 1))
    den = MSB + (m0 - 1.0) * MSW
    return (np.nan if den == 0 else (MSB - MSW) / den), m0


say("# [rf136b] 反証レーン — 標的 = c136 §5-3「n_eff/N=0.815・遡及修正不要」と §11-6「日の定義」")
say("")
say("事前固定: `data/rf136_prereg.md`（RF5/RF6）。RF7 は追加だがスクリプト冒頭で走る前に閾値を宣言。")
say(f"**台帳凍結** `logged_at < {FREEZE}`（c136 実行後に増えた行を見ない）⇒ N = **{N}** / k = **{k}**。")
say("")

# ================= RF5 =================
say("## RF5（主・実務）— `t 膨張 1.108×` を ICC 経由でなく**直接**測る")
say("")
say("c136 §5-3 は `ICC → n_eff → 1/√(n_eff/N) = 1.108×` と**線形・等分散モデル経由**で出した。")
say("R は fat tail（補遺 D）。そこで**本レーンが実際に使っているブートストラップそのもの**で測り直す。")
say("")
B = 4000
rng = np.random.default_rng(RSEED + 11)
idx_by_day = [np.where(g == i)[0] for i in range(k)]
OUT5 = {}
say("| 量 | 平均 | iid ブートストラップ SE | 日クラスタ SE | **膨張比** | c136 の予言(ICC 経由) |")
say("|---|---|---|---|---|---|")
for nm, y in (("`R`", Rv), ("`hold`", h)):
    bi = np.array([y[rng.integers(0, N, size=N)].mean() for _ in range(B)])
    bl = np.empty(B)
    for b in range(B):
        ds = rng.integers(0, k, size=k)
        bl[b] = np.concatenate([idx_by_day[d] for d in ds]).size and \
            float(np.concatenate([y[idx_by_day[d]] for d in ds]).mean())
    se_i, se_b = float(bi.std(ddof=1)), float(bl.std(ddof=1))
    ic, m0 = icc(y, g)
    pred = float(np.sqrt(1.0 + (m0 - 1.0) * ic))
    say(f"| {nm} | {y.mean():+.4f} | {se_i:.5f} | {se_b:.5f} | **{se_b/se_i:.3f}×** | {pred:.3f}× |")
    OUT5[nm] = dict(mean=round(float(y.mean()), 6), se_iid=round(se_i, 6), se_block=round(se_b, 6),
                    inflation=round(se_b / se_i, 4), icc_pred=round(pred, 4))
RES["RF5_bootstrap"] = OUT5
infl = OUT5["`R`"]["inflation"]
say("")
say(f"**RF5 判定（R）= {'BROKEN（比 >= 1.25）' if infl >= 1.25 else ('SURVIVED（比 ∈ [0.95,1.20]）' if 0.95 <= infl <= 1.20 else 'inconclusive（帯の間）')}**"
    f" — 実測 **{infl:.3f}×** vs c136 の **1.108×**")
RES["RF5_verdict"] = ("broken" if infl >= 1.25 else ("survived" if 0.95 <= infl <= 1.20 else "inconclusive"))
say("")

# ---- ICC_R と n_eff/N の不確実性（c136 は点推定で「確定」とした） ----
say("### RF5b — `ICC_R = +0.0326` と `n_eff/N = 0.815` の**不確実性**（c136 は点推定で判定した）")
say("")
rng2 = np.random.default_rng(RSEED + 12)
BB = 2000
ic_b = np.empty(BB); ne_b = np.empty(BB)
for b in range(BB):
    ds = rng2.integers(0, k, size=k)
    yy = np.concatenate([Rv[idx_by_day[d]] for d in ds])
    gg = np.concatenate([np.full(len(idx_by_day[d]), j) for j, d in enumerate(ds)])
    v, m0b = icc(yy, gg)
    ic_b[b] = v
    ne_b[b] = 1.0 / (1.0 + (m0b - 1.0) * v)
ic0, m00 = icc(Rv, g)
lo, hi = float(np.nanpercentile(ic_b, 5)), float(np.nanpercentile(ic_b, 95))
nlo, nhi = float(np.nanpercentile(ne_b, 5)), float(np.nanpercentile(ne_b, 95))
say(f"- `ICC_R` 点推定 **{ic0:+.4f}** ／ 日ブートストラップ 90% CI = **[{lo:+.4f}, {hi:+.4f}]**")
say(f"- `n_eff/N` 点推定 **{1.0/(1.0+(m00-1)*ic0):.3f}** ／ 90% CI = **[{nhi:.3f}, {nlo:.3f}]**（ICC と逆順）")
say(f"- **P4 の実質閾値 ICC = 0.036 を CI は {'跨ぐ' if lo <= 0.036 <= hi else '跨がない'}** "
    f"⇒ 「P4 = MISS」は {'測定ではなくコイン投げ（CI の幅が判定幅の ' + f'{(hi-lo)/0.036:.1f}' + ' 倍）' if lo <= 0.036 <= hi else '安定'}")
RES["RF5b"] = dict(icc=round(float(ic0), 6), ci=[round(lo, 6), round(hi, 6)],
                   neff=round(float(1.0 / (1.0 + (m00 - 1) * ic0)), 4), neff_ci=[round(nhi, 4), round(nlo, 4)],
                   straddles_p4=bool(lo <= 0.036 <= hi))
say("")

# ================= RF6 =================
say("## RF6 — 日の定義を変えると判定は生き残るか（申し送り §11-6 / H174）")
say("")


DST_END = datetime.datetime(2026, 11, 1, 6, 0, tzinfo=datetime.timezone.utc).timestamp()


def et_day(ts):
    """ET 取引日（17:00 ET 境界）。2026 の DST: 11/01 06:00 UTC に EDT(-4) → EST(-5)。"""
    off = -4 if ts < DST_END else -5
    lt = datetime.datetime.fromtimestamp(ts + off * 3600, datetime.timezone.utc)
    return (lt - datetime.timedelta(hours=17)).strftime("%Y-%m-%d")


def utc_day(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def jst_day(ts):
    return datetime.datetime.fromtimestamp(ts + 9 * 3600, datetime.timezone.utc).strftime("%Y-%m-%d")


n_ent = sum(1 for r in rows if r["entry_time"])
DEFS = [("UTC 退出日（c136）", [utc_day(r["exit_time"]) for r in rows]),
        ("ET 取引日 17:00 境界", [et_day(r["exit_time"]) for r in rows]),
        ("JST 退出日", [jst_day(r["exit_time"]) for r in rows])]
if n_ent == N:
    DEFS.append(("UTC **エントリ日**", [utc_day(r["entry_time"]) for r in rows]))
else:
    say(f"※ `entry_time` は {n_ent}/{N} 本にしか無いため**エントリ日セルは成立しない**（データの欠落を明示・憲章 1 条 7）。")
    say("")


def ca_band(y, gg, B=2000, seed=0):
    r = np.random.default_rng(seed)
    v = np.array([icc(r.permutation(y), gg)[0] for _ in range(B)])
    return float(np.nanpercentile(v, 5)), float(np.nanpercentile(v, 95)), float(np.nanmedian(v))


say("| 日の定義 | k | `hold` ICC | C-A 95% | 外 | `R` ICC | C-A 95% | 外 |")
say("|---|---|---|---|---|---|---|---|")
RF6 = {}
for nm, dl in DEFS:
    u, gg = np.unique(np.array(dl), return_inverse=True)
    row = [nm, len(u)]
    cells = {}
    for mn, y in (("hold", h), ("R", Rv)):
        ic = icc(y, gg)[0]
        _, hi95, _ = ca_band(y, gg, 2000, RSEED + 20 + len(u) + (0 if mn == "hold" else 1))
        cells[mn] = dict(icc=round(float(ic), 6), hi95=round(hi95, 6), outside=bool(ic > hi95))
        row += [f"{ic:+.4f}", f"{hi95:+.4f}", "**yes**" if ic > hi95 else "no"]
    say("| " + " | ".join(str(x) for x in row) + " |")
    RF6[nm] = dict(k=int(len(u)), **cells)
RES["RF6"] = RF6
nout = sum(1 for v in RF6.values() if v["hold"]["outside"])
say("")
say(f"`hold` が C-A 帯の外になった定義 = **{nout}/{len(RF6)}**  ⇒ "
    f"**{'BROKEN（定義依存）' if (len(RF6)-nout) >= 2 else 'SURVIVED（定義に頑健）'}**")
RES["RF6_verdict"] = ("broken" if (len(RF6) - nout) >= 2 else "survived")
say("")

# ================= RF7 =================
say("## RF7【追加・走る前に閾値宣言】c136 の P1（在 `ICC_R` = +0.1042）は**分割の運**か")
say("")
say("c136 は「在 40 日 / 外 32 日」の 1 分割で在だけ帯の外になり、外で符号反転した。")
say("**40/32 のランダム日分割を 500 本**引き、どちらかの半分で `ICC_R >= +0.1042` になる割合 q を測る。")
say("")
rng3 = np.random.default_rng(RSEED + 31)
NS = 500
hit = 0; mx = []
for _ in range(NS):
    perm = rng3.permutation(k)
    a, b_ = set(perm[:40].tolist()), set(perm[40:].tolist())
    best = -9.0
    for S in (a, b_):
        m = np.array([gi in S for gi in g])
        _u, gg = np.unique(g[m], return_inverse=True)
        v = icc(Rv[m], gg)[0]
        best = max(best, float(v))
    mx.append(best)
    if best >= 0.1042:
        hit += 1
q = hit / NS
say(f"- 500 分割の「良い方の半分の `ICC_R`」: 中央値 **{np.median(mx):+.4f}**・90 パーセンタイル **{np.percentile(mx,90):+.4f}**・最大 {max(mx):+.4f}")
say(f"- **q = P(どちらかの半分で ICC_R >= +0.1042) = {q:.3f}**")
say(f"- ⇒ **{'BROKEN（P1 は分割の拾い物）' if q >= 0.25 else ('SURVIVED（分割の運では説明できない）' if q < 0.10 else 'inconclusive')}**")
RES["RF7"] = dict(q=q, n_split=NS, med_best=round(float(np.median(mx)), 6),
                  p90_best=round(float(np.percentile(mx, 90)), 6),
                  verdict=("broken" if q >= 0.25 else ("survived" if q < 0.10 else "inconclusive")))
say("")

say(f"---\n経過 {time.time()-T0:.1f}s ／ 発注ゼロ・MT5 非接続・新規 scan ゼロ・台帳読取のみ・本番ファイル無改変。")
open(os.path.join(DATA, "rf136b_neff.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump(RES, open(os.path.join(DATA, "rf136b_neff.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n[written] data/rf136b_neff.md / .json", flush=True)
