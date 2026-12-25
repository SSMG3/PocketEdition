# Forgejo and Codemagic

The Forgejo workflows run on pushes to `main` and support manual runs for both platforms, Android only or iOS only. Debug builds upload separate artifacts. Release builds publish the selected files together to a Forgejo release after all selected builds succeed. Push releases are prereleases named `main-<commit SHA>`. Manual releases use the supplied tag or `v<manifest version>`.

To point an existing local clone at Forgejo, run the following after the repository has been created and migrated.

```bash
git remote set-url origin https://git.ssmg4.indevs.in/SSMG4/PocketEdition.git
```

## Forgejo runner

1. Enable Actions for `SSMG4/PocketEdition` in the repository settings.
2. Register a Linux AMD64 Forgejo Runner with access to the repository. The workflows use the label `self-hosted`.
3. Configure the label to use the Android build image. Build the image on the runner's Docker host with the command below.

```bash
docker build --platform linux/amd64 -f tools/ci/android.Dockerfile -t pocketedition-android:ci tools/ci
```

For a Docker runner, configure the label as `self-hosted:docker://pocketedition-android:ci`; the workflows request the `self-hosted` label. Ensure the runner uses the Docker daemon where the image was built and set `container.force_pull` to `false` for the local image. Then restart the runner so the label configuration takes effect. If your runner requires a registry, push the image to your registry and use its full name in the label. For a host runner, install the same toolchain on the host and set `ANDROID_NDK_HOME` to the NDK 27.1.12297006 directory. Follow the [runner configuration guide](https://forgejo.org/docs/latest/admin/actions/configuration/).

If Android reports `set ANDROID_NDK_HOME to NDK 27.1.12297006`, the job is running outside the configured Android image or the host does not have that NDK installed. Rebuild the image after changing the Dockerfile and confirm the runner label points to the image above.

The image includes JDK 17, Python, Bash, Node, Android SDK 37.0, Build Tools 36.0.0 and NDK 27.1.12297006. The runner needs network access to Forgejo, the Forgejo action repositories and Codemagic. Use a dedicated runner for trusted repository code. Avoid mounting the Docker socket into job containers.

## Codemagic

1. Open the PocketEdition app in Codemagic and click **Finish build setup** (shown in the screenshot). Add/confirm the repository connection using HTTPS or SSH. For a private repository, generate a read-only deploy key and add its public key in Forgejo. Use `https://git.ssmg4.indevs.in/SSMG4/PocketEdition.git` or the SSH clone URL shown by Forgejo.
2. Select **codemagic.yaml** as the configuration file and finish/save the setup. Confirm that `ios-debug` and `ios-release` are available. These workflows build unsigned iOS simulator products; they do not produce device IPAs.
3. Copy the application ID from the Codemagic app URL (the value after `/app/`, not the app name) and create an API token with permission to start and read builds.
4. In Forgejo, open **Settings → Actions → Secrets** for this repository and add `CODEMAGIC_APP_ID` and `CODEMAGIC_API_TOKEN` with those exact values. Do not put the API token in the YAML file.
5. Rerun the failed Forgejo iOS job. If it still gets HTTP 404, verify the app ID, repository connection and that the YAML setup was saved. The CI now reports those checks explicitly for a 404.

Forgejo starts Codemagic through its API and waits for the result. No repository webhook is required. The requested commit is checked out on the Mac before building, and the archive is copied back to Forgejo. A reachable Git server and sufficient Codemagic macOS build quota are required. Manual builds can also be started in Codemagic.

## Releases

Add a `FORGEJO_RELEASE_TOKEN` Actions secret containing a Forgejo access token with repository write access. Limit the token to the repository where supported. The workflow creates a draft, uploads the selected assets and publishes it after uploads succeed. If an upload fails, inspect the draft before retrying. Existing releases are never deleted automatically.

For private Android signing, add `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and optionally `ANDROID_KEY_PASSWORD` as Actions secrets. Without these, the public development key is used. Keep the signing key consistent across releases.

The Android version code is 6006 plus the Forgejo release workflow run number. When moving existing installations to this application ID, install the new package separately. Existing app-specific worlds require a separate transfer.

## Validation

Run the Debug Build workflow manually after configuring the services. Check both artifacts, then run a manual release with a new tag and verify the release assets. The release workflow needs the release token even for an iOS-only release.

The Forgejo instance controls artifact retention. Configure its Actions retention policy to seven days if you want the previous debug artifact retention period.
