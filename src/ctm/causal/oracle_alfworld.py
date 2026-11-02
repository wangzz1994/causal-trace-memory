"""Rule-based causal-edge extractor for ALFWorld trajectories.

Produces three edge kinds (see docs/06):
  enables      - prerequisite via location/open/take/pre-place
  causes_retry - a failed obs is immediately followed by another act
  supplies     - an obs instance later referenced in an action (dist >= 2)
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


# "a mug 2" / "mug 2" — only two-token lower-case + integer forms (ALFWorld style).
_ENT_RE = re.compile(r"\b([a-z]+)\s+(\d+)\b")
_YOU_ARRIVE = re.compile(r"you arrive at ([a-z]+ \d+)")


def extract_entities(text: str) -> List[str]:
    """Return entity instances like ['mug 2', 'countertop 1'] in order of appearance."""
    if not text:
        return []
    return [f"{m.group(1)} {m.group(2)}" for m in _ENT_RE.finditer(text.lower())]


def parse_target_types(task: str, task_type: str) -> List[str]:
    """Target OBJECT types (lower-cased singular nouns). look-at tasks also include 'desklamp'."""
    t = task.lower().strip().rstrip(".").strip()
    det = r"(?:a |an |some |the )?"
    if task_type == "look_at_obj_in_light":
        m = re.search(rf"(?:examine|look at) {det}(\w+) (?:with|under) the desklamp", t)
        return [m.group(1), "desklamp"] if m else []
    patterns = [
        r"(?:put|find) two (\w+)",
        rf"(?:clean|heat|cool) {det}(\w+) and put",
        rf"put {det}(?:clean|hot|cool) (\w+) (?:in|on)",
        rf"put {det}(\w+) (?:in|on)",
    ]
    for p in patterns:
        m = re.search(p, t)
        if m:
            return [m.group(1)]
    return []


def _is_search_fail(obs: str, target_types: List[str]) -> bool:
    if not target_types:
        return False
    low = obs.lower()
    if low.startswith("you are in the middle of a room"):
        return False  # room overview from 'look', not a container/surface listing
    if "you see nothing" in low:
        return True
    if " you see " not in low:
        return False
    tail = low.split(" you see ", 1)[1]
    types_seen = {m.group(1) for m in re.finditer(r"\ba ([a-z]+) \d+", tail)}
    return not any(t in types_seen for t in target_types)


def is_failure(obs: str, target_types: List[str]) -> bool:
    if obs.strip() == "Nothing happens.":
        return True
    return _is_search_fail(obs, target_types)


def _location_from_obs(obs: str) -> Optional[str]:
    m = _YOU_ARRIVE.search(obs.lower())
    return m.group(1) if m else None


_E = r"[a-z]+ \d+"
_VALID_CMD = re.compile(
    rf"^(go to {_E}|open {_E}|close {_E}|take {_E} from {_E}|put {_E} in/on {_E}"
    rf"|(heat|cool|clean) {_E} with {_E}|use {_E}|examine {_E}|look|inventory)$"
)


def is_valid_command(text: str) -> bool:
    return bool(_VALID_CMD.match(text.strip()))


def revealed_objects(obs: str) -> List[str]:
    """Object instances listed after 'you see' (container/surface contents). Locations excluded."""
    low = obs.lower()
    if " you see " not in low:
        return []
    tail = low.split(" you see ", 1)[1]
    return [f"{m.group(1)} {m.group(2)}" for m in re.finditer(r"\ba ([a-z]+) (\d+)", tail)]


_TAKE_FROM = re.compile(r"^take ([a-z]+ \d+) from ([a-z]+ \d+)")
_PUT_IN_ON = re.compile(r"^put ([a-z]+ \d+) in/on ([a-z]+ \d+)")
_PREP = re.compile(r"^(heat|cool|clean) ([a-z]+ \d+)")
_OPEN_X = re.compile(r"^open ([a-z]+ \d+)")
_USE_X = re.compile(r"^use ([a-z]+ \d+)")
_GO_TO = re.compile(r"^go to ([a-z]+ \d+)")

_PREP_FOR_TASK = {
    "pick_heat_then_place_in_recep": "heat",
    "pick_cool_then_place_in_recep": "cool",
    "pick_clean_then_place_in_recep": "clean",
}


def extract_edges(trajectory: dict) -> Tuple[List[dict], List[str]]:
    """Entry point. Returns (edges, target_types)."""
    steps = trajectory["steps"]
    task = trajectory["task"]
    task_type = trajectory["task_type"]
    target_types = parse_target_types(task, task_type)

    acts = [s for s in steps if s["kind"] == "act"]
    trial_of = {s["idx"]: s.get("trial", 1) for s in steps}
    revealed: Dict[str, int] = {}   # persists across trials: the reset restores the initial layout
    held: set = set()               # per trial: picked up and not yet put down
    edges: List[dict] = []

    def add(rel: str, src: int, dst: int, **meta):
        if dst - src < 1:
            return
        edges.append({"src": src, "dst": dst, "rel": rel, "dist": dst - src,
                      "trial_src": trial_of[src], "trial_dst": trial_of[dst], **meta})

    def later_same_trial(k):
        for kk in range(k + 1, len(acts)):
            if trial_of[acts[kk]["idx"]] != trial_of[acts[k]["idx"]]:
                return
            yield acts[kk]

    prev_trial = 1
    for k, a in enumerate(acts):
        text, obs, idx = a["text"], a["obs"], a["idx"]
        if trial_of[idx] != prev_trial:
            held = set()
            prev_trial = trial_of[idx]
        nxt = next(later_same_trial(k), None)
        succeeded = obs.strip() != "Nothing happens."

        # --- supplies: pre-take references only (post-take uses are covered by enables(take -> use)) ---
        if is_valid_command(text):
            for ent in extract_entities(text):
                if ent not in held and ent in revealed and idx - revealed[ent] >= 2:
                    add("supplies", revealed[ent], idx, entity=ent,
                        evidence=f"step {revealed[ent]} revealed '{ent}'")
        m_go = _GO_TO.match(text)
        if m_go and nxt is not None:
            m_take = _TAKE_FROM.match(nxt["text"])
            if m_take and m_take.group(2) == m_go.group(1):
                ent = m_take.group(1)
                if ent not in held and ent in revealed and idx - revealed[ent] >= 2:
                    add("supplies", revealed[ent], idx, entity=ent,
                        evidence=f"go-to {m_go.group(1)} to retrieve '{ent}'")

        # --- enables (source must succeed; target searched within the same trial) ---
        if m_go and succeeded:
            loc = m_go.group(1)
            for b in later_same_trial(k):
                nt = b["text"]
                if nt == f"open {loc}" or nt == f"use {loc}" or f" from {loc}" in nt or f" in/on {loc}" in nt:
                    add("enables", idx, b["idx"])
                    break
        m_open = _OPEN_X.match(text)
        if m_open and succeeded:
            for b in later_same_trial(k):
                m_tk = _TAKE_FROM.match(b["text"])
                if m_tk and m_tk.group(2) == m_open.group(1):
                    add("enables", idx, b["idx"])
                    break
        m_tk_here = _TAKE_FROM.match(text)
        if m_tk_here and succeeded:
            ent = m_tk_here.group(1)
            for b in later_same_trial(k):
                nt = b["text"]
                if (nt.startswith(f"put {ent} ") or nt.startswith(f"heat {ent} ") or
                        nt.startswith(f"cool {ent} ") or nt.startswith(f"clean {ent} ") or nt == f"use {ent}"):
                    add("enables", idx, b["idx"])
                    break
        m_prep = _PREP.match(text)
        if m_prep and succeeded and _PREP_FOR_TASK.get(task_type) == m_prep.group(1):
            for b in later_same_trial(k):
                m_put = _PUT_IN_ON.match(b["text"])
                if m_put and m_put.group(1) == m_prep.group(2):
                    add("enables", idx, b["idx"])
                    break

        # --- causes_retry: failed obs -> next act in the same trial, and not a verbatim repeat ---
        if is_failure(obs, target_types) and nxt is not None and nxt["text"] != text:
            add("causes_retry", idx, nxt["idx"], evidence=f"obs: {obs[:80]!r}")

        # --- state updates ---
        low = obs.lower()
        if m_tk_here and low.startswith(f"you pick up the {m_tk_here.group(1)}"):
            held.add(m_tk_here.group(1))
        m_put_here = _PUT_IN_ON.match(text)
        if m_put_here and low.startswith(f"you put the {m_put_here.group(1)}"):
            held.discard(m_put_here.group(1))
        for ent in revealed_objects(obs):
            revealed[ent] = idx

    return edges, target_types


def annotate(trajectory: dict, source_run: str) -> dict:
    edges, target_types = extract_edges(trajectory)
    import os
    ep_name = os.path.basename(trajectory.get("gamefile", "")).replace(".tw-pddl", "") or "unknown"
    return {
        "episode_id": ep_name,
        "source_run": source_run,
        "task": trajectory["task"],
        "task_type": trajectory["task_type"],
        "won": trajectory["won"],
        "n_steps": trajectory["n_steps"],
        "target_types": target_types,
        "edges": edges,
        "annotator": "rule-v2",
        "verified_by_human": False,
    }
