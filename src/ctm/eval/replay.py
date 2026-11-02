"""Offline replay of a saved trajectory through a memory class.

Returns, for each step idx, the memory render that the agent would see
BEFORE taking that step (i.e. render after all strictly-earlier steps are added).
"""
from __future__ import annotations

import inspect
from typing import Dict, Optional

from ..memory.base import BaseMemory
from ..types import Step


def replay(trajectory: dict, memory_cls, budget: int,
           llm=None, tokenizer=None, header: Optional[str] = None) -> Dict[int, str]:
    tok = tokenizer or (llm.tokenizer if llm is not None else None)
    if "llm" in inspect.signature(memory_cls.__init__).parameters:  # RecursiveSummary, CTMCEM
        mem: BaseMemory = memory_cls(tokenizer=tok, llm=llm)
    else:
        mem = memory_cls(tokenizer=tok)
    mem.reset(trajectory["task"])
    if header is not None and hasattr(mem, "set_room"):
        mem.set_room(header)

    renders: Dict[int, str] = {}
    for s in trajectory["steps"]:
        renders[s["idx"]] = mem.render(budget)
        mem.add(Step(idx=s["idx"], kind=s["kind"], text=s["text"], obs=s["obs"]))
    return renders
