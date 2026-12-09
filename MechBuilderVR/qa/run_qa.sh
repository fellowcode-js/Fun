#!/usr/bin/env bash
# Runs the QA bot (every Qa* test) and prints the scorecard. Needs the same Gradle setup as a normal build.
# Usage: qa/run_qa.sh [extra gradle args, e.g. -I mirrors.gradle]
set -u
cd "$(dirname "$0")/.."
rm -rf app/build/qa
./gradlew "$@" testDebugUnitTest --tests '*Qa*' -i > app/build/qa-run.log 2>&1
tests_green=1; grep -q 'BUILD SUCCESSFUL' app/build/qa-run.log || tests_green=0
grep -E 'QA-FINDING' app/build/qa-run.log | sort -u | cut -c1-220
QA_TESTS_GREEN=$tests_green python3 qa/score.py --json app/build/qa/scorecard.json
