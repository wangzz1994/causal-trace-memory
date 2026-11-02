"""Episode-level metrics: SR_strict (env win + completion action present) and ALFWorld-MT metrics."""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from ..causal.oracle_alfworld import _is_search_fail, parse_target_types

_PUT = re.compile(r"^put ([a-z]+) \d+ in/on ([a-z]+) \d+$")
_TAKE = re.compile(r"^take ([a-z]+ \d+) from ")
_PUT_INST = re.compile(r"^put ([a-z]+ \d+) in/on ")
_USE_LAMP = re.compile(r"^use desklamp \d+$")
_LOC = re.compile(r"^(?:go to|open) ([a-z]+ \d+)$")


def parse_target_receptacle(task: str, task_type: str) -> Optional[str]:
    if task_type == "look_at_obj_in_light":
        return None
    m = re.search(r"\b(?:in|on) (?:the |a )?(\w+)$", task.lower().strip().rstrip("."))
    return m.group(1) if m else None


def _winning_trial_acts(traj: dict) -> List[dict]:
    steps = traj["steps"]
    wt = traj.get("won_at_trial")
    if wt is not None:
        steps = [s for s in steps if s.get("trial", 1) == wt]
    return [s for s in steps if s["kind"] == "act"]


def strict_success(traj: dict) -> bool:
    """Env says won AND the winning attempt contains the completing action(s):
    put of a target object into the target receptacle type (two distinct instances for pick_two),
    or 'use desklamp' while holding the target object for look_at_obj_in_light."""
    if not traj["won"]:
        return False
    if traj["task_type"].startswith("textcraft"):  # TextCraft: the env only rewards crafting the goal item itself
        return True
    tt = traj["task_type"]
    objs = parse_target_types(traj["task"], tt)
    if not objs:
        return False
    acts = _winning_trial_acts(traj)
    if tt == "look_at_obj_in_light":
        held = set()
        for a in acts:
            low = a["obs"].lower()
            m_t = _TAKE.match(a["text"])
            if m_t and low.startswith("you pick up the"):
                held.add(m_t.group(1))
            m_p = _PUT_INST.match(a["text"])
            if m_p and low.startswith("you put the"):
                held.discard(m_p.group(1))
            if _USE_LAMP.match(a["text"]) and low.startswith("you turn on") and \
                    any(h.split()[0] == objs[0] for h in held):
                return True
        return False
    recep = parse_target_receptacle(traj["task"], tt)
    placed = set()
    for a in acts:
        m = _PUT.match(a["text"])
        if m and m.group(1) == objs[0] and m.group(2) == recep and a["obs"].lower().startswith("you put the"):
            placed.add(a["text"].split(" in/on ")[0])
    return len(placed) >= (2 if tt == "pick_two_obj_and_place" else 1)


def redundant_visits(traj: dict) -> Tuple[int, int]:
    """(redundant, total) search visits in trials >= 2. A search visit is a go-to/open whose obs lists
    contents; it is redundant if an earlier trial already showed that location lacks the target."""
    objs = parse_target_types(traj["task"], traj["task_type"])
    confirmed, cur_empty = set(), set()
    cur_trial, red, total = 1, 0, 0
    for s in traj["steps"]:
        if s["kind"] != "act":
            continue
        t = s.get("trial", 1)
        if t != cur_trial:
            confirmed |= cur_empty
            cur_empty, cur_trial = set(), t
        m = _LOC.match(s["text"])
        low = s["obs"].lower()
        if not m or " you see " not in low or low.startswith("you are in the middle of a room"):
            continue
        loc = m.group(1)
        if t >= 2:
            total += 1
            red += loc in confirmed
        if _is_search_fail(s["obs"], objs):
            cur_empty.add(loc)
    return red, total


def mt_summary(trajs: List[dict], k: int = 3) -> dict:
    n = len(trajs)
    wat = [t.get("won_at_trial") for t in trajs]
    won = [t for t in trajs if t.get("won_at_trial") is not None]
    win_steps = [next(x["n_steps"] for x in t["trials"] if x["won"]) for t in won]
    rv = [redundant_visits(t) for t in trajs]
    red, tot = sum(r for r, _ in rv), sum(x for _, x in rv)
    per_game = [r / x for r, x in rv if x]
    return {
        "n": n,
        "SR@k": {i: sum(1 for w in wat if w is not None and w <= i) / n for i in range(1, k + 1)},
        "mean_trials_to_success": sum(t["won_at_trial"] for t in won) / len(won) if won else None,
        "mean_steps_winning_trial": sum(win_steps) / len(win_steps) if win_steps else None,
        "redundant_visit_rate_micro": red / tot if tot else None,
        "redundant_visit_rate_macro": sum(per_game) / len(per_game) if per_game else None,
        "redundant_visits": (red, tot),
    }


def paired_redundant(runs: dict) -> dict:
    """Redundant-visit rate restricted to games that reached trial 2 in every config.
    runs: {config: [traj per game index]} with aligned game order."""
    n = min(len(v) for v in runs.values())
    common = [i for i in range(n) if all(len(v[i].get("trials", [])) >= 2 for v in runs.values())]
    out = {"games": common, "n_games": len(common)}
    for name, trajs in runs.items():
        rv = [redundant_visits(trajs[i]) for i in common]
        red, tot = sum(r for r, _ in rv), sum(t for _, t in rv)
        out[name] = (red / tot if tot else None, red, tot)
    return out


def sw_best_score(traj: dict) -> float:
    """ScienceWorld: highest score reached in any trial (0-100); negative (failed-task) scores count as 0."""
    sc = [s.get("score", 0) for s in traj["steps"] if s["kind"] != "trial_sep"]
    return max([0] + [x for x in sc if x is not None])


def sw_summary(trajs: list) -> dict:
    best = [sw_best_score(t) for t in trajs]
    n = len(best)
    acts = [s for t in trajs for s in t["steps"] if s["kind"] == "act"]
    invalid = sum(s["obs"].startswith("No known action matches") for s in acts)
    pre = sum(not s["align"]["raw_valid"] if "align" in s else s["obs"].startswith("No known action matches") for s in acts)
    return {"invalid_before_align": pre / len(acts) if acts else 0.0,"n": n, "mean_score": sum(best) / n if n else 0.0,
            "SR": sum(b >= 100 for b in best) / n if n else 0.0, "best_scores": best,
            "invalid_action_rate": invalid / len(acts) if acts else 0.0}
