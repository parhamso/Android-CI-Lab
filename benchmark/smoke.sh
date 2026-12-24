#!/usr/bin/env bash
# Runs the benchmark's own tests, the app's unit tests, and the app's instrumented tests once on ApkSim. Fails if any test fails.
set -euo pipefail

benchmark=$(cd "$(dirname "$0")" && pwd)
folder=$(mktemp -d)
trap 'rm -rf "${folder:?}"' EXIT

for tests in lib defects report; do
  (cd "$benchmark/$tests" && python3 -m unittest)
done
(cd "$benchmark/.." && ./gradlew :app:testDebugUnitTest)
"$benchmark/build.sh" --working "$folder/builds"
python3 "$benchmark/lib/run.py" begin "$folder/run" --device apksim --build working --attempt 1 --builds "$folder/builds"
"$benchmark/devices/apksim.sh" "$folder/builds/working" "$folder/run"
python3 "$benchmark/lib/run.py" check "$folder/run"
