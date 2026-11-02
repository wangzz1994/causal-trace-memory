"""ALFWorld-MT game set: 5 per task type from data/tasks_50.json (seed=0), round-robin interleaved."""
import json
import random
import sys
from collections import defaultdict

sys.path.insert(0, "/workspace/src")
from ctm.paths import TASKS_50  # noqa: E402

SEED = 0
PER_TYPE = 5
OUT = "/workspace/data/tasks_mt30.json"

tasks = json.load(open(TASKS_50))
by_type = defaultdict(list)
for t in tasks:
    by_type[t["task_type"]].append(t)
types = list(dict.fromkeys(t["task_type"] for t in tasks))  # keep tasks_50 type order

rng = random.Random(SEED)
per_type = [rng.sample(by_type[tt], PER_TYPE) for tt in types]
picks = [lst[i] for i in range(PER_TYPE) for lst in per_type]

json.dump(picks, open(OUT, "w"), indent=2)
print(f"wrote {len(picks)} games -> {OUT}")
print("first 6 types:", [p["task_type"] for p in picks[:6]])
