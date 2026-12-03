"""Sliding window with the rule-derived failure cause inlined (11/03, review C025, --inline-cause).

Identical to SlidingWindow except that a valid command answered with "Nothing happens." is rendered as
"Nothing happens. (<cause>)", the cause being the one the CTM rule ledger records for that step (failure_cause, from
the tracked position and held items before the step; "cause unknown" when no rule applies). The ledger itself is not
rendered. Invalid non-commands keep the plain observation, as in the CTM ledger, which only counts them.
"""
import re
from dataclasses import replace

from ..causal.oracle_alfworld import is_valid_command
from ..types import Step
from .ctm_lite import _Ledger
from .sliding import SlidingWindow


class SlidingWindowCause(SlidingWindow):
    def reset(self, task: str) -> None:
        super().reset(task)
        self.ledger = _Ledger(task)
        self.n_inlined = 0

    def set_room(self, header: str) -> None:
        self.ledger.room = set(re.findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower()))

    def add(self, step: Step) -> None:
        self.ledger.update(step)
        if step.kind == "act" and step.obs.strip() == "Nothing happens." and is_valid_command(step.text):
            step = replace(step, obs=f"{step.obs.strip()} ({self.ledger.fail_cause[step.text]})")
            self.n_inlined += 1
        super().add(step)

    def stats(self) -> dict:
        return {**super().stats(), "n_inlined_causes": self.n_inlined}
