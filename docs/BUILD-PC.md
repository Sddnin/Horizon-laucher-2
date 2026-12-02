# Build and download the desktop version

This repository contains two separate desktop programs: `horizon-client` (the game executable) and `horizon-launcher` (the desktop launcher). These PC builds use the Horizon desktop client and the Horizon Fork Launcher already present in this source tree. They are an unofficial community build, not an official Minecraft product or a Mojang/Microsoft release.

## Automatic build and direct downloads

The GitHub Actions workflow `desktop builds` compiles Windows x64 and Linux x86_64 whenever code is pushed, and also runs for pull requests and manual dispatches. A successful run always uploads build artifacts in **Actions**.

When a push reaches the repository's default branch, the workflow also refreshes a rolling prerelease named **Latest PC build** with the stable tag `pc-latest`. Open **GitHub → Releases → Latest PC build** to download the files directly. Pushing a version tag such as `v1.0.0` creates a versioned release with the same assets.

Windows release files include:

- `horizon-fork-launcher-setup.exe`: the graphical per-user installer for the launcher. This is the normal file to download and run first.
- `horizon-fork-launcher.exe`: the portable launcher executable.
- `horizon-client.exe`: the game executable. It is not a complete game installation and should be imported into the launcher against a compatible prepared Horizon base.
- `horizon-fork-pc-windows-x64.zip`: all Windows executables, instructions, licenses, notices, and checksums in one package.

The `.sha256` sidecars are provided for verifying that downloads were not corrupted. GitHub Releases are published only from the default branch or a version tag, not from pull requests or arbitrary feature branches.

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
cargo build --release --manifest-path launcher/Cargo.toml --bin horizon-launcher
```

The launcher in this tree is configured as **Horizon Fork Launcher (arismoko)** and reads its release catalogue from `arismoko/horizon`. Keep `HORIZON_LAUNCHER_REPOSITORY=arismoko/horizon` when building it so its icon and executable identity match the fork configuration. The launcher is a separate Cargo workspace; its checked-in `launcher/Cargo.lock` currently needs Cargo to reconcile changes in local path crates, so do not pass `--locked` to the launcher build. The game client continues to use the root `Cargo.lock` with `--locked`. For example, on PowerShell:

```powershell
$env:HORIZON_LAUNCHER_REPOSITORY = "arismoko/horizon"
cargo build --release --manifest-path launcher/Cargo.toml --bin horizon-launcher
```

## First run and game files

Run `horizon-fork-launcher-setup.exe` to install the launcher for the current Windows user, or run `horizon-fork-launcher.exe` as a portable launcher. Before importing the bundled `horizon-client.exe`, install or select a compatible Horizon release, Nightly, or local developer base whose game files are already prepared. In **Versions → Import a game build**, select the bundled game executable; the imported build reuses the selected base's game files. Start the imported build from the launcher rather than opening `horizon-client.exe` directly.

A valid Microsoft application client ID must be configured as the GitHub repository variable `HORIZON_MSA_CLIENT_ID` when building (or supplied as the runtime environment variable). Without it, Microsoft sign-in is not configured and the launcher blocks Play; this CI build does **not** provide an offline single-player bypass. Players must sign in with a Microsoft account that owns Minecraft: Java Edition. Minecraft jars, libraries, assets, worlds, account tokens, and player data are deliberately not included in the build artifact and must not be committed to this repository.

The Windows builds are not Authenticode-signed. Windows may display a SmartScreen or unknown-publisher warning. The provided SHA-256 files detect accidental corruption, but a checksum alone does not prove who published a binary.
