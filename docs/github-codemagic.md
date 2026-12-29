# GitHub Actions and Codemagic

GitHub Actions runs on pushes to `main` and supports manual runs for both platforms, Android only or iOS only. Debug builds upload separate artifacts. Release builds publish the selected files together to a GitHub release after all selected builds succeed. Push releases are prereleases named `main-<commit SHA>`. Manual releases use the supplied tag or `v<manifest version>`.

## GitHub Actions

The workflows are in `.github/workflows/`. Android builds use GitHub-hosted Ubuntu runners and download Android NDK `27.1.12297006` into the runner's temporary directory. No self-hosted runner setup is required.

Add these repository Actions secrets for iOS builds:

- `CODEMAGIC_APP_ID`
- `CODEMAGIC_API_TOKEN`

For private Android signing, also add `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and optionally `ANDROID_KEY_PASSWORD`. If these signing secrets are absent, release builds use the public development key.

The release workflow uses the built-in `GITHUB_TOKEN` with `contents: write` permission to create a draft, upload the selected assets and publish it after uploads succeed. If an upload fails, inspect the draft before retrying. Existing releases are never deleted automatically.

## Codemagic

1. Connect the PocketEdition app in Codemagic to `https://github.com/SSMG3/PocketEdition`. For a private repository, grant Codemagic read access through its GitHub App connection or a read-only deploy key.
2. Select `codemagic.yaml` as the configuration file and save the setup. Confirm that `ios-debug` and `ios-release` are available. These workflows build unsigned iOS simulator products; they do not produce device IPAs.
3. Copy the application ID from the Codemagic app URL (the value after `/app/`, not the app name) and create an API token with permission to start and read builds.
4. Add `CODEMAGIC_APP_ID` and `CODEMAGIC_API_TOKEN` as GitHub repository Actions secrets. Do not put the API token in the YAML file.
5. Run the Debug Build workflow manually and select iOS to check the connection. If Codemagic returns HTTP 404, verify the app ID, API token access and that Codemagic points to this GitHub repository.

GitHub Actions starts Codemagic through its API and waits for the result. No repository webhook is required. Codemagic checks out the requested commit before building, and the archive is uploaded back to the GitHub Actions run. Sufficient Codemagic macOS build quota is required. Builds can also be started manually in Codemagic.

## Releases

Successful pushes to `main` publish prereleases tagged `main-<commit SHA>`. A manual release can select one or both platforms and provide a tag; if the tag is blank, the workflow uses `v<manifest version>`. The Android version code is 6006 plus the GitHub release workflow run number. Keep the same Android signing key across releases to allow updates.

When moving existing installations to this application ID, install the new package separately. Existing app-specific worlds require a separate transfer.

## Validation

Run the Debug Build workflow manually after adding the Codemagic secrets. Check both platform artifacts, then run a manual release with a new tag and verify the release assets. The release workflow needs the built-in `GITHUB_TOKEN` permission to write repository contents.
