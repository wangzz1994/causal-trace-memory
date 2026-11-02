"""CR_probe scoring: one forward pass, argmax over the A/B/C/D letter logits (docs/06 §6)."""
from __future__ import annotations

from typing import List

import torch

PROBE_SYSTEM = ("Answer using only the memory. If the memory does not contain the answer, "
                "choose 'Not mentioned in the memory.'")


def probe_user_msg(render: str, probe: dict) -> str:
    opts = "\n".join(f"{L}. {o}" for L, o in zip("ABCD", probe["options"]))
    return (f"Memory:\n<<<{render}>>>\n\nQuestion: {probe['question']}\n{opts}\n"
            f"Answer with a single letter.")


def letter_token_ids(tokenizer) -> List[int]:
    ids = [tokenizer.encode(L, add_special_tokens=False) for L in "ABCD"]
    assert all(len(i) == 1 for i in ids), f"letters are not single tokens: {ids}"
    return [i[0] for i in ids]


@torch.inference_mode()
def score_probe(model, tokenizer, render: str, probe: dict, letter_ids: List[int]) -> int:
    msgs = [{"role": "system", "content": PROBE_SYSTEM},
            {"role": "user", "content": probe_user_msg(render, probe)}]
    ids = tokenizer.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt").to(model.device)
    logits = model(input_ids=ids).logits[0, -1]
    return int(torch.argmax(logits[letter_ids]).item())
