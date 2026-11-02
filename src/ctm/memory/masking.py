from .base import BaseMemory

OBS_PLACEHOLDER = "[obs omitted]"


class ObservationMasking(BaseMemory):
    """Keep every step text; mask old obs first; then drop entire old steps if still over budget."""

    def render(self, budget_tokens: int) -> str:
        if not self.steps:
            self.last_render_tokens = 0
            self.last_render_compressed = False
            return ""

        # per-step state: ("full", "masked", "dropped")
        state = ["full"] * len(self.steps)

        def compose():
            parts = []
            for s, st in zip(self.steps, state):
                if st == "dropped":
                    continue
                if st == "masked" and s.kind != "trial_sep":
                    parts.append(f"> {s.text}\n{OBS_PLACEHOLDER}")
                else:
                    parts.append(self.format_step(s))
            return "\n".join(parts) + ("\n" if parts else "")

        def _finalize(text, compressed):
            self.last_render_tokens = self.count_tokens(text)
            self.last_render_compressed = compressed
            self.last_render_text = text
            return text

        text = compose()
        if self.count_tokens(text) <= budget_tokens:
            return _finalize(text, False)

        for i in range(len(self.steps)):
            state[i] = "masked"
            text = compose()
            if self.count_tokens(text) <= budget_tokens:
                return _finalize(text, True)

        for i in range(len(self.steps)):
            state[i] = "dropped"
            text = compose()
            if self.count_tokens(text) <= budget_tokens:
                return _finalize(text, True)

        return _finalize(text, True)
