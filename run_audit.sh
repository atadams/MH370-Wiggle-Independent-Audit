#!/usr/bin/env bash
# Run the audit against the pinned historical binary and repository.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
PY="${AUDIT_PYTHON:-python3}"
export AUDIT_REPO="${AUDIT_REPO:-$(cd .. && pwd)/MH370x-Camera-Shake}"
export AUDIT_OUT="${AUDIT_OUT:-$PWD/reproduced}"
: "${AUDIT_BEE:?Set AUDIT_BEE to the original BEE.dylib; see docs/REPRODUCE.md}"
export AUDIT_BEE
mkdir -p "$AUDIT_OUT"
# Normalize paths before subprocesses.
export AUDIT_REPO="$(cd "$AUDIT_REPO" && pwd)"
export AUDIT_OUT="$(cd "$AUDIT_OUT" && pwd)"
export AUDIT_BEE="$(cd "$(dirname "$AUDIT_BEE")" && pwd)/$(basename "$AUDIT_BEE")"

"$PY" scripts/verify_inputs.py
clang -arch x86_64 -O2 scripts/adobe_runner.c scripts/wiggle_block.s -o scripts/adobe_runner

"$PY" scripts/independent_numeric_audit.py | tee "$AUDIT_OUT/numeric_log.txt"
"$PY" scripts/independent_motion.py
"$PY" "$AUDIT_REPO/tools/measure_shake.py" --out "$AUDIT_OUT/remeasured.csv" | tee "$AUDIT_OUT/measurement_log.txt"
AUDIT_VERSION=2014 AUDIT_NULL_COUNT=16 "$PY" scripts/independent_search.py | tee "$AUDIT_OUT/independent_search_2014_log.txt"
AUDIT_VERSION=2026 AUDIT_NULL_COUNT=0 "$PY" scripts/independent_search.py | tee "$AUDIT_OUT/independent_search_2026_log.txt"
"$PY" scripts/independent_fit.py | tee "$AUDIT_OUT/independent_fit_log.txt"
"$PY" "$AUDIT_REPO/tools/fit_wiggle.py" --measured "$AUDIT_OUT/remeasured.csv" --out "$AUDIT_OUT/fit_results.json" | tee "$AUDIT_OUT/fit_log.txt"
if [[ "${AUDIT_FULL_SEARCH:-0}" == "1" ]]; then
    "$PY" "$AUDIT_REPO/tools/search_wiggle.py" --seeds 1-200 --workers 8 --measured "$AUDIT_OUT/remeasured.csv" --out "$AUDIT_OUT/repo_full_search.csv" | tee "$AUDIT_OUT/repo_full_search_log.txt"
fi
