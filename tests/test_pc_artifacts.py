"""Packaging contract for the GitHub desktop-build workflow."""
from __future__ import annotations

import hashlib
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGER = ROOT / "tools" / "package_pc_artifact.py"


class PcArtifactTests(unittest.TestCase):
    def test_release_job_checks_out_repository_before_using_gh(self) -> None:
        workflow = (ROOT / ".github/workflows/pc-build.yml").read_text(encoding="utf-8")
        release_job = workflow.split("  publish-release:", 1)[1]
        checkout = release_job.find("uses: actions/checkout@v4")
        release_command = release_job.find("\n            gh release create")
        self.assertGreaterEqual(checkout, 0, "release job needs a local git checkout")
        self.assertGreaterEqual(release_command, 0, "release job must create a release")
        self.assertLess(checkout, release_command, "checkout must run before the GitHub CLI release command")

    def run_packager(self, *arguments: str) -> None:
        subprocess.run(
            [sys.executable, str(PACKAGER), *arguments],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

    def test_windows_bundle_contains_launcher_setup_and_game(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = root / "horizon-client.exe"
            launcher = root / "horizon-launcher.exe"
            out = root / "dist"
            game.write_bytes(b"game test binary")
            launcher.write_bytes(b"launcher test binary")

            self.run_packager(
                "--platform", "windows-x64",
                "--game-binary", str(game),
                "--launcher-binary", str(launcher),
                "--out", str(out),
            )

            bundle = out / "horizon-fork-pc-windows-x64.zip"
            with zipfile.ZipFile(bundle) as archive:
                names = set(archive.namelist())
                self.assertTrue({
                    "horizon-client.exe",
                    "horizon-fork-launcher.exe",
                    "horizon-fork-launcher-setup.exe",
                    "LICENSE",
                    "MIT-Horizon.txt",
                    "THIRD_PARTY_NOTICES.md",
                    "README-PC.txt",
                    "SHA256SUMS",
                }.issubset(names))
                self.assertEqual(
                    archive.read("horizon-fork-launcher.exe"),
                    archive.read("horizon-fork-launcher-setup.exe"),
                )
                self.assertNotIn("assets/", "\n".join(names))
            self.assertEqual(
                (out / f"{bundle.name}.sha256").read_text().split()[0],
                hashlib.sha256(bundle.read_bytes()).hexdigest(),
            )
            # Each executable is also a standalone GitHub Release asset, not hidden
            # only inside the ZIP. Verify its detached checksum as well.
            for filename in (
                "horizon-client.exe",
                "horizon-fork-launcher.exe",
                "horizon-fork-launcher-setup.exe",
            ):
                published = out / filename
                self.assertTrue(published.is_file())
                self.assertEqual(
                    (out / f"{filename}.sha256").read_text().split()[0],
                    hashlib.sha256(published.read_bytes()).hexdigest(),
                )

    def test_linux_bundle_contains_appimage_and_game_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            game = root / "horizon-client"
            appimage = root / "horizon-fork-launcher-linux-x86_64.AppImage"
            out = root / "dist"
            game.write_bytes(b"game test binary")
            appimage.write_bytes(b"AppImage test binary")

            self.run_packager(
                "--platform", "linux-x86_64",
                "--game-binary", str(game),
                "--appimage", str(appimage),
                "--out", str(out),
            )

            bundle = out / "horizon-fork-pc-linux-x86_64.tar.gz"
            with tarfile.open(bundle, "r:gz") as archive:
                names = set(archive.getnames())
                self.assertTrue({
                    "horizon-client",
                    appimage.name,
                    "LICENSE",
                    "MIT-Horizon.txt",
                    "THIRD_PARTY_NOTICES.md",
                    "README-PC.txt",
                    "SHA256SUMS",
                }.issubset(names))
            self.assertEqual(
                (out / f"{bundle.name}.sha256").read_text().split()[0],
                hashlib.sha256(bundle.read_bytes()).hexdigest(),
            )
            published_appimage = out / appimage.name
            self.assertTrue(published_appimage.is_file())
            self.assertEqual(
                (out / f"{appimage.name}.sha256").read_text().split()[0],
                hashlib.sha256(published_appimage.read_bytes()).hexdigest(),
            )


if __name__ == "__main__":
    unittest.main()
