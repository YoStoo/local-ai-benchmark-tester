#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1; then
  PYTHON=python
else
  echo "Python 3.10+ is required. Install it from https://www.python.org/downloads/"
  exit 1
fi

if [[ ! -d .venv ]]; then
  echo "Creating a local virtual environment in .venv ..."
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -e . >/dev/null

if [[ "${1:-}" == "--demo" ]]; then
  echo "Running demo benchmark (no GPU required)..."
  python -m local_ai_bench --demo "${@:2}"
else
  echo "Running live benchmark against a local OpenAI-compatible server..."
  python -m local_ai_bench "$@"
fi

echo
echo "Open report.html in your browser, or read BENCHMARK_RESULTS.md."
