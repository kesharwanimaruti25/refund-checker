#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT/tui"
if [ ! -d node_modules ]; then
  echo "Installing TUI dependencies (first run)..."
  npm install
fi
exec npx tsx src/index.tsx
