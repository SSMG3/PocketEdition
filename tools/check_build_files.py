from functools import lru_cache
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
JNI = ROOT / "handheld/project/android/jni"
RAK = ROOT / "handheld/project/lib_projects/raknet/jni"
errors = []


@lru_cache(maxsize=None)
def directory_entries(path):
    return {entry.name for entry in path.iterdir()}


def check_case(path):
    current = Path(path.anchor)
    for part in path.parts[1:]:
        if part == "..":
            current = current.parent
        elif part != ".":
            if not current.is_dir() or part not in directory_entries(current):
                return False
            current = current / part
    return current.is_file()


text = (JNI / "Android.mk").read_text(encoding="utf-8")
match = re.search(r"^LOCAL_SRC_FILES\s*:=\s*(.*?(?<!\\))\n", text, re.MULTILINE | re.DOTALL)
if not match:
    errors.append("Cannot locate Android LOCAL_SRC_FILES")
else:
    sources = match.group(1).replace("\\\n", " ").split()
    if not sources:
        errors.append("Android source list is empty")
    for source in sources:
        if not check_case(JNI / source):
            errors.append(f"Missing or incorrectly cased Android source: {source}")

rak_text = (RAK / "Android.mk").read_text(encoding="utf-8")
prefix = re.search(r"^MY_PREFIX\s*:=\s*\$\(LOCAL_PATH\)/([^\n]+?)/\s*$", rak_text, re.MULTILINE)
if not prefix:
    errors.append("Cannot locate RakNet source directory")
else:
    directory = RAK / prefix.group(1)
    if not directory.is_dir() or directory.name not in {p.name for p in RAK.iterdir()}:
        errors.append(f"Missing or incorrectly cased RakNet directory: {directory}")
    elif not (directory / "BitStream.cpp").is_file() or not list(directory.glob("*.cpp")):
        errors.append("RakNet source list is empty or incomplete")
    if f"={prefix.group(1)}/%)" not in rak_text.replace(" ", ""):
        errors.append("RakNet source substitution does not match the directory")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("Android source paths and RakNet module validated")
