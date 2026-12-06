#!/bin/bash
# Verifier. Reward: 0.0 if any regression test fails, else share of passing feature tests.
set -uo pipefail
REPO_DIR="${REPO_DIR:-/app}"
LOG_DIR="${LOG_DIR:-/logs/verifier}"
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BASE_COMMIT="$(cat "$TESTS_DIR/base_commit.txt")"
mkdir -p "$LOG_DIR"
echo 0.0 > "$LOG_DIR/reward.txt"
cd "$REPO_DIR" || exit 0

# Anti-tamper: restore the repository's own tests, drop anything the agent added under tests/.
git checkout -q "$BASE_COMMIT" -- tests && git clean -fdq -- tests
cp "$TESTS_DIR"/test_task_*.py tests/

export CTF_RESULTS="$LOG_DIR/results.json"
rm -f "$CTF_RESULTS"
PYTHONPATH="$TESTS_DIR:${PYTHONPATH:-}" python -m pytest -p pytest_report -q \
  -p no:cacheprovider --tb=short -o "addopts=-m 'not stress'" \
  --ignore=tests/test_utils/test_echo_via_pager.py tests > "$LOG_DIR/pytest.log" 2>&1

python "$TESTS_DIR/grade.py" --results "$CTF_RESULTS" \
  --f2p "$TESTS_DIR/fail_to_pass.json" --p2p "$TESTS_DIR/pass_to_pass.json" --out "$LOG_DIR"
exit 0
