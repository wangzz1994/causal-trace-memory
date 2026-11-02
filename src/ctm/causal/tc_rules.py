"""TextCraft failure rules shared by the rule ledger, CEM's TextCraft mode and the oracle (no imports of memory/)."""
import re

FAIL_RULES = [
    (re.compile(r"^could not find enough items to craft"), "missing_ingredients"),
    (re.compile(r"^could not find a valid recipe"), "wrong_recipe"),
    (re.compile(r"^(could not extract recipe|could not execute|wrong item format)"), "bad_format"),
    (re.compile(r"^could not find "), "not_obtainable"),  # 'get' of an item that must be crafted (or does not exist)
]
CAUSE_TEXT = {"missing_ingredients": "ingredients missing from the inventory (or a generic ingredient not "
                                     "written as a specific kind)",
              "wrong_recipe": "ingredients/counts do not match a crafting command",
              "bad_format": "command not understood",
              "not_obtainable": "cannot be fetched; it must be crafted"}
SHORT_CAUSE_TEXT = {"missing_ingredients": "ingredients not in inventory", "wrong_recipe": "no matching recipe",
                    "bad_format": "not understood", "not_obtainable": "cannot be fetched, must be crafted"}
GET = re.compile(r"^get (\d+) (.+)$")
CRAFT = re.compile(r"^craft (\d+) (.+?) using (.+)$")


def is_failure(obs: str) -> bool:
    return obs.strip().lower().startswith(("could not", "wrong item format"))


def failure_cause(obs: str) -> str:
    """TextCraft states the failure reason in its response; map it to a cause code."""
    o = obs.strip().lower()
    for rx, code in FAIL_RULES:
        if rx.match(o):
            return code
    return "unknown"


def craft_inputs(text: str):
    """'craft 1 x using 2 a, 1 b' -> [(2, 'a'), (1, 'b')]; [] if not a craft command."""
    m = CRAFT.match(text)
    if not m:
        return []
    out = []
    for part in m.group(3).split(","):
        bits = part.strip().split(" ", 1)
        if len(bits) == 2 and bits[0].isdigit():
            out.append((int(bits[0]), bits[1]))
    return out
