"""CPU tests for TextCraft (FakeLLM): reset consistency across attempts and processes, grammar audit of the few-shot,
expert replay through the real agent loop (K=3: fail, fail, win) with FullContext."""
import importlib.util
import json
import re
import subprocess
import sys

sys.path.insert(0, "/workspace/src")
from transformers import AutoTokenizer  # noqa: E402

from ctm.agent import ReActAgent  # noqa: E402
from ctm.env_textcraft import TextCraft  # noqa: E402
from ctm.eval.metrics import strict_success  # noqa: E402
from ctm.memory import FullContext  # noqa: E402
from ctm.paths import QWEN_7B, TC_FEWSHOT, TC_TASKS_60, TC_TRAIN  # noqa: E402
from ctm.prompts import load_react_prompts, load_tc_fewshot  # noqa: E402

sp = importlib.util.spec_from_file_location("f", "/workspace/src/ctm/fake_llm.py")
fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm)
ok = True


def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok &= bool(c)


tasks = json.load(open(TC_TASKS_60))
env = TextCraft([TC_TASKS_60])
# 1. reset consistency: same header + signature on repeated resets, also after acting
t = tasks[40]
h1, task1, _ = env.reset_to(t["gamefile"]); s1 = env.state_signature
env.step(t["gold"][0]); env.step("inventory")
h2, _, _ = env.reset_to(t["gamefile"]); s2 = env.state_signature
check(h1 == h2 and s1 == s2 and env.env.inventory == {}, "reset_to restores identical commands, goal, empty inventory")
check(h1.startswith("Crafting commands:") and h1.endswith(f"Goal: craft {task1[6:]}."), f"header / task text ({task1})")
# 2. cross-process: stored commands make headers independent of PYTHONHASHSEED
code = ("import sys,json;sys.path.insert(0,'/workspace/src');from ctm.env_textcraft import TextCraft;"
        f"e=TextCraft(['{TC_TASKS_60}']);print(json.dumps([e.reset_to(t['gamefile'])[0] for t in json.load(open('{TC_TASKS_60}'))]))")
outs = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                       env={"PYTHONHASHSEED": h, "PATH": "/usr/bin:/bin:/opt/conda/bin"}).stdout.strip().splitlines()[-1]
        for h in ("1", "12345")]
check(outs[0] == outs[1] and json.loads(outs[0])[0] == env.reset_to(tasks[0]["gamefile"])[0],
      "60 headers identical across processes with different PYTHONHASHSEED")
# 3. gold plans succeed on all 60 test games
wins = 0
for x in tasks:
    env.reset_to(x["gamefile"])
    for a in x["gold"]:
        _, done, won, _ = env.step(a)
    wins += won
check(wins == 60, f"expert plan wins {wins}/60 test games")
# 4. grammar audit of the few-shot: every action matches one of the env's 3 templates and is accepted
system, few = load_tc_fewshot()
acts = [ln[2:] for ln in few.splitlines() if ln.startswith("> ") and not ln.startswith("> think:")]
tmpl = [r"^get \d+ .+$", r"^craft \d+ .+ using \d+ .+$", r"^inventory$"]
check(all(any(re.match(p, a) for p in tmpl) for a in acts), f"{len(acts)} few-shot actions match get/craft/inventory")
fx = json.load(open(TC_FEWSHOT))["examples"]
check(not {e["game"] for e in fx} & {x["gamefile"] for x in tasks}, "few-shot games are train-split games")
from ctm.env_textcraft import crafting_tree, parse_commands  # noqa: E402
tree = crafting_tree()


def needs_tag(x):  # a recipe line on the gold path has a generic (tag) ingredient
    used = {re.match(r"craft \d+ (.+?) using", a).group(1) for a in x["gold"] if a.startswith("craft")}
    return any(tree.is_tag("minecraft:" + n.replace(" ", "_")) for r in parse_commands(x["commands"])
               if r["out"] in used for _, n in r["ins"])


tag_tasks = sum(map(needs_tag, tasks))
print(f"     audit: {tag_tasks}/60 test games need a generic ingredient (e.g. 'planks') written as a specific kind")
# 5. agent loop with FakeLLM: attempt 1 and 2 fail (wrong get + loop), attempt 3 replays the expert plan
tok = AutoTokenizer.from_pretrained(QWEN_7B)
t = tasks[30]
cap = t["max_steps"]
first_craft = next(a for a in t["gold"] if a.startswith("craft"))
inter = re.match(r"craft \d+ (.+?) using", first_craft).group(1)
a1 = [f"get 1 {inter}"] + ["inventory"] * (cap - 1)
a2 = ["think: I need the basic ingredients first."] + [t["gold"][0]] + [f"get 1 {inter}"] * (cap - 2)
llm = fm.FakeLLM(a1 + a2 + t["gold"], tokenizer=tok)
agent = ReActAgent(llm, load_react_prompts(), budget_tokens=10**9)
agent.system_override, agent.few_shot_override = system, few
tr = agent.run_episode(env, FullContext(tokenizer=tok), t["gamefile"], t["task_type"], trials=3, max_steps_per_trial=cap)
check([x["won"] for x in tr["trials"]] == [False, False, True], f"trials {tr['trials']}")
check(tr["init_state_identical"], "init_state_identical across the 3 attempts")
check(strict_success(tr), "strict_success = env won for TextCraft")
st = [s for s in tr["steps"] if s["kind"] == "act"]
check(st[0]["obs"] == f"Could not find {inter}", f"failed get observed: {st[0]['obs']}")
p3 = llm.calls[2 * cap]["user"]
check("Could not find" in p3 and "Trial 2 ended without success" in p3, "attempt-3 prompt carries earlier attempts")
check(llm.calls[0]["system"].startswith("You are an agent crafting items"), "TextCraft system prompt used")
print("ALL PASS" if ok else "SOME FAILED")

# 6. CTM-CEM v0.4 TextCraft mode with a FakeLLM extractor (routes A/B calls to fixed JSON); agent replays attempts
from ctm.causal.cem import CTMCEM4TC, SYSTEM_A, SYSTEM_B, derive_cause_tc  # noqa: E402

check(derive_cause_tc("Could not find enough items to craft minecraft:stick") == "missing_ingredients"
      and derive_cause_tc("Could not find diorite") == "not_obtainable"
      and derive_cause_tc("Could not find a valid recipe for X") == "wrong_recipe"
      and derive_cause_tc("Could not execute fly") == "bad_format", "derive_cause_tc maps the 4 env messages")


class Routed(fm.FakeLLM):
    def chat(self, system, user, **kw):
        if system in (SYSTEM_A, SYSTEM_B):
            self.calls.append({"system": system, "user": user, "cem": True})
            new = user.split("New steps:")[-1]
            fails = [ln[2:] for prev, ln in zip(new.splitlines(), new.splitlines()[1:]) if False]
            acts = [ln.split("] > ", 1)[1] for ln in new.splitlines() if "] > " in ln]
            obs = {}
            lines = new.splitlines()
            for i, ln in enumerate(lines):
                if "] > " in ln and i + 1 < len(lines):
                    obs[ln.split("] > ", 1)[1]] = lines[i + 1]
            if system == SYSTEM_A:
                got = [o.split(" ", 2)[2] for o in obs.values() if o.startswith("Got ")]
                return json.dumps({"sightings": [{"entity": g, "location": "inventory"} for g in got],
                                   "searched_empty": []}), 500, 40, 0.1
            eff = [{"action": a, "changed": not obs.get(a, "").startswith("Could not"), "location_after": None,
                    "holding_after": None} for a in acts if not a.startswith("think:")]
            return json.dumps({"effects": eff, "failures": [{"action": e["action"], "cause": "unknown",
                                                             "next_action": None} for e in eff if not e["changed"]],
                               "trial_outcome": None}), 500, 80, 0.1
        return super().chat(system, user, **kw)


llm = Routed(a1 + a2 + t["gold"], tokenizer=tok)
agent = ReActAgent(llm, load_react_prompts(), budget_tokens=512)
agent.system_override, agent.few_shot_override = system, few
mem = CTMCEM4TC(tokenizer=tok, llm=llm)
tr = agent.run_episode(env, mem, t["gamefile"], t["task_type"], trials=3, max_steps_per_trial=cap)
L = mem.ledger
check([x["won"] for x in tr["trials"]] == [False, False, True], f"CEM-TC episode runs, trials {tr['trials']}")
check(f"get 1 {inter}" in L.fail_count and L.fail_cause_raw[f"get 1 {inter}"] == "not_obtainable",
      f"failed get recorded with cause not_obtainable ({dict(L.fail_count)})")
p2 = [c for c in llm.calls if not c.get("cem")][cap + 5]["user"]
check("cannot be fetched" in p2, "attempt-2 prompt shows the failure cause text")
check(max(s["mem_tokens"] for s in tr["steps"] if s["kind"] != "trial_sep") <= 512, "render within budget 512")
check(tr["memory_stats"]["cem_calls"] > 0 and tr["memory_stats"]["cem_parse_fail"] == 0, "CEM calls logged, no parse failures")
print("ALL PASS" if ok else "SOME FAILED")
