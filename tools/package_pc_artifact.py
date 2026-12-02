#!/usr/bin/env python3
"""Create a redistributable desktop *binary* bundle from the local build outputs.

This deliberately does not copy Minecraft jars, assets, worlds, player data, or
account tokens. Those belong to the player and are prepared by the launcher.

Windows:
  python tools/package_pc_artifact.py --platform windows-x64 \
      --game-binary target/x86_64-pc-windows-msvc/release/horizon-client.exe \
      --launcher-binary launcher/target/x86_64-pc-windows-msvc/release/horizon-launcher.exe \
      --out dist

Linux:
  python tools/package_pc_artifact.py --platform linux-x86_64 \
      --game-binary target/release/horizon-client \
      --appimage dist/Horizon-Laucher-2-PC-Linux-x86_64.AppImage --out dist
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import stat
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

README = """Horizon Laucher 2 PC build

This is an experimental desktop build of the Horizon game client and its
Horizon Laucher 2, built from the Horizon source tree.

START HERE
- Windows x64 (PC): run Horizon-Laucher-2-setup.exe and follow the installer.
  To run the already-extracted launcher without installing, use
  Horizon-Laucher-2.exe.
- Linux x86_64 (PC): run `chmod +x Horizon-Laucher-2-PC-Linux-x86_64.AppImage`, then
  launch the AppImage.
- Debian/Ubuntu x86_64 (PC): install `Horizon-Laucher-2-PC-Ubuntu_VERSION_amd64.deb` with
  `sudo apt install ./Horizon-Laucher-2-PC-Ubuntu_VERSION_amd64.deb`.
- Fedora/RHEL/openSUSE x86_64 (PC): install the RPM with `sudo dnf install ./Horizon-Laucher-2-PC-Fedora-VERSION-1.x86_64.rpm`
  (use the distribution's package manager if it is not dnf).

The bundle also contains the game executable (`horizon-client.exe`). It is not
a standalone, ready-to-play game. First install or select a compatible Horizon
release, Nightly, or local developer base that already has its game files
prepared. In the launcher's Versions page, choose Import a game build and
select `horizon-client.exe`. The imported build reuses that base's game files;
start it from the launcher, not by opening the executable directly.

IMPORTANT
- Minecraft Java Edition jars, libraries, assets, worlds, settings, and account
  tokens are NOT included. The launcher prepares game files from Minecraft Java
  Edition files you own. Keep those files on your computer.
- A valid Microsoft application client ID must be supplied through the build
  repository's `HORIZON_MSA_CLIENT_ID` Actions variable, or as a runtime
  environment variable. Without it, Microsoft sign-in is not configured and
  the launcher blocks Play. This CI build has no offline single-player bypass.
  Players must sign in with a Microsoft account that owns Minecraft: Java Edition.
- This is an unofficial community build. It is not approved by or affiliated
  with Mojang or Microsoft.
- The Windows executable is not Authenticode-signed. Windows SmartScreen may
  show an unknown-publisher warning. Verify SHA256SUMS before running it.
- The launcher is branded Horizon Laucher 2. Its game-version catalogue remains
  connected to the upstream Horizon release repository used by this source tree;
  the app's own launcher updates are not published through that catalogue.

See LICENSE, MIT-Horizon.txt, and THIRD_PARTY_NOTICES.md for licensing information.
"""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_file(path: Path, label: str) -> Path:
    path = path.resolve()
    if not path.is_file():
        raise SystemExit(f"missing {label}: {path}")
    return path


def copy_executable(source: Path, destination: Path) -> None:
    shutil.copy2(source, destination)
    destination.chmod(destination.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def write_checksums(folder: Path) -> None:
    lines = []
    for path in sorted(folder.iterdir(), key=lambda item: item.name.casefold()):
        if path.is_file() and path.name != "SHA256SUMS":
            lines.append(f"{sha256(path)}  {path.name}")
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_zip(folder: Path, destination: Path) -> None:
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(folder.iterdir(), key=lambda item: item.name.casefold()):
            if path.is_file():
                info = zipfile.ZipInfo(path.name)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (path.stat().st_mode & 0xFFFF) << 16
                archive.writestr(info, path.read_bytes())


def make_tar(folder: Path, destination: Path) -> None:
    with tarfile.open(destination, "w:gz", compresslevel=6) as archive:
        for path in sorted(folder.iterdir(), key=lambda item: item.name.casefold()):
            if path.is_file():
                archive.add(path, arcname=path.name, recursive=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--platform", required=True, choices=("windows-x64", "linux-x86_64"))
    parser.add_argument("--game-binary", required=True, type=Path)
    parser.add_argument("--launcher-binary", type=Path, help="required for Windows; ignored on Linux")
    parser.add_argument("--appimage", type=Path, help="required for Linux")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()

    game = require_file(args.game_binary, "desktop game binary")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    if args.platform == "windows-x64":
        if args.launcher_binary is None:
            parser.error("--launcher-binary is required for windows-x64")
        launcher = require_file(args.launcher_binary, "desktop launcher binary")
        archive_name = "Horizon-Laucher-2-PC-Windows-x64.zip"
        with tempfile.TemporaryDirectory(prefix="horizon-pc-", dir=out) as temporary:
            stage = Path(temporary)
            # Put directly downloadable executables in dist as well as inside the full ZIP.
            # The setup filename is significant: installer.rs detects this prefix to open
            # the installation wizard instead of the normal launcher window.
            windows_executables = {
                "Horizon-Laucher-2-PC-Windows-x64.exe": "Horizon-Laucher-2.exe",
                "Horizon-Laucher-2-setup-PC-Windows-x64.exe": "Horizon-Laucher-2-setup.exe",
            }
            for published_name, bundle_name in windows_executables.items():
                published = out / published_name
                copy_executable(launcher, published)
                (out / f"{published_name}.sha256").write_text(
                    f"{sha256(published)}  {published_name}\n", encoding="utf-8"
                )
                copy_executable(published, stage / bundle_name)
            # Preserve the engine's expected client filename inside the full bundle.
            copy_executable(game, stage / "horizon-client.exe")
            shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
            shutil.copy2(ROOT / "LICENSES" / "MIT-Horizon.txt", stage / "MIT-Horizon.txt")
            shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.md", stage / "THIRD_PARTY_NOTICES.md")
            (stage / "README-PC.txt").write_text(README, encoding="utf-8")
            write_checksums(stage)
            destination = out / archive_name
            make_zip(stage, destination)
    else:
        if args.appimage is None:
            parser.error("--appimage is required for linux-x86_64")
        appimage = require_file(args.appimage, "Linux launcher AppImage")
        published_appimage = out / appimage.name
        if appimage != published_appimage:
            shutil.copy2(appimage, published_appimage)
        appimage = published_appimage
        archive_name = "Horizon-Laucher-2-PC-Linux-x86_64.tar.gz"
        with tempfile.TemporaryDirectory(prefix="horizon-pc-", dir=out) as temporary:
            stage = Path(temporary)
            copy_executable(game, stage / "horizon-client")
            copy_executable(appimage, stage / appimage.name)
            shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
            shutil.copy2(ROOT / "LICENSES" / "MIT-Horizon.txt", stage / "MIT-Horizon.txt")
            shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.md", stage / "THIRD_PARTY_NOTICES.md")
            (stage / "README-PC.txt").write_text(README, encoding="utf-8")
            write_checksums(stage)
            destination = out / archive_name
            make_tar(stage, destination)
        appimage_digest = sha256(appimage)
        (out / f"{appimage.name}.sha256").write_text(
            f"{appimage_digest}  {appimage.name}\n", encoding="utf-8"
        )

    digest = sha256(destination)
    checksum_file = out / f"{destination.name}.sha256"
    checksum_file.write_text(f"{digest}  {destination.name}\n", encoding="utf-8")
    print(f"Created {destination} ({destination.stat().st_size:,} bytes)")
    print(f"SHA-256 {digest}")


if __name__ == "__main__":
    main()
