#!/usr/bin/env bash
# Full pipeline: build task packages from catalog -> validate (nop/oracle) -> mutation testing -> report.
set -euo pipefail
. .venv/bin/activate
python -m factory all --repo ./click --commit 8.5.1 --python "$(which python)"
echo "see evidence/validation_report.md"
