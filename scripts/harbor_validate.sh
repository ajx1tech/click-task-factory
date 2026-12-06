#!/usr/bin/env bash
# Official validation: Harbor 0.25.x + Docker. Runs the nop (expect 0.0) and oracle (expect 1.0) checks.
# Usage: scripts/harbor_validate.sh [tasks_dir]
set -uo pipefail
TASKS="${1:-tasks}"; OUT="${OUT:-harbor_out}"; mkdir -p "$OUT"
docker info >/dev/null 2>&1 || { echo "Docker is not running"; exit 2; }
harbor --version
for t in "$TASKS"/*/; do
  id="$(basename "$t")"
  for agent in nop oracle; do
    echo "== $id [$agent]"
    harbor run -p "$t" -a "$agent" -k 1 -o "$OUT/$id-$agent" --no-delete -y 2>&1 | tail -5
  done
done
echo "Rewards (expect nop=0.0, oracle=1.0):"
grep -r --include=result.json -H '"reward"' "$OUT" | sed 's/^/  /' || true
