#!/bin/sh
# Start the self-hosted SIE server for experiments. Eviction off; models kept in .sie-local/hf-cache (never touches ~/.cache/huggingface).
cd "$(dirname "$0")"
SIE_DISK_CACHE_ENABLED=false HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" SIE_EXTRA_MODELS="${SIE_EXTRA_MODELS:-fastino/gliguard-LLMGuardrails-300M}" HF_HOME="$PWD/.sie-local/hf-cache" exec .sie-local/bin/sie-server serve --host 127.0.0.1 -p 8090 --local-cache "$PWD/.sie-local/hf-cache"
