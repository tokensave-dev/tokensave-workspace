#!/usr/bin/env bash
set -euo pipefail
unset TOKENSAVE_STATE_DIR TOKENSAVE_FULL_RESOLVE
export PYTHONDONTWRITEBYTECODE=1
A="$PWD/storage-audit"
base=$(bash "$A/setup.sh")
echo "Isolated fixtures and measurements in $base"
mkdir "$base/results"
cp "$A"/*.py "$base/results/"
R="$base/results"
tokensave --version
sha256sum "$(command -v tokensave)"
python3 "$R/run.py" "$base" plugins benchmarks core |tee "$R/init.txt"
for n in plugins benchmarks core; do test -s "$base/$n/.tokensave/beta/tokensave.db"; done
for step in cycles query writes small; do
 python3 "$R/$step.py" "$base" plugins benchmarks core |tee "$R/$step.txt"
done
bash "$A/python.sh" "$base" |tee "$R/python.txt"
bash "$A/repeat.sh" |tee "$R/repeat.txt"
for step in model summary physical verify; do
 python3 "$R/$step.py" "$base" |tee "$R/$step.txt"
done
python3 "$A/drift.py" "$base" |tee "$R/drift.txt"
