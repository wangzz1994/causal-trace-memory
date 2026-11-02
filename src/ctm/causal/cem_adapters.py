"""Environment adapters for CEM v0.5's deterministic post-processing (10/28).

CEM extracts facts with the LLM; what an environment has to supply is only this adapter: its command grammar, when an
LLM 'no effect' judgement is vetoed, how a changed command moves the agent's state, and its failure-cause vocabulary.
The ALFWorld adapter reproduces the original CEMLedgerV5 exactly (tests: scripts/test_cem_adapters.py).
"""
import re
from typing import List, Optional, Tuple

from . import tc_rules
from .oracle_alfworld import is_valid_command

_ENT = re.compile(r"[a-z]+ \d+")


class ALFWorldAdapter:
    name = "alfworld"
    _GO = re.compile(r"^go to ([a-z]+ \d+)$")
    _TAKE = re.compile(r"^take ([a-z]+ \d+) from ([a-z]+ \d+)$")
    _PUT = re.compile(r"^put ([a-z]+ \d+) in/on ([a-z]+ \d+)$")

    def is_command(self, a: str) -> bool:
        return is_valid_command(a)

    def veto_unchanged(self, a: str, obs_list: List[str]) -> bool:
        """A failed command does not echo its arguments: 'go to cabinet 4' -> 'You arrive at cabinet 4 ...'.
        (Judged on the command's last response in the batch, as in the original v0.5.)"""
        obs = obs_list[-1] if obs_list else ""
        ents = _ENT.findall(a)
        return bool(ents) and all(x in obs for x in ents)

    def track(self, a: str, loc: Optional[str], hold: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
        if m := self._GO.match(a):
            return m.group(1), hold
        if m := self._TAKE.match(a):
            return loc, m.group(1)
        if self._PUT.match(a):
            return loc, None
        return loc, hold

    def derive(self, a: str, obs_list: List[str], loc: Optional[str], hold: Optional[str], room: set) -> str:
        """Compare the action text with the tracked state only (no environment rules)."""
        go = self._GO.match(a)
        if go:
            if room and go.group(1) not in room:
                return "no_such_location"
            if go.group(1) == loc:
                return "already_at"
            return "unknown"
        ents = _ENT.findall(a)
        for e in ents:
            if e in room and e != loc:
                return f"not_at:{e}"
        for e in ents:
            if e not in room and e != hold:
                return f"not_holding:{e}"
        return "unknown"

    def cause_text(self, cause: str) -> str:
        if cause.startswith("not_at:"):
            return f"not at {cause[7:]}"
        if cause.startswith("not_holding:"):
            return f"not holding {cause[12:]}"
        return {"no_such_location": "no such location", "already_at": "already there"}.get(cause, "cause unknown")


class TextCraftAdapter:
    name = "textcraft"

    def is_command(self, a: str) -> bool:
        return a == "inventory" or bool(tc_rules.GET.match(a) or tc_rules.CRAFT.match(a))

    def veto_unchanged(self, a: str, obs_list: List[str]) -> bool:
        """TextCraft answers every failed command with one of its failure messages ('Could not ...'); a 'no effect'
        judgement is vetoed when none of the command's responses in the batch is one. (The ALFWorld echo rule does not
        apply: TextCraft failure messages name the item too.)"""
        return bool(obs_list) and not any(tc_rules.is_failure(o) for o in obs_list)

    def track(self, a, loc, hold):
        return loc, hold  # no location / held object in TextCraft

    def derive(self, a: str, obs_list: List[str], loc, hold, room) -> str:
        """The cause named by the first failure message among the command's responses in the batch."""
        return next((tc_rules.failure_cause(o) for o in obs_list if tc_rules.is_failure(o)), "unknown")

    def cause_text(self, cause: str) -> str:
        return tc_rules.CAUSE_TEXT.get(cause, "cause unknown")


ALFWORLD = ALFWorldAdapter()
TEXTCRAFT = TextCraftAdapter()
