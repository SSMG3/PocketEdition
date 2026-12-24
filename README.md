# Minecraft: Pocket Edition (2013 Source Code Archive)

This repository contains the archived source code for a 2013 version of Minecraft: Pocket Edition. The source code comes from the February 28th, 2026 Minecraft LCE source code leak. It includes platform-specific code for both Android and iOS, offering a historical snapshot of the game's development during that era.

> [!NOTE]
> From now on, i will accept pull requests aiming to improve the code, as long as they are correct, and thorough.

## Current State
*   **Core Source Code:** Present, covering the main game logic (`/handheld` directory).
*   **Platform Support:** Contains both Android and iOS specific code.
*   **Build System:** Scripts build Android native libraries and iOS simulator products.
*   **CI:** Debug and release workflows are available in `.github/workflows/`.

## Building

The scripts build native Android libraries and an unsigned iOS simulator app. They do not produce an APK or an installable device build.

### Android

Install Android NDK r10e. The project uses GCC 4.8, STLport and the android-9 platform, which newer NDK releases do not provide. Set `ANDROID_NDK_HOME` to the extracted NDK directory, then run

```bash
export ANDROID_NDK_HOME=/path/to/android-ndk-r10e
bash build_android.sh debug
bash build_android.sh release
```

The libraries are written to `handheld/project/android/libs/armeabi-v7a/`. Unstripped libraries are under `handheld/project/android/obj/local/armeabi-v7a/`. Set `BUILD_JOBS` to limit parallel compilation or `VERBOSE_BUILD=1` for full compiler commands.

### iOS

Use macOS with Xcode and an installed iOS simulator SDK. The script selects the host architecture and targets iOS 12 or later.

```bash
bash build_ios.sh debug
bash build_ios.sh release
```

Products are written to `build/ios/Build/Products/` under the configuration and simulator platform directory. The project still uses OpenGL ES, which Apple has deprecated. The iOS prefix header silences the OpenGL ES deprecation diagnostics for this legacy renderer.

### CI and validation

The Debug Build and Release workflows are available through GitHub Actions workflow dispatch. Select Android, iOS or both. The release workflow publishes a GitHub release after the selected builds succeed.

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
*   `/.github/workflows`: Contains GitHub Actions CI workflow definitions, which are currently a work in progress.
*   `build_android.sh` / `build_ios.sh`: Shell scripts intended to orchestrate the platform-specific builds.

## Contributing

Contributions are focused on the archival and restoration effort. Specifically, help is needed with:

*   **Fixing the Build System:** Correcting paths, dependencies, and script logic to make the project buildable with legacy toolchains.
*   **Improving CI:** Configuring the GitHub Actions workflows to successfully build the project in a CI environment (if possible with legacy dependencies).
*   **Documentation:** Adding information about the code structure, dependencies, and known issues.

If you choose to contribute, please base your work on the main branch and clearly describe the changes you have made.

## Legal Notice

I am not responsible for any damages you cause with this source code. This repository is only an archive of the source.
