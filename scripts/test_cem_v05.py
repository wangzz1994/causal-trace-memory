"""CPU unit test of CEM v0.5 post-processing rules (a1, a2, b) on hand-made batches."""
import sys
sys.path.insert(0, "/workspace/src")
from ctm.causal.cem import CEMLedgerV4, CEMLedgerV5, Delta  # noqa: E402
from ctm.types import Step  # noqa: E402

ok = True


def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok &= bool(c)


steps = [Step(0, "act", "go to cabinet 4", "You arrive at cabinet 4. On the cabinet 4, you see a mug 1."),
         Step(1, "act", "take mug 1 from cabinet 4", "You pick up the mug 1 from the cabinet 4."),
         Step(2, "act", "report issue: cannot find the sink", "Nothing happens."),
         Step(3, "act", "heat mug 1 with microwave 1", "Nothing happens."),
         Step(4, "act", "put mug 1 in/on sidetable 1", "Nothing happens.")]
raw = {"effects": [  # LLM output with three typical mistakes
    {"action": "go to cabinet 4", "changed": False, "location_after": None, "holding_after": None},      # arrived!
    {"action": "take mug 1 from cabinet 4", "changed": True, "location_after": "countertop 1", "holding_after": None},
    {"action": "report issue: cannot find the sink", "changed": False, "location_after": None, "holding_after": None},
    {"action": "heat mug 1 with microwave 1", "changed": False, "location_after": None, "holding_after": None},
    {"action": "put mug 1 in/on sidetable 1", "changed": False, "location_after": None, "holding_after": None}],
    "failures": [{"action": a, "cause": "unknown", "next_action": None} for a in
                 ("go to cabinet 4", "report issue: cannot find the sink", "heat mug 1 with microwave 1", "put mug 1 in/on sidetable 1")]}
res = {}
for Cls in (CEMLedgerV4, CEMLedgerV5):
    L = Cls("heat some mug and put it in sidetable.", None, fewshot=[])
    L.room_text = "You are in the middle of a room. Looking quickly around you, you see a cabinet 4, a microwave 1, a sidetable 1."
    L.apply(Delta.model_validate(raw), steps)
    res[Cls.__name__] = L
v4, v5 = res["CEMLedgerV4"], res["CEMLedgerV5"]
check("go to cabinet 4" in v4.fail_count and "go to cabinet 4" not in v5.fail_count, "(a2) arrived 'go to' vetoed in v0.5")
check("report issue: cannot find the sink" in v4.fail_count and "report issue: cannot find the sink" not in v5.fail_count
      and v5.invalid_count == 1, "(a1) non-command -> invalid output, not a failure")
check(v5.fail_cause_raw.get("heat mug 1 with microwave 1") == "not_at:microwave 1", f"(b) heat cause {v5.fail_cause_raw.get('heat mug 1 with microwave 1')}")
check(v5.fail_cause_raw.get("put mug 1 in/on sidetable 1") == "not_at:sidetable 1", f"(b) put cause {v5.fail_cause_raw.get('put mug 1 in/on sidetable 1')}")
check(v5.state_loc == "cabinet 4" and v5.state_hold == "mug 1", f"(b) state after batch: at {v5.state_loc}, holding {v5.state_hold}")
print("     v0.4 causes:", dict(v4.fail_cause_raw))
print("ALL PASS" if ok else "SOME FAILED")
