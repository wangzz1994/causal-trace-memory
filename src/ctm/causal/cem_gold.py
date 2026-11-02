"""Rule-ledger 'gold' for CEM: per-step deltas in the CEM JSON schema, and cumulative sets for scoring."""
from __future__ import annotations

import re
from typing import Dict, List

from ..memory.ctm_lite import _WHERE, _Ledger
from ..types import Step


def _strip(w: str) -> str:
    return re.sub(r"^(on|in|at) ", "", w)


def pairs(L: _Ledger) -> set:
    p = {(e, _strip(w)) for e, (w, _) in L.initial.items()}
    p |= {(e, _strip(w)) for e, (w, _) in L.current.items() if _WHERE.match(w)}
    return p


def cause_code(c: str) -> str:
    m = re.match(r"^at .+?, not at ([a-z]+ \d+)$", c)
    if m:
        return f"not_at:{m.group(1)}"
    m = re.match(r"^at .+?, ([a-z]+ \d+) is (?:on|in) ([a-z]+ \d+)$", c)
    if m:
        return f"not_at:{m.group(2)}"
    m = re.match(r"^not holding ([a-z]+ \d+)$", c)
    if m:
        return f"not_holding:{m.group(1)}"
    if c == "no such location":
        return "no_such_location"
    if c.startswith("already at"):
        return "already_at"
    return "unknown"


def gold_run(task: str, header: str, steps: List[dict]) -> Dict:
    """Replays the rule ledger; returns per-step deltas and the cumulative gold sets."""
    L = _Ledger(task)
    L.room = set(re.findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower()))
    seen, deltas = set(), []
    for s in steps:
        before_p, before_se, before_f = pairs(L), list(L.searched_empty), dict(L.fail_count)
        before_out = len(L.outcomes)
        L.update(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
        new_p = pairs(L) - before_p
        seen |= pairs(L)
        fails = [a for a in L.fail_count if L.fail_count[a] > before_f.get(a, 0)]
        deltas.append({
            "sightings": [{"entity": e, "location": l} for e, l in sorted(new_p)],
            "searched_empty": [x for x in L.searched_empty if x not in before_se],
            "failures": [{"action": a, "cause": cause_code(L.fail_cause[a])} for a in fails],
            "trial_outcome": L.outcomes[-1].split(": ", 1)[1] if len(L.outcomes) > before_out else None,
        })
    # next_action is only known after later steps; fill from the final ledger.
    for d in deltas:
        for f in d["failures"]:
            if f["action"] in L.fail_resp:
                f["next_action"] = L.fail_resp[f["action"]]
    return {
        "deltas": deltas,
        "pairs": seen,
        "searched_empty": set(L.searched_empty),
        "failures": {a: cause_code(L.fail_cause[a]) for a in L.fail_count},
    }
