use crate::{Result, applications, profile};
use serde_json::{Value, json};
use std::env;
use std::fs::{self, DirBuilder, File, OpenOptions};
use std::io::{ErrorKind, Read, Write};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::path::PathBuf;

pub(crate) const ACTIVE: &str = "current.json";
pub(crate) const BACKUP: &str = "previous.json";

pub struct Store(pub PathBuf);

impl Store {
    pub(crate) fn directory(name: &str) -> Result<Self> {
        let base = env::var_os("XDG_CONFIG_HOME")
            .map(PathBuf::from)
            .filter(|p| p.is_absolute())
            .or_else(|| {
                env::var_os("HOME")
                    .map(PathBuf::from)
                    .filter(|p| p.is_absolute())
                    .map(|p| p.join(".config"))
            })
            .ok_or("set HOME or XDG_CONFIG_HOME to an absolute path")?;
        Ok(Store(base.join("korsi").join(name)))
    }

    pub fn user() -> Result<Self> {
        Self::directory("preview")
    }

    pub fn dock() -> Result<Self> {
        Self::directory("dock")
    }

    fn read(&self, name: &str) -> Result<Value> {
        let path = self.0.join(name);
        match path.symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound && name == ACTIVE => {
                Ok(profile::catalog()["defaults"].clone())
            }
            Err(e) => Err(e.into()),
            Ok(meta) if meta.is_file() => profile::read(&path),
            Ok(_) => Err(format!("expected a regular file: {name}").into()),
        }
    }

    pub fn export(&self) -> Result<Value> {
        self.read(ACTIVE)
    }

    pub(crate) fn lock(&self) -> Result<File> {
        DirBuilder::new()
            .recursive(true)
            .mode(0o700)
            .create(&self.0)?;
        let dir = File::open(&self.0)?;
        dir.lock()?;
        Ok(dir)
    }

    fn stage(&self, name: &str, value: &Value) -> Result<PathBuf> {
        let tmp = self.0.join(format!(".{name}.tmp"));
        // Writers hold the directory lock, so a left-over temporary is stale.
        if let Err(e) = fs::remove_file(&tmp)
            && e.kind() != ErrorKind::NotFound
        {
            return Err(e.into());
        }
        let mut file = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&tmp)?;
        let result = (|| -> Result<()> {
            serde_json::to_writer_pretty(&mut file, value)?;
            writeln!(file)?;
            file.sync_all()?;
            Ok(())
        })();
        if let Err(error) = result {
            let _ = fs::remove_file(tmp);
            return Err(error);
        }
        Ok(tmp)
    }

    pub(crate) fn commit(&self, dir: &File, old: Option<&Value>, new: &Value) -> Result<()> {
        if old == Some(new) && self.0.join(ACTIVE).is_file() {
            return Ok(());
        }
        // Finish writing the proposed profile before rotating the last recovery
        // point. A reader sees either a complete old file or a complete new one.
        let next = self.stage(ACTIVE, new)?;
        let result = (|| -> Result<()> {
            if let Some(old) = old {
                let previous = self.stage(BACKUP, old)?;
                if let Err(error) = fs::rename(&previous, self.0.join(BACKUP)) {
                    let _ = fs::remove_file(previous);
                    return Err(error.into());
                }
                dir.sync_all()?;
            }
            fs::rename(&next, self.0.join(ACTIVE))?;
            dir.sync_all()?;
            Ok(())
        })();
        if result.is_err() {
            let _ = fs::remove_file(next);
        }
        result
    }

    pub fn save(&self, new: &Value) -> Result<()> {
        profile::validate(new)?;
        let dir = self.lock()?;
        self.commit(&dir, Some(&self.export()?), new)
    }

    // A preview and a nested session can both be editing the same account.
    // Compare inside the lock. Return the winning snapshot to a stale editor
    // so it can offer Redo without silently overwriting the newer design.
    pub fn commit_draft(&self, new: &Value, expected: &Value) -> Result<Value> {
        profile::validate(new)?;
        let dir = self.lock()?;
        let current = self.export()?;
        if current != *expected && current != *new {
            return Ok(json!({"conflict": current, "previous": self.read(BACKUP).ok()}));
        }
        self.commit(&dir, Some(&current), new)?;
        Ok(json!({"saved": true, "previous": self.read(BACKUP).ok()}))
    }

    pub fn inspect(&self) -> Value {
        json!({"current": self.export().ok(), "previous": self.read(BACKUP).ok()})
    }

    pub fn repair(&self, expected: &Value) -> Result<Value> {
        let dir = self.lock()?;
        if !self.0.join(ACTIVE).symlink_metadata()?.is_file() || self.export().is_ok() {
            return Err("repair requires a damaged current profile".into());
        }
        let previous = self.read(BACKUP)?;
        if previous != *expected {
            return Err("recovery point changed; reopen Korsi and review the design".into());
        }
        self.commit(&dir, None, &previous)?;
        Ok(previous)
    }

    pub fn apply(&self, name: &str) -> Result<()> {
        if !profile::layout(name) {
            return self.save(&Store::library()?.named(name)?);
        }
        let dir = self.lock()?;
        let old = self.export()?;
        let new = profile::preset(old.clone(), name)?;
        self.commit(&dir, Some(&old), &new)
    }

    pub fn restore(&self) -> Result<()> {
        self.recover(&self.lock()?, |name| self.read(name))
    }

    pub(crate) fn recover(&self, dir: &File, read: impl Fn(&str) -> Result<Value>) -> Result<()> {
        let backup = read(BACKUP)?;
        // Keep the valid backup if the active file is absent or malformed.
        let old = match self.0.join(ACTIVE).symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound => None,
            Ok(meta) if meta.is_file() => read(ACTIVE).ok(),
            Ok(_) => return Err("expected a regular file: current.json".into()),
            Err(e) => return Err(e.into()),
        };
        self.commit(dir, old.as_ref(), &backup)
    }

    fn read_pins(&self, name: &str) -> Result<Vec<String>> {
        let path = self.0.join(name);
        match path.symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound && name == ACTIVE => {
                return Ok(applications::defaults(&applications::installed_ids()));
            }
            Ok(m) if m.is_file() && m.len() <= profile::LIMIT => (),
            _ => return Err("cannot read dock pins".into()),
        }
        let pins: Vec<String> =
            serde_json::from_reader(profile::open(&path)?.take(profile::LIMIT))?;
        if pins.len() > 12
            || pins
                .iter()
                .enumerate()
                .any(|(i, id)| !applications::valid_id(id) || pins[..i].contains(id))
        {
            return Err("invalid dock pins".into());
        }
        Ok(pins)
    }

    pub fn pins(&self) -> Result<Value> {
        Ok(serde_json::to_value(self.read_pins(ACTIVE)?)?)
    }

    pub fn pin(&self, id: &str, add: bool) -> Result<Value> {
        if !applications::valid_id(id) {
            return Err("invalid desktop ID".into());
        }
        let installed = applications::installed_ids();
        if add && !installed.contains(id) {
            return Err("application is unavailable".into());
        }
        let dir = self.lock()?;
        let mut pins = self.read_pins(ACTIVE)?;
        let old = serde_json::to_value(&pins)?;
        pins.retain(|entry| installed.contains(entry) && (add || entry != id));
        if add && !pins.iter().any(|p| p == id) {
            if pins.len() == 12 {
                return Err("the dock already has 12 pins".into());
            }
            pins.push(id.into());
        }
        let new = serde_json::to_value(pins)?;
        self.commit(&dir, Some(&old), &new)?;
        Ok(new)
    }

    pub fn restore_pins(&self) -> Result<()> {
        self.recover(&self.lock()?, |name| {
            Ok(serde_json::to_value(self.read_pins(name)?)?)
        })
    }

    pub fn doctor() -> Result<()> {
        let store = Self::user()?;
        let active = store.inspect();
        let library = Self::library()?.library_state();
        let dock = Self::dock()?;
        let states = [
            (
                "Desktop profile",
                !active["current"].is_null(),
                !active["previous"].is_null(),
                "profile restore",
            ),
            (
                "Named designs",
                library["copies"].is_array(),
                library["canRestore"] == true,
                "profile restore-copies",
            ),
            (
                "Dock favorites",
                dock.read_pins(ACTIVE).is_ok(),
                dock.read_pins(BACKUP).is_ok(),
                "apps restore-pins",
            ),
        ];
        println!("Config directory: {}", store.0.parent().unwrap().display());
        let mut healthy = true;
        for (name, valid, backup, command) in states {
            let status = if valid { "valid" } else { "unreadable" };
            let recovery = if backup { "available" } else { "unavailable" };
            println!("{name}: {status} · recovery point: {recovery}");
            if !valid {
                healthy = false;
                if backup {
                    eprintln!("{name}: preserve the damaged file before running ./korsi {command}");
                }
            }
        }
        if !healthy {
            return Err(
                "check Profiles in Lahaf Studio or see docs/architecture.md for recovery".into(),
            );
        }
        Ok(())
    }
}
