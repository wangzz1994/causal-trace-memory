import time
from .types import Step
from .prompts import MT_SYSTEM_NOTE, SYSTEM_PROMPT, TRIAL_SEP_TEMPLATE, few_shot_for


def _seed(base: int, gamefile: str, trial: int, step: int) -> int:
    import zlib
    return zlib.crc32(f"{base}|{gamefile}|{trial}|{step}".encode()) & 0x7FFFFFFF


def _normalize_action(a: str) -> str:
    a = a.strip().lower()
    # Strip a leading '> ' if the model echoed the ReAct prefix.
    while a.startswith(">"):
        a = a[1:].lstrip()
    while a.endswith("."):
        a = a[:-1].rstrip()
    return a


def _build_user_msg(few_shot: str, header: str, history: str, current_obs: str) -> str:
    body = header
    if history:
        body = f"{body}\n{history.rstrip()}"
    if current_obs:
        body = f"{body}\n{current_obs}"
    return (
        f"Here are two example trajectories showing the exact style:\n\n"
        f"{few_shot}\n\n"
        f"---\n\n"
        f"Now the real task. Continue from the last line.\n\n"
        f"{body}\n> "
    )


class ReActAgent:
    few_shot_override: str = None   # e.g. ScienceWorld few-shot; default = ALFWorld ReAct few-shot
    system_override: str = None
    temperature: float = None  # None = greedy (default); else sample every step with a per-step seed
    seed: int = 0
    retry_nomem: bool = False
    retry_temperature: float = 0.7
    retry_seed: int = 0
    # B5 stall guard (10/30): in attempts >= 2, once `guard_think` consecutive think steps or `guard_rep` repetitions of
    # one command occur, the rest of the attempt uses G1 = a retry-style context (fresh full history from the trigger
    # on, no multi-attempt note) or G2 = the ledger's failure section + steps since the trigger + GUARD_HINT.
    stall_guard: str = None
    guard_think: int = 6
    guard_rep: int = 4
    GUARD_HINT = "Your recent steps repeat; try an unexplored location or action."

    def __init__(self, llm, prompts, max_steps: int = 50, budget_tokens: int = 10_000,
                 show_admissible: bool = False, save_renders: bool = False):
        self.llm = llm
        self.prompts = prompts
        self.max_steps = max_steps
        self.budget_tokens = budget_tokens
        self.show_admissible = show_admissible
        self.save_renders = save_renders

    @staticmethod
    def _annotate(obs: str, admissible) -> str:
        if not admissible:
            return obs
        joined = ", ".join(admissible)
        if obs:
            return f"{obs}\n[Admissible actions: {joined}]"
        return f"[Admissible actions: {joined}]"

    def run_episode(self, env, memory, gamefile: str, task_type: str,
                    trials: int = 1, max_steps_per_trial: int = None, start_trial: int = 1,
                    stop_after: int = None) -> dict:
        """trials=1 is the single-attempt setting. With trials>1, memory persists across
        resets of the same game and a 'trial_sep' step is inserted between attempts.
        start_trial > 1 (with retry_nomem) runs only the retries; attempt 1 comes from another run (--first-trial-from).
        stop_after = k (11/02) plays only attempts 1..k of a K-attempt episode: same prompt (multi-attempt note) and
        per-step seeds as the full run, so its SR@k is paired with that of the K-attempt runs."""
        multi = trials > 1
        per_trial = max_steps_per_trial or self.max_steps
        base_system = self.system_override or SYSTEM_PROMPT
        system = f"{base_system}\n{MT_SYSTEM_NOTE}" if multi else base_system

        header, task, admissible = env.reset_to(gamefile)
        memory.reset(task)
        if hasattr(memory, "set_room"):
            memory.set_room(header)
        few_shot = self.few_shot_override or few_shot_for(task_type, self.prompts)
        def _sig(h, adm):
            return getattr(env, "state_signature", None) or (h, list(adm))
        initial_states = [_sig(header, admissible)]

        steps_log = []
        trial_log = []
        won = False
        idx = 0
        t_start = time.time()

        for trial in range(start_trial, min(trials, stop_after or trials) + 1):
            if trial > 1 and self.retry_nomem:
                # Control: each retry starts from scratch (no memory, no separator, no MT note),
                # sampling with a fixed per-game/trial seed.
                header_t, _, admissible = env.reset_to(gamefile)
                initial_states.append(_sig(header_t, admissible))
                memory.reset(task)
                if hasattr(memory, "set_room"):
                    memory.set_room(header)
                system = base_system
            elif trial > 1:
                header_t, _, admissible = env.reset_to(gamefile)
                initial_states.append(_sig(header_t, admissible))
                sep = Step(idx=idx, kind="trial_sep", obs="",
                           text=TRIAL_SEP_TEMPLATE.format(prev=trial - 1, next=trial))
                memory.add(sep)
                steps_log.append({"idx": idx, "kind": "trial_sep", "text": sep.text,
                                  "obs": "", "trial": trial})
                idx += 1

            # Each attempt starts from the initial room shown in the header.
            current_obs = ""
            done = False
            n_in_trial = 0
            guard_on, guard_alt, guard_since, consec_think, cmd_n = None, None, 0, 0, {}
            trial_system = system
            for _ in range(per_trial):
                if guard_on == "G1":
                    history = guard_alt.render(self.budget_tokens)
                elif guard_on == "G2":
                    hint = self.GUARD_HINT + "\n"
                    history = hint + memory.render_guard(self.budget_tokens - memory.count_tokens(hint), guard_since)
                else:
                    history = memory.render(self.budget_tokens)
                shown_obs = self._annotate(current_obs, admissible) if self.show_admissible else current_obs
                user_msg = _build_user_msg(few_shot, header, history, shown_obs)
                sample = None
                if self.temperature:
                    sample = {"temperature": self.temperature, "seed": _seed(self.seed, gamefile, trial, n_in_trial)}
                if trial > 1 and self.retry_nomem:
                    sample = {"temperature": self.retry_temperature,
                              "seed": _seed(self.retry_seed, gamefile, trial, n_in_trial)}
                text, n_prompt, n_gen, latency = self.llm.chat(
                    trial_system, user_msg, max_new_tokens=64, stop=("\n",),
                    **({"sample": sample} if sample else {}),
                )
                raw = text.strip()
                if raw.startswith(">"):
                    raw = raw[1:].lstrip()
                action_env = obs_raw = None
                if raw.lower().startswith("think:"):
                    kind = "think"
                    step_text = raw
                    new_obs = "OK."
                else:
                    kind = "act"
                    step_text = _normalize_action(raw)
                    new_obs, done, won, admissible = env.step(step_text)
                    action_env, obs_raw = env.last_action_env, env.last_obs_raw
                memory.add(Step(idx=idx, kind=kind, text=step_text, obs=new_obs))
                if guard_alt is not None:
                    guard_alt.add(Step(idx=idx, kind=kind, text=step_text, obs=new_obs))
                entry = {
                    "idx": idx,
                    "kind": kind,
                    "text": step_text,
                    "obs": new_obs,
                    "action_raw": text,
                    "action_env": action_env,
                    "obs_raw": obs_raw,
                    "prompt_tokens": n_prompt,
                    "gen_tokens": n_gen,
                    "latency": latency,
                    "mem_tokens": memory.last_render_tokens,
                    "mem_compressed": memory.last_render_compressed,
                }
                if multi:
                    entry["trial"] = trial
                if hasattr(env, "last_score"):
                    entry["score"] = env.last_score
                if kind == "act" and getattr(env, "last_align", None) is not None:
                    entry["align"] = env.last_align
                if self.save_renders:
                    entry["mem_render"] = memory.last_render_text
                if guard_on:
                    entry["guard"] = guard_on
                steps_log.append(entry)
                if self.stall_guard and trial > 1 and not self.retry_nomem and guard_on is None:
                    consec_think = consec_think + 1 if kind == "think" else 0
                    if kind == "act":
                        cmd_n[step_text] = cmd_n.get(step_text, 0) + 1
                    if consec_think >= self.guard_think or max(cmd_n.values(), default=0) >= self.guard_rep:
                        guard_on, guard_since = self.stall_guard, len(memory.steps)
                        entry["guard_fired"] = True
                        if guard_on == "G1":
                            from .memory.full import FullContext
                            guard_alt = FullContext(tokenizer=getattr(memory, "tokenizer", None))
                            guard_alt.reset(task)
                            trial_system = base_system
                current_obs = new_obs
                idx += 1
                n_in_trial += 1
                if done:
                    break
            trial_log.append({"trial": trial, "won": bool(won), "n_steps": n_in_trial})
            if won:
                break

        elapsed = time.time() - t_start
        model_steps = [s for s in steps_log if s["kind"] != "trial_sep"]
        out = {
            "task": task,
            "gamefile": gamefile,
            "task_type": task_type,
            "won": bool(won),
            "n_steps": len(model_steps),
            "elapsed": elapsed,
            "total_prompt_tokens": sum(s["prompt_tokens"] for s in model_steps),
            "max_prompt_tokens": max((s["prompt_tokens"] for s in model_steps), default=0),
            "memory_stats": memory.stats(),
            "steps": steps_log,
        }
        if multi:
            out["trials"] = trial_log
            out["won_at_trial"] = next((t["trial"] for t in trial_log if t["won"]), None)
            out["init_state_identical"] = all(s == initial_states[0] for s in initial_states)
        return out
