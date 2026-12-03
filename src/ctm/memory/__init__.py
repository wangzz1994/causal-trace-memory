from .base import BaseMemory
from .full import FullContext
from .sliding import SlidingWindow
from .sliding_cause import SlidingWindowCause
from .masking import ObservationMasking
from .summary import RecursiveSummary
from .ctm_lite import CTMLite, FullContextLedger
from .reflexion import Reflexion, ReflexionGrounded

REGISTRY = {
    "full": FullContext,
    "sliding": SlidingWindow,
    "masking": ObservationMasking,
    "summary": RecursiveSummary,
    "ctm": CTMLite,
    "reflexion": Reflexion,
    "reflexion_grounded": ReflexionGrounded,
}

