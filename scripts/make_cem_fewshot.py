"""Pick 3-4 short few-shot windows from mt_full30 that together cover the failure causes
not_at / no_such_location / already_at / not_holding and a close failure; answers = rule oracle.
Writes configs/cem_fewshot.json. Games used here must be excluded from CEM evaluation."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import user_msg  # noqa: E402
from ctm.causal.cem_gold import gold_run  # noqa: E402
from ctm.causal.oracle_alfworld import is_valid_command  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.memory.ctm_lite import _Ledger  # noqa: E402
from ctm.types import Step  # noqa: E402

RUN = Path("/workspace/results/mt_full30/episodes")
NEED = {"not_at", "no_such_location", "already_at", "not_holding", "close"}
W = 4  # short windows keep the prompt small


def cats(fails):
    c = set()
    for f in fails:
        c.add(f["cause"].split(":")[0])
        if f["action"].startswith("close "):
            c.add("close")
    return c & NEED


env = AlfredTW()
cands = []  # (covered categories, game, start, user, answer)
for f in sorted(RUN.glob("ep_*.json")):
    t = json.load(open(f))
    header = env.reset_to(t["gamefile"])[0]
    room = header.split("Your task is to:")[0].strip()
    g = gold_run(t["task"], header, t["steps"])
    steps = t["steps"]
    for w0 in range(0, len(steps) - W):
        win = steps[w0:w0 + W]
        if any(s["kind"] == "trial_sep" for s in win):
            continue
        ds = g["deltas"][w0:w0 + W]
        fails = list({f["action"]: f for f in sum((d["failures"] for d in ds), [])}.values())
        c = cats(fails)
        if not c or len(fails) > 3:
            continue
        acts = [s["text"] for s in win if s["kind"] == "act"]
        for fl in fails:
            fl.pop("next_action", None)
            later = acts[acts.index(fl["action"]) + 1:] if fl["action"] in acts else []
            nxt = next((a for a in later if a != fl["action"] and is_valid_command(a)), None)
            if nxt:
                fl["next_action"] = nxt
        ans = {"sightings": sum((d["sightings"] for d in ds), []),
               "searched_empty": sum((d["searched_empty"] for d in ds), []),
               "failures": fails, "trial_outcome": None}
        L = _Ledger(t["task"])
        for s in steps[:w0]:
            L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        u = user_msg(t["task"], room, L, [Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]) for s in win])
        cands.append((c, f.stem, w0, u, ans))

picked, covered = [], set()
while covered != NEED and len(picked) < 4:
    best = max((c for c in cands if c[1] not in {p[1] for p in picked}),
               key=lambda c: (len(c[0] - covered), bool(c[4]["sightings"]), -len(c[3])), default=None)
    if best is None or not best[0] - covered:
        break
    picked.append(best)
    covered |= best[0]
# Search-miss example (search finds nothing, no failures) from an already-picked game, so the eval set is unchanged.
miss = None
for f in sorted(RUN.glob("ep_*.json")):
    if f.stem not in {p[1] for p in picked}:
        continue
    t = json.load(open(f))
    header = env.reset_to(t["gamefile"])[0]
    g = gold_run(t["task"], header, t["steps"])
    for w0 in range(0, len(t["steps"]) - W):
        win = t["steps"][w0:w0 + W]
        ds = g["deltas"][w0:w0 + W]
        if any(s["kind"] == "trial_sep" for s in win) or any(d["failures"] or d["sightings"] for d in ds):
            continue
        if sum(len(d["searched_empty"]) for d in ds) >= 2:
            L = _Ledger(t["task"])
            for s in t["steps"][:w0]:
                L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
            u = user_msg(t["task"], header.split("Your task is to:")[0].strip(), L,
                         [Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]) for s in win])
            miss = ({"search_miss"}, f.stem, w0, u, {"sightings": [], "searched_empty": sum((d["searched_empty"] for d in ds), []),
                                                       "failures": [], "trial_outcome": None})
            break
    if miss:
        break
if miss:
    picked.append(miss)


def with_effects(user, ans):
    """Prepend effects (oracle: no effect iff the env replied 'Nothing happens.') in schema order."""
    block = user.split("New steps:\n", 1)[1]
    pairs = re.findall(r"^\[\d+\] > (?!think:)(.+)\n(.*)$", block, re.M)
    eff = [{"action": a, "changed": o.strip() != "Nothing happens."} for a, o in pairs]
    return {"effects": eff, **ans}


out = {"examples": [{"game": p[1], "window_start": p[2], "covers": sorted(p[0]), "user": p[3], "answer": with_effects(p[3], p[4])}
                    for p in picked]}
json.dump(out, open("/workspace/configs/cem_fewshot.json", "w"), indent=2)
print("covered", sorted(covered), "missing", sorted(NEED - covered))
for p in picked:
    print(p[1], p[2], sorted(p[0]), json.dumps(p[4])[:300])
