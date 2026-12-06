#!/usr/bin/env bash
# Demo script for the walkthrough video (run after scripts/setup.sh).
set -euo pipefail; . .venv/bin/activate
echo "### 1. Pinned starting repo"; git -C click log -1 --format='%H %d'
echo "### 2. Run the factory (build + nop/oracle + mutation)"; python -m factory all --repo ./click --python "$(which python)"
echo "### 3. One package"; find tasks/group-aliases -type f | sort; cat tasks/group-aliases/task.toml
echo "### 4. Evidence"; cat evidence/validation_report.md
