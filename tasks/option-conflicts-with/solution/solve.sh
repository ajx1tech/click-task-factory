#!/bin/bash
# Reference solution: applies the oracle patch to the repository at the base commit.
set -euo pipefail
cd "${REPO_DIR:-/app}"
git apply "$(cd "$(dirname "$0")" && pwd)/solution.patch"
