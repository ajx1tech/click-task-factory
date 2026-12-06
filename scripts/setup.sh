#!/usr/bin/env bash
# One-time setup: clone the starter repo at the pinned release, create a venv, install deps.
set -euo pipefail
[ -d click ] || git clone https://github.com/pallets/click.git click
git -C click checkout --quiet 8.5.1            # cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
python3 -m venv .venv && . .venv/bin/activate
pip install -q -e ./click pytest
pip install -q "harbor==0.25.*" || echo "harbor install failed: needed only for scripts/harbor_validate.sh"
echo "ready. next: scripts/run_all.sh"
