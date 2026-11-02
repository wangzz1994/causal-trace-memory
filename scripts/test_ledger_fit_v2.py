"""--ledger-fit v2 (knowledge-first trimming) tests; CPU, tokenizer only.

1. TextCraft smoke (tc_smoke_q7b, the 2 failed games, replayed through CTMTextCraft): at every attempt-2/3 step,
   every attempt-1 failed command and every must-craft fact verified in attempt 1 is rendered (directly, or in a
   merged 'xN' line of the same verb and cause, which shows the latest command of the group).
2. Same on the real tc60_ctm512 lost games with v1 for contrast (counts only, no assertion on v1).
3. v2 == v1 whenever the v1 ledger fits the cap; render never exceeds the budget.
4. ALFWorld rule ledger and CEM v0.4 ledger (replayed deltas) both render under v2 without errors.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.memory.ctm_lite import LEDGER_SHARE, CTMLite  # noqa: E402
from ctm.memory.ctm_textcraft import CTMTextCraft  # noqa: E402
from ctm.types import Step  # noqa: E402

R = Path("/workspace/results")
BUDGET = 512
tok = AutoTokenizer.from_pretrained("/workspace/models/Qwen2.5-7B-Instruct")
ok = True


def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)


def replay(e, Mem, fit):
    m = Mem(tokenizer=tok)
    m.fit_version = fit
    m.reset(e["task"])
    for s in e["steps"]:
        st = Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"])
        if s["kind"] != "trial_sep":
            txt = m.render(BUDGET)
            yield s, txt, m
        m.add(st)


def t1_knowledge_shown(e, Mem, fit):
    """(steps checked, steps where some attempt-1 knowledge is missing from the rendered ledger)."""
    n = miss = 0
    t1_fail, t1_must = set(), set()
    for s, txt, m in replay(e, Mem, fit):
        if s["trial"] == 1:
            continue
        if not t1_fail:
            t1_fail = {a for a, t in m.fail_trial.items() if t == 1}
            t1_must = {it for it, t in getattr(m.ledger, "must_craft", {}).items() if t == 1}
        led = txt.split("[Recent steps]")[0]
        n += 1
        missing = [a for a in t1_fail if f"'{a}'" not in led and not _in_merged(a, led, m)]
        missing += [it for it in t1_must if f"- {it}:" not in led]
        miss += bool(missing)
        if missing and fit == 2 and miss == 1:
            print("   first miss:", missing[:3], "\n", led[:800])
    return n, miss


def _in_merged(a, led, m):
    g = re.match(r"^get \d+ (.+)$", a)
    if g and f"- {g.group(1)}: cannot be fetched" in led:  # the must-craft fact states the same knowledge
        return True
    verb = a.split(" ", 1)[0]
    return any(line.startswith("- T") and f"'{verb} ...' commands" in line for line in led.splitlines())


smoke = {e["gamefile"]: e for e in (json.load(open(f)) for f in sorted((R / "tc_smoke_q7b" / "episodes").glob("ep_*.json")))}
for g, e in smoke.items():
    if e["won"]:
        continue
    n2, m2 = t1_knowledge_shown(e, CTMTextCraft, 2)
    n1, m1 = t1_knowledge_shown(e, CTMTextCraft, 1)
    check(n2 > 0 and m2 == 0, f"smoke {g} ({e['task']}): v2 shows all attempt-1 knowledge at {n2 - m2}/{n2} attempt-2/3 "
          f"steps (v1: {n1 - m1}/{n1})")

lost = [json.load(open(f)) for f in sorted((R / "tc60_ctm512" / "episodes").glob("ep_*.json"))]
lost = [e for e in lost if not e["won"]]
tot = {1: [0, 0], 2: [0, 0]}
for e in lost:
    for fit in (1, 2):
        n, m = t1_knowledge_shown(e, CTMTextCraft, fit)
        tot[fit][0] += n
        tot[fit][1] += m
print(f"INFO tc60_ctm512 lost games ({len(lost)}): attempt-2/3 steps with all attempt-1 knowledge rendered: "
      f"v1 {100 * (1 - tot[1][1] / tot[1][0]):.0f}%, v2 {100 * (1 - tot[2][1] / tot[2][0]):.0f}%")
check(tot[2][1] < tot[1][1], "v2 loses attempt-1 knowledge at fewer steps than v1 on tc60_ctm512")

# 3. identical when v1 fits; budget respected
cap = int(LEDGER_SHARE * BUDGET)
same = diff_fit = over = 0
for e in lost[:10]:
    a, b = replay(e, CTMTextCraft, 1), replay(e, CTMTextCraft, 2)
    for (s, t1, m1), (_, t2, m2) in zip(a, b):
        if m1.count_tokens(m1.ledger.text()) <= cap:
            same += t1 == t2
            diff_fit += t1 != t2
        over += m2.last_render_tokens > BUDGET
check(diff_fit == 0 and same > 0, f"v2 render == v1 at all {same} steps where the v1 ledger fits")
check(over == 0, "v2 render within budget")

# 4. ALFWorld rule + CEM ledgers
alf = [json.load(open(f)) for f in sorted((R / "mt140_ctm512" / "episodes").glob("ep_*.json"))[:20]]
n_steps = 0
for e in alf:
    for s, txt, m in replay(e, CTMLite, 2):
        n_steps += 1
check(n_steps > 0, f"ALFWorld rule ledger v2 replay ({len(alf)} games, {n_steps} steps)")
from ctm.causal.cem import CEMLedgerV4, Delta  # noqa: E402

L = CEMLedgerV4("put a mug in coffeemachine.", llm=None, fewshot=[{"user": "", "answer": {}}] * 2)
m = CTMLite(tokenizer=tok)
m.fit_version = 2
m.reset("put a mug in coffeemachine.")
m.ledger = L
for i in range(40):
    m.steps.append(Step(idx=i, kind="act", text=f"go to cabinet {i}", obs="Nothing happens."))
    L.fail_count[f"take mug {i} from cabinet {i}"] = 2
    L.fail_cause[f"take mug {i} from cabinet {i}"] = f"at cabinet {i + 1}, not at cabinet {i}"
    m.fail_trial.setdefault(f"take mug {i} from cabinet {i}", 1 if i < 20 else 2)
L.trial = 2
L.outcomes.append("T1 failed (30 steps): no target object taken")
txt = m.render(BUDGET)
led = txt.split("[Recent steps]")[0]
check(m.count_tokens(led) <= cap and "T1 " in led, "CEM-style ledger over the cap: v2 keeps attempt-1 failures")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
