//! Repository-selected identity. An upstream build retains its original namespaces.
macro_rules! identity {
    ($($name:ident: $upstream:literal => $fork:literal),* $(,)?) => {$ (
        pub const $name: &str = if cfg!(horizon_fork_launcher) { $fork } else { $upstream };
    )*};
}
identity! {
    VERSION_PREFIX: "horizon-laucher-2 " => "horizon-laucher-2 ",
    DESKTOP_ENTRY: "horizon-laucher-2.desktop" => "horizon-laucher-2.desktop",
    WINDOW_TITLE: "Horizon Laucher 2" => "Horizon Laucher 2",
    QUIT_LABEL: "Quit Horizon Laucher 2" => "Quit Horizon Laucher 2",
    DISPLAY_NAME: "Horizon Laucher 2" => "Horizon Laucher 2",
    EXECUTABLE: "horizon-laucher-2" => "horizon-laucher-2",
    WINDOWS_EXECUTABLE: "Horizon-Laucher-2.exe" => "Horizon-Laucher-2.exe",
    WINDOWS_EXECUTABLE_PREFIX: "Horizon-Laucher-2.exe." => "Horizon-Laucher-2.exe.",
    APP_ID: "dev.horizon.laucher2" => "dev.horizon.laucher2",
    KEYCHAIN_SERVICE: "io.github.arismoko.horizonfork.launcher" => "io.github.arismoko.horizonfork.launcher",
    // Stable internal storage paths preserve existing installs, worlds, builds and settings.
    LOCATION_FOLDER: "horizon-fork-arismoko-location" => "horizon-fork-arismoko-location",
    LAUNCHER_FOLDER: "horizon-fork-arismoko/launcher" => "horizon-fork-arismoko/launcher",
    GAME_FOLDER: "horizon-fork-arismoko/game" => "horizon-fork-arismoko/game",
    PUBLISHER: "Horizon Laucher 2" => "Horizon Laucher 2",
    UNINSTALL_KEY: "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\HorizonLaucher2" => "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\HorizonLaucher2",
    INSTALL_KEY: "Software\\HorizonLaucher2\\Launcher" => "Software\\HorizonLaucher2\\Launcher",
    REGISTRY_PARENT: "Software\\HorizonLaucher2" => "Software\\HorizonLaucher2",
    UNINSTALL_PREFIX: "horizon-laucher-2-uninstall-" => "horizon-laucher-2-uninstall-",
    SETUP_PREFIX: "horizon-laucher-2-setup" => "horizon-laucher-2-setup",
    PROCESS_FILTER: "IMAGENAME eq Horizon-Laucher-2.exe" => "IMAGENAME eq Horizon-Laucher-2.exe",
}

/// Project page used by the Windows installer's About link; set by the release workflow.
pub const ABOUT_URL: &str = env!("HORIZON_LAUNCHER_ABOUT_URL");

/// The complete launcher-owned suffix, not just a generic leaf selected by an override.
/// Uninstallation keeps the existing named-folder guard for relocated data as well.
pub fn owns_launcher_data_dir(path: &std::path::Path) -> bool {
    let mut actual = path.components().rev();
    std::path::Path::new(LAUNCHER_FOLDER)
        .components()
        .rev()
        .all(|expected| {
            actual.next().is_some_and(|component| {
                component
                    .as_os_str()
                    .eq_ignore_ascii_case(expected.as_os_str())
            })
        })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::Path;

    #[test]
    fn data_removal_requires_the_complete_owned_namespace() {
        let profile = Path::new("profile");
        assert!(owns_launcher_data_dir(&profile.join(LAUNCHER_FOLDER)));
        assert!(owns_launcher_data_dir(
            &profile.join(LAUNCHER_FOLDER.to_ascii_uppercase())
        ));
        for unowned in [
            "horizon-launcher",
            "horizon-laucher-2/launcher",
            "launcher",
            "unrelated/launcher",
            "not-horizon-laucher-2/launcher",
        ] {
            assert!(!owns_launcher_data_dir(&profile.join(unowned)), "{unowned}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::SETUP_PREFIX;

    #[test]
    fn the_published_windows_setup_name_matches_its_prefix() {
        let filename = "Horizon-Laucher-2-setup-PC-Windows-x64.exe";
        assert!(filename.to_ascii_lowercase().starts_with(SETUP_PREFIX));
    }
}
