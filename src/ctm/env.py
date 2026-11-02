import os
import re
import yaml

from .paths import ALFWORLD_CONFIG, ALFWORLD_DATA as ALFWORLD_DATA_PATH

os.environ.setdefault("ALFWORLD_DATA", ALFWORLD_DATA_PATH)

from alfworld.agents.environment import get_environment  # noqa: E402


_TASK_RE = re.compile(r"Your task is to:\s*(.+)", re.IGNORECASE)

# ALFWorld 0.4.2 renamed the place action; the ReAct few-shot uses the old grammar.
# Translate at the env boundary in both directions so the model sees few-shot wording.
_PUT_IN_ON = re.compile(r"^put (.+?) in/on (.+)$")
_MOVE_TO = re.compile(r"^move (.+?) to (.+)$")
_MOVE_FEEDBACK = re.compile(r"^You move the (.+?) to the (.+?)\.$")


def to_env_action(action: str) -> str:
    m = _PUT_IN_ON.match(action)
    return f"move {m.group(1)} to {m.group(2)}" if m else action


def to_model_action(command: str) -> str:
    m = _MOVE_TO.match(command)
    return f"put {m.group(1)} in/on {m.group(2)}" if m else command


def to_model_obs(obs: str) -> str:
    m = _MOVE_FEEDBACK.match(obs.strip())
    return f"You put the {m.group(1)} in/on the {m.group(2)}." if m else obs


class AlfredTW:
    """Thin wrapper. One builder loads the game list once; reset(gamefile) seeks to a specific game."""

    def __init__(self, config_path: str = ALFWORLD_CONFIG,
                 split: str = "eval_in_distribution"):
        with open(config_path) as f:
            cfg = yaml.safe_load(f)
        self.cfg = cfg
        EnvCls = get_environment(cfg["env"]["type"])
        self.builder = EnvCls(cfg, train_eval=split)
        self._game_files = list(self.builder.game_files)
        self.env = None
        self.last_action_env = None
        self.last_obs_raw = None

    @property
    def gamefiles(self):
        return list(self._game_files)

    def reset_to(self, gamefile: str):
        """Reset to a specific game by swapping the builder's queue to that single file.

        Returns (header, task, admissible). header matches the ReAct few-shot format:
        '<room description>\nYour task is to: <task>'. The '-= Welcome =-' preamble is stripped.
        """
        # textworld.gym bakes game_files into a new env_id at init_env time, so we
        # must rebuild the gym env for each new target game.
        self.builder.game_files = [gamefile]
        self.env = self.builder.init_env(batch_size=1)
        obs, info = self.env.reset()
        obs0 = obs[0]
        m = _TASK_RE.search(obs0)
        task = m.group(1).strip() if m else ""
        # Keep only lines from "You are in the middle of a room" onward.
        lines = obs0.splitlines()
        start = 0
        for i, line in enumerate(lines):
            if line.startswith("You are in the middle of a room"):
                start = i
                break
        header = "\n".join(l for l in lines[start:] if l.strip())
        return header, task, [to_model_action(c) for c in info["admissible_commands"][0]]

    def step(self, action: str):
        """Takes a few-shot-grammar action; returns the few-shot-grammar obs.
        The command actually sent and the raw env obs are kept in last_action_env / last_obs_raw."""
        self.last_action_env = to_env_action(action)
        obs, scores, dones, infos = self.env.step([self.last_action_env])
        self.last_obs_raw = obs[0]
        done = bool(dones[0])
        won = bool(infos.get("won", [False])[0]) if "won" in infos else False
        adm = infos["admissible_commands"][0] if "admissible_commands" in infos else []
        return to_model_obs(self.last_obs_raw), done, won, [to_model_action(c) for c in adm]
