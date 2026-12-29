# Minecraft: Pocket Edition (2013 Source Code Archive)

This repository contains the archived source code for a 2013 version of Minecraft: Pocket Edition. The source code comes from the February 28th, 2026 Minecraft LCE source code leak. It includes platform-specific code for both Android and iOS, offering a historical snapshot of the game's development during that era.

> [!NOTE]
> From now on, i will accept pull requests aiming to improve the code, as long as they are correct, and thorough.

## Current State
*   **Core Source Code:** Present, covering the main game logic (`/handheld` directory).
*   **Platform Support:** Contains Android, iOS and WebAssembly platform code.
*   **Build System:** Scripts build Android native libraries and iOS simulator products.
*   **CI:** GitHub Actions builds Android and coordinates iOS simulator builds on Codemagic.

## Building

The scripts build a signed Android APK and an unsigned iOS simulator app.

### Android

Install JDK 17, Android SDK Platform 37.0, Build Tools 36.0.0 and NDK 27.1.12297006. Set `ANDROID_SDK_ROOT` and `ANDROID_NDK_HOME` to their installation directories. The build supports Android 5.0 or later, targets Android 17 and includes both `armeabi-v7a` and `arm64-v8a`.

```bash
export ANDROID_SDK_ROOT=/path/to/android-sdk
export ANDROID_NDK_HOME="$ANDROID_SDK_ROOT/ndk/27.1.12297006"
bash build_android.sh debug
bash build_android.sh release
```

APKs are written to `build/android/{debug,release}/minecraftpe-{debug,release}.apk`. Set `BUILD_JOBS` to limit parallel compilation or `VERBOSE_BUILD=1` for full compiler commands.

On Windows, the equivalent debug build in PowerShell uses

```powershell
$root = (Get-Location).Path.Replace('\', '/')
$env:NDK_MODULE_PATH = "$root/handheld/project/lib_projects"
& "$env:ANDROID_NDK_HOME/ndk-build.cmd" "NDK_PROJECT_PATH=$root/handheld/project/android" "NDK_OUT=$root/build/android/debug/obj" "NDK_LIBS_OUT=$root/build/android/debug/libs" NDK_DEBUG=1
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python tools/package_android.py debug --libs build/android/debug/libs
```

World data is stored in the app-specific external directory, with internal storage as a fallback. Existing saves in the legacy shared-storage location are not migrated automatically.

The included development keystore is public and intended only for testing. To sign with your own key, set `ANDROID_KEYSTORE`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and, if different, `ANDROID_KEY_PASSWORD`. CI also accepts `ANDROID_KEYSTORE_BASE64` as a GitHub Actions secret. Configure the password and alias secrets alongside it. Keep the same signing key across releases to allow Android updates.

The Android application ID is `com.mojang.minecraftpe.old`. It installs separately from the previous package and does not inherit its app-specific saves. On Android 17, the app requests local network permission on launch when it has not been granted, to support LAN multiplayer.

The unused `android_java` variant retains its legacy target SDK because it still relies on shared external storage. The maintained build and CI use `handheld/project/android`.

### WebAssembly

The Emscripten build packages the game images and language file, uses a WebGL canvas that fills the page, and stores worlds in browser IndexedDB. Desktop players use the keyboard and mouse; touch devices use the in-game touch controls. The Fullscreen button expands the canvas when the browser supports the Fullscreen API. Browser multiplayer is disabled because web pages cannot open the game's native UDP sockets.

Install and activate Emscripten, then build with:

```bash
python3 tools/build_web.py
```

The static site is written to `build/web`. The `WebAssembly Pages` workflow builds and deploys it on pushes to `main`. In the repository's **Settings → Pages**, set the publishing source to **GitHub Actions** once. The site URL is `https://ssmg3.github.io/PocketEdition/`.

### iOS

Use macOS with Xcode and an installed iOS simulator SDK. The script selects the host architecture and targets iOS 12 or later.

```bash
bash build_ios.sh debug
bash build_ios.sh release
```

Products are written to `build/ios/Build/Products/` under the configuration and simulator platform directory. The project still uses OpenGL ES, which Apple has deprecated. The iOS prefix header silences the OpenGL ES deprecation diagnostics for this legacy renderer.

### CI and validation

Both workflows run on pushes to `main` and can also be started manually. Each successful main-branch release publishes a GitHub prerelease tagged `main-<commit SHA>` containing the signed APK and iOS simulator archive. Manual releases use the supplied tag or the manifest version. Android release version codes increase with the release workflow run number.

See [GitHub Actions and Codemagic setup](docs/github-codemagic.md) for secrets and release setup.

To check the Android source paths and run the script tests locally, use

```bash
python3 tools/check_build_files.py
python3 -m unittest discover -s tools -p 'test_build_scripts.py'
bash -n build_android.sh
bash -n build_ios.sh
```

The script tests use mock toolchains and require a POSIX environment with Bash. Full builds require the platform toolchains described above.

## Repository Structure

A brief overview of the key directories:

*   `/handheld`: The main source code for the game, shared across platforms. This is where the core C++ game logic resides.
*   `/docs`: Contains documentation files from the original source archive.
*   `/tools`: Likely contains helper tools or utilities used in the development or build process (e.g., for data processing).
*   `/.github/workflows`: Contains GitHub Actions workflows.
*   `/codemagic.yaml`: Configures iOS simulator builds on Codemagic.
*   `build_android.sh` / `build_ios.sh`: Shell scripts intended to orchestrate the platform-specific builds.

## Contributing

Contributions are focused on the archival and restoration effort. Specifically, help is needed with:

*   **Fixing the Build System:** Correcting paths, dependencies, and script logic to make the project buildable with legacy toolchains.
*   **Improving CI:** Maintaining the GitHub Actions and Codemagic build workflows.
*   **Documentation:** Adding information about the code structure, dependencies, and known issues.

If you choose to contribute, please base your work on the main branch and clearly describe the changes you have made.

## Legal Notice

I am not responsible for any damages you cause with this source code. This repository is only an archive of the source.
