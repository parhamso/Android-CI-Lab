#!/usr/bin/env bash
# Installs a build and runs its tests on an emulator that is already running.
#
#   emulator.sh BUILD OUT     BUILD holds app.apk and test.apk, and OUT was started with run.py begin
#   emulator.sh --snapshot-loaded LOG   succeeds if the emulator's log says that it loaded a snapshot
#
# ANDROID_SERIAL chooses the emulator, and EMULATOR_LOG is the file its output went to.
set -euo pipefail

snapshot_loaded() { [[ -f $1 ]] && grep -q "Successfully loaded snapshot" "$1"; }

if [[ ${1:-} == --snapshot-loaded ]]; then
  snapshot_loaded "$2"
  exit
fi

build=${1:?usage: emulator.sh BUILD OUT}
out=${2:?usage: emulator.sh BUILD OUT}
here=$(cd "$(dirname "$0")" && pwd)
package=com.parhamsoltani.androidcilab
: "${ANDROID_HOME:?}" "${ANDROID_SERIAL:?set ANDROID_SERIAL to the emulator to use}"
source "$here/../versions.env"

run() { python3 "$here/../lib/run.py" "$1" "$out" "${@:2}"; }
adb() { "$ANDROID_HOME/platform-tools/adb" "$@" < /dev/null; }
# macOS has no `timeout`
limit() { perl -e 'alarm shift; exec @ARGV' "$@"; }
fail() {
  run fail "$1"
  run finish
  exit 1
}

run mark device_start

# Defect runs share one emulator, and an app left from the run before would keep its data.
if grep -q '"kind": "defect"' "$out/state.json"; then
  adb uninstall "$package" > /dev/null 2>&1 || true
  adb uninstall "$package.test" > /dev/null 2>&1 || true
fi
for apk in app test; do
  adb install -t "$build/$apk.apk" >> "$out/install.txt" 2>&1 || fail "$apk.apk could not be installed"
done
run mark installation

limit 600 "$ANDROID_HOME/platform-tools/adb" shell am instrument -w -r \
  "$package.test/androidx.test.runner.AndroidJUnitRunner" < /dev/null > "$out/instrumentation.txt" 2>&1 || true
run tests "$out/instrumentation.txt"

# The total job time has ended. What follows is not timed.
property() { sed -n "s/^$1=//p" "$2" 2> /dev/null | tr -d '\r'; }
image=$(ls -d "$ANDROID_HOME"/system-images/android-37.0/google_atd/*/ | head -1)source.properties
api_level=$(adb shell getprop ro.build.version.sdk | tr -d '\r')
tools_revision=$(property Pkg.Revision "$ANDROID_HOME/platform-tools/source.properties")
image_revision=$(property Pkg.Revision "$image")
if [[ -e /dev/kvm ]]; then
  acceleration=$([[ -r /dev/kvm && -w /dev/kvm ]] && echo KVM || echo none)
else
  acceleration=$([[ $(uname) == Darwin ]] && echo Hypervisor.framework || echo none)
fi
run environment \
  "api_level=$api_level" \
  "emulator=$(property Pkg.Revision "$ANDROID_HOME/emulator/source.properties") ($(property Pkg.BuildId "$ANDROID_HOME/emulator/source.properties"))" \
  "system_image=google_atd $(property SystemImage.Abi "$image") revision $image_revision" \
  "platform_tools=$tools_revision" \
  "sdk_tools=$(property Pkg.Revision "$ANDROID_HOME/cmdline-tools/latest/source.properties")" \
  "emulator_action=${ACTION_EMULATOR#* }" \
  "acceleration=$acceleration"

[[ $api_level == "$API_LEVEL" ]] || run problem "the emulator runs API level $api_level, not $API_LEVEL"
[[ $image_revision == "$SYSTEM_IMAGE_REVISION" ]] || run problem "the system image is revision $image_revision, not $SYSTEM_IMAGE_REVISION"
[[ $tools_revision == "$PLATFORM_TOOLS_REVISION" ]] || run problem "platform-tools is $tools_revision, not $PLATFORM_TOOLS_REVISION"
[[ $acceleration != none ]] || run problem "the emulator had no hardware acceleration"

if grep -q '"cache": "warm"' "$out/state.json"; then
  snapshot_loaded "${EMULATOR_LOG:-}" || run problem "the emulator did not load its snapshot, so it was not a warm start"
elif grep -q '"cache": "cold"' "$out/state.json"; then
  ! snapshot_loaded "${EMULATOR_LOG:-}" || run problem "the emulator loaded a snapshot, so it was not a cold start"
fi
run finish
