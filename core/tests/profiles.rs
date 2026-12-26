//! Exercise the same command boundary that Quickshell uses, with private XDG roots.
use serde_json::{Value, json};
use std::fs::{self, DirBuilder};
use std::io::Write;
use std::os::unix::fs::{DirBuilderExt, PermissionsExt, symlink};
use std::path::PathBuf;
use std::process::{Command, Output, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Sandbox(PathBuf);

impl Sandbox {
    fn new() -> Self {
        static SERIAL: AtomicUsize = AtomicUsize::new(0);
        let path = std::env::temp_dir().join(format!(
            "korsi-test-{}-{}",
            std::process::id(),
            SERIAL.fetch_add(1, Ordering::Relaxed)
        ));
        DirBuilder::new().mode(0o700).create(&path).unwrap();
        Self(path)
    }

    fn path(&self, name: &str) -> PathBuf {
        self.0.join("korsi/preview").join(name)
    }

    fn command(&self) -> Command {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_korsi-core"));
        cmd.env_clear().env("XDG_CONFIG_HOME", &self.0);
        cmd
    }

    fn call(&self, args: &[&str], data: &[u8], ok: bool) -> Output {
        let mut child = self
            .command()
            .args(args)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap();
        child.stdin.take().unwrap().write_all(data).unwrap();
        let out = child.wait_with_output().unwrap();
        assert_eq!(out.status.success(), ok, "{args:?}: {out:?}");
        assert_eq!(out.stderr.is_empty(), ok, "{args:?}: {out:?}");
        out
    }

    fn export(&self) -> Value {
        let out = self.call(&["profile", "export"], b"", true);
        serde_json::from_slice(&out.stdout).unwrap()
    }

    fn apply(&self, layout: &str) {
        self.call(&["profile", "apply", layout], b"", true);
    }

    fn import(&self, profile: &Value, ok: bool) {
        self.call(&["profile", "import"], profile.to_string().as_bytes(), ok);
    }
}

impl Drop for Sandbox {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

fn catalog() -> Value {
    serde_json::from_str(include_str!("../../themes/aurora.json")).unwrap()
}

#[test]
fn info_reports_the_saved_design_without_escapes_or_paths() {
    let env = Sandbox::new();
    env.apply("canvas");
    let out = env.call(&["info"], b"", true);
    let text = String::from_utf8(out.stdout).unwrap();
    assert!(text.contains(concat!("Korsi Desktop ", env!("CARGO_PKG_VERSION"))));
    assert!(text.contains("Canvas") && text.contains("Off"));
    assert!(!text.contains(['/', '\x1b']));
}

#[test]
fn reads_and_validation_do_not_create_a_profile() {
    let env = Sandbox::new();
    let profile = env.export();
    assert_eq!(profile, catalog()["defaults"]);
    let out = env.call(&["profile", "list"], b"", true);
    assert_eq!(out.stdout, b"flow\nedge\nfocus\ncanvas\n");
    env.call(
        &["profile", "validate"],
        profile.to_string().as_bytes(),
        true,
    );
    env.call(&["doctor"], b"", true);
    assert!(!env.0.join("korsi").exists());
}

#[test]
fn schema_rejects_unknown_missing_duplicate_and_malformed_fields() {
    let env = Sandbox::new();
    let mut p = env.export();
    p["command"] = json!("example");
    env.import(&p, false);
    p.as_object_mut().unwrap().remove("gap");
    env.import(&p, false);
    p.as_object_mut().unwrap().remove("command");
    env.import(&p, false);
    let default = env.export().to_string();
    let duplicate = default.replacen('{', "{\"theme\":\"tide\",", 1);
    let trailing = format!("{default} false");
    for data in ["", "{", "[]", "null", &duplicate, &trailing] {
        env.call(&["profile", "import"], data.as_bytes(), false);
    }
    env.call(&["profile", "import"], &[0xff], false);
    let mut bytes = default.into_bytes();
    bytes.resize(16 * 1024, b' ');
    env.call(&["profile", "validate"], &bytes, true);
    bytes.push(b' ');
    env.call(&["profile", "import"], &bytes, false);
    assert!(!env.path("current.json").exists());
}

#[test]
fn invalid_values_never_replace_a_good_file_or_its_backup() {
    let env = Sandbox::new();
    env.apply("canvas");
    let good = env.export();
    let backup = fs::read(env.path("previous.json")).unwrap();
    for (key, invalid) in [
        ("version", json!(2)),
        ("theme", json!("other")),
        ("wallpaper", json!("../elsewhere")),
        ("barHeight", json!(48.2)),
        ("layout", json!(null)),
        ("opacity", json!("98")),
        ("gap", json!(-1)),
        ("dockSize", json!(61)),
        ("variant", json!({"light": true})),
        ("borders", json!(1)),
        ("easing", json!("sine")),
    ] {
        let mut p = good.clone();
        p[key] = invalid;
        env.import(&p, false);
    }
    env.call(&["profile", "apply", "unknown"], b"", false);
    env.call(&["profile", "apply", "edge", "extra"], b"", false);
    assert_eq!(env.export(), good);
    assert_eq!(fs::read(env.path("previous.json")).unwrap(), backup);
}

#[test]
fn supported_designs_and_limits_round_trip() {
    let env = Sandbox::new();
    let spec = catalog();
    let mut p = env.export();
    for i in [0, 1] {
        for (name, limits) in spec["ranges"].as_object().unwrap() {
            p[name] = limits[i].clone();
        }
        env.import(&p, true);
        assert_eq!(env.export(), p);
    }
    for (key, options) in spec["choices"].as_object().unwrap() {
        for choice in options.as_array().unwrap() {
            p[key] = choice.clone();
            env.import(&p, true);
        }
    }
    for theme in spec["themes"].as_array().unwrap() {
        p["theme"] = theme["id"].clone();
        env.import(&p, true);
    }
    for w in spec["wallpapers"].as_array().unwrap() {
        p["wallpaper"] = json!(w.as_str().unwrap().to_ascii_lowercase());
        env.call(&["profile", "save", &p.to_string()], b"", true);
        assert_eq!(env.export(), p);
    }
    for layout in spec["layouts"].as_array().unwrap() {
        env.apply(layout["id"].as_str().unwrap());
        p["layout"] = layout["id"].clone();
        for key in ["bar", "dock", "clock", "notes"] {
            p[key] = layout[key].clone();
        }
        assert_eq!(env.export(), p);
    }
}

#[test]
fn restore_swaps_valid_files_and_recovers_corruption() {
    let env = Sandbox::new();
    let restore = ["profile", "restore"];
    env.call(&restore, b"", false);
    env.apply("edge");
    let first = env.export();
    env.apply("canvas");
    let second = env.export();
    env.import(&second, true); // A no-op must not erase the previous design.
    env.call(&restore, b"", true);
    assert_eq!(env.export(), first);
    env.call(&restore, b"", true);
    assert_eq!(env.export(), second);
    fs::write(env.path("current.json"), b"{broken").unwrap();
    env.call(&["doctor"], b"", false);
    env.import(&second, false);
    env.call(&restore, b"", true);
    assert_eq!(env.export(), first);
    fs::remove_file(env.path("current.json")).unwrap();
    env.call(&restore, b"", true);
    assert_eq!(env.export(), first);
    fs::write(env.path("previous.json"), b"invalid").unwrap();
    env.call(&restore, b"", false);
    assert_eq!(env.export(), first);
}

#[test]
fn failed_writes_leave_the_active_profile_usable() {
    let env = Sandbox::new();
    env.apply("focus");
    let current = env.export();
    let backup = fs::read(env.path("previous.json")).unwrap();
    for name in [".current.json.tmp", ".previous.json.tmp"] {
        fs::create_dir(env.path(name)).unwrap();
        env.call(&["profile", "apply", "canvas"], b"", false);
        fs::remove_dir(env.path(name)).unwrap();
        assert_eq!(env.export(), current);
        assert_eq!(fs::read(env.path("previous.json")).unwrap(), backup);
        assert_eq!(fs::read_dir(env.path("")).unwrap().count(), 2);
    }
    fs::write(env.path(".current.json.tmp"), b"interrupted").unwrap();
    env.apply("edge");
    assert_eq!(env.export()["layout"], "edge");
    assert!(!env.path(".current.json.tmp").exists());
}

#[test]
fn refuses_non_regular_profiles_and_uses_private_permissions() {
    let env = Sandbox::new();
    env.apply("canvas");
    for (name, mode) in [
        ("", 0o700),
        ("current.json", 0o600),
        ("previous.json", 0o600),
    ] {
        let permissions = fs::metadata(env.path(name)).unwrap().permissions();
        assert_eq!(permissions.mode() & 0o777, mode);
    }
    fs::remove_file(env.path("current.json")).unwrap();
    symlink(env.path("previous.json"), env.path("current.json")).unwrap();
    env.call(&["profile", "export"], b"", false);
    env.call(&["profile", "restore"], b"", false);
    assert!(env.path("current.json").is_symlink());
}

#[test]
fn writers_serialize_and_keep_one_recovery_point() {
    let env = Sandbox::new();
    let mut writers = Vec::new();
    for name in ["edge", "focus", "canvas", "flow"]
        .into_iter()
        .cycle()
        .take(16)
    {
        writers.push(
            env.command()
                .args(["profile", "apply", name])
                .spawn()
                .unwrap(),
        );
    }
    for mut writer in writers {
        assert!(writer.wait().unwrap().success());
    }
    let latest = env.export();
    env.call(&["profile", "restore"], b"", true);
    assert_ne!(latest, env.export());
    assert_eq!(fs::read_dir(env.path("")).unwrap().count(), 2);
}

#[test]
fn relative_xdg_roots_fall_back_to_an_absolute_home() {
    let env = Sandbox::new();
    let mut cmd = env.command();
    cmd.env("XDG_CONFIG_HOME", "relative")
        .args(["profile", "apply", "edge"]);
    assert!(!cmd.output().unwrap().status.success());
    cmd.env("HOME", &env.0);
    assert!(cmd.output().unwrap().status.success());
    assert!(env.0.join(".config/korsi/preview/current.json").is_file());
}
