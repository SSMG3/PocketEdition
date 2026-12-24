#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
ANDROID_PROJECT="$ROOT/handheld/project/android"
MODE="${1:-debug}"

case "$MODE" in
  debug) NDK_DEBUG=1; APP_OPTIM=debug ;;
  release) NDK_DEBUG=0; APP_OPTIM=release ;;
  *) echo "usage: $0 {debug|release}" >&2; exit 1 ;;
esac

if [[ ! -f "$ANDROID_PROJECT/jni/Android.mk" || ! -f "$ANDROID_PROJECT/jni/Application.mk" ]]; then
  echo "error: missing Android makefiles in $ANDROID_PROJECT/jni" >&2
  exit 1
fi

if [[ -z "${ANDROID_NDK_HOME:-}" || ! -x "$ANDROID_NDK_HOME/ndk-build" ]]; then
  echo "error: set ANDROID_NDK_HOME to an NDK r10e installation" >&2
  exit 1
fi

export NDK_MODULE_PATH="$ROOT/handheld/project/lib_projects${NDK_MODULE_PATH:+:$NDK_MODULE_PATH}"
NPROC="${BUILD_JOBS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"

"$ANDROID_NDK_HOME/ndk-build" \
  NDK_PROJECT_PATH="$ANDROID_PROJECT" \
  NDK_DEBUG="$NDK_DEBUG" \
  APP_OPTIM="$APP_OPTIM" \
  -j"$NPROC" \
  V="${VERBOSE_BUILD:-0}"

if [[ ! -f "$ANDROID_PROJECT/libs/armeabi-v7a/libminecraftpe.so" ]]; then
  echo "error: expected Android shared library was not produced" >&2
  exit 1
fi

echo "Android $MODE build completed"
