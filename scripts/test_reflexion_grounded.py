"""CPU test for the grounded Reflexion baseline (FakeLLM, real ALFWorld game)."""
import importlib.util
import json
import sys

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.memory import REGISTRY  # noqa: E402
from ctm.memory.reflexion import REFLECT_GROUNDED_SYSTEM, REFLECT_SYSTEM, ReflexionGrounded  # noqa: E402
from ctm.paths import QWEN_7B, TASKS_50  # noqa: E402
from ctm.prompts import load_react_prompts  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
tok = AutoTokenizer.from_pretrained(QWEN_7B)
REFL = ("FAILED STEP: > put mug 1 in/on coffeemachine 1\nROOT CAUSE: Nothing happens because I was not holding the "
        "mug.\nNEW PLAN: go to fridge 1, open fridge 1, take mug 1, cool it, then put it in the coffeemachine.")


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    return c


class Routed(fm.FakeLLM):
    def chat(self, system, user, **kw):
        if system in (REFLECT_SYSTEM, REFLECT_GROUNDED_SYSTEM):
            self.calls.append({"system": system, "user": user, "reflect": True})
            return REFL, 900, 60, 0.5
        return super().chat(system, user, **kw)


env = AlfredTW()
task = json.load(open(TASKS_50))[4]
win = [s["text"] for s in json.load(open("/workspace/results/full50/episodes/ep_0004.json"))["steps"]]
t1 = ["go to countertop 1", "put mug 1 in/on coffeemachine 1"] + ["look"] * 28  # no-effect put + 28x look loop
t2 = ["go to countertop 2", "go to countertop 1", "go to countertop 2", "go to countertop 1", "go to countertop 2",
      "go to countertop 1"] + ["inventory"] * 24
llm = Routed(t1 + t2 + win, tokenizer=tok)
mem = ReflexionGrounded(tokenizer=tok, llm=llm)
tr = ReActAgent(llm, load_react_prompts(), budget_tokens=512).run_episode(
    env, mem, task["gamefile"], task["task_type"], trials=3, max_steps_per_trial=30)
ok = check(REGISTRY.get("reflexion_grounded") is ReflexionGrounded, "registered as --memory reflexion_grounded")
rc = [c for c in llm.calls if c.get("reflect")]
ok &= check(len(rc) == 2 and all(c["system"] == REFLECT_GROUNDED_SYSTEM for c in rc), "2 grounded reflection calls")
u1, u2 = rc[0]["user"], rc[1]["user"]
ok &= check("Failure evidence from the environment:" in u1, "reflection prompt carries the failure block")
ok &= check("no effect: '> put mug 1 in/on coffeemachine 1' -> 'Nothing happens.'" in u1, "no-effect put listed: "
            + [ln for ln in u1.splitlines() if "no effect" in ln][0][:90])
ok &= check("'> look' repeated 28 times in a row" in u1, "consecutive loop detected")
ok &= check("'> go to countertop 1' issued 3 times" in u2 and "'> go to countertop 2' issued 3 times" in u2,
            "non-consecutive loop (A-B-A-B) detected in attempt 2")
ok &= check("coffeemachine" not in u2.split("Failure evidence")[1], "attempt-2 evidence covers only attempt 2")
ok &= check(all(k in mem.reflections[0] for k in ("FAILED STEP:", "ROOT CAUSE:", "NEW PLAN:")), "format kept in memory")
agent_t3 = [c for c in llm.calls if not c.get("reflect")][60]["user"]
ok &= check("[Reflections on earlier attempts]" in agent_t3 and "T2: FAILED STEP:" in agent_t3, "trial-3 prompt shows them")
ok &= check(tr["won_at_trial"] == 3, f"won in trial 3 ({tr['trials']})")
ok &= check(max(s["mem_tokens"] for s in tr["steps"] if s["kind"] != "trial_sep") <= 512, "render within budget 512")
ms = tr["memory_stats"]
ok &= check(ms["summary_calls"] == 2 and ms["summary_gen_tokens"] == 120, "reflection cost logged")
print("ALL PASS" if ok else "SOME FAILED")
