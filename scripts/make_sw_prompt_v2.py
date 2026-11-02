"""ScienceWorld prompt v2: action templates (not the full valid-action list) + focus/door rules, and a
few-shot pair: find-non-living-thing (full gold, from v1) + identify-life-stages-2 (gold prefix up to and
including the focus step: doors opened and rooms explored before focusing). Train variations only."""
import json
import sys

sys.path.insert(0, "/workspace/src")
from ctm.env_sciworld import SciWorld  # noqa: E402
from ctm.paths import WORKSPACE  # noqa: E402

OUT = f"{WORKSPACE}/configs/sw_fewshot_v2.json"
sw = SciWorld()
env = sw.env
env.load("boil", 0)
env.reset()
templates = [t for t in env.get_possible_actions() if t not in ("reset task", "task")]

examples, audit = [], []
for name, cut_at_focus in [("find-non-living-thing", False), ("identify-life-stages-2", True)]:
    env.load(name, 0)
    var = sorted(env.get_variations_train())[0]
    env.load(name, var, generateGoldPath=True)
    obs, info = env.reset()
    gold = env.get_gold_action_sequence()
    if cut_at_focus:
        gold = gold[: next(i for i, a in enumerate(gold) if a.startswith("focus on")) + 1]
    desc = info["taskDesc"].replace("Task Description:", "").strip()
    lines = [obs.strip(), f"Your task is to: {desc[len('Your task is to'):].strip(' :')}"]
    for a in gold:
        audit.append((name, a, a in info["valid"]))
        obs, r, done, info = env.step(a)
        assert not obs.startswith("No known action"), (name, a, obs)
        lines += [f"> {a}", obs.strip()]
    examples.append({"task_type": name, "variation": var, "split": "train", "n_actions": len(gold),
                     "truncated_at_focus": cut_at_focus, "final_score": info["score"], "text": "\n".join(lines)})
    print(f"{name} train var {var}: {len(gold)} actions{' (prefix up to focus)' if cut_at_focus else ''}, score {info['score']}")
bad = [(n, a) for n, a, ok in audit if not ok]
print(f"grammar audit: {len(audit)} actions, {len(audit) - len(bad)} verbatim in valid actions; accepted but not verbatim: {bad}")
json.dump({"templates": templates, "examples": examples, "audit": {"n_actions": len(audit), "not_verbatim": bad}},
          open(OUT, "w"), indent=1)
print(f"{len(templates)} templates -> {OUT}")
sw.close()
