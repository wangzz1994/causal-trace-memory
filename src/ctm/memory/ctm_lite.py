"""CTM-lite v0: an online causal ledger (rule-based, ALFWorld) + the most recent raw steps.

render(budget) = "[Causal trace]" (<= 45% of budget) + "[Recent steps]" (rest, newest first).
The ledger is updated in add() from already-taken steps only.
"""
from __future__ import annotations

import re
from collections import OrderedDict, defaultdict
from typing import Dict, List, Optional

from ..causal.tc_rules import CAUSE_TEXT as _TC_CAUSE, SHORT_CAUSE_TEXT as _TC_SHORT
from ..causal.oracle_alfworld import _is_search_fail, is_valid_command, parse_target_types, revealed_objects
from ..eval.metrics import parse_target_receptacle
from ..types import Step
from .base import BaseMemory
from .full import FullContext

LEDGER_SHARE = 0.45
# v2 trimming (10/26, after the TextCraft test results): compact failure lines, long cause texts shortened.
_SHORT_CAUSE = {_TC_CAUSE[k]: v for k, v in _TC_SHORT.items()}

_LOC_ACT = re.compile(r"^(?:go to|open) ([a-z]+ \d+)$")
_ON_LIST = re.compile(r"on the ([a-z]+ \d+), you see")
_IN_LIST = re.compile(r"the ([a-z]+ \d+) is open\. in it, you see")
_TAKE = re.compile(r"^take ([a-z]+ \d+) from ([a-z]+ \d+)$")
_PUT = re.compile(r"^put ([a-z]+ \d+) in/on ([a-z]+ \d+)$")
_PREP = re.compile(r"^(heat|cool|clean) ([a-z]+ \d+) with ([a-z]+ \d+)$")
_USE = re.compile(r"^use ([a-z]+ \d+)$")
_PAST = {"heat": "heated", "cool": "cooled", "clean": "cleaned"}
_GO_TO = re.compile(r"^go to ([a-z]+ \d+)$")
_WHERE = re.compile(r"^(?:on|in) [a-z]+ \d+$")


_NEEDS_R = [  # (regex, group of the receptacle/device R)
    (re.compile(r"^take [a-z]+ \d+ from ([a-z]+ \d+)$"), 1),
    (re.compile(r"^put [a-z]+ \d+ in/on ([a-z]+ \d+)$"), 1),
    (re.compile(r"^(?:clean|heat|cool) [a-z]+ \d+ with ([a-z]+ \d+)$"), 1),
    (re.compile(r"^open ([a-z]+ \d+)$"), 1),
]
_NEEDS_HELD = re.compile(r"^(?:put|clean|heat|cool) ([a-z]+ \d+) ")


def failure_cause(action: str, at: Optional[str], holding: set, obj_location: Dict[str, str],
                  room: Optional[set] = None) -> str:
    """Why a valid command returned 'Nothing happens.', from tracked state before the step."""
    here = at or "the starting position"
    m = _GO_TO.match(action)
    if m:
        if room and m.group(1) not in room:
            return "no such location"
        if m.group(1) == at:
            return f"already at {at}"
    for rx, g in _NEEDS_R:
        m = rx.match(action)
        if m and m.group(g) != at:
            return f"at {here}, not at {m.group(g)}"
    m = _USE.match(action)
    if m:  # 'use desklamp 1': R is an object, so compare with where it was last seen
        where = obj_location.get(m.group(1))
        if where and where.split(" ", 1)[1] != at:
            return f"at {here}, {m.group(1)} is {where}"
    m = _NEEDS_HELD.match(action)
    if m and m.group(1) not in holding:
        return f"not holding {m.group(1)}"
    return "cause unknown"


def infer_task_type(task: str) -> str:
    t = task.lower()
    if "desklamp" in t:
        return "look_at_obj_in_light"
    if " two " in f" {t} ":
        return "pick_two_obj_and_place"
    if "clean" in t:
        return "pick_clean_then_place_in_recep"
    if "hot" in t or "heat" in t:
        return "pick_heat_then_place_in_recep"
    if "cool" in t or "cold" in t:
        return "pick_cool_then_place_in_recep"
    return "pick_and_place_simple"


def _etype(entity: str) -> str:
    return entity.split()[0]


def _compress_locations(locs, merge: bool) -> str:
    by_type: Dict[str, List[int]] = defaultdict(list)
    plain = []  # locations without an instance number (e.g. ScienceWorld rooms) are listed as-is
    for l in locs:
        t, _, n = l.rpartition(" ")
        if t and n.isdigit():
            by_type[t].append(int(n))
        else:
            plain.append(l)
    parts = []
    for t in sorted(by_type):
        nums = sorted(set(by_type[t]))
        if merge:
            parts.append(f"{t} x{len(nums)}")
            continue
        runs, start, prev = [], nums[0], nums[0]
        for x in nums[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            runs.append(f"{start}" if start == prev else f"{start}-{prev}")
            if x is not None:
                start = prev = x
        parts.append(f"{t} {','.join(runs)}")
    return ", ".join(parts + sorted(dict.fromkeys(plain)))


class _Ledger:
    """Rule-based causal ledger, updated online one step at a time."""

    def __init__(self, task: str):
        self.task = task
        self.task_type = infer_task_type(task)
        self.targets = parse_target_types(task, self.task_type)
        self.devices = {"look_at_obj_in_light": ["desklamp"]}.get(self.task_type, [])
        self.recep = parse_target_receptacle(task, self.task_type)
        self.trial = 1
        self.trial_steps = 0
        self.initial: "OrderedDict[str, tuple]" = OrderedDict()  # entity -> (where, first-seen trial)
        self.current: Dict[str, tuple] = {}                       # entity -> (state, trial), this trial only
        self.searched_empty: List[str] = []
        self.listed_this_trial: set = set()
        self.fail_count: "OrderedDict[str, int]" = OrderedDict()
        self.fail_resp: Dict[str, str] = {}
        self.fail_cause: Dict[str, str] = {}
        self.invalid_count = 0
        self.room: Optional[set] = None  # locations listed in the initial obs
        self.at: Optional[str] = None   # last successful go to, this trial
        self.holding: set = set()       # this trial
        self._pending_fail: Optional[str] = None
        self.key_actions: List[str] = []
        self.outcomes: List[str] = []
        self.render_unsearched = False  # --render-unsearched (10/28, dev-only): see text()
        self.searched_ever: set = set()  # locations whose contents were listed in any attempt
        self.mask_cause = False  # --mask-cause (11/03, C025): every failure cause is rendered as 'cause unknown'

    def _object_locations(self) -> Dict[str, str]:
        locs = {e: w for e, (w, _) in self.initial.items()}
        for e, (state, _) in self.current.items():
            if _WHERE.match(state):
                locs[e] = state
        return locs

    def _tracked(self, ent: str) -> bool:
        return _etype(ent) in self.targets or _etype(ent) in self.devices

    def _end_trial(self):
        placed = any((m := _PUT.match(a)) and _etype(m.group(1)) in self.targets
                     and self.recep and _etype(m.group(2)) == self.recep for a in self.key_actions)
        chain = " -> ".join(self.key_actions) if self.key_actions else "no target object taken"
        tail = ""
        if self.task_type == "look_at_obj_in_light":
            if not any(_USE.match(a) for a in self.key_actions):
                tail = " -> never used the desklamp"
        elif not placed and self.recep:
            tail = f" -> never put a {self.targets[0] if self.targets else 'target'} in/on a {self.recep}"
        self.outcomes.append(f"T{self.trial} failed ({self.trial_steps} steps): {chain}{tail}")
        self.trial += 1
        self.trial_steps = 0
        self.current = {}
        self.listed_this_trial = set()
        self._pending_fail = None
        self.key_actions = []
        self.at = None
        self.holding = set()

    def update(self, step: Step):
        if step.kind == "trial_sep":
            self._end_trial()
            return
        self.trial_steps += 1
        if step.kind != "act":
            return
        text, obs = step.text, step.obs
        low = obs.lower()

        # Failures (env "Nothing happens."); search misses go to the searched list instead.
        if self._pending_fail and text != self._pending_fail:
            self.fail_resp[self._pending_fail] = text
            self._pending_fail = None
        if obs.strip() == "Nothing happens.":
            if not is_valid_command(text):
                self.invalid_count += 1
            else:
                self.fail_count[text] = self.fail_count.get(text, 0) + 1
                self.fail_count.move_to_end(text)
                self.fail_cause[text] = "cause unknown" if getattr(self, "mask_cause", False) else \
                    failure_cause(text, self.at, self.holding, self._object_locations(), self.room)
                self._pending_fail = text

        # Sightings and searched-without-target from content listings.
        objs = revealed_objects(obs)
        m_on, m_in = _ON_LIST.search(low), _IN_LIST.search(low)
        where = f"on {m_on.group(1)}" if m_on else f"in {m_in.group(1)}" if m_in else None
        for o in objs:
            if where and self._tracked(o):
                if o not in self.initial:
                    self.initial[o] = (where, self.trial)
                self.current[o] = (where, self.trial)
        m_loc = _LOC_ACT.match(text)
        if m_loc and " you see " in low and not low.startswith("you are in the middle of a room"):
            loc = m_loc.group(1)
            if not hasattr(self, "searched_ever"):
                self.searched_ever = set()
            self.searched_ever.add(loc)
            if loc not in self.listed_this_trial:
                self.listed_this_trial.add(loc)
                if _is_search_fail(obs, self.targets) and loc not in self.searched_empty:
                    self.searched_empty.append(loc)

        # Successful moves and manipulations (also maintain position / held items for failure causes).
        m = _GO_TO.match(text)
        if m and low.startswith("you arrive at"):
            self.at = m.group(1)
        m = _TAKE.match(text)
        if m and low.startswith("you pick up the"):
            self.holding.add(m.group(1))
            if self._tracked(m.group(1)):
                self.current[m.group(1)] = ("in hand", self.trial)
            self.key_actions.append(text)
        m = _PUT.match(text)
        if m and low.startswith("you put the"):
            self.holding.discard(m.group(1))
            if self._tracked(m.group(1)):
                self.current[m.group(1)] = (f"put in/on {m.group(2)}", self.trial)
            self.key_actions.append(text)
        m = _PREP.match(text)
        if m and low.startswith(f"you {m.group(1)} the"):
            if self._tracked(m.group(2)):
                self.current[m.group(2)] = (f"in hand, {_PAST[m.group(1)]} with {m.group(3)}", self.trial)
            self.key_actions.append(text)
        if _USE.match(text) and low.startswith("you turn on"):
            self.key_actions.append(text)

    # ---- rendering ----
    def sections(self) -> Dict[str, List[str]]:
        sight = []
        for ent, (where0, t0) in self.initial.items():
            cur = self.current.get(ent)
            if cur and cur[0] != where0:
                sight.append(f"- {ent}: {cur[0]} (T{cur[1]}); initial location: {where0}")
            elif cur:
                sight.append(f"- {ent}: {where0} (initial location, seen T{cur[1]})")
            else:
                sight.append(f"- {ent}: initial location {where0} (seen T{t0})")
        for ent, cur in self.current.items():  # taken without ever being listed (rare)
            if ent not in self.initial:
                sight.append(f"- {ent}: {cur[0]} (T{cur[1]})")
        def q(a):  # the follow-up may be model prose rather than a command
            return a if len(a) <= 60 else a[:57] + "..."
        fails = [f"- '{a}' failed x{n} ({self.fail_cause.get(a, 'cause unknown')})"
                 + (f" -> tried '{q(self.fail_resp[a])}'" if a in self.fail_resp else "")
                 for a, n in self.fail_count.items()]
        if self.invalid_count:
            fails.append(f"- Invalid non-command outputs: x{self.invalid_count}")
        return {"sightings": sight, "failures": fails, "outcomes": list(self.outcomes)}

    def text(self, n_fail_drop: int = 0, merge_searched: bool = False, drop_devices: bool = False,
             n_outcome_drop: int = 0, n_sight_drop: int = 0) -> str:
        sec = self.sections()
        sight = sec["sightings"]
        if drop_devices:
            sight = [s for s in sight if _etype(s[2:].split(":")[0]) not in self.devices
                     or _etype(s[2:].split(":")[0]) in self.targets]
        sight = sight[n_sight_drop:]
        fails = sec["failures"][n_fail_drop:]
        outs = sec["outcomes"][n_outcome_drop:]
        drop = getattr(self, "drop", ())
        if "sightings" in drop:
            sight = []
        if "failures" in drop:
            fails = []
        if "outcomes" in drop:
            outs = []
        lines = ["[Causal trace]"]
        if sight:
            lines += ["Object sightings:"] + sight
        if self.searched_empty and "searched" not in drop:
            lines.append("Searched without target (initial state): "
                         + _compress_locations(self.searched_empty, merge_searched))
        if getattr(self, "render_unsearched", False):
            un = self.unsearched()
            if un:
                lines.append("Not yet searched in any attempt: " + _compress_locations(un, merge_searched))
        if fails:
            lines += ["Failures:"] + fails
        if outs:
            lines += ["Trial outcomes:"] + [f"- {o}" for o in outs]
        return "\n".join(lines) if len(lines) > 1 else ""

    def unsearched(self) -> List[str]:
        """--render-unsearched: after a failed attempt in which no target object was ever seen, the locations of the
        initial room listing whose contents were never listed in any attempt (empty otherwise)."""
        if self.trial < 2 or not self.room or any(_etype(e) in self.targets for e in self.initial):
            return []
        seen = getattr(self, "searched_ever", set())
        key = lambda x: (x.rsplit(" ", 1)[0], int(x.rsplit(" ", 1)[1]))  # noqa: E731
        return sorted((loc for loc in self.room if loc not in seen), key=key)


def ledger_text_v2(L, fail_trial: Dict[str, int], n_cur_drop: int = 0, merge: bool = False,
                   merge_searched: bool = False, drop_devices: bool = False, n_outcome_drop: int = 0,
                   n_cross_drop: int = 0, n_sight_drop: int = 0) -> str:
    """v2 rendering for any ledger with the _Ledger/TCLedger interface (rule, CEM, TextCraft): the knowledge block
    exactly as text() renders it, then compact failure lines -- failures first seen in an earlier attempt ('T1 ...')
    before those of the current attempt -- then the attempt outcomes."""
    drop = getattr(L, "drop", ())
    big = 10 ** 9
    head = L.text(n_fail_drop=big, merge_searched=merge_searched, drop_devices=drop_devices,
                  n_outcome_drop=big, n_sight_drop=n_sight_drop) or "[Causal trace]"
    lines = [head]
    if "failures" not in drop:
        cross = [(a, n) for a, n in L.fail_count.items() if fail_trial.get(a, L.trial) < L.trial]
        cur = [(a, n) for a, n in L.fail_count.items() if fail_trial.get(a, L.trial) >= L.trial]
        inval = getattr(L, "invalid_count", 0)
        if n_cur_drop == 0 and inval:
            cur_lines = [f"- invalid non-command outputs x{inval}"]
        else:
            cur_lines = []
            n_cur_drop = max(0, n_cur_drop - (1 if inval else 0))

        def cause(a):
            c = L.fail_cause.get(a, "cause unknown")
            return _SHORT_CAUSE.get(c, c)

        def block(items, tag):
            if not merge:
                return [f"- {tag(a)}'{a}' x{n}: {cause(a)}" for a, n in items]
            groups: "OrderedDict[tuple, list]" = OrderedDict()
            for a, n in items:
                groups.setdefault((tag(a), a.split(" ", 1)[0], cause(a)), []).append((a, n))
            out = []
            for (t, verb, c), g in groups.items():
                if len(g) == 1:
                    out.append(f"- {t}'{g[0][0]}' x{g[0][1]}: {c}")
                else:
                    out.append(f"- {t}{len(g)} '{verb} ...' commands x{sum(n for _, n in g)}: {c} (e.g. '{g[-1][0]}')")
            return out

        fl = block(cross, lambda a: f"T{fail_trial.get(a, 1)} ")[n_cross_drop:] + cur_lines + block(cur[n_cur_drop:], lambda a: "")
        if fl:
            lines += ["Failures:"] + fl
    if "outcomes" not in drop:
        outs = L.outcomes[n_outcome_drop:]
        if outs:
            lines += ["Trial outcomes:"] + [f"- {o}" for o in outs]
    txt = "\n".join(lines)
    return txt if txt != "[Causal trace]" else ""


class CTMLite(BaseMemory):
    ledger_drop: tuple = ()  # ablation: subset of {"sightings", "searched", "failures", "outcomes"}
    fit_version: int = 1     # 2 = knowledge-first trimming (--ledger-fit v2)
    render_unsearched: bool = False  # --render-unsearched (rule ledger only)
    mask_cause: bool = False  # --mask-cause (C025 ablation)

    def reset(self, task: str) -> None:
        super().reset(task)
        self.ledger = _Ledger(task)
        self.ledger.drop = tuple(self.ledger_drop)
        self.ledger.render_unsearched = self.render_unsearched
        self.ledger.mask_cause = self.mask_cause
        self.last_ledger_tokens = 0
        self.fail_trial: Dict[str, int] = {}

    def set_room(self, header: str) -> None:
        self.ledger.room = set(re.findall(r"[a-z]+ \d+", header.split("Your task is to:")[0].lower()))

    def add(self, step: Step) -> None:
        super().add(step)
        t0 = self.ledger.trial  # CEM flushes the previous attempt's last batch on the trial_sep step
        self.ledger.update(step)
        if not hasattr(self, "fail_trial"):
            self.fail_trial = {}
        for a in self.ledger.fail_count:
            self.fail_trial.setdefault(a, t0)

    def _fit_ledger(self, cap: int) -> str:
        if self.fit_version == 2:
            return self._fit_ledger_v2(cap)
        return self._fit_ledger_v1(cap)

    def _fit_ledger_v2(self, cap: int) -> str:
        """Knowledge-first trimming. If the v1 ledger fits, it is rendered unchanged. Otherwise compact lines and,
        while over the cap, drop: (1) the current attempt's oldest failures, (2) merge failures with the same verb
        and cause into one 'xN' line, (3) merge searched locations / drop the device (fetchable) list, (4) oldest
        attempt outcomes, (5) oldest failures carried over from earlier attempts, (6) oldest sightings/knowledge."""
        L = self.ledger
        txt = L.text()
        if self.count_tokens(txt) <= cap:
            return txt
        ft = self.fail_trial
        kw = {"n_cur_drop": 0, "merge": False, "merge_searched": False, "drop_devices": False,
              "n_outcome_drop": 0, "n_cross_drop": 0, "n_sight_drop": 0}
        fits = lambda: self.count_tokens(ledger_text_v2(L, ft, **kw)) <= cap  # noqa: E731
        n_cur = sum(1 for a in L.fail_count if ft.get(a, L.trial) >= L.trial) + (1 if getattr(L, "invalid_count", 0) else 0)
        while not fits() and kw["n_cur_drop"] < n_cur:
            kw["n_cur_drop"] += 1
        for k in ("merge", "merge_searched", "drop_devices"):
            if not fits():
                kw[k] = True
        while not fits() and kw["n_outcome_drop"] < len(L.outcomes):
            kw["n_outcome_drop"] += 1
        while not fits() and kw["n_cross_drop"] < len(L.fail_count):
            kw["n_cross_drop"] += 1
        while not fits() and kw["n_sight_drop"] < len(L.sections()["sightings"]):
            kw["n_sight_drop"] += 1
        txt = ledger_text_v2(L, ft, **kw)
        return txt if self.count_tokens(txt) <= cap else ""

    def _fit_ledger_v1(self, cap: int) -> str:
        L = self.ledger
        n_fail = len(L.fail_count)
        txt = L.text()
        # 1) drop oldest failures
        k = 0
        while self.count_tokens(txt) > cap and k < n_fail:
            k += 1
            txt = L.text(n_fail_drop=k)
        # 2) merge searched locations by type
        if self.count_tokens(txt) > cap:
            txt = L.text(n_fail_drop=k, merge_searched=True)
        # 3) drop non-target device sightings
        if self.count_tokens(txt) > cap:
            txt = L.text(n_fail_drop=k, merge_searched=True, drop_devices=True)
        # last resort: oldest trial outcomes, then oldest sightings
        o = s = 0
        while self.count_tokens(txt) > cap and o < len(L.outcomes):
            o += 1
            txt = L.text(n_fail_drop=k, merge_searched=True, drop_devices=True, n_outcome_drop=o)
        while self.count_tokens(txt) > cap and s < len(L.sections()["sightings"]):
            s += 1
            txt = L.text(n_fail_drop=k, merge_searched=True, drop_devices=True, n_outcome_drop=o, n_sight_drop=s)
        return txt if self.count_tokens(txt) <= cap else ""

    def render(self, budget_tokens: int) -> str:
        return self._render(budget_tokens, self.steps, bool(self.steps))

    def render_guard(self, budget_tokens: int, since: int) -> str:
        """B5 stall guard, variant G2 (10/30): the ledger's failure section only, and only the steps taken since the
        guard fired (index `since`); the ledger itself is not changed, so the next attempt sees the full ledger again."""
        drop0, uns0 = self.ledger.drop, getattr(self.ledger, "render_unsearched", False)
        self.ledger.drop = tuple(set(drop0) | {"sightings", "searched", "outcomes"})
        self.ledger.render_unsearched = False
        try:
            return self._render(budget_tokens, self.steps[since:], True)
        finally:
            self.ledger.drop, self.ledger.render_unsearched = drop0, uns0

    def _render(self, budget_tokens: int, steps, with_ledger: bool) -> str:
        ledger = self._fit_ledger(int(LEDGER_SHARE * budget_tokens)) if with_ledger else ""
        head = f"{ledger}\n[Recent steps]\n" if ledger else ""
        kept: List[str] = []
        for step in reversed(steps):
            cand = head + "\n".join([self.format_step(step)] + kept) + "\n"
            if self.count_tokens(cand) > budget_tokens:
                break
            kept.insert(0, self.format_step(step))
        text = head + ("\n".join(kept) + "\n" if kept else "")
        if not ledger and not kept:
            text = ""
        n = self.count_tokens(text)
        assert n <= budget_tokens, f"CTM render {n} > budget {budget_tokens}"
        self.last_ledger_tokens = self.count_tokens(ledger)
        self.last_render_tokens = n
        self.last_render_compressed = len(kept) < len(steps)
        self.last_render_text = text
        return text


class FullContextLedger(FullContext):
    """Diagnostic: the same ledger (uncapped) prepended to the full history; no budget."""

    def reset(self, task: str) -> None:
        super().reset(task)
        self.ledger = _Ledger(task)

    set_room = CTMLite.set_room

    def add(self, step: Step) -> None:
        super().add(step)
        self.ledger.update(step)

    def render(self, budget_tokens: int) -> str:
        hist = super().render(budget_tokens)
        led = self.ledger.text() if self.steps else ""
        text = f"{led}\n[Full history]\n{hist}" if led else hist
        self.last_render_tokens = self.count_tokens(text)
        self.last_render_text = text
        return text
