# Horizon Laucher 2 v0.9.0 — upgrade and log-fix report

## 1. Log analysis and fixes

The two uploaded log archives are byte-for-byte identical (SHA-256:
`146bf9339c975336a6959be524569c220d04623ddbdf46504df6be6133fc8b39`). They contain the same four build jobs, so the duplicate archive was not counted as a second independent run.

### Linux x86_64: AppImage menu-entry check

The launcher and the hidden game desktop entry were both written to
`applications/horizon-laucher-2.desktop`. The hidden game's `Exec=horizon-client` entry therefore
replaced the launcher entry before the AppImage smoke check. The check also used an upstream
filename that does not match this fork's desktop-entry name.

Changes:

- Give the hidden game entry its own `horizon-laucher-2-game.desktop` filename.
- Check the actual launcher entry, `applications/horizon-laucher-2.desktop`, in the AppImage smoke test.
- Add a Rust regression test that checks both entries are present, distinct and removed together.
- Update the Linux integration test to obtain the launcher's real entry name from
  `horizon_launcher::identity::DESKTOP_ENTRY` rather than an obsolete hard-coded name.

### Android arm64-v8a: cargo-ndk cannot start

The Android job sets `RUSTFLAGS=-C prefer-dynamic` for the arm64 game. The host-side
`cargo install cargo-ndk` inherited that target linking flag, so its executable needed a Rust
`libstd` shared library that was not available to the runner.

Change: install the host-side helper with `env -u RUSTFLAGS cargo install cargo-ndk --version 3.5.4 --locked`. The Android build step still receives the job's target `RUSTFLAGS` afterwards.

### Other logged targets

Android armeabi-v7a and Windows x64 reached artifact upload in the supplied logs and had no fatal
build error recorded there.

## 2. Upgrade in the order shown in the image

1. **Installation and updates** — the two CI failures above are fixed. The launcher already has a
   signed SHA-256 self-updater, staged updates, restart handoff and recovery/rollback logic; that
   existing implementation was retained.
2. **Microsoft sign-in** — the OAuth device-code, Xbox/XSTS, Minecraft ownership/profile checks,
   multiple-account handling and OS-keychain storage are already implemented. The supplied build
   logs show `HORIZON_MSA_CLIENT_ID` is empty in the Linux, Android and Windows jobs, so this build
   cannot complete Microsoft sign-in. The workflow already blocks tagged release publishing when
   that variable is empty. Set the repository variable to the project's own Azure app registration
   client ID, then complete Mojang's Minecraft API app-ID approval described in
   `docs/microsoft-account.md`. No client ID was invented or borrowed.
3. **Consistent blue interface** — blue (`#2563eb`) is already the new-install accent. The Glass
   accent input still advertised the old violet as its placeholder, so it now shows blue. Stale UI
   comments were corrected, and a Rust regression test asserts that the default accent is blue.
   User-selected accents and named themes remain available.
4. **Data backup** — existing support includes per-world ZIP backups, instance export to ZIP or
   Modrinth `.mrpack` with worlds available, and automatic server backups with retention. There is
   no cloud-sync or whole-device backup in this source; those were not added because they require
   a separate storage/restore contract.
5. **Mod and resource-pack management** — already present: Modrinth discovery/installation and
   updates, Update all, resource packs, shader packs and world data packs. Existing SHA-512 checks
   and per-instance separation were retained.
6. **Performance** — already present: a lower-cost scene mode, reduced blur/backdrop work and
   performance/session benchmark reporting. Retained without replacing its tuning logic.
7. **Touch controls** — already present in the client: touch movement/look, interaction modes,
   configurable buttons and a layout editor persisted in `touch-layout.json`.
8. **Automatic updates** — already present: release polling, signed archive verification, staged
   application and rollback/recovery. No second updater was introduced.
9. **Multiple languages** — the launcher exposes 87 choices (English plus 86 locale tables).
   Tables can be partial and missing strings intentionally fall back to English; translation
   coverage is reported by the i18n test. This is not the same as 87 fully human-reviewed
   translations, so no bulk machine translations were inserted.

## 3. Verification performed

- `python3 -m py_compile tests/test_pc_artifacts.py` — passed.
- `python3 tests/test_pc_artifacts.py` — 8 tests passed, including regression checks for the Android
  host-tool flags, Microsoft release configuration, AppImage desktop-entry path and separate
  launcher/game entries.
- `bash -n packaging/linux/appimage.sh` — passed.
- `python3 tests/test_android_apk_abis.py` — 1 test passed.
- `python3 tests/test_android_release_assets.py` — passed (4 tests).
- `python3 tests/test_ci_cargo_jobs.py` — 4 tests passed.
- CI failure-visibility and ignored-test completion suite — 40 tests passed. This runner has an
  unrelated installed `tests` package that shadows the repository's namespace on direct execution,
  so the module was loaded with the repository-local test path explicitly.
- `cargo fmt`, Rust unit tests and real Linux/Android/Windows builds were not run: this environment
  does not contain `cargo`, `rustc` or `rustup`. The Rust regression tests are added but remain
  unexecuted; Python and shell checks do not substitute for a native build.

The supplied archive is named v0.9.0; the checked-in launcher crate's `Cargo.toml` still declares
`0.2.0`. No application version was silently changed as part of these fixes.
