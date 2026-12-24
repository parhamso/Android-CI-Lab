#!/usr/bin/env bash
# Replaces the Android command-line tools on a GitHub runner with the pinned version.
#
# The runner's own tools are too old for API level "37.0". They create a virtual device for "android-0",
# which starts but never comes online. The emulator action keeps whatever tools it finds.
set -euo pipefail

source "$(dirname "$0")/../versions.env"
[[ ${GITHUB_ACTIONS:-} == true ]] || { echo "This replaces a part of the Android SDK, so it only runs on GitHub"; exit 1; }

folder=$(mktemp -d)
trap 'rm -rf "${folder:?}"' EXIT
curl --fail --silent --show-error --retry 3 --output "$folder/tools.zip" \
  "https://dl.google.com/android/repository/$SDK_TOOLS_FILE"
echo "$SDK_TOOLS_SHA1  $folder/tools.zip" | shasum --check
unzip -q "$folder/tools.zip" -d "$folder"
rm -rf "${ANDROID_HOME:?}/cmdline-tools"
mkdir "$ANDROID_HOME/cmdline-tools"
mv "$folder/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
