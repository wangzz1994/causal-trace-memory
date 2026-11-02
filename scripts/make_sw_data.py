"""ScienceWorld data: 60 test games (2 test variations per task type, seed=0) and 2 ReAct few-shot
examples cut from gold action sequences of TRAIN variations, with an action-grammar audit."""
import json
import random
import re
import sys

sys.path.insert(0, "/workspace/src")
from ctm.env_sciworld import SciWorld  # noqa: E402
from ctm.paths import SW_FEWSHOT, SW_TASKS_60  # noqa: E402

SEED = 0
FEWSHOT_TASKS = ["find-non-living-thing", "power-component"]  # short gold paths, different topics

sw = SciWorld()
env = sw.env
rng = random.Random(SEED)
games = []
for name in env.get_task_names():
    env.load(name, 0)
    test = sorted(env.get_variations_test())
    train0 = sorted(env.get_variations_train())[0]
    env.load(name, train0, generateGoldPath=True)
    env.reset()
    gold_len = len(env.get_gold_action_sequence())
    cap = min(100, max(30, 2 * gold_len))  # per-trial step cap = clip(2 x gold length, 30, 100)
    for v in sorted(rng.sample(test, 2)):
        games.append({"gamefile": f"sw:{name}:{v}", "task_type": name, "gold_len_train0": gold_len, "max_steps": cap})
json.dump(games, open(SW_TASKS_60, "w"), indent=1)
print("per-trial step caps:", sorted({(g["task_type"], g["gold_len_train0"], g["max_steps"]) for g in games}, key=lambda x: x[1]))
print(f"wrote {len(games)} test games over {len(set(g['task_type'] for g in games))} task types -> {SW_TASKS_60}")

examples, audit = [], []
for name in FEWSHOT_TASKS:
    env.load(name, 0)
    var = sorted(env.get_variations_train())[0]
    env.load(name, var, generateGoldPath=True)
    obs, info = env.reset()
    gold = env.get_gold_action_sequence()
    desc = info["taskDesc"].replace("Task Description:", "").strip()
    lines = [obs.strip(), f"Your task is to: {desc[len('Your task is to'):].strip(' :')}"]
    for a in gold:
        audit.append((name, a, a in info["valid"]))
        obs, r, done, info = env.step(a)
        lines += [f"> {a}", obs.strip()]
    assert info["score"] >= 100, (name, info["score"])
    examples.append({"task_type": name, "variation": var, "split": "train", "n_actions": len(gold),
                     "text": "\n".join(lines)})
    print(f"few-shot {name} train var {var}: {len(gold)} gold actions, final score {info['score']}")

bad = [(n, a) for n, a, ok in audit if not ok]
print(f"grammar audit: {len(audit)} few-shot actions, {len(audit)-len(bad)} found in env valid actions; not found: {bad}")
print("few-shot verbs:", sorted({a.split(' ')[0] for _, a, _ in audit}))
json.dump({"examples": examples, "audit": {"n_actions": len(audit), "not_in_valid": bad}}, open(SW_FEWSHOT, "w"), indent=1)
sw.close()
