#!/bin/sh
# Run SIE experiments against a self-hosted sie-server on this Mac (free). Start the server first:
#   ../../../.sie-local/bin/sie-server serve --host 127.0.0.1 -p 8090
cd "$(dirname "$0")"
SIE_BASE_URL=http://127.0.0.1:8090 exec ../../../.sie-local/bin/python sie_validation.py \
  --timeout 900 --skip "Qwen/Qwen3-Embedding-4B,Qwen/Qwen3-Reranker-4B" "$@"
