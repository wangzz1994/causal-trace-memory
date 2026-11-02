"""Causal-edge statistics on real TextCraft trajectories (oracle_textcraft) -> results/TC_EDGES.md (appended).

usage: tc_edge_stats.py RUN [RUN ...]   (run dirs under results/)
"""
import collections
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.oracle_textcraft import extract_edges  # noqa: E402

R = Path(os.environ.get("NIGHT_R", "/workspace/results"))
lines = []
for run in sys.argv[1:]:
    eps = [json.load(open(f)) for f in sorted((R / run / "episodes").glob("ep_*.json"))]
    E = [(e, x) for e in eps for x in extract_edges(e)[0]]
    d2 = [x for _, x in E if x["dist"] >= 2]
    rel = collections.Counter(x["rel"] for x in d2)
    b = collections.Counter("2-5" if x["dist"] <= 5 else "6-15" if x["dist"] <= 15 else ">15" for x in d2)
    cross = [x for x in d2 if x["trial_src"] != x["trial_dst"]]
    failed = [e for e in eps if not e.get("won_at_trial") or e["won_at_trial"] > 1]
    lines += [f"## {run} — {len(eps)} games ({len(failed)} needed >1 attempt) — {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}",
              f"- edges d>=2: {len(d2)} ({len(d2)/max(1,len(eps)):.1f}/game); by type {dict(rel)}",
              f"- by distance: 2-5 {b['2-5']}, 6-15 {b['6-15']}, >15 {b['>15']}",
              f"- cross-attempt: {len(cross)} (all 'informs'? {all(x['rel'] == 'informs' for x in cross)}), "
              f"of which d>15: {sum(x['dist'] > 15 for x in cross)}; games with >=1 cross-attempt edge: "
              f"{len({id(e) for e, x in E if x['dist'] >= 2 and x['trial_src'] != x['trial_dst']})}", ""]
with open(R / "TC_EDGES.md", "a") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
