"""CEM v0.4 few-shot for TextCraft (configs/tc_cem_fewshot.json): 3 windows from train-split games, observations
from the real env, answers written by hand below (sightings = items now in the inventory, location 'inventory';
failures = commands without effect, cause 'unknown' (derived from the env message later); trial_outcome at a trial end).
"""
import json
import sys

sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import CEMLedgerV4TC, user_msg  # noqa: E402
from ctm.env_textcraft import TextCraft  # noqa: E402
from ctm.paths import TC_CEM_FEWSHOT, TC_TRAIN  # noqa: E402
from ctm.prompts import TRIAL_SEP_TEMPLATE  # noqa: E402
from ctm.types import Step  # noqa: E402

train = {t["gamefile"]: t for t in json.load(open(TC_TRAIN))}
env = TextCraft([TC_TRAIN])


def find(goal):
    return next(t for t in train.values() if t["goal"] == f"minecraft:{goal}")


def window(t, actions, start=0):
    header, task, _ = env.reset_to(t["gamefile"])
    steps, i = [], start
    for a in actions:
        if a == "SEP":
            env.reset_to(t["gamefile"])
            steps.append(Step(idx=i, kind="trial_sep", text=TRIAL_SEP_TEMPLATE.format(prev=1, next=2), obs=""))
        elif a.startswith("think:"):
            steps.append(Step(idx=i, kind="think", text=a, obs="OK."))
        else:
            obs, *_ = env.step(a)
            steps.append(Step(idx=i, kind="act", text=a, obs=obs))
        i += 1
    L = CEMLedgerV4TC(task, None, fewshot=[])
    return user_msg(task, header, L, steps), steps


EX = []
# W1: 'get' of an intermediate fails; fetch the basic ingredient; craft the intermediate
t = find("target")
user, st = window(t, ["get 1 hay block", "think: hay block must be crafted from 9 wheat.", "get 9 wheat",
                      "craft 1 hay block using 9 wheat", "get 4 redstone"])
assert [s.obs for s in st][0] == "Could not find hay block", st[0].obs
EX.append({"game": t["gamefile"], "split": "train", "covers": ["get of a craftable item", "crafting an intermediate"],
           "user": user, "answer": {
               "sightings": [{"entity": "wheat", "location": "inventory"}, {"entity": "hay block", "location": "inventory"},
                             {"entity": "redstone", "location": "inventory"}],
               "searched_empty": [],
               "effects": [{"action": "get 1 hay block", "changed": False, "location_after": None, "holding_after": None},
                           {"action": "get 9 wheat", "changed": True, "location_after": None, "holding_after": None},
                           {"action": "craft 1 hay block using 9 wheat", "changed": True, "location_after": None,
                            "holding_after": None},
                           {"action": "get 4 redstone", "changed": True, "location_after": None, "holding_after": None}],
               "failures": [{"action": "get 1 hay block", "cause": "unknown", "next_action": "get 9 wheat"}],
               "trial_outcome": None}})
# W2: generic ingredient written as the tag ('planks') fails; wrong count fails; fixed with the specific kind
t = find("trapped_chest")
user, st = window(t, ["get 3 oak logs", "craft 4 oak planks using 1 oak logs", "craft 4 stick using 2 planks",
                      "craft 4 stick using 1 oak planks", "craft 4 stick using 2 oak planks", "inventory"])
obs = [s.obs for s in st]
assert obs[2].startswith("Could not find enough items") and obs[3].startswith("Could not find"), obs
EX.append({"game": t["gamefile"], "split": "train", "covers": ["generic ingredient", "wrong count", "inventory"],
           "user": user, "answer": {
               "sightings": [{"entity": "oak logs", "location": "inventory"}, {"entity": "oak planks", "location": "inventory"},
                             {"entity": "stick", "location": "inventory"}],
               "searched_empty": [],
               "effects": [{"action": a, "changed": c, "location_after": None, "holding_after": None}
                           for a, c in [("get 3 oak logs", True), ("craft 4 oak planks using 1 oak logs", True),
                                        ("craft 4 stick using 2 planks", False), ("craft 4 stick using 1 oak planks", False),
                                        ("craft 4 stick using 2 oak planks", True), ("inventory", True)]],
               "failures": [{"action": "craft 4 stick using 2 planks", "cause": "unknown",
                             "next_action": "craft 4 stick using 1 oak planks"},
                            {"action": "craft 4 stick using 1 oak planks", "cause": "unknown",
                             "next_action": "craft 4 stick using 2 oak planks"}],
               "trial_outcome": None}})
# W3: end of a failed attempt (missing ingredient) -> trial outcome
t = find("target")
user, st = window(t, ["get 9 wheat", "craft 1 hay block using 9 wheat", "craft 1 target using 1 hay block, 4 redstone",
                      "craft 1 target using 1 hay block, 4 redstone", "SEP"], start=24)
assert st[2].obs.startswith("Could not find enough items"), st[2].obs
EX.append({"game": t["gamefile"], "split": "train", "covers": ["missing ingredient", "repeated failure", "trial end"],
           "user": user, "answer": {
               "sightings": [{"entity": "wheat", "location": "inventory"}, {"entity": "hay block", "location": "inventory"}],
               "searched_empty": [],
               "effects": [{"action": "get 9 wheat", "changed": True, "location_after": None, "holding_after": None},
                           {"action": "craft 1 hay block using 9 wheat", "changed": True, "location_after": None,
                            "holding_after": None},
                           {"action": "craft 1 target using 1 hay block, 4 redstone", "changed": False,
                            "location_after": None, "holding_after": None},
                           {"action": "craft 1 target using 1 hay block, 4 redstone", "changed": False,
                            "location_after": None, "holding_after": None}],
               "failures": [{"action": "craft 1 target using 1 hay block, 4 redstone", "cause": "unknown",
                             "next_action": None}],
               "trial_outcome": "Trial failed: got 9 wheat and crafted 1 hay block, but never fetched the 4 redstone "
                                "needed to craft the target."}})
json.dump({"examples": EX}, open(TC_CEM_FEWSHOT, "w"), indent=1)
for e in EX:
    print(e["user"][-700:], "\n->", json.dumps(e["answer"])[:300], "\n")
