//! The Download Manager page: live transfer statistics, Minecraft preparation progress and the
//! most recent preparation log. The downloader currently exposes aggregate session metrics, not
//! independently cancellable per-file jobs, so the UI reports only controls the backend supports.
use super::*;
use crate::glass_ui::{self as ui};
use horizon_theme::glass::{ink, radius};

impl Launcher {
    pub(super) fn downloads_page(&mut self, cx: &mut Context<Self>) -> Div {
        let t = self.theme;
        let network = horizon_launcher::downloads::current_progress();
        let minecraft = horizon_launcher::mojang::progress();
        let preparing = self.preparing;
        let installing = self.installing.clone();
        let importing = self.importing_build;
        let mod_download = self.mods.busy.clone();
        let github_busy = self.github.busy();
        let self_update = match &self.self_update {
            SelfUpdate::Downloading(version, fraction) => Some((version.clone(), *fraction)),
            _ => None,
        };
        let busy = preparing
            || installing.is_some()
            || importing
            || mod_download.is_some()
            || github_busy
            || self_update.is_some()
            || network.is_some();

        let head = if t.glass {
            ui::page_head(
                tr("Download Manager"),
                tr("Track Minecraft files, launcher builds and verified transfers in one place."),
            )
        } else {
            div()
                .flex()
                .flex_col()
                .gap(px(10.))
                .pt(px(28.))
                .mb(px(28.))
                .child(
                    blocks::pixel(36., FontWeight::SEMIBOLD)
                        .text_color(t.ink)
                        .child(tr("Download Manager").to_string()),
                )
                .child(
                    text(theme::UI)
                        .max_w(px(560.))
                        .text_color(t.muted)
                        .child(tr("Track Minecraft files, launcher builds and verified transfers in one place.").to_string()),
                )
        };

        let status = if preparing {
            tr("Preparing Minecraft").to_string()
        } else if let Some((version, _)) = &installing {
            trf("Installing {version}", &[("version", version)])
        } else if let Some((name, _, _)) = &mod_download {
            trf("Downloading {name}", &[("name", name)])
        } else if github_busy {
            tr("Downloading a GitHub mod").to_string()
        } else if let Some((version, _)) = &self_update {
            trf("Updating launcher to {version}", &[("version", version)])
        } else if importing {
            tr("Importing a game build").to_string()
        } else if network.is_some() {
            tr("Downloading files").to_string()
        } else {
            tr("No active downloads").to_string()
        };
        let state_note = if busy {
            tr("Transfers are running in the background. You can keep using the launcher.").to_string()
        } else {
            tr("New downloads will appear here when you install a version, prepare a game or add content.").to_string()
        };

        let mut activity = div()
            .flex()
            .flex_col()
            .gap(px(14.))
            .child(
                div()
                    .flex()
                    .items_center()
                    .justify_between()
                    .gap(px(12.))
                    .child(
                        div()
                            .flex()
                            .items_center()
                            .gap(px(10.))
                            .child(ui::icon("download-04", 20., if busy { if t.glass { ui::live() } else { t.success } } else { if t.glass { ui::white(ink::QUIET) } else { t.muted } }))
                            .child(line_text(17., FontWeight::SEMIBOLD, &t, status, false)),
                    )
                    .child(
                        line_text(12., FontWeight::MEDIUM, &t, if busy { tr("ACTIVE").to_string() } else { tr("IDLE").to_string() }, true),
                    ),
            )
            .child(if t.glass {
                ui::card_note(state_note)
            } else {
                text(theme::UI).text_color(t.muted).child(state_note)
            });

        if let Some((done, total)) = minecraft {
            let fraction = if total == 0 { 0. } else { done as f32 / total as f32 };
            activity = activity.child(
                div()
                    .flex()
                    .flex_col()
                    .gap(px(8.))
                    .child(
                        div()
                            .flex()
                            .items_center()
                            .justify_between()
                            .gap(px(12.))
                            .child(line_text(14., FontWeight::MEDIUM, &t, tr("Minecraft files").to_string(), false))
                            .child(line_text(13., FontWeight::NORMAL, &t, format!("{} / {}", thousands(done as u64), thousands(total as u64)), true)),
                    )
                    .child(transfer_bar(fraction, &t)),
            );
        }

        if let Some(progress) = &network {
            let fraction = (progress.total_bytes > 0).then(|| {
                progress.downloaded_bytes as f32 / progress.total_bytes as f32
            });
            let mut metrics = div()
                .flex()
                .flex_wrap()
                .gap(px(10.))
                .children([
                    metric_card("SPEED", format!("{:.1} MiB/s", progress.mib_per_second), &t),
                    metric_card("ACTIVE", progress.active.to_string(), &t),
                    metric_card("QUEUED", progress.pending.to_string(), &t),
                    metric_card("VERIFIED", format!("{} MB", progress.verified_bytes / 1_000_000), &t),
                ]);
            if progress.failed > 0 || progress.retried > 0 {
                metrics = metrics.child(metric_card(
                    "RETRIES / ERRORS",
                    format!("{} / {}", progress.retried, progress.failed),
                    &t,
                ));
            }
            activity = activity
                .child(
                    div()
                        .flex()
                        .items_center()
                        .justify_between()
                        .gap(px(12.))
                        .child(line_text(14., FontWeight::MEDIUM, &t, tr("Network transfers").to_string(), false))
                        .child(line_text(13., FontWeight::NORMAL, &t, format!("{} connections", progress.connections), true)),
                )
                .children(fraction.map(|value| transfer_bar(value, &t)))
                .child(metrics);
        }

        if let Some((name, phase, fraction)) = mod_download {
            activity = activity.child(
                div()
                    .flex()
                    .flex_col()
                    .gap(px(8.))
                    .child(
                        div()
                            .flex()
                            .items_center()
                            .justify_between()
                            .gap(px(12.))
                            .child(line_text(14., FontWeight::MEDIUM, &t, name, false))
                            .child(line_text(13., FontWeight::NORMAL, &t, phase, true)),
                    )
                    .child(transfer_bar(fraction, &t)),
            );
        }

        if let Some((version, fraction)) = self_update {
            activity = activity.child(
                div()
                    .flex()
                    .flex_col()
                    .gap(px(8.))
                    .child(
                        div()
                            .flex()
                            .items_center()
                            .justify_between()
                            .gap(px(12.))
                            .child(line_text(14., FontWeight::MEDIUM, &t, trf("Launcher update {version}", &[("version", &version)]), false))
                            .child(line_text(13., FontWeight::NORMAL, &t, format!("{:.0}%", fraction.clamp(0., 1.) * 100.), true)),
                    )
                    .child(transfer_bar(fraction, &t)),
            );
        }

        if let Some((version, fraction)) = installing {
            activity = activity.child(
                div()
                    .flex()
                    .flex_col()
                    .gap(px(8.))
                    .child(
                        div()
                            .flex()
                            .justify_between()
                            .gap(px(12.))
                            .child(line_text(14., FontWeight::MEDIUM, &t, trf("Launcher build {version}", &[("version", &version)]), false))
                            .child(line_text(13., FontWeight::NORMAL, &t, format!("{:.0}%", fraction.clamp(0., 1.) * 100.), true)),
                    )
                    .child(transfer_bar(fraction, &t)),
            );
        }

        if preparing && minecraft.is_some() {
            activity = activity.child(
                button("downloads-cancel", "Cancel Minecraft download", Kind::Secondary, &t)
                    .on_click(|_, _, _| {
                        horizon_launcher::mojang::CANCEL.store(true, std::sync::atomic::Ordering::Relaxed);
                    }),
            );
        }

        let mut page = div()
            .flex()
            .flex_col()
            .gap(px(20.))
            .child(head)
            .child(panel(activity, &t));

        let recent: Vec<String> = self.prepare_log.iter().rev().take(10).cloned().collect();
        if !recent.is_empty() {
            let rows = div()
                .flex()
                .flex_col()
                .gap(px(8.))
                .children(recent.into_iter().rev().map(|line| {
                    div()
                        .flex()
                        .items_start()
                        .gap(px(10.))
                        .child(ui::icon("clock", 15., if t.glass { ui::white(ink::QUIET) } else { t.muted }))
                        .child(if t.glass {
                            ui::text(13., FontWeight::NORMAL, ink::BODY).child(line)
                        } else {
                            text(theme::UI).text_color(t.ink_soft).child(line)
                        })
                }));
            let recent_panel = div()
                .flex()
                .flex_col()
                .gap(px(14.))
                .child(if t.glass {
                    ui::card_heading(tr("Recent activity"))
                } else {
                    blocks::pixel(18., FontWeight::SEMIBOLD).text_color(t.ink).child(tr("Recent activity").to_string())
                })
                .child(rows);
            page = page.child(panel(recent_panel, &t));
        }

        let mut errors = Vec::new();
        if let Some(error) = &self.prepare_error {
            errors.push(error.clone());
        }
        if let Some((version, error)) = &self.install_error {
            errors.push(trf("{version}: {error}", &[("version", version), ("error", error)]));
        }
        if let Some(error) = &self.import_error {
            errors.push(error.clone());
        }
        if let Some(Err(error)) = &self.mods.message {
            errors.push(error.clone());
        }
        if !errors.is_empty() {
            page = page.child(
                div()
                    .flex()
                    .flex_col()
                    .gap(px(8.))
                    .children(errors.into_iter().map(|error| notice(error, &t))),
            );
        }

        let actions = div()
            .flex()
            .flex_wrap()
            .gap(px(10.))
            .child(
                button("downloads-versions", "Manage versions", Kind::Secondary, &t).on_click(cx.listener(
                    |this, _: &ClickEvent, _, cx| {
                        this.go(Page::Versions);
                        cx.notify();
                    },
                )),
            )
            .child(
                button("downloads-mods", "Browse mods and packs", Kind::Secondary, &t).on_click(cx.listener(
                    |this, _: &ClickEvent, _, cx| {
                        this.go(Page::Mods);
                        cx.notify();
                    },
                )),
            );
        page.child(actions)
    }
}

fn line_text(size: f32, weight: FontWeight, t: &Theme, value: String, muted: bool) -> Div {
    if t.glass {
        ui::text(
            size,
            weight,
            if muted { ink::QUIET } else { ink::BODY },
        )
        .child(value)
    } else {
        div()
            .text_size(px(size))
            .line_height(px((size * 1.4).round()))
            .font_weight(weight)
            .text_color(if muted { t.muted } else { t.ink_soft })
            .child(value)
    }
}

fn panel(content: Div, t: &Theme) -> Div {
    crate::plate::plate(&t.night)
        .w_full()
        .p(px(20.))
        .child(content)
}

fn metric_card(label: &'static str, value: String, t: &Theme) -> Div {
    let label = if t.glass {
        ui::text(11., FontWeight::MEDIUM, ink::QUIET).child(tr(label).to_string())
    } else {
        text(theme::MICRO).text_color(t.muted).child(tr(label).to_string())
    };
    let value = if t.glass {
        ui::text(17., FontWeight::SEMIBOLD, ink::FULL).child(value)
    } else {
        text(theme::TITLE).text_color(t.ink).child(value)
    };
    div()
        .flex()
        .flex_col()
        .gap(px(4.))
        .min_w(px(112.))
        .flex_1()
        .p(px(12.))
        .rounded(px(if t.glass { radius::ROW } else { theme::RADIUS }))
        .bg(if t.glass { ui::white(horizon_theme::glass::fill::ROW_HOVER) } else { t.plate_soft })
        .child(label)
        .child(value)
}

fn transfer_bar(fraction: f32, t: &Theme) -> Div {
    let fill = if t.glass { ui::color(t.look.accent_soft) } else { t.accent };
    div()
        .h(px(7.))
        .w_full()
        .rounded_full()
        .overflow_hidden()
        .bg(if t.glass { ui::white(horizon_theme::glass::fill::ACTIVE) } else { t.well })
        .child(
            div()
                .h_full()
                .w(gpui::relative(fraction.clamp(0., 1.)))
                .rounded_full()
                .bg(fill),
        )
}
