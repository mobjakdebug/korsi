//! Drive the same processes as the live shell. All paths, IPC and desktop
//! entries belong to a private fixture, with a recording stand-in for GIO.
use serde_json::{Value, json};
use std::fs::{self, DirBuilder};
use std::io::{BufRead, BufReader, Write};
use std::os::unix::fs::{DirBuilderExt, MetadataExt, PermissionsExt, symlink};
use std::os::unix::net::UnixListener;
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Duration;

struct Session(PathBuf);

impl Session {
    fn new() -> Self {
        static COUNT: AtomicUsize = AtomicUsize::new(0);
        let root = std::env::temp_dir().join(format!(
            "korsi-live-{}-{}",
            std::process::id(),
            COUNT.fetch_add(1, Ordering::Relaxed)
        ));
        DirBuilder::new().mode(0o700).create(&root).unwrap();
        for dir in ["applications", "system/applications", "korsi.test"] {
            fs::create_dir_all(root.join(dir)).unwrap();
        }
        let gio = root.join("gio");
        fs::write(
            &gio,
            "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$HOME/request\"\n",
        )
        .unwrap();
        fs::set_permissions(gio, fs::Permissions::from_mode(0o700)).unwrap();
        Self(root)
    }

    fn command(&self) -> Command {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_korsi-core"));
        cmd.env_clear()
            .env("HOME", &self.0)
            .env("PATH", &self.0)
            .env("LANG", "fa_IR.UTF-8")
            .env("XDG_CURRENT_DESKTOP", "Korsi:niri")
            .env("XDG_CONFIG_HOME", &self.0)
            .env("XDG_DATA_HOME", &self.0)
            .env("XDG_DATA_DIRS", self.0.join("system"))
            .env("XDG_RUNTIME_DIR", &self.0)
            .env("KORSI_SESSION_DIR", self.0.join("korsi.test"))
            .env("NIRI_SOCKET", self.0.join("niri.sock"));
        cmd
    }

    fn run(&self, args: &[&str], ok: bool) -> Value {
        let out = self.command().args(args).output().unwrap();
        assert_eq!(out.status.success(), ok, "{args:?}: {out:?}");
        assert_eq!(out.stderr.is_empty(), ok, "{args:?}: {out:?}");
        if out.stdout.is_empty() {
            Value::Null
        } else {
            serde_json::from_slice(&out.stdout).unwrap()
        }
    }

    fn entry(&self, id: &str, fields: &str) {
        fs::write(
            self.0.join(format!("applications/{id}.desktop")),
            format!("[Desktop Entry]\nType=Application\nName={id}\nExec=example %U\n{fields}\n"),
        )
        .unwrap();
    }

    fn request(&self, args: &[&str], reply: &str, ok: bool) -> (Value, Vec<Value>) {
        let path = self.0.join("niri.sock");
        let listener = UnixListener::bind(&path).unwrap();
        let child = self
            .command()
            .args(args)
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap();
        let mut socket = listener.accept().unwrap().0;
        socket
            .set_read_timeout(Some(Duration::from_secs(3)))
            .unwrap();
        let mut request = String::new();
        BufReader::new(&socket).read_line(&mut request).unwrap();
        socket.write_all(reply.as_bytes()).unwrap();
        drop(socket);
        let out = child.wait_with_output().unwrap();
        assert_eq!(out.status.success(), ok, "{args:?}: {out:?}");
        assert!(!String::from_utf8_lossy(&out.stderr).contains("panicked"));
        fs::remove_file(path).unwrap();
        let updates = out
            .stdout
            .lines()
            .map(|s| serde_json::from_str(&s.unwrap()).unwrap())
            .collect();
        (serde_json::from_str(&request).unwrap(), updates)
    }
}

impl Drop for Session {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn application_precedence_visibility_and_localization() {
    let s = Session::new();
    for (name, fields) in [
        (
            "visible",
            "OnlyShowIn=Korsi;\nTryExec=gio\nName[fa_IR]=کرسی\nKeywords=design;shell;\nStartupWMClass=Window",
        ),
        ("hidden", "Hidden=true"),
        ("private", "NoDisplay=true"),
        ("wrong", "OnlyShowIn=GNOME;"),
        ("excluded", "NotShowIn=niri;"),
        ("missing", "TryExec=not-installed"),
    ] {
        s.entry(name, fields);
    }
    for name in ["hidden", "visible"] {
        fs::write(
            s.0.join(format!("system/applications/{name}.desktop")),
            "[Desktop Entry]\nType=Application\nName=System\nExec=system\n",
        )
        .unwrap();
    }
    fs::write(
        s.0.join("applications/folder.desktop"),
        "[Desktop Entry]\nType=Directory\nName=Folder\n",
    )
    .unwrap();
    fs::write(
        s.0.join("applications/no-command.desktop"),
        "[Desktop Entry]\nType=Application\nName=Blank\n",
    )
    .unwrap();
    fs::write(
        s.0.join("applications/dbus.desktop"),
        "[Desktop Entry]\nType=Application\nName=Activated\nDBusActivatable=true\n",
    )
    .unwrap();
    let apps = s.run(&["apps", "list"], true);
    assert_eq!(apps.as_array().unwrap().len(), 2, "{apps}");
    assert_eq!(apps[0]["id"], "dbus");
    assert_eq!(apps[1]["name"], "کرسی");
    assert_eq!(apps[1]["class"], "Window");
    assert!(apps[1]["keywords"].as_str().unwrap().contains("design"));
    assert!(apps[1].get("exec").is_none());
    assert!(!s.0.join("request").exists());
}

#[test]
fn launching_rechecks_the_installed_id_and_passes_one_path_to_gio() {
    let s = Session::new();
    s.entry("Test App", "");
    let app = s.0.join("applications/Test App.desktop");
    for name in [
        "Test",
        "Test App.desktop",
        "../Test App",
        app.to_str().unwrap(),
    ] {
        s.run(&["apps", "launch", name], false);
    }
    assert!(!s.0.join("request").exists());
    s.run(&["apps", "launch", "Test App"], true);
    assert_eq!(
        fs::read_to_string(s.0.join("request")).unwrap(),
        format!("launch\n{}\n", app.display())
    );
    s.entry("Test App", "Hidden=true");
    s.run(&["apps", "launch", "Test App"], false);
}

#[test]
fn dock_is_bounded_private_and_recoverable_independently_of_appearance() {
    let s = Session::new();
    let dock = s.0.join("korsi/dock");
    s.entry("foot", "");
    assert_eq!(s.run(&["apps", "pins"], true), json!(["foot"]));
    assert!(!dock.exists());
    s.run(&["apps", "pin", "absent"], false);
    s.run(&["apps", "unpin", "../hidden"], false);
    for i in 1..=12 {
        let id = format!("App{i}");
        s.entry(&id, "");
        s.run(&["apps", "pin", &id], i != 12);
    }
    let full = s.run(&["apps", "pins"], true);
    assert_eq!(full.as_array().unwrap().len(), 12);
    assert_eq!(s.run(&["apps", "pin", "App4"], true), full);
    let fewer = s.run(&["apps", "unpin", "foot"], true);
    assert_eq!(fewer.as_array().unwrap().len(), 11);
    assert!(!s.0.join("korsi/preview").exists());
    assert_eq!(fs::read_dir(&dock).unwrap().count(), 2);
    let current = dock.join("current.json");
    assert_eq!(fs::metadata(&current).unwrap().mode() & 0o777, 0o600);
    for data in [
        "{",
        "[\"duplicate\",\"duplicate\"]",
        "[\"/tmp/app\"]",
        "[42]",
    ] {
        fs::write(&current, data).unwrap();
        s.run(&["apps", "pins"], false);
        s.run(&["apps", "pin", "App12"], false);
        assert_eq!(fs::read_to_string(&current).unwrap(), data);
    }
    s.run(&["apps", "restore-pins"], true);
    assert_eq!(s.run(&["apps", "pins"], true), full);
    fs::remove_file(&current).unwrap();
    symlink(dock.join("previous.json"), &current).unwrap();
    s.run(&["apps", "restore-pins"], false);
    assert!(current.is_symlink());
}

#[test]
fn recent_documents_are_local_non_private_and_rechecked_before_open() {
    let s = Session::new();
    let list = ["recent", "list"];
    assert_eq!(s.run(&list, true), json!([]));
    let xbel = s.0.join("recently-used.xbel");
    for file in ["a & b.txt", "c.txt", "private", "launcher.Desktop", "other"] {
        fs::write(s.0.join(file), "test").unwrap();
    }
    symlink(s.0.join("c.txt"), s.0.join("link")).unwrap();
    let base = format!("file://{}", s.0.display());
    fs::write(
        &xbel,
        format!(
            r#"<xbel xmlns:b="http://www.freedesktop.org/standards/desktop-bookmarks">
      <bookmark href="{base}/a%20&amp;%20b.txt" modified="2025-01-02T01:02:03Z"/>
      <bookmark href="{base}/c.txt" modified="2026-01-02T01:02:03Z"></bookmark>
      <bookmark href="{base}/private"><info><metadata><b:private/></metadata></info></bookmark>
      <bookmark href="{base}/c.txt"/><bookmark href="{base}/link"/>
      <bookmark href="{base}/gio"/><bookmark href="{base}/missing"/>
      <bookmark href="{base}/launcher.Desktop"/><bookmark href="{base}/system"/>
      <bookmark href="https://example.invalid/test"/><bookmark href="file://server/share"/>
    </xbel>"#
        ),
    )
    .unwrap();
    let docs = s.run(&list, true);
    assert_eq!(docs.as_array().unwrap().len(), 2, "{docs}");
    assert_eq!(docs[0]["name"], "c.txt");
    assert_eq!(docs[1]["name"], "a & b.txt");
    let path = docs[1]["path"].as_str().unwrap();
    s.run(
        &["recent", "open", s.0.join("other").to_str().unwrap()],
        false,
    );
    s.run(&["recent", "open", path], true);
    assert_eq!(
        fs::read_to_string(s.0.join("request")).unwrap(),
        format!("open\n{path}\n")
    );
    fs::remove_file(path).unwrap();
    s.run(&["recent", "open", path], false);
    fs::write(&xbel, "<xbel><bookmark></xbel>").unwrap();
    s.run(&list, false);
    fs::File::create(xbel)
        .unwrap()
        .set_len(4 * 1024 * 1024 + 1)
        .unwrap();
    s.run(&list, false);
}

#[test]
fn niri_actions_are_typed_and_lossless() {
    let s = Session::new();
    let handled = "{\"Ok\":\"Handled\"}\n";
    let large = u64::MAX.to_string();
    for (args, action) in [
        (
            vec!["niri", "workspace", &large],
            json!({"FocusWorkspace":{"reference":{"Id":u64::MAX}}}),
        ),
        (
            vec!["niri", "focus", &large],
            json!({"FocusWindow":{"id":u64::MAX}}),
        ),
        (
            vec!["niri", "monitor", "DP-2"],
            json!({"FocusMonitor":{"output":"DP-2"}}),
        ),
        (
            vec!["niri", "move-to-monitor", &large, "eDP-1"],
            json!({"MoveWindowToMonitor":{"id":u64::MAX,"output":"eDP-1"}}),
        ),
        (
            vec!["niri", "keyboard"],
            json!({"SwitchLayout":{"layout":"Next"}}),
        ),
        (
            vec!["niri", "keyboard", "1"],
            json!({"SwitchLayout":{"layout":{"Index":1}}}),
        ),
        (vec!["niri", "overview"], json!({"ToggleOverview":{}})),
        (
            vec!["niri", "quit"],
            json!({"Quit":{"skip_confirmation":false}}),
        ),
    ] {
        let (request, updates) = s.request(&args, handled, true);
        assert_eq!(request, json!({"Action":action}));
        assert!(updates.is_empty());
    }
    s.request(&["niri", "keyboard"], "{\"Err\":\"failed\"}\n", false);
    s.request(&["niri", "keyboard"], "{\"Ok\":\"Handled\"}", false);
    s.run(&["niri", "focus", "-2"], false);
    for index in ["-1", "256", "", "1.5", "Next"] {
        s.run(&["niri", "keyboard", index], false);
    }
    s.run(&["niri", "monitor", ""], false);
    s.run(&["niri", "move-to-monitor", &large, "a\nb"], false);
    s.run(&["niri", "spawn", "test"], false);
}

#[test]
fn niri_snapshots_deltas_and_disconnect() {
    let s = Session::new();
    let stream = [
        json!({"Ok":"Handled"}),
        json!({"WorkspacesChanged":{"workspaces":[
            {"id":4,"idx":2,"output":"one"}, {"id":u64::MAX,"idx":1,"output":"one","is_active":true},
            {"id":8,"idx":1,"output":"two","is_active":true} ]}}),
        json!({"WorkspaceActivated":{"id":4,"focused":true}}),
        json!({"WorkspaceUrgencyChanged":{"id":8,"urgent":true}}),
        json!({"WindowsChanged":{"windows":[{"id":u64::MAX,"workspace_id":4,"title":"a".repeat(600),"is_focused":true}]}}),
        json!({"WindowOpenedOrChanged":{"window":{"id":2,"workspace_id":8,"is_focused":true,"app_id":"foot"}}}),
        json!({"WindowOpenedOrChanged":{"window":{"id":2,"workspace_id":8,"is_focused":true,"app_id":"foot"}}}),
        json!({"WindowLayoutsChanged":{"changes":[]}}),
        json!({"WindowUrgencyChanged":{"id":2,"urgent":true}}),
        json!({"WindowFocusChanged":{"id":null}}),
        json!({"WindowClosed":{"id":2}}),
        json!({"KeyboardLayoutsChanged":{"keyboard_layouts":{"names":["English", "Persian"],"current_idx":0}}}),
        json!({"KeyboardLayoutSwitched":{"idx":1}}),
        json!({"WorkspaceActiveWindowChanged":{"workspace_id":4,"active_window_id":u64::MAX}}),
        json!({"WorkspaceActiveWindowChanged":{"workspace_id":4,"active_window_id":null}}),
    ].iter().map(|v|format!("{v}\n")).collect::<String>();
    // EOF is an error: Quickshell must reconnect and get fresh snapshots.
    let (request, updates) = s.request(&["niri", "watch"], &stream, false);
    assert_eq!(request, "EventStream");
    assert_eq!(updates.len(), 12);
    assert_eq!(
        updates[10]["workspaces"][2]["activeWindow"],
        u64::MAX.to_string()
    );
    assert!(updates[11]["workspaces"][2]["activeWindow"].is_null());
    assert_eq!(updates[0]["workspaces"][0]["id"], u64::MAX.to_string());
    assert_eq!(updates[1]["workspaces"][0]["active"], false);
    assert_eq!(updates[1]["workspaces"][1]["active"], true);
    assert_eq!(updates[1]["workspaces"][2]["focused"], true);
    assert_eq!(updates[2]["workspaces"][1]["urgent"], true);
    assert_eq!(
        updates[3]["windows"][0]["title"].as_str().unwrap().len(),
        512
    );
    assert_eq!(updates[4]["windows"][0]["focused"], false);
    assert_eq!(updates[5]["windows"][1]["urgent"], true);
    assert_eq!(updates[6]["windows"][1]["focused"], false);
    assert_eq!(updates[7]["windows"].as_array().unwrap().len(), 1);
    assert_eq!(updates[7]["windows"][0]["id"], u64::MAX.to_string());
    assert_eq!(
        updates[9]["keyboard"],
        json!({"names":["English", "Persian"],"current_idx":1})
    );
}

fn output(scale: f64) -> Value {
    json!({"name":"DP-1", "make":"Korsi", "model":"Test", "serial":"private-123",
        "modes":[{"refresh_rate":59940}], "current_mode":0,
        "logical":{"x":-1024,"y":40,"width":1024,"height":640,"scale":scale}})
}

#[test]
fn displays_sorted_active_only_and_no_hardware_identifiers() {
    let s = Session::new();
    let mut other = output(1.5);
    other["name"] = "HDMI-A-1".into();
    other["logical"]["x"] = 0.into();
    let list = json!({"Ok":{"Outputs":{
        "HDMI-A-1":other, "DP-1":output(1.25), "DP-2":{"name":"DP-2","logical":null},
        "wrong":output(1.0), "off":{"name":"off","logical":{"width":0,"height":480,"scale":1.0}}
    }}});
    let (req, rows) = s.request(&["niri", "displays"], &format!("{list}\n"), true);
    assert_eq!(req, "Outputs");
    assert_eq!(rows[0].as_array().unwrap().len(), 2);
    assert_eq!(
        rows[0][0],
        json!({"name":"DP-1","scale":1.25,"x":-1024,"y":40,
        "width":1024,"height":640,"refresh":59940})
    );
    assert_eq!(rows[0][1]["name"], "HDMI-A-1");
    assert!(!rows[0].to_string().contains("private-123"));
    s.request(&["niri", "displays"], "{\"Ok\":\"Handled\"}\n", false);
}

#[test]
fn scale_guards_require_exclusive_access_to_the_private_session() {
    let s = Session::new();
    let socket = UnixListener::bind(s.0.join("niri.sock")).unwrap();
    socket.set_nonblocking(true).unwrap();
    let dir = s.0.join("korsi.test");
    let locked = fs::File::open(&dir).unwrap();
    locked.lock().unwrap();
    let args = ["niri", "try-scale", "DP-1", "1.25", "150"];
    s.run(&args, false);
    drop(locked);
    let link = s.0.join("korsi.link");
    symlink(&dir, &link).unwrap();
    for invalid in [&s.0, &link, &s.0.join("applications")] {
        let out = s
            .command()
            .env("KORSI_SESSION_DIR", invalid)
            .args(args)
            .output()
            .unwrap();
        assert!(!out.status.success());
    }
    // No rejected trial should even reach Niri.
    assert_eq!(
        socket.accept().unwrap_err().kind(),
        std::io::ErrorKind::WouldBlock
    );
}

#[test]
fn stale_or_unreadable_scale_requests_do_not_change_an_output() {
    let s = Session::new();
    for (scale, target) in [(1.0, "150"), (1.25, "125"), (1.25, "175")] {
        let list = json!({"Ok":{"Outputs":{"DP-1":output(scale)}}});
        let (req, _) = s.request(
            &["niri", "guard-scale", "DP-1", "1.25", target],
            &format!("{list}\n"),
            false,
        );
        assert_eq!(req, "Outputs");
    }
    for target in ["0", "-1", "101", "125.5", "275", "NaN"] {
        s.run(&["niri", "guard-scale", "DP-1", "1.25", target], false);
    }
}

// Script exact exchanges with a compositor, including dropped acknowledgements
// and a physical output being replaced in the middle of a trial.
fn trial(answer: &str, ack: Option<&str>, snapshots: &[Value], expected: &str) {
    let s = Session::new();
    let listener = UnixListener::bind(s.0.join("niri.sock")).unwrap();
    listener.set_nonblocking(true).unwrap();
    let mut child = s
        .command()
        .args(["niri", "try-scale", "DP-1", "1.25", "150"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut input = child.stdin.take().unwrap();
    input.write_all(answer.as_bytes()).unwrap();
    drop(input);
    let until = std::time::Instant::now() + Duration::from_secs(5);
    let mut requests = Vec::new();
    let mut scale = 1.25;
    let mut checked = false;
    let mut ready = false;
    let mut after = snapshots.iter();
    while child.try_wait().unwrap().is_none() {
        assert!(std::time::Instant::now() < until, "{requests:?}");
        let Ok((mut sock, _)) = listener.accept() else {
            std::thread::sleep(Duration::from_millis(2));
            continue;
        };
        sock.set_read_timeout(Some(Duration::from_secs(2))).unwrap();
        let mut line = String::new();
        BufReader::new(&sock).read_line(&mut line).unwrap();
        let req: Value = serde_json::from_str(&line).unwrap();
        if req == "Outputs" {
            let row = if scale == 1.25 {
                output(scale)
            } else if !checked {
                // One stale frame is normal even if the reply was lost.
                checked = true;
                output(1.25)
            } else if !ready && ack == Some("Applied") {
                ready = true;
                output(scale)
            } else {
                after.next().or_else(|| snapshots.last()).unwrap().clone()
            };
            writeln!(sock, "{}", json!({"Ok":{"Outputs":{"DP-1":row}}})).unwrap();
        } else {
            assert_eq!(req["Output"]["output"], "DP-1");
            scale = req["Output"]["action"]["Scale"]["scale"]["Specific"]
                .as_f64()
                .unwrap();
            requests.push(scale);
            if let Some(reply) = if scale == 1.25 { Some("Applied") } else { ack } {
                writeln!(sock, "{}", json!({"Ok":{"OutputConfigChanged":reply}})).unwrap();
            }
        }
    }
    let out = child.wait_with_output().unwrap();
    assert_eq!(out.status.success(), !expected.is_empty(), "{out:?}");
    let response = if expected.is_empty() && ready {
        "ready\n"
    } else {
        expected
    };
    assert_eq!(String::from_utf8(out.stdout).unwrap(), response);
    assert_eq!(
        requests,
        if expected.ends_with("restored\n") {
            vec![1.5, 1.25]
        } else {
            vec![1.5]
        }
    );
}

#[test]
fn display_trial_keep_revert_and_shell_loss() {
    for input in ["undo\n", "", "ke", "nope\n"] {
        trial(input, Some("Applied"), &[output(1.5)], "ready\nrestored\n");
    }
    trial("keep\n", Some("Applied"), &[output(1.5)], "ready\nkept\n");
    trial("keep\n", None, &[output(1.5)], "restored\n");
}

#[test]
fn display_trial_undo_on_brief_reconnection() {
    let snapshots = [Value::Null, output(1.5)];
    trial("keep\n", Some("Applied"), &snapshots, "ready\nrestored\n");
    trial("undo\n", Some("Applied"), &snapshots, "ready\nrestored\n");
    trial("keep\n", Some("OutputWasMissing"), &snapshots, "restored\n");
}

#[test]
fn display_trial_does_not_overwrite_an_external_change_or_replacement() {
    let mut swapped = output(1.5);
    swapped["serial"] = "replacement".into();
    trial("undo\n", Some("Applied"), &[Value::Null, swapped], "");
    trial("undo\n", Some("Applied"), &[output(1.0)], "");
    trial("keep\n", Some("Applied"), &[Value::Null], "");
    trial("keep\n", Some("OutputWasMissing"), &[Value::Null], "");
}

#[test]
fn kdl_is_a_validated_private_include_and_unchanged_styles_do_not_reload() {
    let s = Session::new();
    let mut p = s.run(&["profile", "export"], true);
    p["theme"] = json!("contrast");
    p["reduceMotion"] = json!(true);
    p["borders"] = json!(false);
    p["gap"] = json!(23);
    let style = ["niri", "style", &p.to_string()];
    s.run(&style, true);
    let file = s.0.join("korsi.test/appearance.kdl");
    let meta = fs::metadata(&file).unwrap();
    assert_eq!(meta.mode() & 0o777, 0o600);
    let kdl = fs::read_to_string(&file).unwrap();
    for token in [
        "gaps 23",
        "#FFE453",
        "focus-ring { on;",
        "shadow { off;",
        "animations { off;",
        "Mod+Space repeat=false",
        "Mod+Comma repeat=false",
    ] {
        assert!(kdl.contains(token), "{kdl}");
    }
    s.run(&style, true);
    p["gap"] = json!("0; spawn");
    s.run(&["niri", "style", &p.to_string()], false);
    assert_eq!(meta.ino(), fs::metadata(&file).unwrap().ino());
    assert!(
        !s.command()
            .env("KORSI_SESSION_DIR", &s.0)
            .args(style)
            .output()
            .unwrap()
            .status
            .success()
    );
    assert!(!s.0.join("appearance.kdl").exists());
    fs::remove_file(&file).unwrap();
    symlink(s.0.join("gio"), &file).unwrap();
    s.run(&style, false);
    assert!(file.is_symlink());
}

#[test]
fn style_uses_fixed_shortcuts_and_palette_accents() {
    let s = Session::new();
    let mut p = s.run(&["profile", "defaults"], true);
    p["accent"] = json!("rose");
    p["launcherKey"] = json!("k");
    p["studioKey"] = json!("i");
    let file = s.0.join("korsi.test/appearance.kdl");
    for (theme, expected) in [
        ("tide", "#FFADC8"),
        ("porcelain", "#A11B52"),
        ("contrast", "#FFE453"),
    ] {
        p["theme"] = json!(theme);
        s.run(&["niri", "style", &p.to_string()], true);
        let kdl = fs::read_to_string(&file).unwrap();
        assert!(kdl.contains(expected) && kdl.contains("Mod+K ") && kdl.contains("Mod+I "));
    }
    p["studioKey"] = json!("anything else");
    s.run(&["niri", "style", &p.to_string()], false);
}
