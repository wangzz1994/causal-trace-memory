"""Download the agent and embedding models from the Hugging Face Hub into models/ (inside the container:
/workspace/models). Set HF_ENDPOINT to use a mirror and HF_TOKEN if your account needs one; nothing else is configured.

  python scripts/download_models.py            # Qwen2.5-7B-Instruct, Qwen2.5-3B-Instruct, bge-small-en-v1.5
  python scripts/download_models.py --glm      # also GLM-4-9B-chat-hf (only for the GLM-4-9B rows)
"""
import sys
from pathlib import Path

from huggingface_hub import snapshot_download

MODELS = Path(__file__).resolve().parent.parent / "models"
REPOS = {"Qwen2.5-7B-Instruct": "Qwen/Qwen2.5-7B-Instruct", "Qwen2.5-3B-Instruct": "Qwen/Qwen2.5-3B-Instruct",
         "bge-small-en-v1.5": "BAAI/bge-small-en-v1.5"}
if "--glm" in sys.argv:
    REPOS["glm-4-9b-chat-hf"] = "THUDM/glm-4-9b-chat-hf"
for name, repo in REPOS.items():
    print("downloading", repo)
    snapshot_download(repo_id=repo, local_dir=str(MODELS / name), allow_patterns=["*.json", "*.safetensors", "*.txt",
                                                                                     "*.model", "*.py", "*.tiktoken"])
print("models in", MODELS)
