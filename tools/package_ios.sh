#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODE="${1:-debug}"

case "$MODE" in
  debug) CONFIGURATION=Debug; ARCHIVE=ios-debug-build.zip ;;
  release) CONFIGURATION=Release; ARCHIVE=ios-build.zip ;;
  *) echo "usage: $0 {debug|release}" >&2; exit 1 ;;
esac

cd "$ROOT"
bash build_ios.sh "$MODE"
PRODUCTS="build/ios/Build/Products/$CONFIGURATION-iphonesimulator"
test -d "$PRODUCTS/minecraftpe.app"
mkdir -p build/ci
ditto -c -k --sequesterRsrc "$PRODUCTS" "build/ci/$ARCHIVE"
