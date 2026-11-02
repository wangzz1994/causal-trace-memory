"""Scripted stand-in for ctm.llm.LLM (CPU tests). Standalone: imports nothing from ctm."""


class FakeLLM:
    def __init__(self, script, tokenizer=None, default="look"):
        self.script = list(script)
        self.tokenizer = tokenizer
        self.default = default
        self.calls = []

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text, add_special_tokens=False)) if self.tokenizer else 0

    def chat(self, system: str, user: str, max_new_tokens: int = 64, stop=("\n",), **kw):
        self.calls.append({"system": system, "user": user, **({"kw": kw} if kw else {})})
        text = self.script.pop(0) if self.script else self.default
        return text, self.count_tokens(system + user), 1, 0.0
