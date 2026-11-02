"""ReAct few-shot for TextCraft from train-split gold sequences (observations are real env outputs).

Example 1 (depth 2): includes one realistic failure ('get' of a craftable intermediate -> "Could not find ...")
followed by a think and the fix. Example 2 (depth 3): plain gold sequence with planning thinks.
Writes configs/tc_fewshot.json {"system": ..., "examples": [{"game", "text"}]}.
"""
import json
import sys

sys.path.insert(0, "/workspace/src")
from ctm.env_textcraft import TextCraft, parse_commands  # noqa: E402
from ctm.paths import TC_FEWSHOT, TC_TRAIN  # noqa: E402

SYSTEM = (
    "You are an agent crafting items in a text version of Minecraft. "
    "At every turn you output exactly ONE line.\n"
    "- Begin the line with 'think: ' when you want to reason without acting; the environment then returns 'OK.'.\n"
    "- Otherwise the line is a single action, exactly one of:\n"
    "  get <count> <item>                       (fetch a basic item from the environment)\n"
    "  craft <count> <item> using <count> <item>, <count> <item>, ...   (use one of the crafting commands)\n"
    "  inventory\n"
    "- Only basic items can be fetched with get; intermediate items must be crafted first. Crafting uses exactly the "
    "ingredient counts of the crafting command; a generic ingredient such as 'planks' must be written as a specific "
    "kind, e.g. 'oak planks'.\n"
    "Follow the two examples below and keep the exact style. Do not emit any text other than that one line."
)

train = json.load(open(TC_TRAIN))
env = TextCraft([TC_TRAIN])


def run(t, actions):
    header, _, _ = env.reset_to(t["gamefile"])
    lines = [header, ""]
    for a in actions:
        if a.startswith("think:"):
            obs = "OK."
        else:
            obs, done, won, _ = env.step(a)
        lines += [f"> {a}", obs]
    return "\n".join(lines), won


def pick(depth, n_min, n_max):
    for t in train:
        if t["depth"] == depth and n_min <= t["gold_len"] <= n_max and len(t["commands"].splitlines()) >= 6:
            return t
    raise SystemExit(f"no train task at depth {depth}")


ex = []
t1 = pick(2, 3, 4)
inter = [a for a in t1["gold"] if a.startswith("craft")][0]
inter_item = parse_commands(inter.replace("craft ", "craft ", 1))[0]["out"] if parse_commands(inter) else None
acts1 = [f"think: To craft {t1['task'][6:]}, I need to check the crafting commands for its ingredients."]
first_craft_ins = parse_commands(inter)[0]
acts1 += [f"get {first_craft_ins['n']} {first_craft_ins['out']}",
          f"think: {first_craft_ins['out']} cannot be fetched, so I must craft it: {inter}. I first get its ingredients."]
acts1 += t1["gold"]
text1, won1 = run(t1, acts1)
t2 = pick(3, 7, 10)
acts2 = [f"think: To craft {t2['task'][6:]}, I will work backwards from the crafting commands and fetch the basic "
         f"ingredients first."] + t2["gold"][:len(t2["gold"]) // 2] + ["inventory",
         "think: I have the intermediate items. Now I craft the remaining steps."] + t2["gold"][len(t2["gold"]) // 2:]
text2, won2 = run(t2, acts2)
assert won1 and won2, (won1, won2)
json.dump({"system": SYSTEM, "examples": [{"game": t1["gamefile"], "text": text1}, {"game": t2["gamefile"], "text": text2}]},
          open(TC_FEWSHOT, "w"), indent=1)
print(text1, "\n\n=====\n", text2)
