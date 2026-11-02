import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

model_path = "/models/Qwen2.5-7B-Instruct"

print(f"[smoke] device: {torch.cuda.get_device_name(0)} cap={torch.cuda.get_device_capability(0)}")
print(f"[smoke] free gpu mem before: {torch.cuda.mem_get_info()[0]/1e9:.2f} GB")

print("[smoke] loading tokenizer...")
tok = AutoTokenizer.from_pretrained(model_path)

print("[smoke] loading model (fp16, device_map='cuda:0')...")
t0 = time.time()
model = AutoModelForCausalLM.from_pretrained(
    model_path,
    torch_dtype=torch.float16,
    device_map="cuda:0",
)
load_s = time.time() - t0
print(f"[smoke] load time: {load_s:.1f}s")
print(f"[smoke] gpu allocated: {torch.cuda.memory_allocated()/1e9:.2f} GB")
print(f"[smoke] gpu reserved:  {torch.cuda.memory_reserved()/1e9:.2f} GB")

msg = [{"role": "user", "content": "What is 2+2? Answer in one word."}]
inputs = tok.apply_chat_template(msg, add_generation_prompt=True, return_tensors="pt").to("cuda:0")

print("[smoke] warmup generate (not counted)...")
_ = model.generate(inputs, max_new_tokens=5, do_sample=False)

print("[smoke] timed generate (max_new_tokens=20, greedy)...")
torch.cuda.synchronize()
t0 = time.time()
out = model.generate(inputs, max_new_tokens=20, do_sample=False)
torch.cuda.synchronize()
gen_s = time.time() - t0
n_new = out.shape[-1] - inputs.shape[-1]
response = tok.decode(out[0][inputs.shape[-1]:], skip_special_tokens=True)

print(f"[smoke] gen time: {gen_s:.2f}s for {n_new} tokens ({n_new/gen_s:.1f} tok/s)")
print(f"[smoke] response: {response!r}")
print(f"[smoke] peak gpu alloc: {torch.cuda.max_memory_allocated()/1e9:.2f} GB")
