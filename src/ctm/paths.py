"""Single source of truth for in-container file paths."""

import os

# Repository root inside the container (docker/run.sh mounts the repository here); override with CTM_ROOT.
WORKSPACE = os.environ.get("CTM_ROOT", "/workspace")
MODELS_DIR = f"{WORKSPACE}/models"

QWEN_7B = f"{MODELS_DIR}/Qwen2.5-7B-Instruct"
BGE_SMALL_EN = f"{MODELS_DIR}/bge-small-en-v1.5"

ALFWORLD_CONFIG = f"{WORKSPACE}/configs/base_config.yaml"
ALFWORLD_DATA = f"{WORKSPACE}/data/alfworld"
REACT_PROMPTS = f"{WORKSPACE}/configs/react_prompts/alfworld_3prompts.json"

TASKS_50 = f"{WORKSPACE}/data/tasks_50.json"
QWEN_3B = f"{MODELS_DIR}/Qwen2.5-3B-Instruct"

# ScienceWorld (portable JRE + --target install, both under /workspace/tools; nothing in the container layer)
SW_JAVA_HOME = f"{WORKSPACE}/tools/jre17"
SW_PYLIB = f"{WORKSPACE}/tools/sw_pylib"
SW_TASKS_60 = f"{WORKSPACE}/data/sw_tasks_60.json"
SW_FEWSHOT = f"{WORKSPACE}/configs/sw_fewshot.json"
GLM_9B = f"{MODELS_DIR}/glm-4-9b-chat-hf"
MODEL_ALIASES = {"qwen7b": QWEN_7B, "qwen3b": QWEN_3B, "glm9b": GLM_9B}
TC_DIR = f"{WORKSPACE}/tools/textcraft"
TC_PYLIB = f"{WORKSPACE}/tools/tc_pylib"
TC_TASKS_60 = f"{WORKSPACE}/data/tc_tasks_60.json"
TC_TRAIN = f"{WORKSPACE}/data/tc_train.json"
TC_FEWSHOT = f"{WORKSPACE}/configs/tc_fewshot.json"
TC_CEM_FEWSHOT = f"{WORKSPACE}/configs/tc_cem_fewshot.json"
