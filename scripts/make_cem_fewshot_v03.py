"""CEM v0.3 few-shot: the v0.2 windows + per-action state (location_after / holding_after, from the rule
ledger) + one more search-miss window whose listing has other objects. Failure causes are 'unknown'
(v0.3 derives them). Uses only games already excluded from evaluation."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import user_msg  # noqa: E402
from ctm.causal.cem_gold import gold_run  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402

RUN = Path("/workspace/results/mt_full30/episodes")
v02 = json.load(open("/workspace/configs/cem_fewshot.json"))["examples"]
env = AlfredTW()
W = 4


def stepobj(s):
    return Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])


def effects_with_state(t, w0, room):
    L = _Ledger(t["task"])
    L.room = room
    for s in t["steps"][:w0]:
        L.update(stepobj(s))
    eff = []
    for s in t["steps"][w0:w0 + W]:
        L.update(stepobj(s))
        if s["kind"] != "act":
            continue
        eff.append({"action": s["text"], "changed": s["obs"].strip() != "Nothing happens.",
                    "location_after": L.at, "holding_after": next(iter(sorted(L.holding)), None)})
    return eff


examples = []
for ex in v02:
    t = json.load(open(RUN / f"{ex['game']}.json"))
    header = env.reset_to(t["gamefile"])[0]
    room = {e for e in __import__("re").findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower())}
    ans = dict(ex["answer"])
    ans["effects"] = effects_with_state(t, ex["window_start"], room)
    ans["failures"] = [dict(f, cause="unknown") for f in ans["failures"]]
    examples.append({**ex, "answer": {"effects": ans.pop("effects"), **ans}})

# Extra search-miss window: contents listed with other objects, none of the target type.
used = {(e["game"], e["window_start"]) for e in examples}
extra = None
for game in sorted({e["game"] for e in examples}):
    t = json.load(open(RUN / f"{game}.json"))
    header = env.reset_to(t["gamefile"])[0]
    room = set(__import__("re").findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower()))
    g = gold_run(t["task"], header, t["steps"])
    for w0 in range(0, len(t["steps"]) - W):
        if (game, w0) in used:
            continue
        win = t["steps"][w0:w0 + W]
        ds = g["deltas"][w0:w0 + W]
        listed_objects = any(" you see a " in s["obs"].lower() for s in win)
        if any(s["kind"] == "trial_sep" for s in win) or any(d["failures"] or d["sightings"] for d in ds):
            continue
        if listed_objects and sum(len(d["searched_empty"]) for d in ds) >= 1:
            L = _Ledger(t["task"])
            for s in t["steps"][:w0]:
                L.update(stepobj(s))
            u = user_msg(t["task"], header.split("Your task is to:")[0].strip(), L, [stepobj(s) for s in win])
            extra = {"game": game, "window_start": w0, "covers": ["search_miss_with_objects"], "user": u,
                     "answer": {"effects": effects_with_state(t, w0, room), "sightings": [],
                                "searched_empty": sum((d["searched_empty"] for d in ds), []),
                                "failures": [], "trial_outcome": None}}
            break
    if extra:
        break
if extra:
    examples.append(extra)
json.dump({"examples": examples}, open("/workspace/configs/cem_fewshot_v03.json", "w"), indent=2)
print("games", sorted({e["game"] for e in examples}), "n_examples", len(examples))
for e in examples:
    print(e["game"], e["window_start"], e["covers"], json.dumps(e["answer"]["effects"])[:230])
