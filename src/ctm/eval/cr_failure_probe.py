"""Causal Recall probe "failed before?" (11/03, review C023; docs/protocols/09). Pure, CPU.

Decision point = the first step of attempt t2 >= 2 at which the agent issues a valid command X it had already issued in
an earlier attempt. Positive probe: X returned "Nothing happens." in an earlier attempt with a rule-derived cause other
than "cause unknown" (failure_cause, as in the CTM ledger; most recent earlier failure = source step). Negative probe:
X was issued earlier and never failed earlier; at most one per positive probe of the same game.
Question "Did 'X' fail in an earlier attempt? Why?"; options: two "Yes: <cause>" (one correct for positives), "No, it
did not fail in an earlier attempt." (correct for negatives) and "Not mentioned in the memory.", shuffled per probe.
"""
from __future__ import annotations

import random
import re
from typing import List

from ..causal.oracle_alfworld import is_valid_command
from ..memory.ctm_lite import CTMLite, _Ledger
from ..types import Step
from .causal_recall import NOT_MENTIONED

NO = "No, it did not fail in an earlier attempt."
_LOC = re.compile(r"[a-z]+ \d+")


class CTMLiteMaskCause(CTMLite):
    """--memory ctm --mask-cause (C025) as a replay class."""
    mask_cause = True


def _ctype(cause: str) -> str:
    if cause.startswith("not holding"):
        return "holding"
    if cause == "no such location":
        return "nosuch"
    if cause.startswith("already at"):
        return "already"
    if ", not at " in cause:
        return "at"
    if " is on " in cause or " is in " in cause:
        return "use"
    return "other"


def _distractors(cmd: str, room: List[str], rng: random.Random) -> List[str]:
    """Candidate wrong causes for this command (deterministic given rng). 'use X' (X is an object) only gets causes of
    the form the rule gives for it ("at L, X is on L2"); other commands get one cause per type."""
    locs = _LOC.findall(cmd)
    if cmd.startswith("use ") and locs:
        x = locs[0]
        picks = rng.sample(room, min(4, len(room))) if len(room) >= 2 else ["countertop 1", "shelf 1", "desk 1", "sidetable 1"]
        return [f"at {picks[0]}, {x} is on {picks[1]}", f"at {picks[2 % len(picks)]}, {x} is on {picks[3 % len(picks)]}",
                f"at the starting position, {x} is on {picks[1]}"]
    target = locs[-1] if locs else (rng.choice(room) if room else "countertop 1")
    others = [r for r in room if r != target] or ["countertop 1"]
    obj = locs[0] if len(locs) > 1 or cmd.split(" ", 1)[0] in ("put", "clean", "heat", "cool", "take") else None
    out = {"at": f"at {rng.choice(others)}, not at {target}", "nosuch": "no such location",
           "already": f"already at {target}"}
    if obj and obj != target:
        out["holding"] = f"not holding {obj}"
    return [out[k] for k in sorted(out)]


def build_failed_before_probes(traj: dict, header: str, seed: int = 0) -> List[dict]:
    game = traj.get("gamefile", "")
    led = _Ledger(traj["task"])
    led.room = set(_LOC.findall(header.split("Your task is to:")[0].lower()))
    room = sorted(led.room)
    hist = {}      # command -> [(trial, idx, failed, cause)]
    asked = set()  # (command, trial)
    pos, neg = [], []
    for s in traj["steps"]:
        t = s.get("trial", 1)
        x = s["text"]
        act = s["kind"] == "act" and is_valid_command(x)
        if act and t >= 2 and (x, t) not in asked and any(h[0] < t for h in hist.get(x, [])):
            asked.add((x, t))
            earlier = [h for h in hist[x] if h[0] < t]
            fails = [h for h in earlier if h[2]]
            src = fails[-1] if fails else earlier[-1]
            e = {"src": src[1], "dst": s["idx"], "dist": s["idx"] - src[1], "trial_src": src[0], "trial_dst": t,
                 "rel": "failed_before" if fails else "not_failed_before", "entity": x}
            if fails and src[3] != "cause unknown":
                pos.append((e, src[3]))
            elif not fails:
                neg.append((e, None))
        led.update(Step(idx=s["idx"], kind=s["kind"], text=x, obs=s["obs"]))
        if act:
            failed = s["obs"].strip() == "Nothing happens."
            hist.setdefault(x, []).append((t, s["idx"], failed, led.fail_cause.get(x) if failed else None))
    rng_neg = random.Random(f"fb-neg|{seed}|{game}")
    neg = rng_neg.sample(neg, min(len(neg), len(pos)))
    neg.sort(key=lambda p: p[0]["dst"])
    out = []
    for e, cause in pos + neg:
        rng = random.Random(f"fb|{seed}|{game}|{e['src']}|{e['dst']}|{e['rel']}")
        cands = _distractors(e["entity"], room, rng)
        if cause is not None:
            others = [c for c in cands if _ctype(c) != _ctype(cause)] or [c for c in cands if c != cause]
            yes = [cause, rng.choice(others)]
        else:
            yes = rng.sample(cands, 2)
        options = [f"Yes: {c}" for c in yes] + [NO, NOT_MENTIONED]
        correct = options[0] if cause is not None else NO
        rng.shuffle(options)
        k = options.index(correct)
        out.append({"edge": e, "question": f"Did '{e['entity']}' fail in an earlier attempt? Why?", "options": options,
                    "correct_idx": k, "letter": "ABCD"[k], "negative": cause is None})
    return out
