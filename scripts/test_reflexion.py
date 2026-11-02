"""CPU test for the Reflexion baseline with FakeLLM on a real ALFWorld game."""
import importlib.util
import json
import sys

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.env import AlfredTW  # noqa: E402
from ctm.memory.reflexion import REFLECT_SYSTEM, Reflexion  # noqa: E402
from ctm.paths import QWEN_7B, TASKS_50  # noqa: E402
from ctm.prompts import load_react_prompts  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
tok = AutoTokenizer.from_pretrained(QWEN_7B)


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    return c


class Routed(fm.FakeLLM):
    """Agent turns pop the script; reflection calls get a fixed reflection."""
    def chat(self, system, user, **kw):
        if system == REFLECT_SYSTEM:
            self.calls.append({"system": system, "user": user, "reflect": True})
            return ("I kept looking at countertops but never opened the fridge. Next time I will go to fridge 1, "
                    "open it and take the mug first. " * 3), 900, 60, 0.5
        return super().chat(system, user, **kw)


env = AlfredTW()
task = json.load(open(TASKS_50))[4]
win = [s["text"] for s in json.load(open("/workspace/results/full50/episodes/ep_0004.json"))["steps"]]
llm = Routed(["go to countertop 1"] + ["look"] * 29 + ["go to countertop 2"] + ["look"] * 29 + win, tokenizer=tok)
mem = Reflexion(tokenizer=tok, llm=llm)
tr = ReActAgent(llm, load_react_prompts(), budget_tokens=256).run_episode(
    env, mem, task["gamefile"], task["task_type"], trials=3, max_steps_per_trial=30)
ok = True
refl_calls = [c for c in llm.calls if c.get("reflect")]
ok &= check(len(refl_calls) == 2 and len(mem.reflections) == 2, f"one reflection per failed trial ({len(refl_calls)})")
ok &= check(tr["won_at_trial"] == 3, f"won in trial 3 ({tr['trials']})")
ok &= check("> go to countertop 2" in refl_calls[1]["user"] and "> go to countertop 1" not in refl_calls[1]["user"],
            "reflection prompt contains only the just-finished trial")
agent_t3 = [c for c in llm.calls if not c.get("reflect")][60]["user"]
ok &= check("[Reflections on earlier attempts]" in agent_t3 and "T2:" in agent_t3, "trial-3 prompt shows the reflections")
ok &= check("go to countertop 2\nYou arrive" not in agent_t3.split("Now the real task")[1],
            "previous trials' raw steps are not in memory (only the current trial)")
ok &= check(max(s["mem_tokens"] for s in tr["steps"] if s["kind"] != "trial_sep") <= 256, "render within budget 256")
ms = tr["memory_stats"]
ok &= check(ms["summary_calls"] == 2 and ms["summary_prompt_tokens"] == 1800 and ms["summary_gen_tokens"] == 120,
            f"reflection calls / tokens logged ({ms['summary_calls']}, {ms['summary_prompt_tokens']}, {ms['summary_gen_tokens']})")
print("ALL PASS" if ok else "SOME FAILED")
