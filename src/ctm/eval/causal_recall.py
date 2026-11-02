"""Causal Recall — CR_raw diagnostic (string-match) and CR_probe construction (pure)."""
from __future__ import annotations

import random
import re
from typing import Dict, List, Optional, Tuple


DIST_BUCKETS = ["1", "2-5", "6-15", ">15"]


def bucket_of(dist: int) -> str:
    if dist <= 1:
        return "1"
    if dist <= 5:
        return "2-5"
    if dist <= 15:
        return "6-15"
    return ">15"


def _step_by_idx(trajectory: dict) -> Dict[int, dict]:
    return {s["idx"]: s for s in trajectory["steps"]}


def raw_hit(edge: dict, render: str, step_by_idx: Dict[int, dict]) -> bool:
    rel = edge["rel"]
    src_step = step_by_idx[edge["src"]]
    src_text = src_step["text"]
    src_obs = src_step["obs"]
    if not render:
        return False
    if rel == "enables":
        return src_text in render
    if rel == "causes_retry":
        return (src_text in render) and (src_obs in render)
    if rel == "supplies":
        # The revealing obs itself must survive; a later mention of the entity name doesn't count.
        return src_obs in render
    return False


def cr_raw_table(edges: List[dict], renders: Dict[int, str],
                 step_by_idx: Dict[int, dict]) -> Dict:
    """Return nested dict: {rel: {bucket: {"hit": n, "total": m}}}, plus flat totals."""
    rels = ["enables", "causes_retry", "supplies"]
    table = {r: {b: {"hit": 0, "total": 0} for b in DIST_BUCKETS} for r in rels}
    for e in edges:
        rel = e["rel"]
        b = bucket_of(e["dist"])
        R = renders.get(e["dst"], "")
        table[rel][b]["total"] += 1
        if raw_hit(e, R, step_by_idx):
            table[rel][b]["hit"] += 1
    return table


# ---------------- CR_probe construction (pure, no model call) ----------------

NOT_MENTIONED = "Not mentioned in the memory."


def _acts_before(trajectory: dict, j: int) -> List[dict]:
    return [s for s in trajectory["steps"] if s["kind"] == "act" and s["idx"] < j]


def _locations_before(trajectory: dict, j: int) -> List[str]:
    seen = []
    for s in trajectory["steps"]:
        if s["idx"] >= j:
            break
        if s["kind"] == "act":
            m = re.match(r"go to ([a-z]+ \d+)", s["text"])
            if m and m.group(1) not in seen:
                seen.append(m.group(1))
    return seen


def build_probe(edge: dict, trajectory: dict, rng: random.Random
                ) -> Optional[dict]:
    """Build a 4-way MCQ for this edge. Returns None if too few distractors."""
    sbi = _step_by_idx(trajectory)
    src = sbi[edge["src"]]
    dst = sbi[edge["dst"]]
    rel = edge["rel"]

    if rel == "supplies":
        entity = edge.get("entity", "")
        # Correct answer is the location at step src (either the arrival location of src
        # or the current location at that time).
        src_loc = None
        m = re.search(r"on the ([a-z]+ \d+),", src["obs"].lower())
        src_loc = m.group(1) if m else None
        if not src_loc:
            m = re.match(r"you arrive at ([a-z]+ \d+)", src["obs"].lower())
            src_loc = m.group(1) if m else None
        if not src_loc:
            m = re.match(r"go to ([a-z]+ \d+)", src["text"])
            src_loc = m.group(1) if m else None
        if not src_loc:
            return None
        other_locs = [l for l in _locations_before(trajectory, dst["idx"]) if l != src_loc]
        if len(other_locs) < 2:
            return None
        distractors = rng.sample(other_locs, 2)
        question = f"According to the memory, where did the agent see {entity}?"
        options = [src_loc, distractors[0], distractors[1], NOT_MENTIONED]

    elif rel in ("causes_retry", "informs"):  # informs: cross-attempt (TextCraft)
        correct = f"Because '{src['text']}' resulted in '{src['obs']}'."
        others = [a for a in _acts_before(trajectory, dst["idx"]) if a["idx"] != src["idx"]]
        others_text = [f"Because '{a['text']}' resulted in '{a['obs']}'." for a in others]
        others_text = list(dict.fromkeys(others_text))  # dedupe keeping order
        if len(others_text) < 2:
            return None
        distractors = rng.sample(others_text, 2)
        question = f"Why did the agent do '{dst['text']}'?"
        options = [correct, distractors[0], distractors[1], NOT_MENTIONED]

    elif rel == "enables":
        correct = src["text"]
        others = [a["text"] for a in _acts_before(trajectory, dst["idx"]) if a["idx"] != src["idx"]]
        others = list(dict.fromkeys(others))
        if len(others) < 2:
            return None
        distractors = rng.sample(others, 2)
        question = f"Which earlier step made '{dst['text']}' possible?"
        options = [correct, distractors[0], distractors[1], NOT_MENTIONED]

    else:
        return None

    # Shuffle options with the provided rng; track correct index (letter 0 = original index of correct answer).
    pairs = list(enumerate(options))
    rng.shuffle(pairs)
    shuffled = [p[1] for p in pairs]
    correct_shuffled_idx = next(i for i, p in enumerate(pairs) if p[0] == 0)
    return {
        "edge": edge,
        "question": question,
        "options": shuffled,
        "correct_idx": correct_shuffled_idx,
        "letter": "ABCD"[correct_shuffled_idx],
    }


def build_probes_for_episode(trajectory: dict, edges: List[dict], seed: int = 0
                             ) -> List[dict]:
    out = []
    game = trajectory.get("gamefile", "")
    for e in edges:
        if e["dist"] < 2:
            continue
        # Per-edge seed: a shared per-episode stream repeats permutations across games and skews letters.
        rng = random.Random(f"{seed}|{game}|{e['src']}|{e['dst']}|{e['rel']}|{e.get('entity', '')}")
        p = build_probe(e, trajectory, rng)
        if p is not None:
            out.append(p)
    return out


# ---------------- CR negative control (10/30, review C005) ----------------

def _mentioned_before(trajectory: dict, j: int, text: str) -> bool:
    t = text.lower()
    return any(t in (s.get("text", "") + " " + s.get("obs", "")).lower() for s in trajectory["steps"] if s["idx"] < j)


def build_negative_probe(edge: dict, trajectory: dict, rng: random.Random, foreign_entities: List[str]
                         ) -> Optional[dict]:
    """A probe at the same decision point (edge dst, hence the same memory render) whose correct answer is
    NOT_MENTIONED: the question asks about a fact that is not in the trajectory before dst.
      supplies             -> where the agent saw an object of another game that never occurs in this game;
      causes_retry/informs -> why the agent did a *future* action (first done after dst, never before);
      enables              -> which earlier step made a *future* action possible.
    The three other options are real facts from before dst (locations / outcomes / actions), so picking one of
    them is a false recall. Returns None if no such question or too few options exist."""
    sbi = _step_by_idx(trajectory)
    dst = sbi[edge["dst"]]
    rel = edge["rel"]
    j = dst["idx"]
    everything = " ".join((s.get("text", "") + " " + s.get("obs", "")) for s in trajectory["steps"]).lower()
    if rel == "supplies":
        cands = sorted({e for e in foreign_entities if e and e.lower() not in everything})
        locs = _locations_before(trajectory, j)
        if not cands or len(locs) < 3:
            return None
        question = f"According to the memory, where did the agent see {rng.choice(cands)}?"
        options = rng.sample(locs, 3)
    else:
        future = [s["text"] for s in trajectory["steps"] if s["kind"] == "act" and s["idx"] > j
                  and s["text"] and len(s["text"]) <= 60 and s.get("obs") != "Nothing happens."
                  and not _mentioned_before(trajectory, j, s["text"])]
        future = list(dict.fromkeys(future))
        past = [a for a in _acts_before(trajectory, j)]
        if not future:
            return None
        x = rng.choice(future)
        if rel in ("causes_retry", "informs"):
            opts = list(dict.fromkeys(f"Because '{a['text']}' resulted in '{a['obs']}'." for a in past))
            question = f"Why did the agent do '{x}'?"
        elif rel == "enables":
            opts = list(dict.fromkeys(a["text"] for a in past))
            question = f"Which earlier step made '{x}' possible?"
        else:
            return None
        if len(opts) < 3:
            return None
        options = rng.sample(opts, 3)
    options = options + [NOT_MENTIONED]
    rng.shuffle(options)
    k = options.index(NOT_MENTIONED)
    return {"edge": edge, "question": question, "options": options, "correct_idx": k, "letter": "ABCD"[k],
            "negative": True}
