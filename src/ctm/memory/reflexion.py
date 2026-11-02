"""Reflexion baseline (Shinn et al., 2023) for multi-attempt episodes.

After each failed trial (signalled by the trial separator) the same LLM writes a short verbal reflection on that
trial. render(budget) = reflections of all earlier trials (<= 45% of the budget, oldest dropped first) + a sliding
window over the current trial's raw steps.
"""
from __future__ import annotations

from typing import List

from ..types import Step
from .base import BaseMemory

REFLECT_SHARE = 0.45
TRAJ_TOKENS = 1500

REFLECT_SYSTEM = (
    "You will be given the history of a past attempt in which you were placed in a household environment and "
    "given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, "
    "but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new "
    "plan of action that accounts for your mistake with reference to specific actions that you should have taken. "
    "Answer in 2-4 sentences: why the attempt failed, and the plan for the next attempt."
)


class Reflexion(BaseMemory):
    def __init__(self, tokenizer=None, llm=None, max_new_tokens: int = 160):
        super().__init__(tokenizer=tokenizer)
        self.llm = llm
        self.max_new_tokens = max_new_tokens
        self.reflections: List[str] = []
        self.trial_steps: List[Step] = []

    def reset(self, task: str) -> None:
        super().reset(task)
        self.reflections = []
        self.trial_steps = []

    def _trajectory_text(self) -> str:
        lines = [self.format_step(s) for s in self.trial_steps]
        kept: List[str] = []
        for line in reversed(lines):  # keep the most recent part if the trial is long
            if self.count_tokens("\n".join([line] + kept)) > TRAJ_TOKENS:
                break
            kept.insert(0, line)
        return "\n".join(kept)

    def _reflect(self) -> None:
        user = (f"Task: {self.task}\n\nAttempt {len(self.reflections) + 1} (failed):\n{self._trajectory_text()}\n\n"
                f"Reflection:")
        text, n_prompt, n_gen, latency = self.llm.chat(getattr(self, "reflect_system", REFLECT_SYSTEM), user, max_new_tokens=self.max_new_tokens, stop=())
        self.reflections.append(" ".join(text.strip().split()))
        self.summary_calls += 1
        self.summary_prompt_tokens += int(n_prompt)
        self.summary_gen_tokens += int(n_gen)
        self.summary_time_s += float(latency)

    def add(self, step: Step) -> None:
        super().add(step)
        if step.kind == "trial_sep":
            self._reflect()
            self.trial_steps = []
        else:
            self.trial_steps.append(step)

    def _reflection_block(self, cap: int) -> str:
        refl = [f"T{i + 1}: {r}" for i, r in enumerate(self.reflections)]
        while refl:
            text = "[Reflections on earlier attempts]\n" + "\n".join(refl)
            if self.count_tokens(text) <= cap:
                return text
            refl = refl[1:]  # drop the oldest
        return ""

    def render(self, budget_tokens: int) -> str:
        head = self._reflection_block(int(REFLECT_SHARE * budget_tokens))
        head = f"{head}\n[Current attempt]\n" if head else ""
        kept: List[str] = []
        for step in reversed(self.trial_steps):
            cand = head + "\n".join([self.format_step(step)] + kept) + "\n"
            if self.count_tokens(cand) > budget_tokens:
                break
            kept.insert(0, self.format_step(step))
        text = head + ("\n".join(kept) + "\n" if kept else "")
        if not self.reflections and not kept:
            text = ""
        n = self.count_tokens(text)
        assert n <= budget_tokens, f"Reflexion render {n} > budget {budget_tokens}"
        self.last_render_tokens = n
        self.last_render_compressed = len(kept) < len(self.trial_steps) or bool(self.reflections)
        self.last_render_text = text
        return text


REFLECT_GROUNDED_SYSTEM = (
    "You will be given the history of a past attempt in which you were placed in a household environment and "
    "given a task to complete. You were unsuccessful in completing the task. You are also given a list of failure "
    "evidence extracted from the environment's own responses: actions that had no effect ('Nothing happens.') "
    "and actions you repeated in a loop. Ground your reflection in this evidence: name a step that actually "
    "appears in the evidence or the history, do not invent events. Answer in exactly this format, one line each:\n"
    "FAILED STEP: <the action that went wrong, quoted from the history>\n"
    "ROOT CAUSE: <why it failed, using the environment's response>\n"
    "NEW PLAN: <the concrete actions to take in the next attempt>"
)
EVIDENCE_TOKENS = 400
LOOP_MIN = 3


class ReflexionGrounded(Reflexion):
    """Grounded reflection (after "Honest Lying", arXiv 2605.29463): the reflection prompt additionally carries a
    rule-extracted failure block (no-effect actions with the environment's response, repeated-action loops) and the
    reflection must follow the FAILED STEP / ROOT CAUSE / NEW PLAN format. Rendering is identical to Reflexion."""

    reflect_system = REFLECT_GROUNDED_SYSTEM

    def _evidence(self) -> str:
        acts = [s for s in self.trial_steps if s.kind == "act"]
        lines, seen = [], {}
        for i, s in enumerate(acts):  # no-effect actions, consecutive repeats collapsed
            if s.obs.strip().startswith("Nothing happens"):
                key = s.text.strip()
                if key in seen:
                    seen[key][1] += 1
                else:
                    seen[key] = [i + 1, 1]
        for key, (first, n) in seen.items():
            lines.append(f"- no effect: '> {key}' -> 'Nothing happens.' (first at step {first}, {n}x)")
        run, prev = 1, None  # consecutive identical actions
        for s in acts + [None]:
            cur = s.text.strip() if s is not None else None
            if cur == prev:
                run += 1
                continue
            if prev is not None and run >= LOOP_MIN:
                lines.append(f"- loop: '> {prev}' repeated {run} times in a row")
            run, prev = 1, cur
        counts = {}
        for s in acts:
            counts[s.text.strip()] = counts.get(s.text.strip(), 0) + 1
        for a, n in sorted(counts.items(), key=lambda x: -x[1]):
            if n >= LOOP_MIN and not any(f"'> {a}' repeated" in ln for ln in lines):
                lines.append(f"- loop: '> {a}' issued {n} times in this attempt")
        kept = []
        for ln in lines:
            if self.count_tokens("\n".join(kept + [ln])) > EVIDENCE_TOKENS:
                break
            kept.append(ln)
        return "\n".join(kept) if kept else "- (no no-effect actions or loops detected)"

    def _reflect(self) -> None:
        user = (f"Task: {self.task}\n\nAttempt {len(self.reflections) + 1} (failed):\n{self._trajectory_text()}\n\n"
                f"Failure evidence from the environment:\n{self._evidence()}\n\nReflection:")
        text, n_prompt, n_gen, latency = self.llm.chat(self.reflect_system, user, max_new_tokens=self.max_new_tokens,
                                                       stop=())
        self.reflections.append(" ".join(text.strip().split()))
        self.summary_calls += 1
        self.summary_prompt_tokens += int(n_prompt)
        self.summary_gen_tokens += int(n_gen)
        self.summary_time_s += float(latency)
