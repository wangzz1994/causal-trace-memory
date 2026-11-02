import os
os.environ.setdefault("ALFWORLD_DATA", "/workspace/data/alfworld")

import yaml
from alfworld.agents.environment import get_environment

with open("/workspace/configs/base_config.yaml") as f:
    config = yaml.safe_load(f)

EnvCls = get_environment(config["env"]["type"])  # AlfredTWEnv
env_builder = EnvCls(config, train_eval="eval_in_distribution")
env = env_builder.init_env(batch_size=1)
obs, info = env.reset()

print("=== obs[0] ===")
print(obs[0][:800])
print()
print("=== admissible commands (first 10) ===")
for cmd in info["admissible_commands"][0][:10]:
    print(" -", cmd)
print()
print("=== keys in info ===", sorted(info.keys()))
print("num_games:", env_builder.num_games)
