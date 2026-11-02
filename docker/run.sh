#!/usr/bin/env bash
# Start the experiment container with this repository mounted at /workspace (all code and job lists use that path).
# Usage (from the repository root):  CTM_IMAGE=<image> bash docker/run.sh
# The image needs Python 3.11, PyTorch 2.4.1 (CUDA 12.1) and requirements.txt; see README.md ("Environment").
set -euo pipefail

IMAGE="${CTM_IMAGE:-ctm-release:latest}"
NAME="${CTM_NAME:-ctm}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"

docker run -d --name "$NAME" \
  --gpus all \
  --shm-size=16g \
  -v "$REPO":/workspace \
  -w /workspace \
  -e HF_HOME=/workspace/cache/hf \
  -e TMPDIR=/workspace/tmp \
  -e ALFWORLD_DATA=/workspace/data/alfworld \
  "$IMAGE" \
  sleep infinity

# A few ALFWorld code paths read from /root/.cache/alfworld directly.
docker exec "$NAME" bash -c 'mkdir -p /root/.cache /workspace/tmp /workspace/results /workspace/logs; [ -e /root/.cache/alfworld ] || ln -s /workspace/data/alfworld /root/.cache/alfworld'
docker exec "$NAME" python -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
echo "container $NAME ready; run commands with: docker exec -w /workspace $NAME <command>"
