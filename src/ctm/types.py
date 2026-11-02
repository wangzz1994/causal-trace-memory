from dataclasses import dataclass
from typing import Literal

StepKind = Literal["think", "act", "trial_sep"]


@dataclass
class Step:
    idx: int
    kind: StepKind
    text: str
    obs: str
