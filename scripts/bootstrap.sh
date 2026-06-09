#!/usr/bin/env bash
# Bootstrap the in-tree OSS source dependencies (git submodules).
#
# langgraph is consumed from source (external/langgraph) so you can read, modify,
# and contribute upstream. This script initializes it (and optionally langchain).
#
# Usage:
#   scripts/bootstrap.sh            # init langgraph submodule (default)
#   scripts/bootstrap.sh --langchain  # also add langchain (large monorepo)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Initializing git submodules (langgraph)..."
git submodule update --init --depth 1 external/langgraph

if [[ "${1:-}" == "--langchain" ]]; then
  if [[ ! -d external/langchain ]]; then
    echo "==> Adding langchain submodule (this is a large repo)..."
    git submodule add --depth 1 https://github.com/langchain-ai/langchain.git external/langchain
    echo "    Then uncomment the langchain-core mapping in apps/api/pyproject.toml [tool.uv.sources]."
  else
    git submodule update --init --depth 1 external/langchain
  fi
fi

echo "==> Done. Next:  cd apps/api && uv sync --extra dev"
