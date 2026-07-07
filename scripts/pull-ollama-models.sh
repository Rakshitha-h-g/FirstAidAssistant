#!/usr/bin/env bash
# Retry Ollama model downloads on slow or unstable networks.
# Uses single-stream download (OLLAMA_REGISTRY_MAXSTREAMS=1) to avoid TLS timeouts.

set -euo pipefail

export OLLAMA_EXPERIMENT="${OLLAMA_EXPERIMENT:-client2}"
export OLLAMA_REGISTRY_MAXSTREAMS="${OLLAMA_REGISTRY_MAXSTREAMS:-1}"

OLLAMA="${OLLAMA_BIN:-/opt/homebrew/bin/ollama}"
MODELS=("nomic-embed-text" "llama3.2:1b")

if [[ $# -gt 0 ]]; then
  MODELS=("$@")
fi

echo "Using single-stream downloads (OLLAMA_REGISTRY_MAXSTREAMS=1)"
echo "Models: ${MODELS[*]}"
echo ""

for model in "${MODELS[@]}"; do
  attempt=1
  max_attempts=20

  while (( attempt <= max_attempts )); do
    echo "=== Pulling ${model} (attempt ${attempt}/${max_attempts}) ==="
    if "$OLLAMA" pull "$model"; then
      echo "✓ ${model} ready"
      break
    fi

    echo "Download interrupted — retrying in 5s..."
    sleep 5
    (( attempt++ )) || true
  done

  if (( attempt > max_attempts )); then
    echo "✗ Failed to pull ${model} after ${max_attempts} attempts"
    exit 1
  fi
done

echo ""
echo "Installed models:"
"$OLLAMA" list
