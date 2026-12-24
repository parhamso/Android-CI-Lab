#!/usr/bin/env bash
# Runs the app's unit tests, then its instrumented tests once on ApkSim. Fails if any test fails.
set -euo pipefail

benchmark=$(cd "$(dirname "$0")" && pwd)
folder=$(mktemp -d)
trap 'rm -rf "${folder:?}"' EXIT

(cd "$benchmark/.." && ./gradlew :app:testDebugUnitTest)
"$benchmark/build.sh" --working "$folder/builds"
python3 "$benchmark/lib/run.py" begin "$folder/run" --device apksim --build working --attempt 1 --builds "$folder/builds"
"$benchmark/devices/apksim.sh" "$folder/builds/working" "$folder/run"
python3 "$benchmark/lib/run.py" check "$folder/run"
