# Build the desktop version

This source tree contains two separate desktop programs: `horizon-client` (the game executable) and `horizon-launcher` (the desktop launcher). The project README's primary Starling product is still the Android port; these PC builds use the Horizon desktop client and the Horizon Fork Launcher already present in this repository. They are not an official Minecraft product or an official Mojang/Microsoft release.

## Build from GitHub Actions

The workflow [desktop builds](../.github/workflows/pc-build.yml) runs on pushes, pull requests, and manual dispatches. It creates two downloadable artifacts:

- `pc-build-windows-x64`: a ZIP containing the launcher, its Windows setup executable, the game executable, the licences, and checksums.
- `pc-build-linux-x86_64`: a tarball containing the Linux AppImage, the game executable, the licences, and checksums. The AppImage is also uploaded separately for convenient download.

To download a build, open the repository's **Actions** tab, select **desktop builds**, open a successful run, then download the artifact for your operating system. GitHub artifacts are temporary build outputs, not GitHub Releases.

## Build locally

Use the Rust version pinned in `tools/ci/rust-version` and a C/C++ toolchain for your operating system. On Windows, install Visual Studio Build Tools with the **Desktop development with C++** workload. On Ubuntu 22.04, install the native dependencies:

```sh
sudo apt-get update
sudo apt-get install -y pkg-config patchelf libasound2-dev libudev-dev \
  libxkbcommon-x11-dev libwayland-dev libx11-xcb-dev libfontconfig-dev \
  libvulkan-dev libxcursor-dev libxi-dev libxrandr-dev
```

Build both executables from the repository root:

```sh
cargo build --locked --release -p horizon-game --bin horizon-client
cargo build --locked --release --manifest-path launcher/Cargo.toml --bin horizon-launcher
```

The launcher in this tree is configured as **Horizon Fork Launcher (arismoko)** and reads its release catalogue from `arismoko/horizon`. Keep `HORIZON_LAUNCHER_REPOSITORY=arismoko/horizon` when building it so its icon and executable identity match the fork configuration. For example, on PowerShell:

```powershell
$env:HORIZON_LAUNCHER_REPOSITORY = "arismoko/horizon"
cargo build --locked --release --manifest-path launcher/Cargo.toml --bin horizon-launcher
```

On Linux, the AppImage packaging used by CI is:

```sh
python3 tools/stage_launcher_packaging.py "$RUNNER_TEMP/fork-packaging" --repository arismoko/horizon
version="$(sed -n 's/^version = "\([^"]*\)"/\1/p' launcher/Cargo.toml | head -1)"
bash "$RUNNER_TEMP/fork-packaging/linux/appimage.sh" \
  launcher/target/release/horizon-launcher "$version" dist
```

## First run and game files

The bundle is not a standalone, ready-to-play Minecraft installation. Start the launcher first. Before importing the bundled `horizon-client`, install or select a compatible Horizon release, Nightly, or local developer base whose game files are already prepared. In **Versions → Import a game build**, select the bundled `horizon-client[.exe]`; the imported build reuses the selected base's game files. Start the imported build from the launcher rather than opening the executable directly.

Without `HORIZON_MSA_CLIENT_ID`, Microsoft sign-in and ownership verification are unavailable. The remaining offline single-player path still requires compatible game files to have already been prepared locally. Minecraft jars, libraries, assets, worlds, account tokens, and player data are deliberately not included in the build artifact and must not be committed to this repository.

The Windows builds are not Authenticode-signed. Windows may display a SmartScreen or unknown-publisher warning. The provided SHA-256 files detect accidental corruption, but a checksum alone does not prove who published a binary.
