"""CPU tests for the multi-trial flow, driven by FakeLLM on a real ALFWorld game.

  --dump-single OUT   run a single-trial episode and dump prompts + steps (for equivalence vs git HEAD)
  (no flag)           run the multi-trial checks
"""
import argparse
import importlib.util
import json
import sys

from transformers import AutoTokenizer

from ctm.agent import ReActAgent
from ctm.env import AlfredTW
from ctm.memory import FullContext, SlidingWindow
from ctm.paths import QWEN_7B, TASKS_50
from ctm.prompts import load_react_prompts

_spec = importlib.util.spec_from_file_location("fake_llm", "/workspace/src/ctm/fake_llm.py")
_fm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fm)
FakeLLM = _fm.FakeLLM

TASK_IDX = 4  # pick_cool mug; full50 ep4 won in 7 steps
EP4 = "/workspace/results/full50/episodes/ep_0004.json"


def setup():
    tok = AutoTokenizer.from_pretrained(QWEN_7B)
    task = json.load(open(TASKS_50))[TASK_IDX]
    winning = [s["text"] for s in json.load(open(EP4))["steps"]]
    return tok, task, winning, AlfredTW(), load_react_prompts()


def dump_single(out):
    tok, task, winning, env, prompts = setup()
    res = {}
    for name, script in [("win", winning), ("fail", ["go to countertop 1", "think: hmm"])]:
        llm = FakeLLM(script, tokenizer=tok)
        agent = ReActAgent(llm, prompts, max_steps=50, budget_tokens=512)
        traj = agent.run_episode(env, SlidingWindow(tokenizer=tok), task["gamefile"], task["task_type"])
        for s in traj["steps"]:
            s.pop("latency", None)
        traj.pop("elapsed")
        res[name] = {"calls": llm.calls, "traj": traj}
    json.dump(res, open(out, "w"))
    print("dumped", out)


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    return cond


def mt_checks():
    tok, task, winning, env, prompts = setup()
    trial1 = ["think: exploring", "go to countertop 1", "go to countertop 2"] + ["look"] * 27
    ok = True

    # A. FullContext, 3 trials x 30 steps; trial 1 fails, trial 2 replays the winning sequence.
    llm = FakeLLM(trial1 + winning, tokenizer=tok)
    agent = ReActAgent(llm, prompts, budget_tokens=10**9)
    traj = agent.run_episode(env, FullContext(tokenizer=tok), task["gamefile"], task["task_type"],
                             trials=3, max_steps_per_trial=30)
    steps = traj["steps"]
    ok &= check(traj["trials"] == [{"trial": 1, "won": False, "n_steps": 30},
                                   {"trial": 2, "won": True, "n_steps": 7}], f"trial log {traj['trials']}")
    ok &= check(traj["won_at_trial"] == 2 and traj["won"], "won_at_trial == 2, no trial 3")
    ok &= check([s["idx"] for s in steps] == list(range(38)), "global idx contiguous 0..37 (30 + sep + 7)")
    ok &= check(steps[30]["kind"] == "trial_sep" and steps[30]["trial"] == 2
                and steps[30]["text"].startswith("Trial 1 ended without success"), "sep at idx 30, trial=2")
    ok &= check(all("trial" in s for s in steps) and steps[29]["trial"] == 1 and steps[31]["trial"] == 2,
                "every entry carries its trial number")
    ok &= check(traj["init_state_identical"], "reset reproduces identical initial obs + admissible")
    first_t2 = llm.calls[30]["user"]
    ok &= check("Trial 1 ended without success" in first_t2 and "> go to countertop 2" in first_t2,
                "memory carries trial-1 steps + sep into trial 2's first prompt")
    ok &= check(all("attempted this exact task before" in c["system"] for c in llm.calls), "MT system note")
    ok &= check(traj["n_steps"] == 37, "n_steps excludes the sep (37)")

    # B. SlidingWindow@512: budget holds with the sep counted; sep visible at start of trial 2.
    llm = FakeLLM(trial1 + winning, tokenizer=tok)
    agent = ReActAgent(llm, prompts, budget_tokens=512, save_renders=True)
    traj_b = agent.run_episode(env, SlidingWindow(tokenizer=tok), task["gamefile"], task["task_type"],
                               trials=3, max_steps_per_trial=30)
    model_steps = [s for s in traj_b["steps"] if s["kind"] != "trial_sep"]
    ok &= check(max(s["mem_tokens"] for s in model_steps) <= 512, "SW512: all renders <= 512")
    ok &= check("Trial 1 ended without success" in model_steps[30]["mem_render"], "SW512: sep in trial-2 render")

    # C. Three failing trials of 5 steps.
    llm = FakeLLM([], tokenizer=tok)
    agent = ReActAgent(llm, prompts, budget_tokens=512)
    traj_c = agent.run_episode(env, SlidingWindow(tokenizer=tok), task["gamefile"], task["task_type"],
                               trials=3, max_steps_per_trial=5)
    ok &= check(len(traj_c["steps"]) == 17 and traj_c["won_at_trial"] is None
                and [t["trial"] for t in traj_c["trials"]] == [1, 2, 3], "3 failing trials: 15 steps + 2 seps")

    json.dump(traj, open("/workspace/tmp/mt_fake_traj.json", "w"), indent=1)
    print("ALL PASS" if ok else "SOME FAILED")


def run_py_checks():
    """End-to-end ctm.run.main() with --trials, LLM swapped for FakeLLM (CPU)."""
    import shutil
    import ctm.run as run_mod
    tok = AutoTokenizer.from_pretrained(QWEN_7B)
    run_mod.LLM = lambda *a, **k: FakeLLM([], tokenizer=tok)
    ok = True
    for mem, budget, extra in [("full", 512, []), ("summary", 64, []), ("ctm", 128, []),
                               ("full", 512, ["--ledger-prefix"]), ("ctm_cem", 256, [])]:
        tag = mem + ("_ledger" if extra else "")
        out = f"/workspace/tmp/runpy_{tag}"
        shutil.rmtree(out, ignore_errors=True)
        sys.argv = ["ctm.run", "--memory", mem, "--budget-tokens", str(budget),
                    "--tasks", "/workspace/data/tasks_mt30.json", "--limit", "2", "--out", out,
                    "--trials", "3", "--max-steps-per-trial", "3"] + extra
        run_mod.main()
        s = json.load(open(f"{out}/summary.json"))
        ep = json.load(open(f"{out}/episodes/ep_0000.json"))
        ok &= check(s["trials"] == 3 and s["max_steps_per_trial"] == 3, f"{mem}: summary carries trials config")
        ok &= check(all(e["won_at_trial"] is None and len(e["trials"]) == 3 and e["init_state_identical"]
                        for e in s["episodes"]), f"{mem}: 2 games x 3 failing trials, identical resets")
        ok &= check(len(ep["steps"]) == 11 and sum(st["kind"] == "trial_sep" for st in ep["steps"]) == 2,
                    f"{mem}: 9 steps + 2 seps per game")
        if mem == "summary":
            ok &= check(ep["memory_stats"]["summary_calls"] > 0, "summary: compression ran across trials")
        if mem == "ctm_cem":
            ok &= check("cem_calls" in ep["memory_stats"] and ep["memory_stats"]["cem_calls"] > 0,
                        f"ctm_cem: CEM ran ({ep['memory_stats'].get('cem_calls')} calls)")
        if mem in ("ctm", "ctm_cem"):
            ok &= check(max(s.get("mem_tokens", 0) for s in ep["steps"]) <= budget, "ctm: renders within budget")
        if extra:
            ok &= check(s["memory"] == "full+ledger", "full --ledger-prefix: summary tags memory as full+ledger")
    print("ALL PASS" if ok else "SOME FAILED")


def expert_actions(env, gamefile, max_steps=60):
    """ALFWorld's handcoded expert plan (0.4.2 grammar), via a train-mode env for this one game."""
    b = env.builder
    b.game_files, saved = [gamefile], b.train_eval
    b.train_eval = "train"
    e = b.init_env(batch_size=1)
    b.train_eval = saved
    _, info = e.reset()
    acts = []
    for _ in range(max_steps):
        a = info["extra.expert_plan"][0][0]
        acts.append(a)
        _, _, dones, info = e.step([a])
        if dones[0]:
            break
    return acts, bool(info["won"][0])


def grammar_checks():
    """put works through the translation layer; every task type reaches env won AND SR_strict."""
    from ctm.env import to_model_action
    from ctm.eval.metrics import strict_success
    tok, _, _, env, prompts = setup()
    tasks = json.load(open(TASKS_50))
    first_of, plans = {}, {}
    for t in tasks:  # first game per type that the handcoded expert can solve
        tt = t["task_type"]
        if tt in first_of or tt == "pick_two_obj_and_place":  # expert is nondeterministic/looping here
            continue
        plan, won = expert_actions(env, t["gamefile"])
        # Skip games the env scores as won without any placement (e.g. Mug-CoffeeMachine-16 quirk).
        if won and (tt == "look_at_obj_in_light" or any(a.startswith("move ") for a in plan)):
            first_of[tt], plans[tt] = t, plan
        else:
            print(f"      (expert cannot solve {tt} game {t['gamefile'].split('/')[-3]}; trying next)")
    if "pick_two_obj_and_place" not in first_of:
        # The handcoded expert loops after the first object on every pick_two game; hand-written plan
        # (0.4.2 grammar) for pick_two_obj_and_place-Spatula-None-Drawer-13.
        t = next(x for x in tasks if "pick_two_obj_and_place-Spatula-None-Drawer-13" in x["gamefile"])
        first_of["pick_two_obj_and_place"] = t
        plans["pick_two_obj_and_place"] = [
            "go to countertop 1", "take spatula 1 from countertop 1", "go to drawer 1", "open drawer 1",
            "move spatula 1 to drawer 1", "go to countertop 2", "take spatula 2 from countertop 2",
            "go to drawer 1", "move spatula 2 to drawer 1"]
    ok = True
    for tt, task in first_of.items():
        plan, expert_won = plans[tt], True
        script = [to_model_action(a) for a in plan]
        llm = FakeLLM(script, tokenizer=tok)
        traj = ReActAgent(llm, prompts, max_steps=60, budget_tokens=512).run_episode(
            env, SlidingWindow(tokenizer=tok), task["gamefile"], tt)
        puts = [s for s in traj["steps"] if s["kind"] == "act" and s["text"].startswith("put ")]
        put_ok = all(s["action_env"].startswith("move ") and s["obs_raw"].startswith("You move the")
                     and s["obs"].startswith("You put the") and " in/on the " in s["obs"] for s in puts)
        ok &= check(expert_won and traj["won"] and strict_success(traj) and put_ok,
                    f"{tt:32s} expert_won={expert_won} won={traj['won']} strict={strict_success(traj)} "
                    f"steps={traj['n_steps']} puts={len(puts)} translated={put_ok}")
        if puts:
            print(f"      e.g. text={puts[-1]['text']!r} env={puts[-1]['action_env']!r}")
            print(f"           obs_raw={puts[-1]['obs_raw']!r} -> obs={puts[-1]['obs']!r}")

    # Admissible list is shown in few-shot grammar too.
    _, _, adm = env.reset_to(first_of["pick_and_place_simple"]["gamefile"])
    plan, _ = expert_actions(env, first_of["pick_and_place_simple"]["gamefile"])
    env.reset_to(first_of["pick_and_place_simple"]["gamefile"])
    for a in plan:
        if a.startswith("move "):
            break
        _, _, _, adm = env.step(to_model_action(a))
    ok &= check(any(c.startswith("put ") and " in/on " in c for c in adm) and not any(c.startswith("move ") for c in adm),
                "admissible commands are translated to 'put X in/on Y' while holding an object")

    # MT: trial 1 wanders, trial 2 runs the expert plan of a pick_two game.
    task = first_of["pick_two_obj_and_place"]
    plan = plans["pick_two_obj_and_place"]
    trial1 = ["go to countertop 1", "go to countertop 2"] + ["look"] * 28
    llm = FakeLLM(trial1 + [to_model_action(a) for a in plan], tokenizer=tok)
    traj = ReActAgent(llm, prompts, budget_tokens=512).run_episode(
        env, SlidingWindow(tokenizer=tok), task["gamefile"], task["task_type"], trials=3, max_steps_per_trial=30)
    ok &= check(traj["won_at_trial"] == 2 and strict_success(traj), f"MT pick_two: won_at_trial={traj['won_at_trial']} strict={strict_success(traj)}")
    from ctm.causal.oracle_alfworld import extract_edges
    cross = [(e["src"], e["dst"], e["rel"], e.get("entity")) for e in extract_edges(traj)[0]
             if e["trial_src"] != e["trial_dst"]]
    ok &= check(any(r == "supplies" for _, _, r, _ in cross), f"MT pick_two cross-trial edges: {cross}")
    print("ALL PASS" if ok else "SOME FAILED")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-single")
    ap.add_argument("--run-py", action="store_true")
    ap.add_argument("--grammar", action="store_true")
    a = ap.parse_args()
    if a.dump_single:
        dump_single(a.dump_single)
    elif a.run_py:
        run_py_checks()
    elif a.grammar:
        grammar_checks()
    else:
        mt_checks()
