"""Print one trajectory step-by-step plus its rule-extracted edges (for manual review)."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.oracle_alfworld import extract_edges  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    args = ap.parse_args()
    with open(args.episode) as f:
        traj = json.load(f)
    edges, targets = extract_edges(traj)
    print(f"task: {traj['task']}  type={traj['task_type']}  won={traj['won']}  n_steps={traj['n_steps']}")
    print(f"target_types: {targets}")
    print("--- steps ---")
    for s in traj["steps"]:
        obs = s["obs"].replace("\n", " | ")[:120]
        tag = "ACT " if s["kind"] == "act" else "    "
        print(f"[{s['idx']:2d}] {tag}{s['text'][:90]}")
        if s["kind"] == "act":
            print(f"          obs: {obs}")
    print(f"--- edges ({len(edges)}) ---")
    for e in sorted(edges, key=lambda e: (e["dst"], e["src"])):
        extra = f" entity={e['entity']}" if "entity" in e else ""
        print(f"  {e['src']:2d} -> {e['dst']:2d}  d={e['dist']:2d}  {e['rel']:12s}{extra}")


if __name__ == "__main__":
    main()
