"""Condensed per-trial view of MT episodes: separators, memory carry-over, reuse of earlier trials."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.oracle_alfworld import extract_edges  # noqa: E402
from ctm.eval.metrics import redundant_visits, strict_success  # noqa: E402

run = Path(sys.argv[1])
for f in sorted((run / "episodes").glob("ep_*.json")):
    t = json.load(open(f))
    print(f"===== {f.stem}  {t['task_type']}  task={t['task']!r}")
    print(f"  trials={t['trials']}  won_at_trial={t['won_at_trial']}  strict={strict_success(t)}  "
          f"init_state_identical={t['init_state_identical']}  redundant_visits={redundant_visits(t)}")
    cur = None
    for s in t["steps"]:
        if s["kind"] == "trial_sep":
            print(f"  [{s['idx']:2d}] SEP  {s['text']}")
            continue
        if s.get("trial") != cur:
            cur = s.get("trial")
            print(f"  -- trial {cur}: first step idx={s['idx']} mem_tokens={s['mem_tokens']} prompt_tokens={s['prompt_tokens']}")
        if s["kind"] == "act":
            print(f"  [{s['idx']:2d}] {s['text'][:60]:60s} | {s['obs'][:70]}")
        else:
            print(f"  [{s['idx']:2d}] {s['text'][:130]}")
    edges, _ = extract_edges(t)
    cross = [e for e in edges if e["trial_src"] != e["trial_dst"]]
    print(f"  cross-trial edges: {[(e['src'], e['dst'], e['rel'], e.get('entity')) for e in cross]}")
