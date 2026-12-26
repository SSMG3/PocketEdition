import argparse
import io
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

CODEMAGIC_API = "https://api.codemagic.io/api/v3"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
OUTPUT = Path("build/ci")


def request_json(url, method="GET", headers=None, data=None):
    headers = dict(headers or {})
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=90) as response:
        body = response.read()
        return json.loads(body) if body else {}


def release_metadata(event, sha, input_tag, run_number):
    version = ET.parse("handheld/project/android/AndroidManifest.xml").getroot().get(ANDROID_NS + "versionName")
    if not version or not re.fullmatch(r"[A-Za-z0-9._+-]+", version):
        raise ValueError("Invalid manifest version")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
        raise ValueError("Invalid commit SHA")
    if event == "push":
        tag = "main-" + sha
        version += "-main." + sha[:12]
    else:
        tag = input_tag or "v" + version
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", tag) or ".." in tag or tag.endswith((".", ".lock")):
        raise ValueError("Invalid release tag")
    number = int(run_number)
    if number < 1 or 6006 + number > 2100000000:
        raise ValueError("Invalid workflow run number")
    return {"version": version, "tag": tag, "code": str(6006 + number)}


def extract_ios_archive(payload, filename):
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if filename in archive.namelist():
            return archive.read(filename)
        matches = [name for name in archive.namelist() if Path(name).name == filename]
        if len(matches) == 1:
            return archive.read(matches[0])
    raise ValueError(f"Codemagic artifact does not contain {filename}")


def build_ios(mode):
    app_id = os.environ["CODEMAGIC_APP_ID"]
    token = os.environ["CODEMAGIC_API_TOKEN"]
    sha = os.environ["GITHUB_SHA"]
    ref = os.environ["GITHUB_REF"]
    if not re.fullmatch(r"[0-9a-fA-F]{40}", sha):
        raise ValueError("Invalid commit SHA")
    if ref.startswith("refs/heads/"):
        ref_arg = {"branch": ref.removeprefix("refs/heads/")}
    elif ref.startswith("refs/tags/"):
        ref_arg = {"tag": ref.removeprefix("refs/tags/")}
    else:
        raise ValueError("Codemagic requires a branch or tag")
    headers = {"x-auth-token": token, "Accept": "application/json"}
    try:
        result = request_json(
            f"{CODEMAGIC_API}/apps/{urllib.parse.quote(app_id, safe='')}/builds",
            "POST", headers,
            {"workflow_id": f"ios-{mode}", **ref_arg, "environment": {"variables": {"EXPECTED_COMMIT": sha}}},
        )
    except urllib.error.HTTPError as error:
        if error.code == 404:
            details = error.read().decode("utf-8", errors="replace").strip()
            if len(details) > 800:
                details = details[:800] + "..."
            detail_text = f" Codemagic response: {details}" if details else " The API response body was empty."
            raise RuntimeError(
                f"Codemagic returned 404 when starting workflow ios-{mode}. Check that the API token can access this app and that the "
                f"repository URL in Codemagic matches this repository. App ID sent: {app_id}. "
                f"Endpoint: {CODEMAGIC_API}/apps/{urllib.parse.quote(app_id, safe='')}/builds.{detail_text}"
            ) from None
        raise
    build_id = result["data"]["id"]
    print(f"Codemagic build: https://codemagic.io/app/{app_id}/build/{build_id}", flush=True)
    deadline = time.monotonic() + 7200
    while time.monotonic() < deadline:
        try:
            build = request_json(f"{CODEMAGIC_API}/builds/{build_id}", headers=headers)["data"]
        except urllib.error.HTTPError as error:
            if error.code not in (404, 429, 500, 502, 503, 504):
                raise
            time.sleep(20)
            continue
        status = build["status"]
        if status == "finished":
            break
        if status in ("failed", "canceled", "timeout", "skipped"):
            raise RuntimeError(f"Codemagic build ended with status {status}")
        time.sleep(20)
    else:
        raise TimeoutError("Timed out waiting for Codemagic")
    filename = "ios-debug-build.zip" if mode == "debug" else "ios-build.zip"
    artifacts = build.get("artifacts", [])
    matches = [a for a in artifacts if a.get("short_lived_download_url") and a.get("name", "").endswith(".zip")]
    if len(matches) != 1:
        raise RuntimeError("Expected one Codemagic ZIP artifact")
    try:
        with urllib.request.urlopen(matches[0]["short_lived_download_url"], timeout=180) as response:
            payload = response.read()
    except urllib.error.URLError:
        raise RuntimeError("Could not download the Codemagic artifact") from None
    OUTPUT.mkdir(parents=True, exist_ok=True)
    archive = payload if matches[0]["name"] == filename else extract_ios_archive(payload, filename)
    (OUTPUT / filename).write_bytes(archive)


def publish_release(tag, version, files, prerelease):
    files = [Path(path) for path in files]
    for path in files:
        if not path.is_file():
            raise FileNotFoundError(path)
    server = os.environ["GITHUB_SERVER_URL"].rstrip("/")
    repo = os.environ["GITHUB_REPOSITORY"]
    sha = os.environ["GITHUB_SHA"]
    headers = {"Authorization": "token " + os.environ["FORGEJO_RELEASE_TOKEN"], "Accept": "application/json"}
    base = f"{server}/api/v1/repos/{repo}/releases"
    body = (
        "Archival build of Minecraft Pocket Edition.\n\n"
        "Android includes a signed APK for armeabi-v7a and arm64-v8a. "
        "iOS contains an unsigned simulator build.\n\n"
        "Unless a private signing key is configured, the APK uses the public development key.\n\n"
        f"Commit: {sha}\nRun: {server}/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    )
    release = request_json(base, "POST", headers, {
        "tag_name": tag, "target_commitish": sha, "name": f"MCPE {version}",
        "body": body, "draft": True, "prerelease": prerelease,
    })
    release_id = release["id"]
    for path in files:
        boundary = "PocketEditionUploadBoundary"
        filename = urllib.parse.quote(path.name, safe="")
        prefix = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"attachment\"; "
            f"filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
        ).encode()
        payload = prefix + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        url = f"{base}/{release_id}/assets?name={filename}"
        request = urllib.request.Request(url, data=payload, method="POST",
            headers={**headers, "Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(request, timeout=300) as response:
            response.read()
    request_json(f"{base}/{release_id}", "PATCH", headers, {"draft": False})
    print(f"Published release {tag}")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("metadata")
    ios = commands.add_parser("ios")
    ios.add_argument("mode", choices=("debug", "release"))
    release = commands.add_parser("release")
    release.add_argument("--tag", required=True)
    release.add_argument("--version", required=True)
    release.add_argument("files", nargs="+")
    args = parser.parse_args()
    if args.command == "metadata":
        values = release_metadata(os.environ["GITHUB_EVENT_NAME"], os.environ["GITHUB_SHA"],
                                  os.environ.get("INPUT_TAG", ""), os.environ["GITHUB_RUN_NUMBER"])
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            for key, value in values.items():
                output.write(f"{key}={value}\n")
    elif args.command == "ios":
        build_ios(args.mode)
    else:
        publish_release(args.tag, args.version, args.files, os.environ["GITHUB_EVENT_NAME"] == "push")


if __name__ == "__main__":
    main()
