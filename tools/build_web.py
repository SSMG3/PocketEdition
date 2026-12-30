#!/usr/bin/env python3
"""Build the browser version with the project's Android source manifest."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANDROID_MK = ROOT / "handheld/project/android/jni/Android.mk"
RAKNET_DIR = ROOT / "handheld/project/lib_projects/raknet/jni/RaknetSources"
OUTPUT = ROOT / "build/web"


def get_game_sources() -> list[Path]:
    text = ANDROID_MK.read_text(encoding="utf-8")
    match = re.search(r"LOCAL_SRC_FILES\s*:=([\s\S]*?)\n\s*LOCAL_CFLAGS", text)
    if not match:
        raise RuntimeError(f"Could not read the source list from {ANDROID_MK}")
    block = re.sub(r"\\\r?\n", " ", match.group(1))
    entries = re.findall(r"\.\./\.\./\.\./src/[^\s]+\.cpp", block)
    sources = []
    for entry in entries:
        path = (ANDROID_MK.parent / entry).resolve()
        if path.name in {"main_android.cpp", "SoundSystemSL.cpp"}:
            continue
        sources.append(path)
    if not sources:
        raise RuntimeError("The Android source manifest did not contain game sources")
    sources.extend(sorted(RAKNET_DIR.glob("*.cpp")))
    sources.append(ROOT / "handheld/src/main_web.cpp")
    return sources


def main() -> int:
    compiler = shutil.which("em++")
    if compiler is None:
        print("em++ was not found. Install and activate the Emscripten SDK first.", file=sys.stderr)
        return 2

    OUTPUT.mkdir(parents=True, exist_ok=True)
    args = [
        compiler,
        "-O2",
        "-std=gnu++11",
        "-DNO_EGL",
        "-DNO_NETWORK",
        "-DWEB",
        "-Ihandheld/src",
        "-Ihandheld/src/raknet",
        "-Ihandheld/project/lib_projects/raknet/jni/RaknetSources",
        "-sUSE_LIBPNG=1",
        "-sLEGACY_GL_EMULATION=1",
        "-sGL_FFP_ONLY=1",
        "-sGL_UNSAFE_OPTS=0",
        "-sMIN_WEBGL_VERSION=1",
        "-sMAX_WEBGL_VERSION=2",
        "-sALLOW_MEMORY_GROWTH=1",
        "-sINITIAL_MEMORY=268435456",
        "-sMAXIMUM_MEMORY=2147483648",
        "-sSTACK_SIZE=4194304",
        "-sFORCE_FILESYSTEM=1",
        "-sNO_EXIT_RUNTIME=1",
        "-sMODULARIZE=1",
        "-sEXPORT_NAME=createPocketEdition",
        "-lidbfs.js",
        "--preload-file",
        "handheld/data/images@/data/images",
        "--preload-file",
        "handheld/data/lang@/data/lang",
        "-o",
        str(OUTPUT / "pocketedition.js"),
    ]
    args.extend(str(source) for source in get_game_sources())
    if os.name == "nt" and compiler.lower().endswith((".bat", ".cmd")):
        response_file = OUTPUT / "em++.rsp"
        response_args = [arg.replace("\\", "/") for arg in args[1:]]
        response_file.write_text(subprocess.list2cmdline(response_args), encoding="utf-8")
        try:
            command = subprocess.list2cmdline([compiler, f"@{response_file}"])
            subprocess.run(command, cwd=ROOT, check=True, shell=True)
        finally:
            response_file.unlink(missing_ok=True)
    else:
        subprocess.run(args, cwd=ROOT, check=True)
    shutil.copy2(ROOT / "handheld/web/index.html", OUTPUT / "index.html")
    shutil.copy2(ROOT / "handheld/web/.nojekyll", OUTPUT / ".nojekyll")
    shutil.copy2(ROOT / "handheld/project/android/res/drawable-xhdpi/icon.png", OUTPUT / "favicon.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
