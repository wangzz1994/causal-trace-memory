import json

from .paths import REACT_PROMPTS

TASK_TYPE_TO_PROMPT_KEY = {
    "pick_and_place_simple": "put",
    "look_at_obj_in_light": "examine",
    "pick_clean_then_place_in_recep": "clean",
    "pick_heat_then_place_in_recep": "heat",
    "pick_cool_then_place_in_recep": "cool",
    "pick_two_obj_and_place": "puttwo",
}

SYSTEM_PROMPT = (
    "You are an agent solving household tasks in a text environment. "
    "At every turn you output exactly ONE line.\n"
    "- Begin the line with 'think: ' when you want to reason without acting; the environment then returns 'OK.'.\n"
    "- Otherwise the line is a single action (e.g. 'go to drawer 1', 'open cabinet 2', 'take mug 1 from desk 1', 'put mug 1 in/on sidetable 1').\n"
    "Follow the two examples below and keep the exact style. Do not emit any text other than that one line."
)


MT_SYSTEM_NOTE = ("You may have attempted this exact task before; your memory includes "
                  "earlier attempts in the same environment.")

TRIAL_SEP_TEMPLATE = ("Trial {prev} ended without success. The environment has been reset "
                      "to the same initial state. Trial {next} begins.")


def load_react_prompts(path: str = REACT_PROMPTS):
    with open(path) as f:
        return json.load(f)


def few_shot_for(task_type: str, prompts: dict, variants=(0, 1)) -> str:
    key = TASK_TYPE_TO_PROMPT_KEY[task_type]
    parts = [prompts[f"react_{key}_{v}"].rstrip() for v in variants]
    return "\n\n".join(parts)


SW_SYSTEM_PROMPT = (
    "You are an agent solving science tasks in a text environment with several rooms. "
    "At every turn you output exactly ONE line.\n"
    "- Begin the line with 'think: ' when you want to reason without acting; the environment then returns 'OK.'.\n"
    "- Otherwise the line is a single action (e.g. 'open door to kitchen', 'go to kitchen', 'look around', "
    "'pick up thermometer', 'focus on red light bulb', 'move counter to red box', 'connect battery anode to orange wire terminal 1').\n"
    "Follow the two examples below and keep the exact style. Do not emit any text other than that one line."
)


def load_sw_fewshot(path=None) -> str:
    from .paths import SW_FEWSHOT
    ex = json.load(open(path or SW_FEWSHOT))["examples"]
    return "\n\n".join(e["text"] for e in ex)


def load_sw_prompt_v2(path=None):
    """ScienceWorld prompt v2: (system prompt with action templates and rules, few-shot text)."""
    from .paths import WORKSPACE
    d = json.load(open(path or f"{WORKSPACE}/configs/sw_fewshot_v2.json"))
    system = (
        "You are an agent solving science tasks in a text environment with several rooms. "
        "At every turn you output exactly ONE line.\n"
        "- Begin the line with 'think: ' when you want to reason without acting; the environment then returns 'OK.'.\n"
        "- Otherwise the line is a single action built from one of these templates (OBJ = an object or place "
        "named in the observations):\n  " + "\n  ".join(d["templates"]) + "\n"
        "Rules:\n"
        "- 'focus on OBJ' declares that OBJ is the object your task is about. Focusing on the wrong object "
        "ends the task immediately with score -100. Only focus once you are sure.\n"
        "- Doors to other rooms may be closed: first 'open door to X', then 'go to X'.\n"
        "Follow the two examples below and keep the exact style. Do not emit any text other than that one line."
    )
    return system, "\n\n".join(e["text"] for e in d["examples"])


def load_tc_fewshot(path=None):
    """TextCraft: (system prompt, two-example few-shot text) from configs/tc_fewshot.json."""
    from .paths import TC_FEWSHOT
    d = json.load(open(path or TC_FEWSHOT))
    return d["system"], "\n\n".join(e["text"] for e in d["examples"])
