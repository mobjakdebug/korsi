use crate::{Result, applications, profile};
use serde_json::Value;
use std::env;
use std::fs::{self, DirBuilder, File, OpenOptions};
use std::io::{ErrorKind, Read, Write};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::path::PathBuf;

const ACTIVE: &str = "current.json";
const BACKUP: &str = "previous.json";

pub struct Store(pub PathBuf);

impl Store {
    fn directory(name: &str) -> Result<Self> {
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
            Ok(meta) if meta.is_file() => profile::decode(File::open(path)?),
            Ok(_) => Err(format!("expected a regular file: {name}").into()),
        }
    }

    pub fn export(&self) -> Result<Value> {
        self.read(ACTIVE)
    }

    fn lock(&self) -> Result<File> {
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

    fn commit(&self, dir: &File, old: Option<&Value>, new: &Value) -> Result<()> {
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

    pub fn apply(&self, name: &str) -> Result<()> {
        let dir = self.lock()?;
        let old = self.export()?;
        let new = profile::preset(old.clone(), name)?;
        self.commit(&dir, Some(&old), &new)
    }

    pub fn restore(&self) -> Result<()> {
        self.recover(|name| self.read(name))
    }

    fn recover(&self, read: impl Fn(&str) -> Result<Value>) -> Result<()> {
        let dir = self.lock()?;
        let backup = read(BACKUP)?;
        // Keep the valid backup if the active file is absent or malformed.
        let old = match self.0.join(ACTIVE).symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound => None,
            Ok(meta) if meta.is_file() => read(ACTIVE).ok(),
            Ok(_) => return Err("expected a regular file: current.json".into()),
            Err(e) => return Err(e.into()),
        };
        self.commit(&dir, old.as_ref(), &backup)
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
        let pins: Vec<String> = serde_json::from_reader(File::open(path)?.take(profile::LIMIT))?;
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
        self.recover(|name| Ok(serde_json::to_value(self.read_pins(name)?)?))
    }
}
