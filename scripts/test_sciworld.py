"""CPU tests: ScienceWorld multi-trial flow with FakeLLM (FullContext and SlidingWindow)."""
import importlib.util
import json
import sys

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.env_sciworld import SciWorld  # noqa: E402
from ctm.memory import FullContext, SlidingWindow  # noqa: E402
from ctm.paths import QWEN_7B  # noqa: E402
from ctm.prompts import MT_SYSTEM_NOTE, SW_SYSTEM_PROMPT, load_sw_fewshot  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
tok = AutoTokenizer.from_pretrained(QWEN_7B)
sw = SciWorld()


def check(c, m):
    print(("PASS " if c else "FAIL ") + m)
    return c


# A test game whose gold path is short; gold actions from the env (test variation used only inside this CPU test).
game = "sw:find-non-living-thing:" + str(json.load(open("/workspace/data/sw_tasks_60.json"))[
    [g["task_type"] for g in json.load(open("/workspace/data/sw_tasks_60.json"))].index("find-non-living-thing")]["gamefile"].split(":")[2])
task, var = game.split(":")[1], int(game.split(":")[2])
sw.env.load(task, var, generateGoldPath=True); sw.env.reset()
gold = sw.env.get_gold_action_sequence()
ok = True
for name, Mem in [("full", FullContext), ("sliding", SlidingWindow)]:
    trial1 = ["think: explore first", "look around", "open door to art studio"] + ["look around"] * 37
    llm = fm.FakeLLM(trial1 + gold, tokenizer=tok)
    ag = ReActAgent(llm, None, budget_tokens=512)
    ag.few_shot_override, ag.system_override = load_sw_fewshot(), SW_SYSTEM_PROMPT
    tr = ag.run_episode(sw, Mem(tokenizer=tok), game, task, trials=3, max_steps_per_trial=40)
    st = tr["steps"]
    ok &= check(tr["trials"] == [{"trial": 1, "won": False, "n_steps": 40}, {"trial": 2, "won": True, "n_steps": len(gold)}],
                f"{name}: T1 fails after 40 steps, T2 replays gold and wins ({tr['trials']})")
    ok &= check(tr["init_state_identical"], f"{name}: every reset reproduces the same initial obs + valid actions")
    ok &= check(st[-1]["score"] == 100 and all("score" in s for s in st if s["kind"] != "trial_sep"), f"{name}: per-step score logged, final 100")
    ok &= check([s["idx"] for s in st] == list(range(len(st))) and st[40]["kind"] == "trial_sep", f"{name}: global idx + separator at 40")
    first_t2 = llm.calls[40]
    ok &= check(SW_SYSTEM_PROMPT in first_t2["system"] and MT_SYSTEM_NOTE in first_t2["system"]
                and "turn on the red light bulb" in first_t2["user"], f"{name}: SW system prompt + MT note + SW few-shot")
    if name == "full":
        ok &= check("> open door to art studio" in first_t2["user"], "full: T2 prompt carries T1 history")
    else:
        ok &= check(max(s["mem_tokens"] for s in st if s["kind"] != "trial_sep") <= 512, "sliding: renders within 512")
# Prompt v2 + order-insensitive initial-state check on a game whose object order changes between resets.
from ctm.prompts import load_sw_prompt_v2  # noqa: E402
sys2, fs2 = load_sw_prompt_v2()
llm = fm.FakeLLM(["look around", "open door to kitchen"] + ["look around"] * 4, tokenizer=tok)
ag = ReActAgent(llm, None, budget_tokens=512)
ag.system_override, ag.few_shot_override = sys2, fs2
tr = ag.run_episode(sw, FullContext(tokenizer=tok), "sw:boil:27", "boil", trials=3, max_steps_per_trial=2)
ok &= check(tr["init_state_identical"], "v2: boil:27 initial state identical (order-insensitive) across 3 resets")
c = llm.calls[0]
ok &= check("focus on OBJ" in c["system"] and "score -100" in c["system"] and "open door to X" in c["system"]
            and "connect OBJ to OBJ" in c["system"], "v2: system prompt lists templates + focus/door rules")
ok &= check("You focus on the apple seed." in c["user"] and "move cupboard to red box" in c["user"]
            and "turn on the red light bulb" not in c["user"], "v2: few-shot = find-non-living-thing + identify-life-stages-2 prefix")
hdrs = [m["user"].split("Now the real task")[1][:400] for m in (llm.calls[0], llm.calls[2])]
print("     (object order in the boil:27 header may differ between trials:", hdrs[0] != hdrs[1], ")")
# Action alignment (only after an env rejection) + invalid-rate metrics.
from ctm.env_sciworld import ActionAligner  # noqa: E402
from ctm.eval.metrics import sw_summary  # noqa: E402
swa = SciWorld(aligner=ActionAligner("/workspace/models/bge-small-en-v1.5"))
llm = fm.FakeLLM(["open door to kitchen", "look in large cupboard", "ignite wood"] + ["look around"] * 3, tokenizer=tok)
ag = ReActAgent(llm, None, budget_tokens=512)
ag.system_override, ag.few_shot_override = sys2, fs2
tr = ag.run_episode(swa, FullContext(tokenizer=tok), "sw:boil:27", "boil", trials=1, max_steps_per_trial=6)
acts = [s for s in tr["steps"] if s["kind"] == "act"]
ok &= check(all("align" in s for s in acts), "align: every act step logs raw / mapped / sim / method")
mapped = [s for s in acts if s["align"]["method"] in ("bge", "string")]
ok &= check(bool(mapped) and next(s for s in acts if s["text"] == "look in large cupboard")["align"]["method"] == "accepted",
            f"align: rejected actions mapped ({[(s['align']['raw'], s['align']['mapped']) for s in mapped]}), accepted ones left alone")
ok &= check(next(s for s in acts if s["text"] == "ignite wood")["align"]["method"] == "none", "align: unknown verb 'ignite' is not remapped")
m = sw_summary([tr])
ok &= check(m["invalid_before_align"] > m["invalid_action_rate"], f"metrics: invalid before {m['invalid_before_align']:.2f} > after {m['invalid_action_rate']:.2f}")

# CEM v0.4 ScienceWorld mode: two calls per batch, grounding, derived go-to causes, budget.
from ctm.causal.cem import SYSTEM_A, CTMCEM4SW  # noqa: E402
A = json.dumps({"sightings": [{"entity": "cupboard", "location": "kitchen"}, {"entity": "unicorn", "location": "kitchen"}], "searched_empty": []})
B = json.dumps({"effects": [{"action": "go to kitchen", "changed": False, "location_after": "hallway", "holding_after": None},
                            {"action": "go to foundry", "changed": False, "location_after": "hallway", "holding_after": None}],
                "failures": [{"action": "go to kitchen", "cause": "unknown"}, {"action": "go to foundry", "cause": "unknown"}]})


class TwoHead:
    tokenizer = tok

    def __init__(self):
        self.n = 0

    def chat(self, system, user, **kw):
        self.n += 1
        return (A if system == SYSTEM_A else B), 0, 0, 0.0


mem = CTMCEM4SW(tokenizer=tok, llm=TwoHead())
llm = fm.FakeLLM(["go to kitchen", "go to foundry", "open door to kitchen", "go to kitchen", "look around"] + ["look around"] * 5, tokenizer=tok)
ag = ReActAgent(llm, None, budget_tokens=512)
ag.system_override, ag.few_shot_override = sys2, fs2
tr = ag.run_episode(sw, mem, "sw:boil:27", "boil", trials=1, max_steps_per_trial=10)
L = mem.ledger
ok &= check(L.calls == 4, f"cem-sw: two calls per 5-step batch ({L.calls} calls for 2 batches)")
ok &= check("unicorn" not in L.initial, "cem-sw: grounding drops an entity absent from the observations")
ok &= check(L.fail_cause_raw.get("go to foundry") == "no_such_location", f"cem-sw: derived cause {L.fail_cause_raw}")
ok &= check(max(s["mem_tokens"] for s in tr["steps"]) <= 512, "cem-sw: renders within 512")
print("ALL PASS" if ok else "SOME FAILED")
sw.close()
