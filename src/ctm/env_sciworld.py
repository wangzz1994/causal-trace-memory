"""ScienceWorld wrapper with the same interface as AlfredTW (reset_to / step / last_action_env / last_obs_raw).

A game id is 'sw:<task name>:<variation>'. Every reset_to() reloads the same variation, so the initial
state is identical across trials. Success = score 100 (ScienceWorld's completion); score -100 = failed.
"""
from __future__ import annotations

import os
import sys

from .paths import SW_JAVA_HOME, SW_PYLIB

os.environ.setdefault("JAVA_HOME", SW_JAVA_HOME)
os.environ["PATH"] = f"{os.environ['JAVA_HOME']}/bin:" + os.environ.get("PATH", "")
if SW_PYLIB not in sys.path:
    sys.path.insert(0, SW_PYLIB)

from scienceworld import ScienceWorldEnv  # noqa: E402

import difflib  # noqa: E402


class ActionAligner:
    """Map an action that is not in the valid list to the closest valid action (bge-small cosine, string
    similarity as fallback). Below the threshold the action is passed through unchanged."""

    # Verb heads of ScienceWorld's action templates, longest first (e.g. "look at" before "look").
    HEADS = ["connect", "disconnect", "activate", "deactivate", "close", "open", "dunk", "eat", "flush",
             "focus on", "go to", "look around", "look at", "look in", "mix", "move", "pick up", "pour",
             "put down", "read", "use", "wait1", "wait", "inventory"]

    def __init__(self, model_path: str, threshold: float = 0.85, focus_threshold: float = 0.95,
                 str_threshold: float = 0.9, device: str = "cpu"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_path, device=device)
        self.threshold, self.focus_threshold, self.str_threshold = threshold, focus_threshold, str_threshold
        self.cache = {}

    @classmethod
    def head(cls, a: str):
        return next((h for h in cls.HEADS if a == h or a.startswith(h + " ")), None)

    def _emb(self, texts):
        new = [t for t in texts if t not in self.cache]
        if new:
            for t, e in zip(new, self.model.encode(new, batch_size=256, normalize_embeddings=True)):
                self.cache[t] = e
        return [self.cache[t] for t in texts]

    def align(self, action: str, valid: list) -> dict:
        if not valid or action in valid:
            return {"raw": action, "mapped": action, "raw_valid": action in valid, "sim": 1.0, "method": "exact"}
        import numpy as np
        h = self.head(action)
        cands = [v for v in valid if self.head(v) == h] if h else []
        keep = {"raw": action, "mapped": action, "raw_valid": False, "sim": 0.0, "method": "none"}
        if not cands:  # unknown verb or no valid action with this verb: never cross verbs
            return keep
        thr = self.focus_threshold if h == "focus on" else self.threshold  # a wrong focus ends the task
        q = self._emb([action])[0]
        sims = np.stack(self._emb(cands)) @ q
        i = int(sims.argmax())
        keep["sim"] = float(sims[i])
        if sims[i] >= thr:
            return {"raw": action, "mapped": cands[i], "raw_valid": False, "sim": float(sims[i]), "method": "bge"}
        best = max(cands, key=lambda v: difflib.SequenceMatcher(None, action, v).ratio())
        r = difflib.SequenceMatcher(None, action, best).ratio()
        if r >= max(self.str_threshold, thr):
            return {"raw": action, "mapped": best, "raw_valid": False, "sim": float(r), "method": "string"}
        return keep


def parse_game(game: str):
    _, task, var = game.split(":")
    return task, int(var)


class SciWorld:
    def __init__(self, step_limit: int = 10_000, aligner: "ActionAligner" = None):
        self.env = ScienceWorldEnv("", envStepLimit=step_limit)
        self.aligner = aligner
        self.valid = []
        self.last_align = None
        self.last_action_env = None
        self.last_obs_raw = None
        self.last_score = 0

    def reset_to(self, game: str):
        task, var = parse_game(game)
        self.env.load(task, var)
        obs, info = self.env.reset()
        desc = info["taskDesc"].replace("Task Description:", "").strip()
        task_text = desc[len("Your task is to"):].strip(" :") if desc.startswith("Your task is to") else desc
        header = f"{obs.strip()}\nYour task is to: {task_text}"
        self.last_score = info["score"]
        # Each reset lists objects in a different order and may name look-alike objects differently in the
        # valid-action strings; the world is the same. Compare sorted observation lines + action count.
        self.state_signature = (tuple(sorted(header.splitlines())), len(info["valid"]))
        self.valid = list(info["valid"])
        return header, task_text, list(info["valid"])

    def step(self, action: str):
        self.last_action_env = action
        valid_before = self.valid
        obs, reward, done, info = self.env.step(action)
        if self.aligner is not None:
            # Align only when the env could not parse the raw action (a parse failure leaves the state unchanged).
            self.last_align = {"raw": action, "mapped": action, "raw_valid": True, "sim": 1.0, "method": "accepted"}
            if obs.startswith("No known action matches"):
                self.last_align = self.aligner.align(action, valid_before)
                self.last_align["raw_valid"] = False
                if self.last_align["mapped"] != action:
                    self.last_action_env = self.last_align["mapped"]
                    obs, reward, done, info = self.env.step(self.last_action_env)
        self.valid = list(info["valid"])
        self.last_obs_raw = obs
        self.last_score = info["score"]
        won = info["score"] >= 100
        return obs.strip(), bool(done or won or info["score"] < 0), won, list(info["valid"])

    def close(self):
        self.env.close()
