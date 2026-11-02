"""Checkpoint report for an ALFWorld-MT run: SR@k (env and strict), per-type SR@K, trials to win,
cross-trial redundant visits, rule-oracle edge stats with cross-trial edges split out."""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.oracle_alfworld import extract_edges  # noqa: E402
from ctm.eval.causal_recall import DIST_BUCKETS, bucket_of  # noqa: E402
from ctm.eval.metrics import redundant_visits, strict_success  # noqa: E402

run = Path(sys.argv[1])
trajs = [json.load(open(f)) for f in sorted((run / "episodes").glob("ep_*.json"))]
K = max(len(t["trials"]) for t in trajs) if trajs else 3
K = max(K, json.load(open(run / "summary.json")).get("trials", K)) if (run / "summary.json").exists() else K
n = len(trajs)


def at(t, k, strict):
    w = t.get("won_at_trial")
    return w is not None and w <= k and (not strict or strict_success(t))


print(f"=== {run.name}: {n} games, K={K} ===")
for label, strict in [("env   ", False), ("strict", True)]:
    print(f"SR@k {label}: " + "  ".join(f"@{k}={100*sum(at(t, k, strict) for t in trajs)/n:5.1f}%" for k in range(1, K + 1)))
fake = [i for i, t in enumerate(trajs) if t["won"] and not strict_success(t)]
print(f"fake wins (env won, strict not): {fake}")

by_type = defaultdict(list)
for t in trajs:
    by_type[t["task_type"]].append(t)
print(f"\nper-type SR@{K} (env / strict):")
for tt, ts in by_type.items():
    e = sum(at(t, K, False) for t in ts)
    s = sum(at(t, K, True) for t in ts)
    print(f"  {tt:32s} n={len(ts)}  env={e}/{len(ts)}  strict={s}/{len(ts)}")

won = [t for t in trajs if t.get("won_at_trial") is not None]
won_strict = [t for t in won if strict_success(t)]
dist = Counter(t["won_at_trial"] for t in won_strict)
print(f"\nmean trials to success (strict wins, n={len(won_strict)}): "
      + (f"{sum(t['won_at_trial'] for t in won_strict)/len(won_strict):.2f}" if won_strict else "-")
      + f"   distribution: {dict(sorted(dist.items()))}")
steps = [next(x["n_steps"] for x in t["trials"] if x["won"]) for t in won_strict]
print(f"mean steps in winning trial: {sum(steps)/len(steps):.1f}" if steps else "mean steps in winning trial: -")

rv = [redundant_visits(t) for t in trajs]
red, tot = sum(r for r, _ in rv), sum(x for _, x in rv)
per = [r / x for r, x in rv if x]
print(f"cross-trial redundant visit rate: micro {100*red/tot:.1f}% ({red}/{tot})" if tot else "redundant: -",
      f"  macro {100*sum(per)/len(per):.1f}% (n_games={len(per)})" if per else "")

print("\n=== rule-v2 oracle edges ===")
in_c, cross_c = defaultdict(Counter), defaultdict(Counter)
for t in trajs:
    for e in extract_edges(t)[0]:
        (cross_c if e["trial_src"] != e["trial_dst"] else in_c)[e["rel"]][bucket_of(e["dist"])] += 1
for title, c in [("within-trial", in_c), ("cross-trial", cross_c)]:
    print(f"{title}:  {'rel':13s} {'total':>6s} " + " ".join(f"{b:>6s}" for b in DIST_BUCKETS))
    for rel in ["enables", "causes_retry", "supplies"]:
        print(f"{'':14s}{rel:13s} {sum(c[rel].values()):6d} " + " ".join(f"{c[rel][b]:6d}" for b in DIST_BUCKETS))
