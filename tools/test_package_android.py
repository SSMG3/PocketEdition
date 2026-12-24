from pathlib import Path
import struct
import tempfile
import unittest

from package_android import ABIS, validate_library

TEST_ROOT = Path(__file__).resolve().parents[1] / "build"


def temporary_directory():
    TEST_ROOT.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(dir=TEST_ROOT)


def make_elf(abi, alignment=16384):
    elf_class, machine = ABIS[abi]
    data = bytearray(128)
    data[:6] = b"\x7fELF" + bytes((elf_class, 1))
    struct.pack_into("<HH", data, 16, 3, machine)
    if elf_class == 1:
        struct.pack_into("<I", data, 28, 64)
        struct.pack_into("<HH", data, 42, 32, 1)
        struct.pack_into("<I", data, 64, 1)
        struct.pack_into("<I", data, 92, alignment)
    else:
        struct.pack_into("<Q", data, 32, 64)
        struct.pack_into("<HH", data, 54, 56, 1)
        struct.pack_into("<I", data, 64, 1)
        struct.pack_into("<Q", data, 112, alignment)
    return data


class PackageTests(unittest.TestCase):
    def test_native_libraries(self):
        with temporary_directory() as temp:
            path = Path(temp) / "library.so"
            for abi in ABIS:
                path.write_bytes(make_elf(abi))
                validate_library(path, abi)
                path.write_bytes(make_elf(abi, 4096))
                with self.assertRaises(ValueError):
                    validate_library(path, abi)

    def test_wrong_abi(self):
        with temporary_directory() as temp:
            path = Path(temp) / "library.so"
            path.write_bytes(make_elf("armeabi-v7a"))
            with self.assertRaises(ValueError):
                validate_library(path, "arm64-v8a")


if __name__ == "__main__":
    unittest.main()
