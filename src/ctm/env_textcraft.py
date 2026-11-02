"""TextCraft (ADaPT, Prasad et al. 2023; AgentGym version vendored in /workspace/tools/textcraft) with the AlfredTW
interface: reset_to(game) -> (header, task, admissible), step(action) -> (obs, done, won, admissible).

Games are "tc:<data_idx>". The task files (data/tc_*.json) store each game's goal and crafting-command list, and
reset_to replays exactly that list, so runs are reproducible regardless of PYTHONHASHSEED (the upstream generator
orders recipes via set iteration; data/tc_*.json were generated with PYTHONHASHSEED=0).
"""
from __future__ import annotations

import json
import math
import re
import sys
from typing import Dict, List, Optional

from .paths import TC_DIR, TC_PYLIB, TC_TASKS_60, TC_TRAIN

for _p in (TC_DIR, TC_PYLIB):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from agentenv_textcraft import CraftingTree, TextCraftEnv  # noqa: E402
from agentenv_textcraft.utils import item_id_to_str  # noqa: E402

RECIPES_DIR = f"{TC_DIR}/agentenv_textcraft/"
_TREE = None


def crafting_tree() -> CraftingTree:
    global _TREE
    if _TREE is None:
        _TREE = CraftingTree(minecraft_dir=RECIPES_DIR)
    return _TREE


def load_games(*paths) -> Dict[str, dict]:
    games = {}
    for p in paths:
        for t in json.load(open(p)):
            games[t["gamefile"]] = t
    return games


class TextCraft:
    def __init__(self, task_files=()):
        self.tree = crafting_tree()
        self.env = TextCraftEnv(self.tree, None, None)
        import os
        self.games = load_games(*[p for p in (list(task_files) + [TC_TASKS_60, TC_TRAIN]) if os.path.exists(p)])
        self.last_action_env = None
        self.last_obs_raw = None
        self.state_signature = None

    def reset_to(self, game: str):
        g = self.games.get(game)
        if g is not None:
            obs, _ = self.env.reset(commands=g["commands"], goal=g["goal"])
        else:
            obs, _ = self.env.reset(data_idx=int(game.split(":")[1]))
        task = f"craft {item_id_to_str(self.env.goal)}"
        self.state_signature = (self.env.commands, self.env.goal, tuple(sorted(self.env.inventory.items())))
        return obs.strip(), task, []

    def step(self, action: str):
        self.last_action_env = action
        obs, reward, terminated, _, _ = self.env.step(action)
        self.last_obs_raw = obs
        won = reward == 1
        return obs.strip(), bool(terminated or won), won, []

    def close(self):
        pass


# ---------------- expert solver (gold sequences, few-shot, FakeLLM tests) ----------------
_RECIPE_LINE = re.compile(r"^craft (\d+) (.+?) using (.+)$")


def parse_commands(commands: str) -> List[dict]:
    out = []
    for line in commands.splitlines():
        m = _RECIPE_LINE.match(line.strip())
        if m:
            ins = []
            for part in m.group(3).split(","):
                n, name = part.strip().split(" ", 1)
                ins.append((int(n), name))
            out.append({"n": int(m.group(1)), "out": m.group(2), "ins": ins, "line": line.strip()})
    return out


def expert_plan(commands: str, goal: str, tree: Optional[CraftingTree] = None) -> List[str]:
    """Shortest-ish action list that crafts `goal` (item id) using the listed recipes; raises if impossible."""
    tree = tree or crafting_tree()
    recipes = parse_commands(commands)
    by_out = {}
    for r in recipes:
        by_out.setdefault("minecraft:" + r["out"].replace(" ", "_"), []).append(r)
    inv: Dict[str, int] = {}
    plan: List[str] = []

    def gettable(item_id):
        return not tree.is_craftable(item_id) and tree.is_valid_item(item_id) and not tree.is_tag(item_id)

    def resolve(name: str, depth: int) -> str:
        """Concrete item id for a recipe input (tags -> a member that is gettable or craftable from the list)."""
        iid = "minecraft:" + name.replace(" ", "_")
        if not tree.is_tag(iid):
            return iid
        members = sorted(tree.get_items_with_tags(iid))
        for m in members:  # prefer something we can make from the listed recipes, then something gettable
            if m in by_out:
                return m
        for m in members:
            if gettable(m):
                return m
        raise ValueError(f"cannot resolve tag {name}")

    def need(item_id: str, n: int, depth: int = 0):
        if depth > 8:
            raise ValueError("recursion too deep")
        have = inv.get(item_id, 0)
        if have >= n:
            return
        short = n - have
        if item_id in by_out:
            r = by_out[item_id][0]
            times = math.ceil(short / r["n"])
            ins = [(c, resolve(name, depth)) for c, name in r["ins"]]
            for c, iid in ins:
                need(iid, c * times, depth + 1)
            for _ in range(times):
                for c, iid in ins:
                    inv[iid] -= c
                inv[item_id] = inv.get(item_id, 0) + r["n"]
                plan.append(f"craft {r['n']} {item_id_to_str(item_id)} using "
                            + ", ".join(f"{c} {item_id_to_str(iid)}" for c, iid in ins))
        elif gettable(item_id):
            plan.append(f"get {short} {item_id_to_str(item_id)}")
            inv[item_id] = inv.get(item_id, 0) + short
        else:
            raise ValueError(f"no recipe listed and not gettable: {item_id}")

    need(goal, 1)
    return plan
