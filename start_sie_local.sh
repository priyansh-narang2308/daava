#!/bin/sh
# Start the self-hosted SIE server for experiments. Eviction off; models kept in .sie-local/hf-cache (never touches ~/.cache/huggingface).
# First run on a fresh clone: creates .sie-local with sie-server 0.11.1 (Python 3.12, via uv) and lets models download once.
cd "$(dirname "$0")"
if [ ! -x .sie-local/bin/sie-server ]; then
  echo "First run: installing sie-server 0.11.1 into .sie-local (needs uv and Python 3.12)..."
  uv venv --python 3.12 .sie-local && uv pip install --python .sie-local/bin/python "sie-server==0.11.1" || exit 1
fi
# Offline once models are cached; online on the first run so they can download.
if [ -z "$HF_HUB_OFFLINE" ]; then
  if ls -d .sie-local/hf-cache/models--* .sie-local/hf-cache/hub/models--* >/dev/null 2>&1; then HF_HUB_OFFLINE=1; else HF_HUB_OFFLINE=0; fi
fi
SIE_DISK_CACHE_ENABLED=false HF_HUB_OFFLINE="$HF_HUB_OFFLINE" SIE_EXTRA_MODELS="${SIE_EXTRA_MODELS:-fastino/gliguard-LLMGuardrails-300M}" HF_HOME="$PWD/.sie-local/hf-cache" exec .sie-local/bin/sie-server serve --host 127.0.0.1 -p 8090 --local-cache "$PWD/.sie-local/hf-cache"
