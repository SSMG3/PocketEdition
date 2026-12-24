import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")


@unittest.skipUnless(os.name == "posix" and BASH, "Requires POSIX and Bash")
class BuildScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="build test ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("build_android.sh", "build_ios.sh"):
            shutil.copy(ROOT / name, self.root / name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "arguments"
        self.env = os.environ.copy()
        self.env.update(PATH=str(self.bin) + os.pathsep + self.env["PATH"],
                        MOCK_LOG=str(self.log), BUILD_JOBS="2")
        self.env.pop("ANDROID_NDK_HOME", None)
        self.env.pop("NDK_MODULE_PATH", None)

    def executable(self, path, body):
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def run_script(self, name, mode):
        return subprocess.run([BASH, str(self.root / name), mode], env=self.env,
                              capture_output=True, text=True, cwd=self.root)

    def android_fixture(self):
        jni = self.root / "handheld/project/android/jni"
        jni.mkdir(parents=True)
        tools = self.root / "tools"
        tools.mkdir()
        (tools / "package_android.py").write_text("import sys\nassert '--libs' in sys.argv\n")
        for name in ("Android.mk", "Application.mk"):
            (jni / name).touch()
        ndk = self.root / "ndk"
        ndk.mkdir()
        self.env["ANDROID_NDK_HOME"] = str(ndk)
        self.executable(ndk / "ndk-build", '''printf '%s\\n' "$@" > "$MOCK_LOG"
if [ "${MOCK_PRODUCE:-0}" = 1 ]; then
  for arg in "$@"; do
    case "$arg" in NDK_LIBS_OUT=*) libs=${arg#*=} ;; esac
  done
  for abi in armeabi-v7a arm64-v8a; do
    mkdir -p "$libs/$abi"
    touch "$libs/$abi/libminecraftpe.so"
  done
fi
''')

    def test_android_modes(self):
        self.android_fixture()
        self.env["MOCK_PRODUCE"] = "1"
        for mode, debug in (("debug", "1"), ("release", "0")):
            result = self.run_script("build_android.sh", mode)
            self.assertEqual(result.returncode, 0, result.stderr)
            args = self.log.read_text().splitlines()
            self.assertIn("NDK_DEBUG=" + debug, args)
            self.assertIn("APP_OPTIM=" + mode, args)
            self.assertIn("-j2", args)

    def test_android_missing_output_fails(self):
        self.android_fixture()
        result = self.run_script("build_android.sh", "debug")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing native library", result.stderr)

    def test_invalid_modes_and_missing_ndk(self):
        for name in ("build_android.sh", "build_ios.sh"):
            self.assertNotEqual(self.run_script(name, "invalid").returncode, 0)
        self.android_fixture()
        self.env.pop("ANDROID_NDK_HOME")
        self.assertNotEqual(self.run_script("build_android.sh", "debug").returncode, 0)

    def test_ios_arguments(self):
        (self.root / "handheld/project/iosproj/minecraftpe.xcodeproj").mkdir(parents=True)
        self.executable(self.bin / "uname", "echo arm64\n")
        self.executable(self.bin / "xcodebuild", '''printf '%s\\n' "$@" > "$MOCK_LOG"
''')
        for mode in ("debug", "release"):
            result = self.run_script("build_ios.sh", mode)
            self.assertEqual(result.returncode, 0, result.stderr)
            args = self.log.read_text().splitlines()
            self.assertIn(mode.capitalize(), args)
            self.assertIn("ARCHS=arm64", args)
            self.assertIn("iphonesimulator", args)
            self.assertIn("CODE_SIGNING_ALLOWED=NO", args)


if __name__ == "__main__":
    unittest.main()
