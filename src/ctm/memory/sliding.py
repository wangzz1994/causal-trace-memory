from .base import BaseMemory


class SlidingWindow(BaseMemory):
    """Pack from newest step backward until the token budget is exceeded."""

    def render(self, budget_tokens: int) -> str:
        if not self.steps:
            self.last_render_tokens = 0
            self.last_render_compressed = False
            return ""

        kept = []
        total = 0
        for step in reversed(self.steps):
            piece = self.format_step(step)
            cost = self.count_tokens(piece) + 1  # +1 for the joining newline
            if kept and total + cost > budget_tokens:
                break
            if not kept and self.count_tokens(piece) > budget_tokens:
                # Even one step doesn't fit; keep it anyway so the agent isn't
                # left with an empty history. Over-budget is marked below.
                kept.insert(0, piece)
                total = self.count_tokens(piece)
                break
            kept.insert(0, piece)
            total += cost

        text = "\n".join(kept) + "\n"
        self.last_render_tokens = self.count_tokens(text)
        self.last_render_compressed = len(kept) < len(self.steps)
        self.last_render_text = text
        return text
