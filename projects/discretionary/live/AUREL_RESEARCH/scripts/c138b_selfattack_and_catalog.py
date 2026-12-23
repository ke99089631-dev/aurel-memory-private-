# -*- coding: utf-8 -*-
"""
[c138b] c138a の自分の結論を同一サイクル内でコードで壊しにいく（補遺 C）＋ H177 情報時刻カタログ。
T1 : F3 の「独立」は、母集団の delta_log レンジのどれだけを見た上での主張か（打ち切りの定量化）
T2 : ★ 尾部へ F3 を延長する — 「setup 行に R が書かれた建玉」（= バックフィル再構成・delta_log 巨大）
      vs 「update 行で R が付いた建玉」（= 実時間追跡）の成績比較
T3 : バックフィル事象の特定（いつ観測器が止まり、どの期間を後から埋めたか）
T4 : H177 情報時刻カタログ — 各フィールドが初めて台帳に現れる時刻 − break_time
読取のみ・新規 scan ゼロ・MT5 非接続・発注ゼロ。
"""
import os, sys, json, datetime, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
LIVE = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
from rf137_common import rankdata, pearson, spearman, utcday, jst_epoch

FREEZE = "2026-12-24 06:00:00"
START_DAY = "2026-09-24"
LANES = [("M5", "setup_ledger.jsonl", 300), ("M15", "setup_ledger_15m.jsonl", 900)]
SEED = 20261224
B = 2000
HOUR = 3600.0
FIELDS = ["entry_time", "mfe_R", "mae_R", "hold_bars", "spread_pt", "slip_pt",
          "exit_time", "exit_reason", "R", "outcome", "reaccel", "frozen", "status"]

L = []
OUT = {"freeze": FREEZE, "seed": SEED, "lanes": {}}
def say(s=""):
    L.append(s); print(s)


def scan(fn):
    setups, firstfield, best, setupR = {}, {}, {}, {}
    with open(os.path.join(LIVE, fn), encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            la = d.get("logged_at") or ""
            if la and la > FREEZE:
                continue
            k = d.get("kind")
            if k == "setup":
                bt = d.get("break_time")
                if isinstance(bt, (int, float)) and d.get("id"):
                    tid = d["id"]
                    setups[tid] = dict(bt=int(bt), la=la, la_ep=jst_epoch(la))
                    ff = firstfield.setdefault(tid, {})
                    for q in FIELDS:
                        if d.get(q) is not None and q not in ff:
                            ff[q] = jst_epoch(la)
                    if d.get("R") is not None and d.get("exit_reason"):
                        setupR[tid] = d
            elif k == "update":
                tid = d.get("target")
                if not tid:
                    continue
                ff = firstfield.setdefault(tid, {})
                for q in FIELDS:
                    if d.get(q) is not None and q not in ff:
                        ff[q] = jst_epoch(la)
                if d.get("R") is None or not d.get("exit_reason"):
                    continue
                if tid not in best or la >= best[tid][0]:
                    best[tid] = (la, d)
    return setups, firstfield, best, setupR


def perm_diff(a, b, rng, B=B, stat=np.mean):
    """片側でなく両側用の置換帰無帯（a,b の群ラベルを置換）"""
    obs = stat(a) - stat(b)
    pool = np.concatenate([a, b]); na = len(a)
    out = np.empty(B)
    for i in range(B):
        p = rng.permutation(pool)
        out[i] = stat(p[:na]) - stat(p[na:])
    lo, hi = float(np.percentile(out, 5)), float(np.percentile(out, 95))
    p2 = float((np.abs(out) >= abs(obs)).mean())
    return float(obs), lo, hi, p2


say("# [c138b] 自己反証（補遺 C）＋ H177 情報時刻カタログ")
say()
say(f"凍結 `logged_at <= {FREEZE}` ・ seed {SEED} ・ 置換 B={B} ・ 読取のみ")
say()

for lane, fn, bar in LANES:
    rng = np.random.default_rng(SEED + (0 if lane == "M5" else 1))
    setups, firstfield, best, setupR = scan(fn)
    say(f"## 車線 {lane}")
    say()

    dl_all = np.array([setups[i]["la_ep"] - setups[i]["bt"] for i in setups], float)
    closed_ids = [t for t in best if t in setups and utcday(setups[t]["bt"]) >= START_DAY]
    dl_cl = np.array([setups[t]["la_ep"] - setups[t]["bt"] for t in closed_ids], float)

    # ---------- T1: 打ち切りの定量化 ----------
    say("### T1 — F3 の「独立」は母集団のレンジのどれだけを見たか（★事前固定 §3 の縛り）")
    say()
    say("| 母集団 | n | min | p50 | p95 | p99 | **max** | レンジ比(max/min) |")
    say("|---|---|---|---|---|---|---|---|")
    for nm, a in (("全 setup（観測器の母集団）", dl_all), ("閉じた建玉（F3 の検定母数）", dl_cl)):
        say(f"| {nm} | {len(a)} | {a.min():,.0f} | {np.median(a):,.0f} | "
            f"{np.percentile(a,95):,.0f} | {np.percentile(a,99):,.0f} | **{a.max():,.0f}** | {a.max()/max(a.min(),1):,.0f}× |")
    cov = float(dl_cl.max() / dl_all.max())
    lost = float((dl_all > dl_cl.max()).mean())
    say()
    say(f"⇒ **F3 が見たレンジは母集団の上端の {cov*100:.2f}%**（{dl_cl.max():,.0f} s / {dl_all.max():,.0f} s）。"
        f"母集団の **{lost*100:.1f}%** の setup は、F3 の検定母数に**一本も代表がいない遅延帯**にいる。")
    say()

    # ---------- T2: 尾部へ F3 を延長 ----------
    say("### T2 ★ — 尾部で成績を比較する（`setup` 行に R が書かれた＝バックフィル再構成 vs `update` 行＝実時間追跡）")
    say()
    sid = [t for t in setupR if utcday(setups[t]["bt"]) >= "2000-01-01"]
    if len(sid) >= 10 and len(closed_ids) >= 30:
        Rs = np.array([float(setupR[t]["R"]) for t in sid], float)
        Rl = np.array([float(best[t][1]["R"]) for t in closed_ids], float)
        dls = np.array([setups[t]["la_ep"] - setups[t]["bt"] for t in sid], float)
        say("| 群 | n | median delta_log (s) | 平均 R | median R | 勝率(R>0) | mean mfe_R |")
        say("|---|---|---|---|---|---|---|")
        for nm, ids_, RR in (("バックフィル再構成（setup 行に R）", sid, Rs),
                             ("実時間追跡（update 行に R）", closed_ids, Rl)):
            dd = np.array([setups[t]["la_ep"] - setups[t]["bt"] for t in ids_], float)
            src = setupR if nm.startswith("バック") else {t: best[t][1] for t in ids_}
            mf = np.array([src[t].get("mfe_R") for t in ids_ if isinstance(src[t].get("mfe_R"), (int, float))], float)
            say(f"| {nm} | {len(ids_)} | {np.median(dd):,.0f} | **{RR.mean():+.4f}** | {np.median(RR):+.4f} | "
                f"{(RR>0).mean()*100:.1f}% | {mf.mean() if len(mf) else float('nan'):+.3f} |")
        obs, lo, hi, p2 = perm_diff(Rs, Rl, rng)
        obs_m, lo_m, hi_m, p2_m = perm_diff(np.sign(Rs) > 0, np.sign(Rl) > 0, rng)
        say()
        say(f"平均 R の差（backfill − live）= **{obs:+.4f}** ・ 置換 90% 帯 [{lo:+.4f}, {hi:+.4f}] ・ "
            f"両側 p = **{p2:.4f}** → {'**帯の外**' if (obs<lo or obs>hi) else '帯の中'}")
        say(f"勝率の差 = **{obs_m*100:+.1f} pt** ・ 帯 [{lo_m*100:+.1f}, {hi_m*100:+.1f}] pt ・ p = **{p2_m:.4f}**"
            f" → {'**帯の外**' if (obs_m<lo_m or obs_m>hi_m) else '帯の中'}")
        say()
        say(f"delta_log の中央値は backfill 群 {np.median(dls):,.0f} s vs live 群 {np.median(dl_cl):,.0f} s "
            f"= **{np.median(dls)/max(np.median(dl_cl),1):,.0f}×**。T1 の空白帯をこの群が埋める。")
        OUT["lanes"].setdefault(lane, {})["T2"] = dict(
            n_backfill=len(sid), n_live=len(closed_ids), R_backfill=float(Rs.mean()),
            R_live=float(Rl.mean()), diff=obs, null=[lo, hi], p=p2,
            win_diff=float(obs_m), win_p=float(p2_m))
    else:
        say(f"n 不足（backfill {len(sid)} / live {len(closed_ids)}）")
    say()

    # ---------- T3: バックフィル事象 ----------
    say("### T3 — 観測器はいつ止まり、どこを後から埋めたか（バックフィル事象の特定）")
    say()
    ids = sorted(setups, key=lambda t: setups[t]["la_ep"])
    ev = []
    cur = []
    for t in ids:
        if cur and (setups[t]["la_ep"] - setups[cur[-1]]["la_ep"]) > 60:
            if len(cur) >= 3:
                ev.append(cur)
            cur = []
        cur.append(t)
    if len(cur) >= 3:
        ev.append(cur)
    ev.sort(key=len, reverse=True)
    say("| 書込時刻（JST） | 件数 | 埋めた break 期間 | 最大 delta_log | 建玉化率 |")
    say("|---|---|---|---|---|")
    for g in ev[:6]:
        bts = sorted(setups[t]["bt"] for t in g)
        dmax = max(setups[t]["la_ep"] - setups[t]["bt"] for t in g)
        conv = np.mean([1.0 if (t in best or t in setupR) else 0.0 for t in g])
        say(f"| {setups[g[0]]['la'][:16]} | **{len(g)}** | {utcday(bts[0])} 〜 {utcday(bts[-1])} | "
            f"{dmax:,.0f} s ({dmax/86400:.1f} 日) | {conv*100:.0f}% |")
    say()

    # ---------- T4: H177 情報時刻カタログ ----------
    say("### T4 — ★H177 情報時刻カタログ（各フィールドが**初めて台帳に現れた**時刻 − `break_time`）")
    say()
    say("| フィールド | 出現 id 数 | p50 (s) | p50 (バー) | p95 (s) | **> 1h の割合** | 情報時刻の分類 |")
    say("|---|---|---|---|---|---|---|")
    cat = {}
    for q in FIELDS:
        v = np.array([firstfield[t][q] - setups[t]["bt"]
                      for t in setups if q in firstfield.get(t, {}) and np.isfinite(firstfield[t].get(q, np.nan))], float)
        if len(v) == 0:
            continue
        p50, p95 = float(np.median(v)), float(np.percentile(v, 95))
        frac = float((v > HOUR).mean())
        klass = ("建玉前に既知" if p50 <= 2 * bar and frac < 0.05 else
                 "建玉前に既知だが裾で遅延" if p50 <= 2 * bar else "決済後にしか存在しない")
        cat[q] = dict(n=len(v), p50=p50, p95=p95, frac_gt1h=frac, klass=klass)
        say(f"| `{q}` | {len(v)} | {p50:,.0f} | {p50/bar:.2f} | {p95:,.0f} | {frac*100:.1f}% | {klass} |")
    say()
    OUT["lanes"].setdefault(lane, {}).update(dict(
        T1=dict(pop_max=float(dl_all.max()), closed_max=float(dl_cl.max()),
                coverage=cov, frac_unrepresented=lost,
                pop_n=len(dl_all), closed_n=len(dl_cl)),
        T3=[dict(logged=setups[g[0]]["la"], n=len(g),
                 span=[utcday(min(setups[t]["bt"] for t in g)), utcday(max(setups[t]["bt"] for t in g))])
            for g in ev[:6]],
        T4=cat))
    say("---")
    say()

with open(os.path.join(DATA, "c138b_selfattack_catalog.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, ensure_ascii=False, indent=1, default=str)
with open(os.path.join(DATA, "c138b_selfattack_catalog.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("\n[written] data/c138b_selfattack_catalog.{json,md}")
