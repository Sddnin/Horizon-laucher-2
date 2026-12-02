# Horizon Laucher 2

**Horizon Laucher 2** combines the current Horizon game/launcher source with the Android launcher and migration path maintained in the Starling Lite source tree. It is an unofficial community build. The Android edition includes the Horizon engine and can import worlds and resource packs from an existing Horizon Android installation.

The launcher interface uses **blue as its default accent**. Other accent choices remain available in Appearance settings.

> Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft. Minecraft: Java Edition files are not included; use a copy you legally own.

## Release files

A GitHub release created from a semantic-version `v*` tag publishes seven installable files:

| File | Platform / purpose |
|---|---|
| `Horizon-Laucher-2.exe` | Windows x64 portable launcher |
| `Horizon-Laucher-2-setup.exe` | Windows x64 setup wizard |
| `Horizon-Laucher-2-<version>-arm64-v8a.apk` | Android ARM64 (64-bit) |
| `Horizon-Laucher-2-<version>-armeabi-v7a.apk` | Android ARMv7 (32-bit) |
| `horizon-laucher-2-linux-x86_64.AppImage` | Linux x86_64 portable app image |
| `Horizon-Laucher-2_<version>_amd64.deb` | Debian / Ubuntu x86_64 package |
| `Horizon-Laucher-2-<version>-1.x86_64.rpm` | Fedora / RHEL / compatible x86_64 package |

The two Windows executables are built from the same launcher binary. Their filenames select the normal launcher or the setup wizard; the setup file is not a renamed game client. The Windows release ZIP also contains `horizon-client.exe`, which the launcher imports as its game executable, plus the required notices and checksums.

## Publish a release

1. Push this source tree to a GitHub repository with Actions enabled.
2. Add the four Android signing secrets listed below.
3. Create and push a semantic-version tag such as `v0.9.0`: `git tag v0.9.0` followed by `git push origin v0.9.0`. The Android version name and monotonically increasing version code are derived from this tag.
4. The `desktop builds` workflow builds Windows x64, Linux x86_64 (AppImage, DEB and RPM), and both Android ABIs. It verifies all seven files before publishing them to the GitHub release.

Required repository secrets for permanent APK signing:

- `HORIZON_ANDROID_KEYSTORE_BASE64`: the release `.jks`/`.keystore` file encoded as Base64.
- `HORIZON_ANDROID_KEY_ALIAS`
- `HORIZON_ANDROID_STORE_PASSWORD`
- `HORIZON_ANDROID_KEY_PASSWORD`

Use a release keystore that you control and keep it backed up. Reusing the same key for future versions is required for Android to install updates over this release. The workflow intentionally stops rather than publishing tag builds signed with a temporary debug key.

Set the repository variable `HORIZON_MSA_CLIENT_ID` to a Microsoft application client ID to enable Microsoft sign-in. If it is empty, the build has no Microsoft sign-in configuration.

## Source compatibility and merge notes

The selected Starling Lite tree already contains the current `horizon-android` engine and the `HorizonImport` migration path for the older `dev.horizon.android` app. The separate Horizon archive represents an earlier Android architecture; overlaying its activities and providers on the newer tree would introduce duplicate entry points and incompatible lifecycle code. For that reason, the newer integrated source is the build base, while the older Horizon app's import compatibility is preserved rather than copying obsolete Android modules over it.

Internal Android Java namespaces, the existing `Starling` shared-storage folder, and `.starling` file handling are deliberately retained where they are compatibility interfaces. The installed Android application ID and visible app label are changed for Horizon Laucher 2. Keeping those internal paths prevents existing worlds, packs and settings from becoming orphaned after an update or migration.

The desktop build retains the existing Horizon game-version catalogue. This does not automatically publish Horizon Laucher 2 self-updates to that upstream catalogue; releases for this app are published by the repository's `desktop builds` workflow.

## Build locally

The desktop launcher uses Rust and the Android APK build requires the pinned Rust toolchain, JDK, Android SDK and NDK. See `tools/ci/rust-version` and `packaging/android/build_apk.py` for pinned build requirements. The automated release workflow is the supported route for producing all seven release files consistently. Linux artifacts currently target x86_64/amd64. Use the AppImage for a portable run, install the `.deb` with `sudo apt install ./Horizon-Laucher-2_VERSION_amd64.deb`, or install the RPM with `sudo dnf install ./Horizon-Laucher-2-VERSION-1.x86_64.rpm`. The native packages install the launcher, desktop menu entry and icons; game files are prepared separately by the launcher.

## Credits and licences

This is a derived community project. Source authorship, third-party notices and licensing terms are retained in `LICENSE`, `LICENSES/`, `THIRD_PARTY_NOTICES.md` and the relevant source files. The Horizon game engine and the Starling/Horizon Android integration remain credited to their respective authors and contributors.
