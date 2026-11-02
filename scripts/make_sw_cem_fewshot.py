"""CEM few-shot for ScienceWorld: 3 short windows from TRAIN variations with hand-written answers
(no rule oracle exists for ScienceWorld). Observations are produced by replaying the actions in the env."""
import json
import sys

sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import user_msg  # noqa: E402
from ctm.env_sciworld import SciWorld  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402

N = None
WINDOWS = [
    ("find-non-living-thing", ["go to kitchen", "open door to kitchen", "go to kitchen", "look around", "focus on cupboard"],
     {"effects": [
         {"action": "go to kitchen", "changed": False, "location_after": "hallway", "holding_after": N},
         {"action": "open door to kitchen", "changed": True, "location_after": "hallway", "holding_after": N},
         {"action": "go to kitchen", "changed": True, "location_after": "kitchen", "holding_after": N},
         {"action": "look around", "changed": True, "location_after": "kitchen", "holding_after": N},
         {"action": "focus on cupboard", "changed": True, "location_after": "kitchen", "holding_after": N}],
      "failures": [{"action": "go to kitchen", "cause": "unknown", "next_action": "open door to kitchen"}],
      "sightings": [{"entity": "cupboard", "location": "kitchen"}], "searched_empty": [], "trial_outcome": None},
     ["closed-door failure", "door then move", "focus after looking"]),
    ("identify-life-stages-2", ["open door to greenhouse", "go to greenhouse", "pick up apple seed", "open door to outside", "go to outside"],
     {"effects": [
         {"action": "open door to greenhouse", "changed": True, "location_after": "hallway", "holding_after": N},
         {"action": "go to greenhouse", "changed": True, "location_after": "greenhouse", "holding_after": N},
         {"action": "pick up apple seed", "changed": False, "location_after": "greenhouse", "holding_after": N},
         {"action": "open door to outside", "changed": True, "location_after": "greenhouse", "holding_after": N},
         {"action": "go to outside", "changed": True, "location_after": "outside", "holding_after": N}],
      "failures": [{"action": "pick up apple seed", "cause": "unknown", "next_action": "open door to outside"}],
      "sightings": [], "searched_empty": [], "trial_outcome": None},
     ["unparsed action as failure", "multi-room exploration"]),
    ("power-component", ["open door to workshop", "go to workshop", "look around", "pick up red light bulb",
                         "connect red light bulb to orange wire terminal 1"],
     {"effects": [
         {"action": "open door to workshop", "changed": True, "location_after": "hallway", "holding_after": N},
         {"action": "go to workshop", "changed": True, "location_after": "workshop", "holding_after": N},
         {"action": "look around", "changed": True, "location_after": "workshop", "holding_after": N},
         {"action": "pick up red light bulb", "changed": True, "location_after": "workshop", "holding_after": "red light bulb"},
         {"action": "connect red light bulb to orange wire terminal 1", "changed": False, "location_after": "workshop", "holding_after": "red light bulb"}],
      "failures": [{"action": "connect red light bulb to orange wire terminal 1", "cause": "unknown"}],
      "sightings": [{"entity": "red light bulb", "location": "workshop"}, {"entity": "battery", "location": "table"}],
      "searched_empty": [], "trial_outcome": None},
     ["sighting", "pick up -> holding", "connect failure"]),
]

sw = SciWorld()
examples = []
for name, acts, answer, covers in WINDOWS:
    sw.env.load(name, 0)
    var = sorted(sw.env.get_variations_train())[0]
    header, task, _ = sw.reset_to(f"sw:{name}:{var}")
    steps = []
    for i, a in enumerate(acts):
        obs = sw.step(a)[0]
        steps.append(Step(idx=i, kind="act", text=a, obs=obs))
    room = header.split("Your task is to:")[0].strip()
    u = user_msg(task, room, _Ledger(task), steps)
    examples.append({"game": f"sw:{name}:{var}", "split": "train", "window_start": 0, "covers": covers,
                     "user": u, "answer": answer})
    print(name, var, [s.obs[:40] for s in steps])
json.dump({"examples": examples}, open("/workspace/configs/sw_cem_fewshot.json", "w"), indent=1)
print("wrote", len(examples), "examples -> configs/sw_cem_fewshot.json")
