import argparse
import json
import os
import time
from pathlib import Path

from .llm import LLM
from .env import AlfredTW
from .memory import REGISTRY as MEMORY_REGISTRY, CTMLite, FullContextLedger
from .prompts import load_react_prompts
from .agent import ReActAgent
from .paths import MODEL_ALIASES, QWEN_7B


def first_trial_then_retry(agent, env, memory, t, i, args):
    """Attempt 1 from the source run's episode i (same game); if it failed, attempts 2..K as no-memory retries.
    The retries depend only on (game, attempt, step) seeds and a fresh memory, never on attempt 1."""
    src = json.load(open(Path(args.first_trial_from) / "episodes" / f"ep_{i:04d}.json"))
    assert src["gamefile"] == t["gamefile"], (src["gamefile"], t["gamefile"])
    s1 = [s for s in src["steps"] if s.get("trial") == 1]
    t1 = src["trials"][0]
    out = {k: src[k] for k in ("task", "gamefile", "task_type")}
    out["first_trial_from"] = args.first_trial_from
    if t1["won"]:
        steps, trials, rest = s1, [t1], None
    else:
        rest = agent.run_episode(env, memory, t["gamefile"], t["task_type"], trials=args.trials,
                                 max_steps_per_trial=t.get("max_steps", args.max_steps_per_trial), start_trial=2)
        steps, trials = s1 + rest["steps"], [t1] + rest["trials"]
    model_steps = [s for s in steps if s["kind"] != "trial_sep"]
    out.update(won=any(x["won"] for x in trials), n_steps=len(model_steps),
               elapsed=rest["elapsed"] if rest else 0.0,
               total_prompt_tokens=sum(s["prompt_tokens"] for s in model_steps),
               max_prompt_tokens=max((s["prompt_tokens"] for s in model_steps), default=0),
               memory_stats=rest["memory_stats"] if rest else src.get("memory_stats"), steps=steps, trials=trials,
               won_at_trial=next((x["trial"] for x in trials if x["won"]), None),
               init_state_identical=rest["init_state_identical"] if rest else src.get("init_state_identical"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--memory", required=True, choices=sorted(MEMORY_REGISTRY) + ["ctm_cem", "ctm_cem3", "ctm_cem4", "ctm_cem5"])
    ap.add_argument("--tasks", required=True, help="path to tasks json (list of {gamefile, task_type})")
    ap.add_argument("--limit", type=int, default=None, help="run only the first N tasks")
    ap.add_argument("--out", required=True, help="output dir for per-episode jsons + summary")
    ap.add_argument("--model-path", default=QWEN_7B)
    ap.add_argument("--model", choices=sorted(MODEL_ALIASES), help="model alias (overrides --model-path)")
    ap.add_argument("--temperature", type=float, default=None, help="sample every agent step (default: greedy)")
    ap.add_argument("--seed", type=int, default=0, help="base seed for --temperature sampling")
    ap.add_argument("--max-steps", type=int, default=50)
    ap.add_argument("--budget-tokens", type=int, default=512)
    ap.add_argument("--show-admissible", action="store_true",
                    help="append admissible-commands list after each current obs")
    ap.add_argument("--save-renders", action="store_true",
                    help="dump memory.render() output into each step log (debug)")
    ap.add_argument("--trials", type=int, default=1,
                    help="attempts per game; memory persists across resets when > 1")
    ap.add_argument("--max-steps-per-trial", type=int, default=None,
                    help="step cap per attempt (defaults to --max-steps)")
    ap.add_argument("--env", default="alfworld", choices=["alfworld", "sciworld", "textcraft"])
    ap.add_argument("--sw-prompt", default="v1", choices=["v1", "v2"], help="ScienceWorld prompt version")
    ap.add_argument("--sw-action-align", action="store_true",
                    help="ScienceWorld: map invalid actions to the closest valid one (bge-small, threshold 0.6)")
    ap.add_argument("--render-unsearched", action="store_true",
                    help="rule ledger (ALFWorld --memory ctm): after a failed attempt with no target sighting, list the "
                         "room's locations never searched in any attempt (10/28, dev only)")
    ap.add_argument("--ledger-fit", choices=["v1", "v2"], default="v1",
                    help="ledger trimming when over the 45%% cap: v1 = oldest failures first (original); "
                         "v2 = knowledge-first (keeps knowledge from earlier attempts; added 10/26 after the TC results)")
    ap.add_argument("--ledger-drop", type=lambda s: tuple(s.split(",")),
                    help="with --memory ctm: remove ledger components, comma-separated subset of sightings,searched,"
                         "failures,outcomes (ablation; e.g. sightings,searched,outcomes = failures only, 10/30)")
    ap.add_argument("--retry-nomem", action="store_true",
                    help="control: trials >= 2 start with empty memory and sample (temperature 0.7, fixed seed)")
    ap.add_argument("--first-trial-from",
                    help="with --retry-nomem: take attempt 1 of each game from this finished run (e.g. a CTM run with the same "
                         "seed) and run only attempts 2-3 as no-memory retries (CTM-then-retry control, 10/30)")
    ap.add_argument("--stall-guard", choices=["G1", "G2"],
                    help="with --memory ctm: B5 stall guard in attempts >= 2 (G1 retry-style context, G2 failures + hint)")
    ap.add_argument("--guard-think", type=int, default=6, help="stall guard: consecutive think steps that trigger it")
    ap.add_argument("--guard-rep", type=int, default=4, help="stall guard: repetitions of one command that trigger it")
    ap.add_argument("--stop-after-trial", type=int, default=None,
                    help="play only attempts 1..k of the --trials K episode (same prompt and seeds; for SR@k baselines)")
    ap.add_argument("--mask-cause", action="store_true",
                    help="with --memory ctm: render every failure cause as 'cause unknown', nothing else changed "
                         "(cause-masking ablation, review C025, 11/03)")
    ap.add_argument("--inline-cause", action="store_true",
                    help="with --memory sliding: append the rule-derived failure cause after each 'Nothing happens.' "
                         "(sliding window + cause, review C025, 11/03)")
    ap.add_argument("--ledger-prefix", action="store_true",
                    help="with --memory full: prepend the CTM causal ledger to the full history (diagnostic)")
    args = ap.parse_args()
    if args.model:
        args.model_path = MODEL_ALIASES[args.model]

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "episodes").mkdir(exist_ok=True)

    with open(args.tasks) as f:
        tasks = json.load(f)
    if args.limit:
        tasks = tasks[: args.limit]

    print(f"[run] memory={args.memory} tasks={len(tasks)} out={out_dir}")
    print("[run] loading LLM...")
    llm = LLM(args.model_path)
    print("[run] loading env...")
    if args.env == "sciworld":
        from .env_sciworld import ActionAligner, SciWorld
        from .paths import BGE_SMALL_EN
        env = SciWorld(aligner=ActionAligner(BGE_SMALL_EN) if args.sw_action_align else None)
    elif args.env == "textcraft":
        from .env_textcraft import TextCraft
        env = TextCraft([args.tasks])
    else:
        env = AlfredTW()
    prompts = load_react_prompts()
    if args.memory in ("ctm_cem", "ctm_cem3", "ctm_cem4", "ctm_cem5"):
        from .causal.cem import CTMCEM, CTMCEM3, CTMCEM4, CTMCEM5
        MemCls = {"ctm_cem": CTMCEM, "ctm_cem3": CTMCEM3, "ctm_cem4": CTMCEM4, "ctm_cem5": CTMCEM5}[args.memory]
        if args.env == "textcraft":
            if args.memory not in ("ctm_cem4", "ctm_cem5"):
                ap.error("on TextCraft only --memory ctm_cem4 / ctm_cem5 have a CEM few-shot")
            from .causal.cem import CTMCEM4TC, CTMCEM5TC
            MemCls = CTMCEM5TC if args.memory == "ctm_cem5" else CTMCEM4TC
        if args.env == "sciworld":
            if args.memory != "ctm_cem4":
                ap.error("on ScienceWorld only --memory ctm_cem4 has a CEM few-shot")
            from .causal.cem import CTMCEM4SW
            MemCls = CTMCEM4SW
    else:
        MemCls = MEMORY_REGISTRY[args.memory]
        if args.env == "textcraft" and args.memory == "ctm":
            from .memory.ctm_textcraft import CTMTextCraft
            MemCls = CTMTextCraft
    if args.first_trial_from and not args.retry_nomem:
        ap.error("--first-trial-from requires --retry-nomem")
    if args.inline_cause:
        if args.memory != "sliding" or args.env != "alfworld":
            ap.error("--inline-cause only applies to --memory sliding on ALFWorld")
        from .memory.sliding_cause import SlidingWindowCause
        MemCls = SlidingWindowCause
    if args.ledger_prefix:
        if args.memory != "full":
            ap.error("--ledger-prefix only applies to --memory full")
        MemCls = FullContextLedger
    if args.memory in ("summary", "ctm_cem", "ctm_cem3", "ctm_cem4", "ctm_cem5", "reflexion", "reflexion_grounded"):
        memory = MemCls(tokenizer=llm.tokenizer, llm=llm)
    else:
        memory = MemCls(tokenizer=llm.tokenizer)
    if args.ledger_drop:
        if set(args.ledger_drop) - {"sightings", "searched", "failures", "outcomes"}:
            ap.error(f"unknown --ledger-drop component in {args.ledger_drop}")
        if not isinstance(memory, CTMLite):
            ap.error("--ledger-drop only applies to CTM memories")
        memory.ledger_drop = args.ledger_drop
    if args.env == "textcraft" and args.memory == "reflexion":  # the reflection prompt names the environment
        from .memory.reflexion import REFLECT_SYSTEM
        memory.reflect_system = REFLECT_SYSTEM.replace("a household environment", "a text crafting environment")
    if args.mask_cause:
        if args.memory != "ctm" or args.env != "alfworld":
            ap.error("--mask-cause only applies to --memory ctm on ALFWorld")
        memory.mask_cause = True
    if args.render_unsearched:
        if args.memory != "ctm" or args.env != "alfworld":
            ap.error("--render-unsearched only applies to --memory ctm on ALFWorld")
        memory.render_unsearched = True
    if args.ledger_fit == "v2":
        if not isinstance(memory, CTMLite):
            ap.error("--ledger-fit only applies to CTM memories")
        memory.fit_version = 2
    agent = ReActAgent(llm, prompts, max_steps=args.max_steps,
                       budget_tokens=args.budget_tokens,
                       show_admissible=args.show_admissible,
                       save_renders=args.save_renders)
    if args.env == "sciworld":
        from .prompts import SW_SYSTEM_PROMPT, load_sw_fewshot, load_sw_prompt_v2
        if args.sw_prompt == "v2":
            agent.system_override, agent.few_shot_override = load_sw_prompt_v2()
        else:
            agent.few_shot_override = load_sw_fewshot()
            agent.system_override = SW_SYSTEM_PROMPT
    if args.env == "textcraft":
        from .prompts import load_tc_fewshot
        agent.system_override, agent.few_shot_override = load_tc_fewshot()
    if args.stall_guard:
        if not isinstance(memory, CTMLite):
            ap.error("--stall-guard only applies to CTM memories")
        agent.stall_guard, agent.guard_think, agent.guard_rep = args.stall_guard, args.guard_think, args.guard_rep
    agent.retry_nomem = bool(args.retry_nomem)
    agent.temperature, agent.seed = args.temperature, args.seed
    agent.retry_seed = args.seed  # --retry-nomem retries sample with this seed (default 0 = the greedy control's seed)

    summary = {"temperature": args.temperature, "seed": args.seed if args.temperature else None, "env": args.env, "sw_prompt": args.sw_prompt if args.env == "sciworld" else None,
               "sw_action_align": bool(args.sw_action_align), "memory": args.memory + ("+ledger" if args.ledger_prefix else ""), "model": args.model_path,
               "show_admissible": bool(args.show_admissible), "episodes": []}
    if args.ledger_drop:
        summary["ledger_drop"] = ",".join(args.ledger_drop)
    if args.render_unsearched:
        summary["render_unsearched"] = True
    if args.mask_cause:
        summary["mask_cause"] = True
    if args.inline_cause:
        summary["inline_cause"] = True
    if args.ledger_fit != "v1":
        summary["ledger_fit"] = args.ledger_fit
    if args.retry_nomem:
        summary["retry_nomem"] = True
    if args.stall_guard:
        summary["stall_guard"] = {"variant": args.stall_guard, "think": args.guard_think, "rep": args.guard_rep}
    if args.first_trial_from:
        summary["first_trial_from"] = args.first_trial_from
    if args.trials > 1:
        summary["trials"] = args.trials
        if args.stop_after_trial:
            summary["stop_after_trial"] = args.stop_after_trial
        summary["max_steps_per_trial"] = args.max_steps_per_trial or args.max_steps
    t_all = time.time()
    for i, t in enumerate(tasks):
        print(f"[run] [{i+1}/{len(tasks)}] {t['task_type']}  {os.path.basename(t['gamefile'])}")
        # A task entry may carry its own per-trial cap (ScienceWorld: clip(2 x gold length, 30, 100)).
        if args.first_trial_from:
            traj = first_trial_then_retry(agent, env, memory, t, i, args)
        else:
            traj = agent.run_episode(env, memory, t["gamefile"], t["task_type"],
                                     trials=args.trials,
                                     max_steps_per_trial=t.get("max_steps", args.max_steps_per_trial),
                                     stop_after=args.stop_after_trial)
        with open(out_dir / "episodes" / f"ep_{i:04d}.json", "w") as f:
            json.dump(traj, f, indent=2)
        summary["episodes"].append({
            "idx": i,
            "task_type": t["task_type"],
            "gamefile": t["gamefile"],
            "won": traj["won"],
            "n_steps": traj["n_steps"],
            "elapsed": traj["elapsed"],
            "total_prompt_tokens": traj["total_prompt_tokens"],
            "max_prompt_tokens": traj["max_prompt_tokens"],
        })
        if args.trials > 1:
            summary["episodes"][-1]["won_at_trial"] = traj["won_at_trial"]
            summary["episodes"][-1]["trials"] = traj["trials"]
            summary["episodes"][-1]["init_state_identical"] = traj["init_state_identical"]
        if "max_steps" in t:
            summary["episodes"][-1]["max_steps_per_trial"] = t["max_steps"]
        print(f"       won={traj['won']} steps={traj['n_steps']} elapsed={traj['elapsed']:.1f}s "
              f"max_pt={traj['max_prompt_tokens']}")

    summary["total_elapsed"] = time.time() - t_all
    with open(out_dir / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"[run] done. summary -> {out_dir/'summary.json'}")


if __name__ == "__main__":
    main()
