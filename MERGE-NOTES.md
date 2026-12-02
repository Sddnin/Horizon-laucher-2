# Horizon Laucher 2 merge notes

## Integration choice

The Starling Lite source tree is the integration base because it already includes the newer Horizon Android engine (`crates/horizon-android`) and `HorizonImport`, which migrates worlds and resource packs from the older Horizon Android package (`dev.horizon.android`). The older Horizon archive uses a prior Android activity/provider layout. Copying those files over the newer implementation would create duplicate lifecycle entry points and incompatible resource/provider definitions, so the old implementation is not overlaid wholesale.

The older Horizon app remains supported as an import source. Its data is copied into the current app rather than deleting or rewriting the old installation.

## Product identity

- Visible name: `Horizon Laucher 2` (spelling retained exactly as requested).
- Windows executable names: `Horizon-Laucher-2.exe` and `Horizon-Laucher-2-setup.exe`.
- Android application ID: `dev.horizon.laucher2`.
- Default launcher accent: blue.
- Android shared storage directory `Starling`, Java namespace `io.github.juanluci.starling`, and `.starling` file extension are preserved for existing content and integration compatibility. They are internal compatibility names, not the product label.

## Release outputs

The `.github/workflows/pc-build.yml` release path runs on pushed semantic-version tags matching `vMAJOR.MINOR.PATCH` (for example, `v0.9.0`). The Android version code is derived from the tag so later releases can update earlier APK installs. It builds the Windows x64 launcher, Linux x86_64 AppImage/DEB/RPM packages, and Android `arm64-v8a` and `armeabi-v7a` APKs, validates all seven requested files, and publishes them to the same GitHub Release. The Windows setup executable is a second copy of the launcher binary whose filename selects the install-wizard mode; the portable executable opens the launcher normally. Native Linux packages install the launcher binary, desktop entry, icons, licence and third-party notices; their runtime shared-library dependencies are declared from the built ELF executable.

Android tag builds require a permanent signing keystore supplied through repository secrets. A release must not be signed with a disposable debug key, as that would prevent subsequent APK updates from being installed over it.

## Upstream boundaries

The game's version catalogue still points to the Horizon source repository selected by the existing launcher integration. The new product's self-updates are not registered in that catalogue; this repository's release workflow is responsible for publishing the Horizon Laucher 2 binaries.

All existing licence files, copyright notices and third-party attributions are retained.
