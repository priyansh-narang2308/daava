#!/usr/bin/env bash
# One-command gate (DAAVA-004): every task must leave this green.
# Offline only: no SIE server, no network calls, no paid services.
# Live SIE tests (pytest -m live_local) are deliberately NOT run here.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
failed=0
summary=()

run() {  # run <label> <dir> <command...>
  local label="$1" dir="$2"; shift 2
  local out
  if out="$(cd "$ROOT/$dir" && "$@" 2>&1)"; then
    summary+=("PASS  $label: $(printf '%s\n' "$out" | tail -n 1)")
  else
    summary+=("FAIL  $label: $(printf '%s\n' "$out" | tail -n 1)")
    printf '%s\n' "----- $label output -----" "$out" "-------------------------" >&2
    failed=1
  fi
}

run "starter_kit tests" starter_kit uv run --quiet pytest -q -p no:cacheprovider
run "daava tests"       apps/daava  uv run --quiet pytest -q -p no:cacheprovider

if [[ -f "$ROOT/scripts/secret_scan.py" ]]; then
  run "secret scan" . python3 scripts/secret_scan.py
else
  summary+=("SKIP  secret scan: scripts/secret_scan.py not present yet (DAAVA-005)")
fi

printf '%s\n' "${summary[@]}"
if [[ $failed -ne 0 ]]; then
  echo "check.sh: FAILED"
  exit 1
fi
echo "check.sh: OK"
