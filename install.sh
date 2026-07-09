#!/usr/bin/env bash
# Sets up a local virtual environment and installs the project (with test
# dependencies) into it. Safe to re-run.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment in .venv ..."
    python3 -m venv .venv 2>/dev/null || python -m venv .venv
fi

if [ -f ".venv/Scripts/pip.exe" ]; then
    PIP=".venv/Scripts/pip.exe"
    ACTIVATE=".venv/Scripts/activate"
else
    PIP=".venv/bin/pip"
    ACTIVATE=".venv/bin/activate"
fi

"$PIP" install --upgrade pip
"$PIP" install -e ".[dev]"

echo ""
echo "Setup complete. Activate the environment with:"
echo "  source $ACTIVATE"
echo "Then run the tests with: pytest"
