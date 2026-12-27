//! Line-delimited Niri IPC. Keep IDs as decimal strings at the QML boundary:
//! JavaScript numbers cannot represent all compositor IDs exactly.
use crate::{Result, profile};
use serde_json::{Value, json};
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::os::unix::fs::OpenOptionsExt;
use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use std::time::Duration;

const FRAME_LIMIT: u64 = 8 * 1024 * 1024;

pub(crate) fn session_dir() -> Result<PathBuf> {
    let dir = PathBuf::from(env::var_os("KORSI_SESSION_DIR").ok_or("no session directory")?);
    let runtime = PathBuf::from(env::var_os("XDG_RUNTIME_DIR").ok_or("no runtime directory")?);
    if !runtime.is_absolute()
        || dir.parent() != Some(runtime.as_path())
        || !dir
            .file_name()
            .is_some_and(|s| s.as_encoded_bytes().starts_with(b"korsi."))
        || !dir.symlink_metadata()?.is_dir()
    {
        return Err("unexpected session directory".into());
    }
    Ok(dir)
}

// The only interpolated strings come from the shipped palette or fixed KDL
// keywords. No user-supplied paths or commands are part of this include.
pub fn style(p: &Value) -> Result<()> {
    let dir = session_dir()?;
    let theme = profile::catalog()["themes"]
        .as_array()
        .unwrap()
        .iter()
        .find(|theme| theme["id"] == p["theme"])
        .ok_or("unknown palette")?;
    let ring = if p["borders"] == true || p["theme"] == "contrast" {
        "on"
    } else {
        "off"
    };
    let shadow = if p["shadows"] == true && p["theme"] != "contrast" {
        "on"
    } else {
        "off"
    };
    let motion = if p["reduceMotion"] == true {
        "off;"
    } else {
        ""
    };
    let accent = if p["theme"] == "contrast" || p["accent"] == "auto" {
        &theme["accent"]
    } else {
        let variant = if p["theme"] == "porcelain" {
            "light"
        } else {
            "dark"
        };
        &profile::catalog()["accents"][p["accent"].as_str().unwrap()][variant]
    };
    let launcher = match p["launcherKey"].as_str() {
        Some("k") => "K",
        Some("j") => "J",
        _ => "Space",
    };
    let studio = match p["studioKey"].as_str() {
        Some("i") => "I",
        Some("u") => "U",
        _ => "Comma",
    };
    let kdl = format!(
        r##"layout {{
    gaps {}
    background-color {}
    focus-ring {{ {ring}; width 2; active-color {}; inactive-color {}; }}
    shadow {{ {shadow}; }}
}}
window-rule {{ geometry-corner-radius {}; clip-to-geometry true; }}
animations {{ {motion} }}
binds {{
    Mod+{launcher} repeat=false hotkey-overlay-title="Applications" {{ spawn "korsi-panel" "launcher"; }}
    Mod+{studio} repeat=false hotkey-overlay-title="Lahaf Studio" {{ spawn "korsi-panel" "studio"; }}
}}
"##,
        p["gap"], theme["background"], accent, theme["border"], p["windowRadius"]
    );
    let dest = dir.join("appearance.kdl");
    match dest.symlink_metadata() {
        Ok(meta) if !meta.is_file() => return Err("expected a regular appearance file".into()),
        Ok(meta) if meta.len() == kdl.len() as u64 && fs::read_to_string(&dest)? == kdl => {
            return Ok(());
        }
        Err(e) if e.kind() != io::ErrorKind::NotFound => return Err(e.into()),
        _ => (),
    }
    let temp = dir.join(format!(".appearance-{}", std::process::id()));
    let mut f = OpenOptions::new()
        .write(true)
        .create_new(true)
        .mode(0o600)
        .open(&temp)?;
    if let Err(e) = f
        .write_all(kdl.as_bytes())
        .and_then(|_| f.sync_all())
        .and_then(|_| fs::rename(&temp, dest))
    {
        let _ = fs::remove_file(temp);
        return Err(e.into());
    }
    Ok(())
}

fn frame(reader: &mut impl BufRead) -> Result<Value> {
    let mut bytes = Vec::new();
    reader.take(FRAME_LIMIT).read_until(b'\n', &mut bytes)?;
    if bytes.last() != Some(&b'\n') {
        return Err("Niri disconnected or sent an incomplete frame".into());
    }
    Ok(serde_json::from_slice(&bytes)?)
}

fn exchange(data: Value) -> Result<(BufReader<UnixStream>, Value)> {
    let path = env::var_os("NIRI_SOCKET").ok_or("NIRI_SOCKET is missing")?;
    let mut socket = UnixStream::connect(path)?;
    socket.set_read_timeout(Some(Duration::from_secs(3)))?;
    socket.set_write_timeout(Some(Duration::from_secs(3)))?;
    writeln!(socket, "{data}")?;
    let mut reader = BufReader::new(socket);
    let reply = frame(&mut reader)?;
    let result = reply.get("Ok").ok_or("Niri rejected the request")?;
    Ok((reader, result.clone()))
}

pub(crate) fn query(data: Value) -> Result<Value> {
    Ok(exchange(data)?.1)
}

fn request(data: Value) -> Result<BufReader<UnixStream>> {
    let (reader, result) = exchange(data)?;
    if result != "Handled" {
        return Err("Niri rejected the request".into());
    }
    reader.get_ref().set_read_timeout(None)?;
    Ok(reader)
}

pub fn action(args: &[&str]) -> Result<()> {
    let action = match args {
        ["workspace", id] => json!({"FocusWorkspace":{"reference":{"Id": id.parse::<u64>()?}}}),
        ["focus", id] => json!({"FocusWindow":{"id": id.parse::<u64>()?}}),
        ["monitor", output] if crate::displays::connector(output) => {
            json!({"FocusMonitor":{"output":output}})
        }
        ["move-to-monitor", id, output] if crate::displays::connector(output) => {
            json!({"MoveWindowToMonitor":{"id":id.parse::<u64>()?,"output":output}})
        }
        ["keyboard"] => json!({"SwitchLayout":{"layout":"Next"}}),
        ["keyboard", index] => json!({"SwitchLayout":{"layout":{"Index":index.parse::<u8>()?}}}),
        ["overview"] => json!({"ToggleOverview":{}}),
        ["quit"] => json!({"Quit":{"skip_confirmation":false}}),
        _ => return Err("unsupported compositor action".into()),
    };
    request(json!({"Action":action}))?;
    Ok(())
}

fn id(value: &Value) -> Option<String> {
    value.as_u64().map(|i| i.to_string())
}

fn workspace(w: &Value) -> Option<Value> {
    Some(json!({
        "id":id(&w["id"])?, "index":w["idx"].as_u64()?, "name":w["name"],
        "output":w["output"], "focused":w["is_focused"], "active":w["is_active"],
        "urgent":w["is_urgent"], "activeWindow":id(&w["active_window_id"])
    }))
}

fn window(w: &Value) -> Option<Value> {
    Some(json!({
        "id":id(&w["id"])?, "workspace":id(&w["workspace_id"]),
        "app":w["app_id"].as_str().unwrap_or("").chars().take(256).collect::<String>(),
        "title":w["title"].as_str().unwrap_or("").chars().take(512).collect::<String>(),
        "focused":w["is_focused"], "urgent":w["is_urgent"], "floating":w["is_floating"]
    }))
}

#[derive(Default)]
struct State {
    workspaces: Vec<Value>,
    windows: Vec<Value>,
    keyboard: Value,
}

impl State {
    // Niri sends complete initial snapshots, followed by independent updates.
    // Omit cursor, geometry, timing and unrelated events from the UI stream.
    fn apply(&mut self, event: Value) -> Option<Value> {
        let (kind, change) = event.as_object()?.iter().next()?;
        match kind.as_str() {
            "WorkspacesChanged" => {
                self.workspaces = change["workspaces"]
                    .as_array()?
                    .iter()
                    .filter_map(workspace)
                    .collect();
                self.workspaces.sort_by_key(|w| w["index"].as_u64());
            }
            "WorkspaceActivated" => {
                let target = id(&change["id"])?;
                let output = self.workspaces.iter().find(|w| w["id"] == target)?["output"].clone();
                for w in &mut self.workspaces {
                    let selected = Value::Bool(w["id"] == target);
                    if w["output"] == output {
                        w["active"] = selected.clone();
                    }
                    if change["focused"] == true {
                        w["focused"] = selected;
                    }
                }
            }
            "WorkspaceActiveWindowChanged" => {
                let target = id(&change["workspace_id"])?;
                let space = self.workspaces.iter_mut().find(|w| w["id"] == target)?;
                space["activeWindow"] = json!(id(&change["active_window_id"]));
            }
            "WorkspaceUrgencyChanged" | "WindowUrgencyChanged" => {
                let items = if kind.starts_with("Workspace") {
                    &mut self.workspaces
                } else {
                    &mut self.windows
                };
                let target = id(&change["id"])?;
                items.iter_mut().find(|w| w["id"] == target)?["urgent"] = change["urgent"].clone();
            }
            "WindowsChanged" => {
                self.windows = change["windows"]
                    .as_array()?
                    .iter()
                    .filter_map(window)
                    .collect();
            }
            "WindowOpenedOrChanged" => {
                let next = window(&change["window"])?;
                if next["focused"] == true {
                    for w in &mut self.windows {
                        if w["id"] != next["id"] {
                            w["focused"] = Value::Bool(false);
                        }
                    }
                }
                if let Some(old) = self.windows.iter_mut().find(|w| w["id"] == next["id"]) {
                    if *old == next {
                        return None;
                    }
                    *old = next;
                } else {
                    self.windows.push(next);
                }
            }
            "WindowClosed" => {
                let closed = id(&change["id"])?;
                self.windows.retain(|w| w["id"] != closed);
            }
            "WindowFocusChanged" => {
                let target = id(&change["id"]);
                for w in &mut self.windows {
                    w["focused"] = Value::Bool(w["id"].as_str() == target.as_deref());
                }
            }
            "KeyboardLayoutsChanged" => self.keyboard = change["keyboard_layouts"].clone(),
            "KeyboardLayoutSwitched" => self.keyboard["current_idx"] = change["idx"].clone(),
            _ => return None,
        }
        Some(match kind.as_str() {
            k if k.starts_with("Workspace") => json!({"workspaces": self.workspaces}),
            k if k.starts_with("Window") => json!({"windows": self.windows}),
            _ => json!({"keyboard": self.keyboard}),
        })
    }
}

pub fn watch() -> Result<()> {
    let mut events = request(json!("EventStream"))?;
    let mut state = State::default();
    let mut out = io::stdout().lock();
    loop {
        if let Some(update) = state.apply(frame(&mut events)?) {
            writeln!(out, "{update}")?;
        }
    }
}
