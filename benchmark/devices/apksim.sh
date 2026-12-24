#!/usr/bin/env bash
# Runs a build's tests on ApkSim, in its Linux image.
#
#   apksim.sh BUILD OUT              pull the image and start without translated classes
#   apksim.sh BUILD OUT CACHE        load the image and the translated classes from CACHE
#   apksim.sh --prepare BUILD CACHE  fill the new folder CACHE by running the tests of BUILD
#
# BUILD holds app.apk and test.apk, and OUT was started with run.py begin. A timed run is followed by
# two untimed ones that compare ApkSim's simulated clock with the real one.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
source "$here/../versions.env"
pinned=$APKSIM_IMAGE@$APKSIM_DIGEST
# An image loaded from a file has no digest to refer to it by, so it needs a tag.
cached=apksim-benchmark:$APKSIM_VERSION

absolute() { (cd "$1" && pwd); }
checksum() { shasum -a 256 "$1" | cut -d ' ' -f 1; }
now() { python3 -c 'import time; print(time.time())'; }

volume=
scratch=
cleanup() {
  [[ -z $volume ]] || docker volume rm --force "$volume" > /dev/null
  [[ -z $scratch ]] || rm -rf "${scratch:?}"
}
trap cleanup EXIT
# Docker fills a new volume with what the image has in that folder: ApkSim's own files, but no classes
# of any app. Mounting an empty folder instead would hide those files and slow ApkSim down.
new_class_cache() { volume=$(docker volume create); classes=$volume; }

run_tests() { # IMAGE FOLDER [APKSIM_OPTION...]
  mkdir -p "$2"
  docker run --rm --network none \
    -v "$build:/work:ro" -v "$(absolute "$2"):/out" -v "$classes:/opt/apksim/work/cache" \
    --entrypoint sh "$1" -c '
      date +%s.%N > /out/launched
      python3 /opt/apksim/scripts/instrument.py app.apk test.apk \
        --shards 1 --test-timeout 300 --xml /out/tests.xml -- "$@" > /out/log.txt 2>&1
      status=$?
      chmod -R a+rwX /out
      exit $status' sh "${@:3}"
}

if [[ ${1:-} == --prepare ]]; then
  build=$(absolute "$2")
  mkdir "$3"
  cache=$(absolute "$3")
  mkdir "$cache/classes"
  scratch=$(mktemp -d)
  docker pull --quiet "$pinned"
  new_class_cache
  # The build may have a defect, so a failed test is fine as long as the tests ran.
  run_tests "$pinned" "$scratch" || true
  [[ -s $scratch/tests.xml ]] || { cat "$scratch/log.txt"; exit 1; }
  docker run --rm --network none -v "$classes:/from:ro" -v "$cache/classes:/to" --entrypoint sh "$pinned" \
    -c 'cp -a /from/. /to && chmod -R a+rwX /to'
  docker tag "$pinned" "$cached"
  docker save "$cached" --output "$cache/image.tar"
  docker image inspect --format '{{.Id}}' "$cached" > "$cache/image-id"
  echo "$APKSIM_DIGEST" > "$cache/digest"
  checksum "$build/app.apk" > "$cache/filled-by"
  exit
fi

build=$(absolute "${1:?usage: apksim.sh BUILD OUT [CACHE]}")
out=$(absolute "${2:?usage: apksim.sh BUILD OUT [CACHE]}")
state() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$out/state.json" "$1"; }
run() { python3 "$here/../lib/run.py" "$1" "$out" "${@:2}"; }
fail() {
  run fail "$1"
  run finish
  exit 1
}
# A run without the right cache is a result to report, not an error of this script.
wrong_cache() {
  run problem "the warm cache $1"
  run finish
  exit
}

if grep -q '"cache": "warm"' "$out/state.json"; then
  cache=${3:-}
  for file in image.tar image-id digest filled-by classes/classes; do
    [[ -e $cache/$file ]] || wrong_cache "is missing (no $file)"
  done
  [[ $(cat "$cache/digest") == "$APKSIM_DIGEST" ]] || wrong_cache "has another version of ApkSim"
  [[ $(cat "$cache/filled-by") != "$(checksum "$build/app.apk")" ]] || wrong_cache "was filled by the measured app"
  docker load --quiet --input "$cache/image.tar" > /dev/null || fail "the image could not be loaded"
  image=$cached
  [[ $(docker image inspect --format '{{.Id}}' "$image") == "$(cat "$cache/image-id")" ]] || fail "the loaded image is not the cached one"
  classes=$(absolute "$cache/classes")
else
  if grep -q '"cache": "cold"' "$out/state.json" && docker image inspect "$pinned" > /dev/null 2>&1; then
    run problem "the image was already on this machine, so it was not a cold start"
  fi
  docker pull --quiet "$pinned" > /dev/null || fail "the image could not be pulled"
  image=$pinned
  new_class_cache
fi
run mark setup

run_tests "$image" "$out/tests" || true
[[ -s $out/tests/tests.xml ]] || fail "ApkSim wrote no test results"
run mark launched --at "$(cat "$out/tests/launched")"
run tests "$out/tests/tests.xml"

# The total job time has ended. What follows is not timed.
run environment "api_level=$API_LEVEL" "apksim=$APKSIM_VERSION ($APKSIM_DIGEST)" \
  "docker=$(docker version --format '{{.Server.Version}}')"

if [[ $(state kind) == timed ]]; then
  # The first run after the timed one may still gain from its classes, so take turns going first.
  if (($(state round) % 2)); then order=(simulated real); else order=(real simulated); fi
  for clock in "${order[@]}"; do
    options=()
    [[ $clock == simulated ]] || options=(--realtime-clock)
    start=$(now)
    run_tests "$image" "$out/clock-$clock" ${options[@]+"${options[@]}"} || true
    echo "$start $(now)" > "$out/clock-$clock/span"
  done
  python3 "$here/../lib/clock.py" "$out" "${order[0]}" || echo "The clock comparison was not recorded"
fi
run finish
