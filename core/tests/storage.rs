//! Drive Storage with a temporary, private XDG cache. No host paths are scanned.
use serde_json::Value;
use std::fs::{self, File};
use std::os::unix::fs::{DirBuilderExt, PermissionsExt, symlink};
use std::path::PathBuf;
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::UNIX_EPOCH;

struct Cache(PathBuf);

impl Cache {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let path = std::env::temp_dir().join(format!(
            "korsi-storage-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::DirBuilder::new().mode(0o700).create(&path).unwrap();
        Self(path)
    }
    fn run(&self, args: &[&str], ok: bool) -> Value {
        let out = Command::new(env!("CARGO_BIN_EXE_korsi-core"))
            .env_clear()
            .env("HOME", &self.0)
            .env("XDG_CACHE_HOME", self.0.join("cache"))
            .arg("storage")
            .args(args)
            .output()
            .unwrap();
        assert_eq!(out.status.success(), ok, "{args:?} {out:?}");
        if ok {
            serde_json::from_slice(&out.stdout).unwrap()
        } else {
            Value::Null
        }
    }
    fn scan(&self) -> Value {
        self.run(&["scan"], true)
    }
    fn change(&self, what: &str, view: &Value, ok: bool) -> Value {
        self.run(
            &[
                what,
                view[if what == "hold" { "ready" } else { "held" }]["revision"]
                    .as_str()
                    .unwrap(),
                "confirm",
            ],
            ok,
        )
    }
    fn png(&self, i: usize) -> PathBuf {
        let path = self.0.join(format!("cache/thumbnails/normal/{i:032x}.png"));
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        fs::write(&path, b"\x89PNG\r\n\x1a\n\0\0\0\rIHDRfixture").unwrap();
        File::open(&path).unwrap().set_modified(UNIX_EPOCH).unwrap();
        path
    }
    fn held(&self) -> PathBuf {
        fs::read_dir(self.0.join("cache/korsi-thumbnails-v1/normal"))
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path()
    }
}

impl Drop for Cache {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap()
    }
}

#[test]
fn scan_preview_hold_restore_and_separate_purge() {
    let c = Cache::new();
    assert!(c.scan()["home"]["total"].as_u64().unwrap() > 0);
    assert!(!c.0.join("cache").exists());
    let p = c.png(1);
    let content = fs::read(&p).unwrap();
    let before = c.scan();
    assert_eq!(before["ready"]["files"].as_array().unwrap().len(), 1);
    c.run(
        &["hold", before["ready"]["revision"].as_str().unwrap()],
        false,
    );
    assert!(p.exists());
    assert!(!c.0.join("cache/korsi-thumbnails-v1").exists());
    let moved = c.change("hold", &before, true);
    assert!(!p.exists());
    assert_eq!(moved["completed"], 1);
    let reviewed = moved["held"]["files"][0].as_str().unwrap();
    assert_eq!(
        c.0.join("cache/korsi-thumbnails-v1").join(reviewed),
        c.held()
    );
    let back = c.change("restore", &moved, true);
    assert_eq!(fs::read(&p).unwrap(), content);
    let held = c.change("hold", &back, true);
    let path = c.held();
    assert!(path.is_file());
    c.change("purge", &before, false);
    assert!(path.is_file());
    assert_eq!(c.change("purge", &held, true)["completed"], 1);
    assert!(!path.exists());
}

#[test]
fn preserve_links_new_files_and_documents() {
    let c = Cache::new();
    let keep = c.png(10);
    let normal = keep.parent().unwrap();
    let picture = c.png(11);
    fs::hard_link(&picture, c.0.join("picture.png")).unwrap();
    let document = c.png(12);
    fs::write(&document, b"user file").unwrap();
    File::open(&document)
        .unwrap()
        .set_modified(UNIX_EPOCH)
        .unwrap();
    let recent = c.png(13);
    File::open(&recent)
        .unwrap()
        .set_modified(std::time::SystemTime::now())
        .unwrap();
    let other = normal.join("notes.png");
    fs::copy(&keep, &other).unwrap();
    let link = normal.join(format!("{:032x}.png", 15));
    symlink(&keep, &link).unwrap();
    let moved = c.change("hold", &c.scan(), true);
    assert_eq!(moved["completed"], 1);
    c.change("purge", &moved, true);
    for p in [picture, document, other, recent] {
        assert!(p.is_file())
    }
    assert!(link.is_symlink());
}

#[test]
fn stale_review_and_restore_collisions_preserve_both_files() {
    let c = Cache::new();
    let p = c.png(1);
    let view = c.scan();
    fs::remove_file(&p).unwrap();
    c.png(1);
    c.png(2);
    c.change("hold", &view, false);
    let held = c.change("hold", &c.scan(), true);
    fs::write(&p, "new thumbnail").unwrap();
    let partial = c.change("restore", &held, true);
    assert_eq!(partial["failed"], 1);
    assert_eq!(partial["completed"], 1);
    assert_eq!(fs::read_to_string(&p).unwrap(), "new thumbnail");
    let staged = c.held();
    fs::write(&staged, "changed").unwrap();
    c.change("purge", &partial, false);
    assert_eq!(c.scan()["held"]["skipped"], 1);
    assert_eq!(fs::read_to_string(staged).unwrap(), "changed");
}

#[test]
fn reject_redirected_or_writable_directories() {
    let c = Cache::new();
    let p = c.png(5);
    let view = c.scan();
    let dir = p.parent().unwrap();
    let previous = c.0.join("saved");
    fs::rename(dir, &previous).unwrap();
    symlink(&previous, dir).unwrap();
    c.change("hold", &view, false);
    c.run(&["scan"], false);
    fs::remove_file(dir).unwrap();
    fs::rename(&previous, dir).unwrap();
    fs::set_permissions(dir, fs::Permissions::from_mode(0o777)).unwrap();
    c.change("hold", &view, false);
    fs::set_permissions(dir, fs::Permissions::from_mode(0o700)).unwrap();
    assert!(p.is_file());
    symlink(&c.0, c.0.join("cache/korsi-thumbnails-v1")).unwrap();
    c.run(&["scan"], false);
}

#[test]
fn persian_cache_path_and_read_only_sessions() {
    let c = Cache::new();
    c.png(1);
    let cache = c.0.join("حافظه");
    fs::rename(c.0.join("cache"), &cache).unwrap();
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_korsi-core"));
    cmd.env_clear()
        .env("HOME", &c.0)
        .env("XDG_CACHE_HOME", &cache)
        .arg("storage");
    let view: Value = serde_json::from_slice(&cmd.arg("scan").output().unwrap().stdout).unwrap();
    assert_eq!(view["cachePath"], cache.to_str().unwrap());
    for flag in ["KORSI_SAFE", "KORSI_SESSION_DIR"] {
        let result = Command::new(env!("CARGO_BIN_EXE_korsi-core"))
            .env_clear()
            .env("HOME", &c.0)
            .env("XDG_CACHE_HOME", &cache)
            .env(flag, "1")
            .args([
                "storage",
                "hold",
                view["ready"]["revision"].as_str().unwrap(),
                "confirm",
            ])
            .output()
            .unwrap();
        assert!(!result.status.success());
        assert!(String::from_utf8_lossy(&result.stderr).contains("read-only"));
    }
    assert!(!cache.join("korsi-thumbnails-v1").exists());
}

#[test]
fn never_process_unreviewed_batches() {
    let c = Cache::new();
    for i in 1..132 {
        c.png(i);
    }
    let scan = c.scan();
    assert_eq!(scan["ready"]["more"], true);
    let held = c.change("hold", &scan, true);
    assert_eq!(held["completed"], 128);
    c.change("hold", &held, false);
    let after = c.change("purge", &held, true);
    assert_eq!(after["ready"]["files"].as_array().unwrap().len(), 3);
    assert_eq!(after["ready"]["more"], false);
}
