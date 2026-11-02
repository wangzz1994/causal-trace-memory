import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

from .paths import QWEN_7B


class StopOnStrings(StoppingCriteria):
    def __init__(self, tokenizer, stop_strings, input_len, lstrip=False):
        self.tokenizer = tokenizer
        self.stop_strings = stop_strings
        self.input_len = input_len
        self.lstrip = lstrip

    def __call__(self, input_ids, scores, **kwargs):
        new_tokens = input_ids[0][self.input_len:]
        if len(new_tokens) == 0:
            return False
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True)
        if self.lstrip:
            text = text.lstrip()
        return any(s in text for s in self.stop_strings)


class LLM:
    def __init__(self, model_path: str = QWEN_7B, dtype=torch.float16, device="cuda:0"):
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path, torch_dtype=dtype, device_map=device,
        )
        self.model.eval()
        # GLM-4 opens every reply with "\n"; strip leading whitespace before applying stop strings (GLM only, so
        # Qwen generations stay byte-identical to earlier runs).
        self.lstrip_output = getattr(self.model.config, "model_type", "") == "glm"

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text, add_special_tokens=False))

    @torch.inference_mode()
    def _generate(self, input_ids, max_new_tokens: int, stop, sample: dict = None):
        n_prompt = input_ids.shape[1]
        stopper = StoppingCriteriaList([StopOnStrings(self.tokenizer, list(stop), n_prompt, self.lstrip_output)])
        torch.cuda.synchronize()
        t0 = time.time()
        gen = dict(do_sample=False)
        if sample:  # {"temperature", "top_p", "top_k", "seed"}
            torch.manual_seed(int(sample["seed"]))
            gen = dict(do_sample=True, temperature=sample["temperature"],
                       top_p=sample.get("top_p", 0.8), top_k=sample.get("top_k", 20))
        out = self.model.generate(
            input_ids=input_ids,
            max_new_tokens=max_new_tokens,
            pad_token_id=self.tokenizer.eos_token_id,
            stopping_criteria=stopper,
            **gen,
        )
        torch.cuda.synchronize()
        latency = time.time() - t0
        new_ids = out[0][n_prompt:]
        n_gen = int(new_ids.shape[0])
        text = self.tokenizer.decode(new_ids, skip_special_tokens=True)
        if self.lstrip_output:
            text = text.lstrip()
        cut = len(text)
        for s in stop:
            i = text.find(s)
            if i != -1:
                cut = min(cut, i)
        text = text[:cut]
        return text, int(n_prompt), n_gen, latency

    def chat(self, system: str, user: str, max_new_tokens: int = 64, stop=("\n",), sample: dict = None):
        """Qwen chat-template generation. Returns (text, n_prompt_tokens, n_gen_tokens, latency_s)."""
        msgs = [{"role": "system", "content": system},
                {"role": "user", "content": user}]
        input_ids = self.tokenizer.apply_chat_template(
            msgs, add_generation_prompt=True, return_tensors="pt",
        ).to(self.device)
        return self._generate(input_ids, max_new_tokens, stop, sample)
