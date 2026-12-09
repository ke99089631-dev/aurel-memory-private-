# -*- coding: utf-8 -*-
"""refute c97 — probe: 台帳とキャッシュの素の構造を独立に確認（読取のみ）。"""
import json, os, collections, datetime as dt

ROOT = r"C:\Users\user\.aurel\memory\projects\discretionary\live"
RES = os.path.join(ROOT, "AUREL_RESEARCH")

def lines(path):
    with open(path, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                try:
                    yield json.loads(ln)
                except Exception:
                    pass

for name in ("setup_ledger.jsonl", "setup_ledger_15m.jsonl"):
    path = os.path.join(ROOT, name)
    kinds = collections.Counter()
    keys_setup = collections.Counter()
    keys_upd = collections.Counter()
    n = 0
    for o in lines(path):
        n += 1
        k = o.get("kind")
        kinds[k] += 1
        if k == "setup":
            keys_setup.update(o.keys())
        elif k == "update":
            keys_upd.update(o.keys())
    print("=" * 90)
    print(name, "rows", n, dict(kinds))
    print("  setup keys :", sorted(keys_setup))
    print("  update keys:", sorted(keys_upd))

# 畳み込み（c97e と同一ロジックを独立に書き直す）
SKIP = {"kind", "target", "logged_at"}
def fold(path):
    state, order = {}, []
    for o in lines(path):
        if o.get("kind") == "setup" and o.get("id") is not None:
            state[o["id"]] = dict(o); order.append(o["id"])
        elif o.get("kind") == "update" and o.get("target") in state:
            for k, v in o.items():
                if k not in SKIP:
                    state[o["target"]][k] = v
    return [state[s] for s in order]

for name in ("setup_ledger.jsonl", "setup_ledger_15m.jsonl"):
    rows = fold(os.path.join(ROOT, name))
    print("=" * 90)
    print(name, "folded", len(rows))
    print("  status:", collections.Counter(r.get("status") for r in rows).most_common())
    cl = [r for r in rows if r.get("status") == "closed"]
    print("  closed:", len(cl),
          "R None:", sum(1 for r in cl if r.get("R") is None),
          "exit_reason None:", sum(1 for r in cl if r.get("exit_reason") is None),
          "tp None:", sum(1 for r in cl if r.get("tp") is None),
          "mfe None:", sum(1 for r in cl if r.get("mfe_R") is None),
          "hold None:", sum(1 for r in cl if r.get("hold_bars") is None))
    # 非 closed の素性
    nc = [r for r in rows if r.get("status") != "closed"]
    print("  non-closed status x has_R:",
          collections.Counter((r.get("status"), r.get("R") is not None) for r in nc).most_common())
    ok = [r for r in cl if r.get("R") is not None and r.get("exit_reason") is not None]
    ts = sorted(r.get("entry_time") or r.get("break_time") or 0 for r in ok)
    f = lambda u: dt.datetime.utcfromtimestamp(u).strftime("%Y-%m-%d %H:%M")
    print("  usable", len(ok), "entry span", f(ts[0]), "->", f(ts[-1]))
    xt = [r.get("exit_time") for r in ok if r.get("exit_time")]
    print("  exit_time present", len(xt), "max", f(max(xt)) if xt else None)
    print("  exit_reason:", collections.Counter(r.get("exit_reason") for r in ok).most_common())
    # 1 日あたりの本数（クラスタ構造）
    days = collections.Counter((r.get("entry_time") or 0) // 86400 for r in ok)
    v = sorted(days.values())
    print("  trades/day: n_days", len(days), "median", v[len(v)//2], "max", max(v),
          "mean %.2f" % (len(ok)/len(days)))
    print("  sample row:", {k: rows[0].get(k) for k in sorted(rows[0]) if k not in ("logged_at",)})

cache = json.load(open(os.path.join(RES, "data", "c1_reaccel_paths_2010_2026.json"), encoding="utf-8"))
print("=" * 90)
print("cache top keys:", list(cache.keys()))
for k in cache:
    if k != "trades":
        print("  ", k, "=", str(cache[k])[:400])
T = cache["trades"]
print("trades", len(T), "keys", sorted(T[0].keys()))
print("sample:", {k: (str(T[0][k])[:80]) for k in sorted(T[0])})
print("exit_reason:", collections.Counter(t["exit_reason"] for t in T).most_common())
c24 = [t for t in T if t["year"] >= 2024]
print("2024+ n", len(c24))
d24 = collections.Counter(t["entry_time"] // 86400 for t in c24)
v = sorted(d24.values())
print("cache2024+ trades/day: n_days", len(d24), "median", v[len(v)//2], "max", max(v),
      "mean %.2f" % (len(c24)/len(d24)))
print("cache entry span",
      dt.datetime.utcfromtimestamp(min(t["entry_time"] for t in T)).strftime("%Y-%m-%d"),
      "->", dt.datetime.utcfromtimestamp(max(t["entry_time"] for t in T)).strftime("%Y-%m-%d"))
