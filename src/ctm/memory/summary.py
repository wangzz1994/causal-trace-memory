import time
from typing import List

from .base import BaseMemory
from ..types import Step


SUMMARIZE_SYSTEM = (
    "You compress an agent's trajectory into a brief paragraph. "
    "Preserve: (1) locations already searched and what was in them, "
    "(2) objects currently held, (3) failed actions and why they failed, "
    "(4) key hypotheses or sub-goals. Do not invent anything not in the input. "
    "Return 3–5 short sentences, nothing else."
)


class RecursiveSummary(BaseMemory):
    """Hold a cached summary of older steps + a window of the most recent ones.

    On each render, if (summary + window) exceeds budget, evict the oldest in-window
    steps into the summary one at a time, re-summarizing each time, until it fits
    or the window is at min_window.
    """

    def __init__(self, tokenizer=None, llm=None, min_window: int = 4,
                 summary_max_new_tokens: int = 200):
        super().__init__(tokenizer=tokenizer)
        self.llm = llm
        self.min_window = min_window
        self.summary_max_new_tokens = summary_max_new_tokens
        self.summary: str = ""
        self.window: List[Step] = []

    def reset(self, task: str) -> None:
        super().reset(task)
        self.summary = ""
        self.window = []

    def add(self, step: Step) -> None:
        super().add(step)  # also appends to self.steps for logging continuity
        self.window.append(step)

    def _compose(self) -> str:
        parts = []
        if self.summary:
            parts.append(f"[Summary of earlier steps] {self.summary}")
        for s in self.window:
            parts.append(self.format_step(s))
        return "\n".join(parts) + ("\n" if parts else "")

    def _summarize_once(self, evicted: List[Step]) -> None:
        formatted_old = "\n".join(self.format_step(s) for s in evicted)
        user = (
            f"Current summary:\n{self.summary or '(none)'}\n\n"
            f"New steps to fold in:\n{formatted_old}"
        )
        if self.llm is None:
            # Fallback: pure concatenation (used only in unit tests).
            self.summary = (self.summary + " " + formatted_old).strip()
            return
        text, n_prompt, n_gen, latency = self.llm.chat(
            SUMMARIZE_SYSTEM, user,
            max_new_tokens=self.summary_max_new_tokens,
            stop=(),
        )
        self.summary = text.strip()
        self.summary_calls += 1
        self.summary_prompt_tokens += int(n_prompt)
        self.summary_gen_tokens += int(n_gen)
        self.summary_time_s += float(latency)

    def render(self, budget_tokens: int) -> str:
        if not self.window and not self.summary:
            self.last_render_tokens = 0
            self.last_render_compressed = False
            self.last_render_text = ""
            return ""

        text = self._compose()
        if self.count_tokens(text) <= budget_tokens:
            self.last_render_tokens = self.count_tokens(text)
            self.last_render_compressed = bool(self.summary)
            self.last_render_text = text
            return text

        compressed_this_render = False
        while self.count_tokens(self._compose()) > budget_tokens and len(self.window) > self.min_window:
            # Evict one oldest step from window into the summary.
            evicted = [self.window.pop(0)]
            t0 = time.time()
            self._summarize_once(evicted)
            # Guard against runaway cost — _summarize_once already updates stats.
            compressed_this_render = True

        text = self._compose()
        self.last_render_tokens = self.count_tokens(text)
        self.last_render_compressed = bool(self.summary) or compressed_this_render
        self.last_render_text = text
        return text
