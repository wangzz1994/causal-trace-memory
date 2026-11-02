from typing import List

from ..types import Step


class BaseMemory:
    def __init__(self, tokenizer=None):
        self.tokenizer = tokenizer
        self.task: str = ""
        self.steps: List[Step] = []
        # Last-render diagnostics the agent copies into the trajectory log.
        self.last_render_tokens: int = 0
        self.last_render_compressed: bool = False
        self.last_render_text: str = ""
        # Cumulative LLM-side cost of any summarization this memory did.
        self.summary_calls: int = 0
        self.summary_prompt_tokens: int = 0
        self.summary_gen_tokens: int = 0
        self.summary_time_s: float = 0.0

    def reset(self, task: str) -> None:
        self.task = task
        self.steps = []
        self.last_render_tokens = 0
        self.last_render_compressed = False
        self.last_render_text = ""
        self.summary_calls = 0
        self.summary_prompt_tokens = 0
        self.summary_gen_tokens = 0
        self.summary_time_s = 0.0

    def add(self, step: Step) -> None:
        self.steps.append(step)

    def render(self, budget_tokens: int) -> str:
        raise NotImplementedError

    @staticmethod
    def format_step(step: Step) -> str:
        if step.kind == "trial_sep":
            return step.text
        return f"> {step.text}\n{step.obs}"

    def count_tokens(self, text: str) -> int:
        if not text:
            return 0
        if self.tokenizer is None:
            # Rough fallback — only used before an LLM is wired in.
            return max(1, len(text) // 4)
        return len(self.tokenizer.encode(text, add_special_tokens=False))

    def stats(self) -> dict:
        return {
            "last_render_tokens": self.last_render_tokens,
            "last_render_compressed": self.last_render_compressed,
            "summary_calls": self.summary_calls,
            "summary_prompt_tokens": self.summary_prompt_tokens,
            "summary_gen_tokens": self.summary_gen_tokens,
            "summary_time_s": self.summary_time_s,
        }
