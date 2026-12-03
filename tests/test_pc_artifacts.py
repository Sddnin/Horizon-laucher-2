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
    def test_android_host_tool_install_does_not_inherit_target_link_flags(self) -> None:
        workflow = (ROOT / ".github/workflows/pc-build.yml").read_text(encoding="utf-8")
        android_job = workflow.split("  android-apk:", 1)[1]
        install_step = android_job.split("- name: Install the pinned Rust toolchain and cargo-ndk", 1)[1]
        install_step = install_step.split("      - uses: Swatinem/rust-cache@v2", 1)[0]
        self.assertIn("env -u RUSTFLAGS cargo install cargo-ndk --version 3.5.4 --locked", install_step)

    def test_release_requires_microsoft_sign_in_configuration(self) -> None:
        workflow = (ROOT / ".github/workflows/pc-build.yml").read_text(encoding="utf-8")
        release_job = workflow.split("  publish-release:", 1)[1]
        self.assertIn("HORIZON_MSA_CLIENT_ID: ${{ vars.HORIZON_MSA_CLIENT_ID }}", workflow)
        self.assertIn("Require Microsoft sign-in configuration", release_job)
        self.assertIn('test -n "$HORIZON_MSA_CLIENT_ID"', release_job)

    def test_appimage_smoke_check_uses_the_fork_launcher_entry(self) -> None:
        script = (ROOT / "packaging/linux/appimage.sh").read_text(encoding="utf-8")
        self.assertIn('entry="$data/applications/horizon-laucher-2.desktop"', script)
        self.assertIn(r'grep -Fq "Exec=\"$out/$name\"" "$entry"', script)

    def test_desktop_integration_test_uses_the_configured_launcher_entry(self) -> None:
        test_source = (ROOT / "launcher/tests/desktop.rs").read_text(encoding="utf-8")
        self.assertIn("applications.join(horizon_launcher::identity::DESKTOP_ENTRY)", test_source)
        self.assertIn('applications.join("horizon-launcher.desktop")', test_source)

    def test_fork_launcher_and_game_desktop_entries_are_distinct(self) -> None:
        desktop = (ROOT / "launcher/src/desktop.rs").read_text(encoding="utf-8")
        self.assertIn('const LAUNCHER_ENTRY: &str = crate::identity::DESKTOP_ENTRY;', desktop)
        self.assertIn('"horizon-laucher-2-game.desktop"', desktop)
        self.assertIn('fn launcher_and_game_have_distinct_desktop_entries()', desktop)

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

            bundle = out / "Horizon-Laucher-2-PC-Windows-x64.zip"
            with zipfile.ZipFile(bundle) as archive:
                names = set(archive.namelist())
                self.assertTrue({
                    "horizon-client.exe",
                    "Horizon-Laucher-2.exe",
                    "Horizon-Laucher-2-setup.exe",
                    "LICENSE",
                    "MIT-Horizon.txt",
                    "THIRD_PARTY_NOTICES.md",
                    "README-PC.txt",
                    "SHA256SUMS",
                }.issubset(names))
                self.assertEqual(
                    archive.read("Horizon-Laucher-2.exe"),
                    archive.read("Horizon-Laucher-2-setup.exe"),
                )
                self.assertNotIn("assets/", "\n".join(names))
            self.assertEqual(
                (out / f"{bundle.name}.sha256").read_text().split()[0],
                hashlib.sha256(bundle.read_bytes()).hexdigest(),
            )
            # The launcher and setup executable are standalone release assets;
            # the game binary intentionally stays inside the complete PC bundle.
            for filename in (
                "Horizon-Laucher-2-PC-Windows-x64.exe",
                "Horizon-Laucher-2-setup-PC-Windows-x64.exe",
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
            appimage = root / "Horizon-Laucher-2-PC-Linux-x86_64.AppImage"
            out = root / "dist"
            game.write_bytes(b"game test binary")
            appimage.write_bytes(b"AppImage test binary")

            self.run_packager(
                "--platform", "linux-x86_64",
                "--game-binary", str(game),
                "--appimage", str(appimage),
                "--out", str(out),
            )

            bundle = out / "Horizon-Laucher-2-PC-Linux-x86_64.tar.gz"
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
