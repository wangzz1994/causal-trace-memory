"""ALFWorld dev split from the train games -> data/alf_dev140.json (10/28; for method changes motivated by seen/unseen
results, so that they are validated without touching the evaluation splits).

- 140 games, stratified by task type with the same per-type counts as valid_seen (tasks_mt140.json).
- One trial per task directory (task directory = type-object-[mrecep]-receptacle-floorplan), directories drawn with
  random.Random(0); within a directory the first trial in sorted order.
- Excluded: every task directory whose (type, object, receptacle) matches one of the 12 ReAct few-shot examples used in
  the prompts (variants 0 and 1 of each type), on any floorplan. This is conservative: the few-shot room is excluded
  together with every other room that has the same task.
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.memory.ctm_lite import infer_task_type, parse_target_receptacle, parse_target_types  # noqa: E402
from ctm.prompts import REACT_PROMPTS, TASK_TYPE_TO_PROMPT_KEY  # noqa: E402

TRAIN = Path("/workspace/data/alfworld/json_2.1.1/train")
OUT = Path("/workspace/data/alf_dev140.json")


def norm(x):
    return re.sub(r"[^a-z]", "", (x or "").lower())


def fewshot_keys():
    prompts = json.load(open(REACT_PROMPTS))
    keys = set()
    for tt, key in TASK_TYPE_TO_PROMPT_KEY.items():
        for v in (0, 1):
            m = re.search(r"Your task is to: (.+?)\n", prompts[f"react_{key}_{v}"])
            task = m.group(1).strip()
            assert infer_task_type(task) == tt, (task, tt)
            obj = parse_target_types(task, tt)[0]
            if obj == "it":  # 'find some apple and put it in sidetable.'
                obj = re.search(r"some (\w+)", task).group(1)
            rec = "desklamp" if tt == "look_at_obj_in_light" else parse_target_receptacle(task, tt)
            keys.add((tt, norm(obj), norm(rec)))
    return keys


def main():
    quota = collections.Counter(x["task_type"] for x in json.load(open("/workspace/data/tasks_mt140.json")))
    excl = fewshot_keys()
    dirs = collections.defaultdict(list)
    n_excl = 0
    for d in sorted(TRAIN.iterdir()):
        parts = d.name.split("-")  # type-Object-MRecep-Recep-floorplan
        tt, obj, rec = parts[0], norm(parts[1]), norm(parts[3])
        if tt not in quota:
            continue
        if (tt, obj, rec) in excl:
            n_excl += 1
            continue
        trials = sorted(p for p in d.iterdir() if (p / "game.tw-pddl").exists())
        if trials:
            dirs[tt].append(trials[0] / "game.tw-pddl")
    rng = random.Random(0)
    out = []
    for tt in sorted(quota):
        out += [{"gamefile": str(g), "task_type": tt} for g in sorted(rng.sample(dirs[tt], quota[tt]))]
    OUT.write_text(json.dumps(out, indent=1))
    print(f"{len(out)} games -> {OUT}; per type {dict(quota)}; few-shot keys {sorted(excl)}; "
          f"task directories excluded {n_excl}; candidates per type { {k: len(v) for k, v in dirs.items()} }")


if __name__ == "__main__":
    main()
