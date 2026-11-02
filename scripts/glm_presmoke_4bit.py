"""Pre-check smoke for GLM-4-9B in 4-bit (bitsandbytes nf4, fp16 compute) while no GPU has room for fp16.
Same CLI as ctm.run; only the model loading is replaced. Not part of any summary or gate."""
import sys

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

import ctm.llm
import ctm.run


class LLM4bit(ctm.llm.LLM):
    def __init__(self, model_path, dtype=torch.float16, device="cuda:0"):
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
        self.model = AutoModelForCausalLM.from_pretrained(model_path, quantization_config=q, torch_dtype=dtype,
                                                          device_map=device)
        self.model.eval()
        self.lstrip_output = getattr(self.model.config, "model_type", "") == "glm"


ctm.run.LLM = LLM4bit
if __name__ == "__main__":
    sys.argv = ["ctm.run"] + sys.argv[1:]
    ctm.run.main()
