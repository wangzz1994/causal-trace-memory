"""Rule oracle for TextCraft trajectories: causal edges in the same format as oracle_alfworld.extract_edges.

  enables       a successful get/craft that produced item X -> the first later craft in the same attempt that
                consumes X (the most recent production of X is the source).
  causes_retry  a failed command ("Could not ...") -> the next different command in the same attempt.
  informs       (new, cross-attempt) a 'get X' that failed because X must be crafted -> the first successful
                'craft N X ...' in a LATER attempt (the knowledge carried over the reset). Probed like causes_retry.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from .tc_rules import CRAFT, GET, craft_inputs, failure_cause, is_failure


def extract_edges(trajectory: dict) -> Tuple[List[dict], List[str]]:
    steps = trajectory["steps"]
    acts = [s for s in steps if s["kind"] == "act"]
    trial_of = {s["idx"]: s.get("trial", 1) for s in steps}
    edges: List[dict] = []

    def add(rel, src, dst, **meta):
        if dst - src >= 1:
            edges.append({"src": src, "dst": dst, "rel": rel, "dist": dst - src,
                          "trial_src": trial_of[src], "trial_dst": trial_of[dst], **meta})

    produced: Dict[str, int] = {}          # item -> idx of its latest production (this attempt)
    need_craft: Dict[str, Tuple[int, int]] = {}  # item -> (idx, trial) of the failed get that revealed it
    informed = set()
    prev_trial = 1
    for k, a in enumerate(acts):
        text, obs, idx, tr = a["text"].strip(), a["obs"].strip(), a["idx"], trial_of[a["idx"]]
        if tr != prev_trial:
            produced = {}
            prev_trial = tr
        nxt = acts[k + 1] if k + 1 < len(acts) and trial_of[acts[k + 1]["idx"]] == tr else None
        fail = is_failure(obs)
        if fail:
            if nxt is not None and nxt["text"].strip() != text:
                add("causes_retry", idx, nxt["idx"], evidence=f"obs: {obs[:80]!r}")
            m = GET.match(text)
            if m and failure_cause(obs) == "not_obtainable" and " using " not in m.group(2) and m.group(2) not in need_craft:
                need_craft[m.group(2)] = (idx, tr)
            continue
        m = CRAFT.match(text)
        if m:
            for _, item in craft_inputs(text):
                if item in produced:
                    add("enables", produced[item], idx, entity=item)
                    del produced[item]  # one edge per production
            out = m.group(2)
            produced[out] = idx
            if out in need_craft and need_craft[out][1] < tr and out not in informed:
                add("informs", need_craft[out][0], idx, entity=out,
                    evidence=f"T{need_craft[out][1]}: '{out}' cannot be fetched")
                informed.add(out)
        m = GET.match(text)
        if m and obs.lower().startswith("got "):
            produced[m.group(2)] = idx
    return edges, []
