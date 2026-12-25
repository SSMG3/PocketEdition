import argparse
import base64
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "handheld/project/android"
ANDROID = "http://schemas.android.com/apk/res/android"
ABIS = {"armeabi-v7a": (1, 40), "arm64-v8a": (2, 183)}
ET.register_namespace("android", ANDROID)


def run(args, env=None):
    subprocess.run([str(arg) for arg in args], check=True, env=env)


def executable(directory, name):
    path = directory / (name + (".exe" if os.name == "nt" else ""))
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def java_tool(name):
    home = os.environ.get("JAVA_HOME")
    if home:
        return executable(Path(home) / "bin", name)
    tool = shutil.which(name)
    if not tool:
        raise FileNotFoundError(name)
    return tool


def validate_library(path, abi):
    with path.open("rb") as stream:
        header = stream.read(64)
        elf_class, machine = ABIS[abi]
        if len(header) < 64 or header[:4] != b"\x7fELF" or header[4] != elf_class or header[5] != 1:
            raise ValueError(f"Invalid ELF library for {abi}: {path}")
        if struct.unpack_from("<HH", header, 16) != (3, machine):
            raise ValueError(f"Incorrect ELF type or machine for {abi}: {path}")
        if elf_class == 1:
            offset = struct.unpack_from("<I", header, 28)[0]
            size, count = struct.unpack_from("<HH", header, 42)
            alignment_offset, alignment_format = 28, "<I"
        else:
            offset = struct.unpack_from("<Q", header, 32)[0]
            size, count = struct.unpack_from("<HH", header, 54)
            alignment_offset, alignment_format = 48, "<Q"
        loads = 0
        for index in range(count):
            stream.seek(offset + index * size)
            entry = stream.read(size)
            if len(entry) < alignment_offset + struct.calcsize(alignment_format):
                raise ValueError(f"Invalid ELF program header: {path}")
            if struct.unpack_from("<I", entry)[0] == 1:
                loads += 1
                alignment = struct.unpack_from(alignment_format, entry, alignment_offset)[0]
                if alignment < 16384:
                    raise ValueError(f"ELF load segment lacks 16 KB alignment: {path}")
        if not loads:
            raise ValueError(f"ELF library has no load segments: {path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("debug", "release"))
    parser.add_argument("--libs", type=Path, default=PROJECT / "libs")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ["ANDROID_HOME"])
    tools = sdk / "build-tools/36.0.0"
    android_jar = sdk / "platforms/android-37.0/android.jar"
    if not android_jar.is_file():
        raise FileNotFoundError(android_jar)
    aapt2 = executable(tools, "aapt2")
    zipalign = executable(tools, "zipalign")
    java = java_tool("java")
    javac = java_tool("javac")
    for abi in ABIS:
        validate_library(args.libs / abi / "libminecraftpe.so", abi)
    out = args.output_dir or ROOT / "build/android" / args.mode
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="package-", dir=out) as temp:
        work = Path(temp)
        generated = work / "generated"
        classes = work / "classes"
        dex = work / "dex"
        for directory in (generated, classes, dex):
            directory.mkdir()
        manifest = ET.parse(PROJECT / "AndroidManifest.xml")
        root = manifest.getroot()
        for env_name, attribute in (("ANDROID_VERSION_CODE", "versionCode"), ("ANDROID_VERSION_NAME", "versionName")):
            if os.environ.get(env_name):
                root.set(f"{{{ANDROID}}}{attribute}", os.environ[env_name])
        if args.mode == "debug":
            root.find("application").set(f"{{{ANDROID}}}debuggable", "true")
        manifest_path = work / "AndroidManifest.xml"
        manifest.write(manifest_path, encoding="utf-8", xml_declaration=True)
        compiled = work / "resources.zip"
        base = work / "base.apk"
        run([aapt2, "compile", "--dir", PROJECT / "res", "-o", compiled])
        run([aapt2, "link", "-o", base, "-I", android_jar, "--manifest", manifest_path,
             "--java", generated, "-A", PROJECT / "assets", compiled])
        source = PROJECT / "src"
        run([javac, "-source", "8", "-target", "8", "-bootclasspath", android_jar,
             "-encoding", "UTF-8", "-sourcepath", source, "-d", classes,
             generated / "com/mojang/minecraftpe/old/R.java",
             source / "com/mojang/minecraftpe/old/MainActivity.java",
             source / "com/mojang/minecraftpe/old/MainMenuOptionsActivity.java",
             source / "com/mojang/minecraftpe/old/GameModeButton.java",
             source / "com/mojang/android/EditTextAscii.java",
             source / "com/mojang/android/preferences/SliderPreference.java"])
        classes_jar = work / "classes.jar"
        with zipfile.ZipFile(classes_jar, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(classes.rglob("*.class")):
                archive.write(file, file.relative_to(classes).as_posix())
        run([java, "-cp", tools / "lib/d8.jar", "com.android.tools.r8.D8",
             "--min-api", "21", "--lib", android_jar, "--output", dex, classes_jar])
        if not (dex / "classes.dex").is_file():
            raise ValueError("D8 did not produce classes.dex")
        unsigned = work / "unsigned.apk"
        with zipfile.ZipFile(base) as resources, zipfile.ZipFile(unsigned, "w") as archive:
            for entry in resources.infolist():
                archive.writestr(entry, resources.read(entry))
            for file in sorted(dex.glob("*.dex")):
                archive.write(file, file.name, compress_type=zipfile.ZIP_DEFLATED)
            for abi in ABIS:
                archive.write(args.libs / abi / "libminecraftpe.so",
                              f"lib/{abi}/libminecraftpe.so", compress_type=zipfile.ZIP_STORED)
        aligned = work / "aligned.apk"
        run([zipalign, "-P", "16", "-f", "4", unsigned, aligned])
        env = os.environ.copy()
        if env.get("ANDROID_KEYSTORE_BASE64"):
            keystore = work / "signing.p12"
            keystore.write_bytes(base64.b64decode(env["ANDROID_KEYSTORE_BASE64"], validate=True))
        else:
            keystore = Path(env.get("ANDROID_KEYSTORE", ROOT / "tools/keys/development.p12"))
        if env.get("ANDROID_KEYSTORE_BASE64") and not env.get("ANDROID_KEYSTORE_PASSWORD"):
            raise ValueError("ANDROID_KEYSTORE_PASSWORD is required for a supplied keystore")
        env["ANDROID_KEYSTORE_PASSWORD"] = env.get("ANDROID_KEYSTORE_PASSWORD") or "androiddev"
        env["ANDROID_KEY_PASSWORD"] = env.get("ANDROID_KEY_PASSWORD") or env["ANDROID_KEYSTORE_PASSWORD"]
        alias = env.get("ANDROID_KEY_ALIAS") or "androiddev"
        apk = out / f"minecraftpe-{args.mode}.apk"
        run([java, "-jar", tools / "lib/apksigner.jar", "sign", "--ks", keystore,
             "--ks-key-alias", alias, "--ks-pass", "env:ANDROID_KEYSTORE_PASSWORD",
             "--key-pass", "env:ANDROID_KEY_PASSWORD", "--out", apk, aligned], env)
        run([java, "-jar", tools / "lib/apksigner.jar", "verify", "--verbose", apk])
        run([zipalign, "-c", "-P", "16", "4", apk])
    print(f"APK: {apk}")


if __name__ == "__main__":
    main()
