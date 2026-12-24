#!/usr/bin/env bash
# Builds the working app and one app per defect, and records build times and checksums.
#
#   build.sh OUT            build everything into the new folder OUT
#   build.sh --working OUT  build only the working app
#   build.sh --check OUT    check the APKs in OUT against their checksums
#
# Defects are patched into temporary copies, so the project itself is never changed.
set -euo pipefail

benchmark=$(cd "$(dirname "$0")" && pwd)
project=$(dirname "$benchmark")

if [[ ${1:-} == --check ]]; then
  cd "$2"
  exec shasum -a 256 --check --strict SHA256SUMS
fi

only_working=
if [[ ${1:-} == --working ]]; then
  only_working=yes
  shift
fi

out=${1:?usage: build.sh [--working | --check] OUT}
mkdir "$out"
out=$(cd "$out" && pwd)
copies=$(mktemp -d)
trap 'rm -rf "$copies"' EXIT

commit=$(git -C "$project" rev-parse HEAD)
[[ -z $(git -C "$project" status --porcelain -- app gradle '*.kts' gradle.properties) ]] || commit+=-modified

build() { # NAME [PATCH]
  local copy=$copies/$1 start end
  mkdir "$copy"
  (cd "$project" && git ls-files -z -- . ':!openspec' ':!benchmark' | xargs -0 tar -cf -) | tar -xf - -C "$copy"
  [[ ! -f $project/local.properties ]] || cp "$project/local.properties" "$copy"
  [[ -z ${2:-} ]] || (cd "$copy" && patch --quiet --strip=1 --fuzz=0 < "$2")

  start=$(python3 -c 'import time; print(time.time())')
  (cd "$copy" && ./gradlew --quiet :app:assembleDebug :app:assembleDebugAndroidTest)
  end=$(python3 -c 'import time; print(time.time())')

  mkdir "$out/$1"
  cp "$copy/app/build/outputs/apk/debug/app-debug.apk" "$out/$1/app.apk"
  cp "$copy/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk" "$out/$1/test.apk"
  python3 -c 'import sys; print(sys.argv[1], round(float(sys.argv[3]) - float(sys.argv[2]), 1))' \
    "$1" "$start" "$end" | tee -a "$copies/times"
}

build working
if [[ -z $only_working ]]; then
  for patch in "$benchmark"/defects/*.patch; do
    build "$(basename "$patch" .patch)" "$patch"
  done
fi

(cd "$out" && shasum -a 256 */*.apk > SHA256SUMS)
python3 - "$copies/times" "$out/SHA256SUMS" "$commit" > "$out/builds.json" <<'PYTHON'
import json, sys
times, sums, commit = sys.argv[1:]
builds = {name: {"build_seconds": float(seconds)} for name, seconds in map(str.split, open(times))}
for checksum, path in map(str.split, open(sums)):
    name, apk = path.split("/")
    builds[name][apk.replace(".apk", "_sha256")] = checksum
print(json.dumps({"commit": commit, "builds": builds}, indent=2))
PYTHON
