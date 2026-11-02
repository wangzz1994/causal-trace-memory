"""CEM v0: the same 7B extracts the causal ledger from raw steps (no ALFWorld rules at inference).

Every 5 new steps (and at each trial end) the LLM gets the task, the current ledger as JSON and the new
steps, and returns an incremental JSON delta. The delta fills the same fields as the rule ledger, so
rendering is shared with CTM-lite v0.2.
"""
from __future__ import annotations

import json
import re
import time
from collections import OrderedDict
from typing import List, Optional

from pydantic import BaseModel, ValidationError

from ..memory.ctm_lite import CTMLite, _Ledger
from ..paths import WORKSPACE
from ..types import Step

FEWSHOT_PATH = f"{WORKSPACE}/configs/cem_fewshot.json"
BATCH = 5
_ENT_FORM = re.compile(r"^[a-z]+ \d+$")
CAUSE_RE = re.compile(r"^(not_at:[a-z]+ \d+|not_holding:[a-z]+ \d+|no_such_location|already_at|unknown)$")


class Sighting(BaseModel):
    entity: str
    location: str


class Failure(BaseModel):
    action: str
    cause: str
    next_action: Optional[str] = None


class Effect(BaseModel):
    action: str
    changed: bool
    location_after: Optional[str] = None   # v0.3
    holding_after: Optional[str] = None    # v0.3


class Delta(BaseModel):
    effects: List[Effect] = []
    sightings: List[Sighting] = []
    searched_empty: List[str] = []
    failures: List[Failure] = []
    trial_outcome: Optional[str] = None


SYSTEM = (
    "You maintain a causal memory ledger for an agent in a text household environment. "
    "Given the task, the current ledger and a few new steps, output ONLY a JSON object with the NEW "
    "information from those steps, with the keys in this order:\n"
    '{"effects":[{"action":"go to drawer 1","changed":true}], '
    '"sightings":[{"entity":"mug 1","location":"countertop 2"}], "searched_empty":["cabinet 3"], '
    '"failures":[{"action":"...","cause":"...","next_action":"..."}], "trial_outcome":null}\n'
    "Definitions:\n"
    "- effects: one entry for EVERY action line ('> ...', not 'think:') in the new steps, action copied "
    "verbatim. changed=true if the command had an effect (the agent moved, opened, took, put, heated, "
    "cooled, cleaned or turned something on); changed=false if the command had no effect and the "
    "environment state did not change.\n"
    "- A failure is a command with changed=false. Arriving somewhere or opening something and not finding "
    "the target is NOT a failure: that location goes into searched_empty.\n"
    "- sightings: only instances of the task's target object type (and a desklamp for 'examine ... with "
    "the desklamp' tasks) listed after 'you see', with the receptacle where they were seen.\n"
    "- searched_empty: receptacles whose contents were listed and contain no target-type object.\n"
    "- failures: cause is one of not_at:<receptacle> (the agent was not at the receptacle the command "
    "needs), not_holding:<object>, no_such_location (go to a receptacle that is not in the room), "
    "already_at (go to where the agent already is), unknown. next_action is the next different action, "
    "if present in these steps.\n"
    "- trial_outcome: only when a trial ended without success in these steps: one sentence with the key "
    "successful actions in order and what was never done.\n"
    "Use empty lists when there is nothing new. Output JSON only."
)


def _fmt_steps(steps: List[Step]) -> str:
    out = []
    for s in steps:
        if s.kind == "trial_sep":
            out.append(f"[{s.idx}] {s.text}")
        else:
            out.append(f"[{s.idx}] > {s.text}\n{s.obs}")
    return "\n".join(out)


def ledger_json(L: "_Ledger") -> dict:
    """Current ledger in exactly the output schema, so the model is never shown a different shape."""
    def loc(w):
        return re.sub(r"^(on|in|at) ", "", w)
    return {
        "sightings": [{"entity": e, "location": loc(w)} for e, (w, _) in L.initial.items()],
        "searched_empty": list(L.searched_empty),
        "failures": [{"action": a, "cause": getattr(L, "fail_cause_raw", {}).get(a, "unknown")}
                     for a in L.fail_count],
    }


def user_msg(task: str, room: str, L: "_Ledger", steps: List[Step]) -> str:
    return (f"Task: {task}\nRoom: {room}\nCurrent ledger: {json.dumps(ledger_json(L))}\n"
            f"New steps:\n{_fmt_steps(steps)}\nJSON:")


def parse_delta(text: str) -> Delta:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object")
    obj = json.loads(m.group(0))
    if isinstance(obj.get("sightings"), dict):  # {"mug 1": "countertop 2"} -> list of objects
        obj["sightings"] = [{"entity": k, "location": str(v)} for k, v in obj["sightings"].items()]
    d = Delta.model_validate(obj)
    for f in d.failures:
        if not CAUSE_RE.match(f.cause):
            f.cause = "unknown"
    return d


def cause_text(cause: str) -> str:
    if cause.startswith("not_at:"):
        return f"not at {cause[7:]}"
    if cause.startswith("not_holding:"):
        return f"not holding {cause[12:]}"
    return {"no_such_location": "no such location", "already_at": "already there"}.get(cause, "cause unknown")


class CEMLedger(_Ledger):
    """Same fields and rendering as the rule ledger; filled by LLM deltas instead of rules."""

    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        super().__init__(task)
        self.llm = llm
        self.fewshot = fewshot if fewshot is not None else load_fewshot()
        self.buf: List[Step] = []
        self.room_text = ""
        self.calls = self.parse_fail = self.skipped = 0
        self.time_s = 0.0
        self.pairs_seen = set()   # every (entity, receptacle) ever emitted, for evaluation
        self.deltas: list = []    # (delta, batch steps), to re-apply with/without grounding
        self.ground = ground
        self.filtered = 0
        self.effect_dropped = 0
        self.effects_log: list = []  # (step idxs of the batch, actions judged changed=false)
        self.task_nouns = set(re.findall(r"[a-z]+", task.lower()))

    def update(self, step: Step):
        self.buf.append(step)
        if step.kind == "trial_sep" or sum(s.kind != "trial_sep" for s in self.buf) >= BATCH:
            self.flush()
        if step.kind == "trial_sep":
            self.trial += 1
            self.current = {}

    def flush(self):
        if not self.buf:
            return
        steps, self.buf = self.buf, []
        msgs_user = user_msg(self.task, self.room_text, self, steps)
        user = "".join(f"Example:\n{ex['user']}\n{json.dumps(ex['answer'])}\n\n" for ex in self.fewshot) + msgs_user
        delta = None
        prompt = user
        for _ in range(2):
            t0 = time.time()
            text, *_ = self.llm.chat(SYSTEM, prompt, max_new_tokens=400, stop=())
            self.time_s += time.time() - t0
            self.calls += 1
            try:
                delta = parse_delta(text)
                break
            except (ValueError, ValidationError, json.JSONDecodeError) as e:
                self.parse_fail += 1
                err = str(e).splitlines()[:3]
                prompt = (f"{user} {text.strip()[:600]}\n\nThat output was invalid: {' '.join(err)}\n"
                          f"Output the corrected JSON in exactly the schema above.\nJSON:")
        if delta is None:
            self.skipped += 1
            return
        self.deltas.append((delta, steps))
        self.apply(delta, steps)

    def _grounded_entity(self, ent: str, steps: List[Step]) -> bool:
        if not _ENT_FORM.match(ent):
            return False
        obs = " ".join(s.obs.lower() for s in steps)
        if not re.search(rf"\b{re.escape(ent)}\b", obs):
            return False
        return ent.split()[0] in self.task_nouns

    def apply(self, d: Delta, steps: Optional[List[Step]] = None):
        acts = {s.text.strip().lower() for s in (steps or []) if s.kind == "act"}
        no_effect = {e.action.strip().lower() for e in d.effects if not e.changed}
        if steps is not None:
            self.effects_log.append(([s.idx for s in steps], no_effect))
        for s in d.sightings:
            loc = re.sub(r"^(on|in|at) ", "", s.location.strip().lower())
            ent = s.entity.strip().lower()
            if self.ground and steps is not None and not self._grounded_entity(ent, steps):
                self.filtered += 1
                continue
            if ent not in self.initial:
                self.initial[ent] = (f"at {loc}", self.trial)
            self.current[ent] = (f"at {loc}", self.trial)
            self.pairs_seen.add((ent, loc))
        for loc in d.searched_empty:
            loc = loc.strip().lower()
            if loc not in self.searched_empty:
                self.searched_empty.append(loc)
        for f in d.failures:
            a = f.action.strip().lower()
            if a not in no_effect:  # structural constraint: failures only from changed=false
                self.effect_dropped += 1
                continue
            if self.ground and steps is not None and a not in acts:
                self.filtered += 1
                continue
            self.fail_count[a] = self.fail_count.get(a, 0) + 1
            self.fail_count.move_to_end(a)
            self.fail_cause[a] = cause_text(f.cause)
            self.fail_cause_raw = getattr(self, "fail_cause_raw", {})
            self.fail_cause_raw[a] = f.cause
            if f.next_action:
                self.fail_resp[a] = f.next_action.strip().lower()
        if d.trial_outcome:
            self.outcomes.append(f"T{len(self.outcomes) + 1} failed: {d.trial_outcome.strip()}")


def load_fewshot(path: str = FEWSHOT_PATH) -> list:
    with open(path) as f:
        return json.load(f)["examples"]


class CTMCEM(CTMLite):
    """CTM-lite rendering with a CEM-extracted ledger."""

    def __init__(self, tokenizer=None, llm=None):
        super().__init__(tokenizer=tokenizer)
        self.llm = llm

    def reset(self, task: str) -> None:
        super().reset(task)
        self.ledger = CEMLedger(task, self.llm)

    def set_room(self, header: str) -> None:
        self.ledger.room_text = header.split("Your task is to:")[0].strip()

    def stats(self) -> dict:
        s = super().stats()
        L = self.ledger
        s.update({"cem_calls": L.calls, "cem_parse_fail": L.parse_fail, "cem_skipped": L.skipped,
                  "cem_time_s": L.time_s})
        return s


# ---------------- v0.3: LLM tracks state; failure causes derived deterministically ----------------
FEWSHOT_V03_PATH = f"{WORKSPACE}/configs/cem_fewshot_v03.json"

SYSTEM_V03 = SYSTEM.replace(
    '[{"action":"go to drawer 1","changed":true}]',
    '[{"action":"go to drawer 1","changed":true,"location_after":"drawer 1","holding_after":null}]',
).replace(
    "- A failure is a command",
    "- location_after: where the agent is after this action; holding_after: the object it holds after this "
    "action, or null. For changed=false actions copy the previous state.\n"
    "- Arriving at or opening a receptacle whose listed contents do not include the target: put that "
    "receptacle in searched_empty (also when other objects are listed).\n"
    "- A failure is a command",
).replace(
    "- failures: cause is one of not_at:<receptacle> (the agent was not at the receptacle the command "
    "needs), not_holding:<object>, no_such_location (go to a receptacle that is not in the room), "
    "already_at (go to where the agent already is), unknown. next_action",
    "- failures: list each changed=false command; set cause to \"unknown\" (it is derived later). next_action",
)

_ENT_ANY = re.compile(r"[a-z]+ \d+")


def derive_cause(action: str, location: Optional[str], holding: Optional[str], room: set) -> str:
    """Compare the action text with the extracted state only (no environment rules)."""
    ents = _ENT_ANY.findall(action)
    go = re.match(r"^go to ([a-z]+ \d+)$", action)
    if go:
        if room and go.group(1) not in room:
            return "no_such_location"
        if go.group(1) == location:
            return "already_at"
        return "unknown"
    for e in ents:
        if e in room and e != location:
            return f"not_at:{e}"
    for e in ents:
        if e not in room and e != holding:
            return f"not_holding:{e}"
    return "unknown"


class CEMLedgerV3(CEMLedger):
    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        super().__init__(task, llm, fewshot if fewshot is not None else load_fewshot(FEWSHOT_V03_PATH), ground)
        self.state_loc: Optional[str] = None
        self.state_hold: Optional[str] = None

    @property
    def room_set(self) -> set:
        return set(_ENT_ANY.findall(self.room_text.lower()))

    def flush(self):
        global SYSTEM
        saved = SYSTEM
        SYSTEM = SYSTEM_V03
        try:
            super().flush()
        finally:
            SYSTEM = saved

    def update(self, step: Step):
        if step.kind == "trial_sep":
            pass  # state resets after the flush below
        super().update(step)
        if step.kind == "trial_sep":
            self.state_loc, self.state_hold = None, None

    def apply(self, d: Delta, steps: Optional[List[Step]] = None):
        room = self.room_set
        loc, hold = self.state_loc, self.state_hold
        derived = {}
        for e in d.effects:
            a = e.action.strip().lower()
            if not e.changed:
                derived.setdefault(a, derive_cause(a, loc, hold, room))
            else:
                loc = (e.location_after or loc or "").strip().lower() or None
                h = e.holding_after
                hold = h.strip().lower() if isinstance(h, str) and h.strip() and h.lower() != "null" else None
        self.state_loc, self.state_hold = loc, hold
        for f in d.failures:
            f.cause = derived.get(f.action.strip().lower(), "unknown")
        super().apply(d, steps)


class CTMCEM3(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV3(task, self.llm)


# ---------------- v0.4: two calls per batch (A: perception, B: action effects) ----------------
SYSTEM_A = (
    "You record what an agent in a text household environment has SEEN. Given the task, the current "
    "ledger and a few new steps, output ONLY a JSON object with the NEW information from those steps:\n"
    '{"sightings":[{"entity":"mug 1","location":"countertop 2"}], "searched_empty":["cabinet 3"]}\n'
    "- sightings: every instance of the task's target object type (and a desklamp for 'examine ... with "
    "the desklamp' tasks) listed after 'you see', with the receptacle where it was seen. Copy the "
    "instance with its number, e.g. 'mug 1'.\n"
    "- searched_empty: receptacles whose contents were listed (arriving at or opening them) and contain "
    "no target-type object, also when other objects are listed.\n"
    "Use empty lists when there is nothing new. Output JSON only."
)

SYSTEM_B = (
    "You record the EFFECTS of an agent's commands in a text household environment. Given the task, the "
    "current ledger and a few new steps, output ONLY a JSON object with the keys in this order:\n"
    '{"effects":[{"action":"go to drawer 1","changed":true,"location_after":"drawer 1","holding_after":null}], '
    '"failures":[{"action":"...","cause":"unknown","next_action":"..."}], "trial_outcome":null}\n'
    "- effects: one entry for EVERY action line ('> ...', not 'think:') in the new steps, action copied "
    "verbatim. changed=true if the command had an effect (the agent moved, opened, took, put, heated, "
    "cooled, cleaned or turned something on); changed=false if it had no effect. location_after: where "
    "the agent is after the action; holding_after: the object it holds after the action, or null. For "
    "changed=false actions copy the previous state.\n"
    "- Arriving somewhere or opening something and not finding the target is NOT a failure.\n"
    "- failures: each changed=false command, cause \"unknown\" (derived later); next_action is the next "
    "different action, if present in these steps.\n"
    "- trial_outcome: only when a trial ended without success in these steps: one sentence with the key "
    "successful actions in order and what was never done.\n"
    "Output JSON only."
)


def _split_fewshot(examples: list):
    a, b = [], []
    for ex in examples:
        ans = ex["answer"]
        a.append({"user": ex["user"], "answer": {"sightings": ans.get("sightings", []),
                                                 "searched_empty": ans.get("searched_empty", [])}})
        b.append({"user": ex["user"], "answer": {"effects": ans.get("effects", []),
                                                 "failures": ans.get("failures", []),
                                                 "trial_outcome": ans.get("trial_outcome")}})
    return a, b


class CEMLedgerV4(CEMLedgerV3):
    """Same ledger/rendering/grounding as v0.3; perception and effects come from two separate calls."""

    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        super().__init__(task, llm, fewshot, ground)
        self.fewshot_a, self.fewshot_b = _split_fewshot(self.fewshot)

    def _ask(self, system: str, fewshot: list, msg: str) -> Optional[Delta]:
        user = "".join(f"Example:\n{ex['user']}\n{json.dumps(ex['answer'])}\n\n" for ex in fewshot) + msg
        prompt = user
        for _ in range(2):
            t0 = time.time()
            text, *_ = self.llm.chat(system, prompt, max_new_tokens=400, stop=())
            self.time_s += time.time() - t0
            self.calls += 1
            try:
                return parse_delta(text)
            except (ValueError, ValidationError, json.JSONDecodeError) as e:
                self.parse_fail += 1
                err = " ".join(str(e).splitlines()[:3])
                prompt = (f"{user} {text.strip()[:600]}\n\nThat output was invalid: {err}\n"
                          f"Output the corrected JSON in exactly the schema above.\nJSON:")
        self.skipped += 1
        return None

    def flush(self):
        if not self.buf:
            return
        steps, self.buf = self.buf, []
        msg = user_msg(self.task, self.room_text, self, steps)
        da = self._ask(SYSTEM_A, self.fewshot_a, msg)
        db = self._ask(SYSTEM_B, self.fewshot_b, msg)
        if da is None and db is None:
            return
        merged = Delta(effects=db.effects if db else [], failures=db.failures if db else [],
                       trial_outcome=db.trial_outcome if db else None,
                       sightings=da.sightings if da else [], searched_empty=da.searched_empty if da else [])
        self.deltas.append((merged, steps))
        self.apply(merged, steps)


class CTMCEM4(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV4(task, self.llm)


# ---------------- v0.5 (10/26, from the partial gap analysis): effect precision + deterministic state ----------------
from .cem_adapters import ALFWORLD, TEXTCRAFT  # noqa: E402


class CEMLedgerV5(CEMLedgerV4):
    """Same two LLM calls as v0.4; post-processing of the B-call effects changes:
    (a1) outputs that are not commands of the environment's action grammar (the templates given to the agent) are
         counted as invalid outputs, never as failures (the rule ledger does the same);
    (a2) changed=false is vetoed when the environment's response shows the command had an effect (ALFWorld: the
         observation names every entity of the action, e.g. 'go to cabinet 4' -> 'You arrive at cabinet 4 ...');
    (b)  location / holding used for cause derivation are tracked from the action semantics of the effects judged
         changed (go to -> location, take -> holding, put -> empty hands) instead of the LLM's location_after /
         holding_after fields.
    The environment-specific parts (grammar, veto, state tracking, cause vocabulary) come from `adapter`
    (causal/cem_adapters.py); the ALFWorld adapter reproduces the original v0.5 exactly.
    """
    adapter = ALFWORLD

    def apply(self, d: Delta, steps: Optional[List[Step]] = None):
        ad = self.adapter
        obs_of: dict = {}  # command -> its responses in this batch, in order
        for s in steps or []:
            if s.kind == "act":
                obs_of.setdefault(s.text.strip().lower(), []).append(s.obs.lower())
        loc, hold = self.state_loc, self.state_hold
        for e in d.effects:
            a = e.action.strip().lower()
            if not ad.is_command(a):  # (a1)
                if not e.changed:
                    self.invalid_count += 1
                e.changed = True
                e.location_after, e.holding_after = loc, hold
                continue
            if not e.changed and ad.veto_unchanged(a, obs_of.get(a, [])):  # (a2)
                e.changed = True
                self.v5_vetoed = getattr(self, "v5_vetoed", 0) + 1
            if e.changed:  # (b)
                loc, hold = ad.track(a, loc, hold)
            e.location_after, e.holding_after = loc, hold
        # causes of the changed=false commands from the state before each of them (v0.3 derivation)
        room = self.room_set
        loc, hold = self.state_loc, self.state_hold
        derived = {}
        for e in d.effects:
            a = e.action.strip().lower()
            if not e.changed:
                derived.setdefault(a, ad.derive(a, obs_of.get(a, []), loc, hold, room))
            else:
                loc = (e.location_after or loc or "").strip().lower() or None
                h = e.holding_after
                hold = h.strip().lower() if isinstance(h, str) and h.strip() and h.lower() != "null" else None
        self.state_loc, self.state_hold = loc, hold
        for f in d.failures:
            f.cause = derived.get(f.action.strip().lower(), "unknown")
        CEMLedger.apply(self, d, steps)  # failures only from changed=false
        for a, c in getattr(self, "fail_cause_raw", {}).items():
            self.fail_cause[a] = ad.cause_text(c)


class CTMCEM5(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV5(task, self.llm)


# ---------------- ScienceWorld mode for CEM v0.4 ----------------
SW_FEWSHOT_PATH = f"{WORKSPACE}/configs/sw_cem_fewshot.json"
_SW_ROOM = re.compile(r"(?:called the|door to the) ([a-z][a-z ]*?)(?: \(|\.|$)", re.M)


def derive_cause_sw(action: str, location: Optional[str], rooms: set) -> str:
    """ScienceWorld: only go-to causes are well defined from (location, room list); everything else unknown."""
    m = re.match(r"^go to (.+)$", action)
    if m:
        target = m.group(1).strip()
        if rooms and target not in rooms:
            return "no_such_location"
        if target == location:
            return "already_at"
    return "unknown"


class CEMLedgerV4SW(CEMLedgerV4):
    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        super().__init__(task, llm, fewshot if fewshot is not None else load_fewshot(SW_FEWSHOT_PATH), ground)

    @property
    def room_set(self) -> set:
        return {r.strip() for r in _SW_ROOM.findall(self.room_text.lower())}

    def _grounded_entity(self, ent: str, steps: List[Step]) -> bool:
        obs = " ".join(s.obs.lower() for s in steps)
        return bool(ent) and ent in obs  # ScienceWorld objects carry no instance numbers

    def apply(self, d: Delta, steps: Optional[List[Step]] = None):
        rooms = self.room_set
        loc = self.state_loc
        derived = {}
        for e in d.effects:
            a = e.action.strip().lower()
            if not e.changed:
                derived.setdefault(a, derive_cause_sw(a, loc, rooms))
            else:
                loc = (e.location_after or loc or "").strip().lower() or None
        for f in d.failures:
            f.cause = derived.get(f.action.strip().lower(), "unknown")
        self.state_loc = loc
        CEMLedger.apply(self, d, steps)  # skip V3's ALFWorld cause derivation


class CTMCEM4SW(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV4SW(task, self.llm)


# ---------------- TextCraft mode for CEM v0.4 ----------------
TC_CEM_FEWSHOT_PATH = f"{WORKSPACE}/configs/tc_cem_fewshot.json"
from .tc_rules import CAUSE_TEXT as TC_CAUSE_TEXT, failure_cause as derive_cause_tc  # noqa: E402


class CEMLedgerV4TC(CEMLedgerV4):
    """CEM v0.4 on TextCraft: sightings = items in the inventory (entity, 'inventory'); failures from the B call,
    causes derived from the environment's own failure message of that action in the batch."""

    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        super().__init__(task, llm, fewshot if fewshot is not None else load_fewshot(TC_CEM_FEWSHOT_PATH), ground)

    @property
    def room_set(self) -> set:
        return set()

    def _grounded_entity(self, ent: str, steps: List[Step]) -> bool:
        obs = " ".join(s.obs.lower().replace("minecraft:", "").replace("_", " ") for s in steps)
        return bool(ent) and ent in obs

    def apply(self, d: Delta, steps: Optional[List[Step]] = None):
        obs_of = {s.text.strip().lower(): s.obs for s in (steps or []) if s.kind == "act"}
        for f in d.failures:
            f.cause = derive_cause_tc(obs_of.get(f.action.strip().lower(), ""))
        CEMLedger.apply(self, d, steps)  # skip V3's ALFWorld cause derivation
        for a, c in getattr(self, "fail_cause_raw", {}).items():
            if c in TC_CAUSE_TEXT:
                self.fail_cause[a] = TC_CAUSE_TEXT[c]


class CTMCEM4TC(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV4TC(task, self.llm)


class CEMLedgerV5TC(CEMLedgerV5):
    """CEM v0.5 on TextCraft: v0.4-TC prompts, few-shot and grounding; v0.5 post-processing with the TextCraft adapter."""
    adapter = TEXTCRAFT

    def __init__(self, task: str, llm, fewshot: Optional[list] = None, ground: bool = True):
        CEMLedgerV4.__init__(self, task, llm, fewshot if fewshot is not None else load_fewshot(TC_CEM_FEWSHOT_PATH), ground)

    room_set = CEMLedgerV4TC.room_set
    _grounded_entity = CEMLedgerV4TC._grounded_entity


class CTMCEM5TC(CTMCEM):
    def reset(self, task: str) -> None:
        CTMLite.reset(self, task)
        self.ledger = CEMLedgerV5TC(task, self.llm)
