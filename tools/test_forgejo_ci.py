import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from forgejo_ci import build_ios, extract_ios_archive, release_metadata


class ForgejoCITests(unittest.TestCase):
    def test_push_metadata(self):
        sha = "a" * 40
        result = release_metadata("push", sha, "", "12")
        self.assertEqual(result["tag"], "main-" + sha)
        self.assertTrue(result["version"].endswith("-main." + sha[:12]))
        self.assertEqual(result["code"], "6018")

    def test_manual_metadata(self):
        sha = "b" * 40
        self.assertEqual(release_metadata("workflow_dispatch", sha, "v-test", "1")["tag"], "v-test")
        with self.assertRaises(ValueError):
            release_metadata("workflow_dispatch", sha, "../bad", "1")
        with self.assertRaises(ValueError):
            release_metadata("workflow_dispatch", sha, "v-test", "0")

    def test_codemagic_archive(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            archive.writestr("build/ci/ios-build.zip", b"archive")
        self.assertEqual(extract_ios_archive(payload.getvalue(), "ios-build.zip"), b"archive")
        with self.assertRaises(ValueError):
            extract_ios_archive(payload.getvalue(), "missing.zip")

    def test_codemagic_build_uses_requested_commit(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            archive.writestr("build/ci/ios-build.zip", b"archive")
        environment = {
            "CODEMAGIC_APP_ID": "app",
            "CODEMAGIC_API_TOKEN": "token",
            "GITHUB_SHA": "a" * 40,
            "GITHUB_REF": "refs/heads/main",
        }
        result = {"data": {"status": "finished", "artifacts": [
            {"name": "artifacts.zip", "short_lived_download_url": "https://example.test/file"}
        ]}}
        test_root = Path(__file__).resolve().parents[1] / "build"
        test_root.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=test_root) as temp, patch.dict(os.environ, environment), \
                patch("forgejo_ci.OUTPUT", Path(temp)), \
                patch("forgejo_ci.request_json", side_effect=[{"data": {"id": "build"}}, result]) as request, \
                patch("forgejo_ci.urllib.request.urlopen", return_value=io.BytesIO(payload.getvalue())):
            build_ios("release")
            self.assertEqual((Path(temp) / "ios-build.zip").read_bytes(), b"archive")
            self.assertEqual(request.call_args_list[0].args[3]["environment"]["variables"]["EXPECTED_COMMIT"], "a" * 40)


if __name__ == "__main__":
    unittest.main()
