"""TextCraft task files (run with PYTHONHASHSEED=0): data/tc_tasks_60.json (test, depth-stratified) + data/tc_train.json.

There is no canonical split in the AgentGym package, so we define one: all goals with recipe depth 2-4 whose expert
plan succeeds, shuffled per depth with Random(0); test = 24 depth-2 + 28 depth-3 + 8 depth-4 (of 11), rest = train
(few-shot source). Each entry stores the goal and its crafting-command list (reset_to replays it verbatim) and a
per-attempt step cap max_steps = clip(2 * gold_len + 10, 30, 60).
"""
import json
import os
import random
import sys

sys.path.insert(0, "/workspace/src")
from ctm.env_textcraft import TextCraft, crafting_tree, expert_plan  # noqa: E402

assert os.environ.get("PYTHONHASHSEED") == "0", "run with PYTHONHASHSEED=0"
N_TEST = {2: 24, 3: 28, 4: 8}
env, tree = TextCraft(), crafting_tree()
pool = {2: [], 3: [], 4: []}
for i in range(len(list(tree.item_recipes_min_depth(1)))):
    env.reset_to(f"tc:{i}")
    goal, commands = env.env.goal, env.env.commands
    d = tree.get_min_depth(goal)
    if d not in pool:
        continue
    plan = expert_plan(commands, goal)
    won = False
    for a in plan:
        _, done, won, _ = env.step(a)
        if done:
            break
    if not won:
        continue
    pool[d].append({"gamefile": f"tc:{i}", "task_type": f"textcraft_d{d}", "depth": d, "goal": goal,
                    "task": f"craft {goal.replace('minecraft:', '').replace('_', ' ')}", "commands": commands,
                    "gold": plan, "gold_len": len(plan), "max_steps": min(60, max(30, 2 * len(plan) + 10))})
rng = random.Random(0)
test, train = [], []
for d in (2, 3, 4):
    xs = pool[d][:]
    rng.shuffle(xs)
    test += xs[:N_TEST[d]]
    train += xs[N_TEST[d]:]
json.dump(test, open("/workspace/data/tc_tasks_60.json", "w"), indent=1)
json.dump(train, open("/workspace/data/tc_train.json", "w"), indent=1)
print({d: len(v) for d, v in pool.items()}, "test", len(test), "train", len(train))
print("test gold_len by depth:", {d: sum(t["gold_len"] for t in test if t["depth"] == d) / N_TEST[d] for d in N_TEST})
