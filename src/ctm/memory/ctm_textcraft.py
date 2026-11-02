"""Rule-based causal ledger for TextCraft, same interface and rendering budget as the ALFWorld ledger (CTMLite):
update(step), sections(), text(n_fail_drop, merge_searched, drop_devices, n_outcome_drop, n_sight_drop).

Sections (all derived deterministically from the environment's responses):
  Knowledge   items verified to need crafting ('get' -> "Could not find X") and items verified fetchable ('Got N X');
              valid across resets (the recipe set and the world do not change).
  Recipes     craft commands verified to work ("Crafted ..."), written exactly as accepted.
  Failures    failed commands with count, cause (cannot be fetched / ingredients missing / recipe mismatch /
              not understood) and the next different command.
  Outcomes    per failed attempt: what was crafted, whether the goal was reached, the last failure.
Budget trimming (CTMLite._fit_ledger): oldest failures -> fetchable list (the 'devices' slot) -> oldest outcomes ->
oldest knowledge/recipe lines.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional

from ..causal.tc_rules import CAUSE_TEXT, CRAFT, GET, failure_cause, is_failure
from ..types import Step
from .ctm_lite import CTMLite


class TCLedger:
    def __init__(self, task: str):
        self.task = task
        self.goal = task[len("craft "):] if task.startswith("craft ") else task
        self.trial = 1
        self.trial_steps = 0
        self.must_craft: "OrderedDict[str, int]" = OrderedDict()   # item -> trial first verified
        self.fetchable: "OrderedDict[str, int]" = OrderedDict()
        self.recipes: "OrderedDict[str, int]" = OrderedDict()      # accepted craft command -> trial
        self.fail_count: "OrderedDict[str, int]" = OrderedDict()
        self.fail_cause: Dict[str, str] = {}
        self.fail_cause_raw: Dict[str, str] = {}
        self.fail_resp: Dict[str, str] = {}
        self.outcomes: List[str] = []
        self.searched_empty: List[str] = []   # interface compatibility (unused in TextCraft)
        self.initial = self.must_craft        # interface compatibility (CEM ledger_json, analyses)
        self._pending_fail: Optional[str] = None
        self._crafted: List[str] = []
        self._last_fail: Optional[str] = None
        self.drop = ()

    def _end_trial(self):
        made = ", ".join(dict.fromkeys(self._crafted)) or "nothing crafted"
        last = f"; last failure '{self._last_fail}' ({self.fail_cause.get(self._last_fail, '')})" if self._last_fail else ""
        self.outcomes.append(f"T{self.trial} failed ({self.trial_steps} steps): crafted {made}; "
                             f"{self.goal} never crafted{last}")
        self.trial += 1
        self.trial_steps = 0
        self._pending_fail = None
        self._crafted = []
        self._last_fail = None

    def update(self, step: Step):
        if step.kind == "trial_sep":
            self._end_trial()
            return
        self.trial_steps += 1
        if step.kind != "act":
            return
        text, obs = step.text.strip(), step.obs.strip()
        if self._pending_fail and text != self._pending_fail:
            self.fail_resp[self._pending_fail] = text
            self._pending_fail = None
        if is_failure(obs):
            code = failure_cause(obs)
            self.fail_count[text] = self.fail_count.get(text, 0) + 1
            self.fail_count.move_to_end(text)
            self.fail_cause_raw[text] = code
            self.fail_cause[text] = CAUSE_TEXT.get(code, "cause unknown")
            self._pending_fail = text
            self._last_fail = text
            m = GET.match(text)
            if m and code == "not_obtainable" and " using " not in m.group(2) and m.group(2) not in self.must_craft:
                self.must_craft[m.group(2)] = self.trial
            return
        m = GET.match(text)
        if m and obs.lower().startswith("got "):
            self.fetchable.setdefault(m.group(2), self.trial)
        m = CRAFT.match(text)
        if m and obs.lower().startswith("crafted "):
            self.recipes.setdefault(text, self.trial)
            self._crafted.append(m.group(2))

    # ---- rendering ----
    def sections(self) -> Dict[str, List[str]]:
        sight = [f"- {it}: cannot be fetched, must be crafted (verified T{t})" for it, t in self.must_craft.items()]
        sight += [f"- recipe that worked: '{r}' (T{t})" for r, t in self.recipes.items()]
        fails = [f"- '{a}' failed x{n} ({self.fail_cause.get(a, 'cause unknown')})"
                 + (f" -> tried '{self.fail_resp[a][:60]}'" if a in self.fail_resp else "")
                 for a, n in self.fail_count.items()]
        return {"sightings": sight, "failures": fails, "outcomes": list(self.outcomes)}

    def text(self, n_fail_drop: int = 0, merge_searched: bool = False, drop_devices: bool = False,
             n_outcome_drop: int = 0, n_sight_drop: int = 0) -> str:
        sec = self.sections()
        sight = sec["sightings"][n_sight_drop:]
        fails = sec["failures"][n_fail_drop:]
        outs = sec["outcomes"][n_outcome_drop:]
        drop = getattr(self, "drop", ())
        lines = ["[Causal trace]"]
        if sight and "sightings" not in drop:
            lines += ["Knowledge:"] + sight
        if self.fetchable and not drop_devices and "sightings" not in drop:
            lines.append("Fetchable with get (verified): " + ", ".join(self.fetchable))
        if fails and "failures" not in drop:
            lines += ["Failures:"] + fails
        if outs and "outcomes" not in drop:
            lines += ["Trial outcomes:"] + [f"- {o}" for o in outs]
        return "\n".join(lines) if len(lines) > 1 else ""


class CTMTextCraft(CTMLite):
    """CTM-lite (ledger <= 45% of the budget + recent raw steps) with the TextCraft rule ledger."""

    def reset(self, task: str) -> None:
        super().reset(task)
        self.ledger = TCLedger(task)
        self.ledger.drop = tuple(self.ledger_drop)

    def set_room(self, header: str) -> None:
        pass
