#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$ROOT/handheld/project/iosproj/minecraftpe.xcodeproj"
MODE="${1:-debug}"

case "$MODE" in
  debug) CONFIGURATION=Debug ;;
  release) CONFIGURATION=Release ;;
  *) echo "usage: $0 {debug|release}" >&2; exit 1 ;;
esac

if [[ ! -d "$PROJECT" ]]; then
  echo "error: missing Xcode project: $PROJECT" >&2
  exit 1
fi

if ! command -v xcodebuild >/dev/null 2>&1; then
  echo "error: xcodebuild is required" >&2
  exit 1
fi

case "$(uname -m)" in
  arm64) SIM_ARCH=arm64 ;;
  x86_64) SIM_ARCH=x86_64 ;;
  *) echo "error: unsupported simulator host architecture" >&2; exit 1 ;;
esac

BUILD_IOS="$ROOT/build/ios"
mkdir -p "$BUILD_IOS/Build/Products" "$BUILD_IOS/Build/Intermediates.noindex"

exec xcodebuild \
  -project "$PROJECT" \
  -target minecraftpe \
  -configuration "$CONFIGURATION" \
  -sdk iphonesimulator \
  OBJROOT="$BUILD_IOS/Build/Intermediates.noindex" \
  SYMROOT="$BUILD_IOS/Build/Products" \
  IPHONEOS_DEPLOYMENT_TARGET=15.0 \
  ARCHS="$SIM_ARCH" \
  ONLY_ACTIVE_ARCH=NO \
  GCC_VERSION=com.apple.compilers.llvm.clang.1_0 \
  GCC_TREAT_WARNINGS_AS_ERRORS=NO \
  DEBUG_INFORMATION_FORMAT=dwarf-with-dsym \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY="" \
  build
