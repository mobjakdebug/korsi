//! Resolve desktop IDs against the current XDG search path. Only GIO interprets
//! Exec field codes, terminal requirements and D-Bus activation.
use crate::Result;
use freedesktop_desktop_entry::{self as xdg, DesktopEntry};
use serde_json::{Value, json};
use std::collections::HashSet;
use std::env;
use std::os::unix::fs::PermissionsExt;
use std::path::Path;
use std::process::{Command, Stdio};

fn executable(name: &str) -> bool {
    let check = |p: &Path| {
        p.metadata()
            .is_ok_and(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
    };
    if Path::new(name).is_absolute() {
        return check(Path::new(name));
    }
    !name.contains('/')
        && env::split_paths(&env::var_os("PATH").unwrap_or_default())
            .filter(|p| p.is_absolute())
            .any(|p| check(&p.join(name)))
}

pub fn valid_id(id: &str) -> bool {
    !id.is_empty() && id.len() <= 255 && !id.contains('/') && !id.contains(char::is_control)
}

fn entries(locales: &[String]) -> impl Iterator<Item = DesktopEntry> + '_ {
    let desktops = xdg::current_desktop().unwrap_or_default();
    let shown = move |items: Vec<&str>| {
        items
            .iter()
            .any(|name| desktops.iter().any(|d| d.eq_ignore_ascii_case(name)))
    };
    let mut seen = HashSet::new();
    xdg::Iter::new(xdg::default_paths())
        .filter(|path| path.metadata().is_ok_and(|m| m.len() <= 1024 * 1024))
        .filter_map(|path| DesktopEntry::from_path(path, Some(locales)).ok())
        // A user's Hidden=true tombstone must also hide the system copy.
        .filter(move |e| {
            valid_id(e.id())
                && seen.insert(e.appid.clone())
                && !e.hidden()
                && !e.no_display()
                && e.type_() == Some("Application")
                && e.name(locales).is_some_and(|s| !s.trim().is_empty())
                && (e.exec().is_some_and(|s| !s.trim().is_empty()) || e.dbus_activatable())
                && e.only_show_in().is_none_or(&shown)
                && !e.not_show_in().is_some_and(&shown)
                && e.try_exec().is_none_or(executable)
        })
}

pub fn list() -> Value {
    let locales = xdg::get_languages_from_env();
    let mut apps: Vec<_> = entries(&locales)
        .map(|e| {
            json!({
                "id":e.id(), "name":e.name(&locales), "icon":e.icon().unwrap_or_default(),
                "class":e.startup_wm_class().unwrap_or_default(),
                "generic":e.generic_name(&locales).unwrap_or_default(),
                "keywords":e.keywords(&locales).unwrap_or_default().join(" ")
            })
        })
        .collect();
    apps.sort_by_cached_key(|e| e["name"].as_str().unwrap_or_default().to_lowercase());
    Value::Array(apps)
}

pub fn installed_ids() -> HashSet<String> {
    entries(&xdg::get_languages_from_env())
        .map(|e| e.appid)
        .collect()
}

pub fn defaults(installed: &HashSet<String>) -> Vec<String> {
    let groups: &[&[&str]] = &[
        &[
            "firefox",
            "org.mozilla.firefox",
            "chromium",
            "org.chromium.Chromium",
            "google-chrome",
        ],
        &["org.gnome.Nautilus", "thunar", "org.kde.dolphin", "pcmanfm"],
        &[
            "foot",
            "org.codeberg.dnkl.foot",
            "org.gnome.Ptyxis",
            "Alacritty",
            "kitty",
            "org.kde.konsole",
        ],
        &[
            "org.gnome.TextEditor",
            "org.xfce.mousepad",
            "org.kde.kate",
            "code",
        ],
        &["org.gnome.Loupe", "org.xfce.ristretto", "org.kde.gwenview"],
    ];
    groups
        .iter()
        .filter_map(|group| group.iter().find_map(|name| installed.get(*name).cloned()))
        .collect()
}

pub fn launch(id: &str) -> Result<()> {
    let entry = entries(&xdg::get_languages_from_env())
        .find(|e| e.id() == id)
        .ok_or("application is unavailable")?;
    gio("launch", &entry.path)
}

pub fn gio(action: &str, path: &Path) -> Result<()> {
    // A GUI child must not inherit the pipe used by Quickshell to read JSON.
    let status = Command::new("gio")
        .arg(action)
        .arg(path)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()?;
    if !status.success() {
        return Err("GIO could not open the selection".into());
    }
    Ok(())
}
