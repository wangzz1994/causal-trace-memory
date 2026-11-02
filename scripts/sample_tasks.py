"""Stratified sample of eval_in_distribution ALFWorld games (140 total), 50 games across 6 task types.

Writes data/tasks_50.json: list of {gamefile, task_type}.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.env import AlfredTW  # noqa: E402
from ctm.paths import TASKS_50  # noqa: E402

SEED = 0
OUT = Path(TASKS_50)
# ALFWorld's six task types (see alfworld/agents/environment/alfred_tw_env.py TASK_TYPES).
TASK_TYPES = [
    "pick_and_place_simple",
    "look_at_obj_in_light",
    "pick_clean_then_place_in_recep",
    "pick_heat_then_place_in_recep",
    "pick_cool_then_place_in_recep",
    "pick_two_obj_and_place",
]
TARGET_TOTAL = 50


def task_type_from_gamefile(gf: str) -> str:
    # ALFWorld game paths look like .../<task_type>-<obj>-<...>/trial_T<...>/game.tw-pddl
    # The task_type is the leading segment of the parent-of-trial directory.
    parts = Path(gf).parts
    # find segment that starts with one of TASK_TYPES
    for p in parts:
        for t in TASK_TYPES:
            if p.startswith(t + "-") or p == t:
                return t
    raise ValueError(f"unknown task_type in {gf}")


def main():
    env = AlfredTW()
    games = env.gamefiles
    by_type = defaultdict(list)
    for gf in games:
        t = task_type_from_gamefile(gf)
        by_type[t].append(gf)

    print("eval_in_distribution counts by task_type:")
    for t in TASK_TYPES:
        print(f"  {t}: {len(by_type[t])}")

    rng = random.Random(SEED)
    # Target = 50 across 6 types -> start with floor(50/6)=8, +1 for first (50-48)=2 types.
    base, extra = divmod(TARGET_TOTAL, len(TASK_TYPES))
    per_type = []
    for i, t in enumerate(TASK_TYPES):
        want = base + (1 if i < extra else 0)
        pool = sorted(by_type[t])  # deterministic order
        want = min(want, len(pool))
        chosen = rng.sample(pool, want)
        per_type.append([{"gamefile": gf, "task_type": t} for gf in chosen])

    # Round-robin interleave so that the first N (any N) covers all types.
    picks = []
    for round_idx in range(max(len(lst) for lst in per_type)):
        for lst in per_type:
            if round_idx < len(lst):
                picks.append(lst[round_idx])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(picks, f, indent=2)
    print(f"wrote {len(picks)} tasks -> {OUT}")

    # Report sampled counts
    sampled_counts = defaultdict(int)
    for p in picks:
        sampled_counts[p["task_type"]] += 1
    print("sampled per task_type:")
    for t in TASK_TYPES:
        print(f"  {t}: {sampled_counts[t]}")


if __name__ == "__main__":
    main()
