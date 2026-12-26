#!/usr/bin/env bash
set -euo pipefail

VERSION="27.1.12297006"
INSTALL_ROOT="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/pocketedition-android-ndk"
NDK_HOME="$INSTALL_ROOT/$VERSION"

if [[ -x "$NDK_HOME/ndk-build" ]]; then
  printf 'ANDROID_NDK_HOME=%s\n' "$NDK_HOME" >> "$GITHUB_ENV"
  exit 0
fi

mkdir -p "$INSTALL_ROOT"
TEMP_DIR="$(mktemp -d "$INSTALL_ROOT/download.XXXXXX")"
trap 'rm -rf "$TEMP_DIR"' EXIT
ARCHIVE="$TEMP_DIR/android-ndk-r27c-linux.zip"
curl --fail --location --retry 3 --silent --show-error \
  "https://dl.google.com/android/repository/android-ndk-r27c-linux.zip" \
  --output "$ARCHIVE"
unzip -q "$ARCHIVE" -d "$TEMP_DIR"
mkdir -p "$INSTALL_ROOT"
mv "$TEMP_DIR/android-ndk-r27c" "$NDK_HOME"
printf 'ANDROID_NDK_HOME=%s\n' "$NDK_HOME" >> "$GITHUB_ENV"
