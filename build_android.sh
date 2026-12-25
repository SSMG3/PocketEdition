#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$ROOT/handheld/project/android"
MODE="${1:-debug}"

case "$MODE" in
  debug) NDK_DEBUG=1; APP_OPTIM=debug ;;
  release) NDK_DEBUG=0; APP_OPTIM=release ;;
  *) echo "usage: $0 {debug|release}" >&2; exit 1 ;;
esac

if [[ -z "${ANDROID_NDK_HOME:-}" || ! -x "$ANDROID_NDK_HOME/ndk-build" ]]; then
  echo "error: ANDROID_NDK_HOME must point to an installed NDK 27.1.12297006 (ndk-build was not found)" >&2
  echo "For Forgejo CI, configure the self-hosted runner to use the pocketedition-android:ci Docker image described in docs/forgejo-codemagic.md." >&2
  exit 1
fi

export NDK_MODULE_PATH="$ROOT/handheld/project/lib_projects${NDK_MODULE_PATH:+:$NDK_MODULE_PATH}"
OUT="$ROOT/build/android/$MODE"
NPROC="${BUILD_JOBS:-$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)}"
mkdir -p "$OUT"

"$ANDROID_NDK_HOME/ndk-build" \
  NDK_PROJECT_PATH="$PROJECT" \
  NDK_OUT="$OUT/obj" \
  NDK_LIBS_OUT="$OUT/libs" \
  NDK_DEBUG="$NDK_DEBUG" \
  APP_OPTIM="$APP_OPTIM" \
  -j"$NPROC" \
  V="${VERBOSE_BUILD:-0}"

for abi in armeabi-v7a arm64-v8a; do
  if [[ ! -f "$OUT/libs/$abi/libminecraftpe.so" ]]; then
    echo "error: missing native library for $abi" >&2
    exit 1
  fi
done

python3 "$ROOT/tools/package_android.py" "$MODE" --libs "$OUT/libs"
