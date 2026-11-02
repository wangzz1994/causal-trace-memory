from .base import BaseMemory


class FullContext(BaseMemory):
    """Return the full step history. Budget is treated as an upper bound only, not enforced."""

    def render(self, budget_tokens: int) -> str:
        if not self.steps:
            self.last_render_tokens = 0
            self.last_render_compressed = False
            self.last_render_text = ""
            return ""
        text = "\n".join(self.format_step(s) for s in self.steps) + "\n"
        self.last_render_tokens = self.count_tokens(text)
        self.last_render_compressed = False
        self.last_render_text = text
        return text
