//! A bounded collection of named designs, separate from the active design.
//! Names are labels, never filenames. Mutations happen under the store lock.
use crate::store::{ACTIVE, BACKUP, Store};
use crate::{Result, profile};
use serde::de::{MapAccess, Visitor, value::MapAccessDeserializer};
use serde::{Deserialize, Deserializer, Serialize};
use serde_json::{Value, json};
use std::fmt;
use std::fs::File;
use std::io::{ErrorKind, Read};
use std::os::unix::fs::MetadataExt;

const CAPACITY: usize = 12;
const LIMIT: u64 = 64 * 1024;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Entry {
    name: String,
    #[serde(deserialize_with = "profile::deserialize")]
    data: Value,
}

// Serde structs also accept positional arrays by default. Require an object
// without parsing through Value, which would discard repeated fields.
struct StoredEntry(Entry);

impl<'de> Deserialize<'de> for StoredEntry {
    fn deserialize<D: Deserializer<'de>>(input: D) -> std::result::Result<Self, D::Error> {
        struct Object;
        impl<'de> Visitor<'de> for Object {
            type Value = StoredEntry;

            fn expecting(&self, fmt: &mut fmt::Formatter<'_>) -> fmt::Result {
                fmt.write_str("a named design object")
            }

            fn visit_map<M: MapAccess<'de>>(
                self,
                fields: M,
            ) -> std::result::Result<Self::Value, M::Error> {
                Entry::deserialize(MapAccessDeserializer::new(fields)).map(StoredEntry)
            }
        }
        input.deserialize_map(Object)
    }
}

fn check(entries: &[Entry]) -> Result<()> {
    if entries.len() > CAPACITY {
        return Err("the library holds 12 designs".into());
    }
    for (index, entry) in entries.iter().enumerate() {
        let name = &entry.name;
        if name.trim() != name
            || name.is_empty()
            || name.encode_utf16().count() > 40
            || name.chars().any(|c| {
                c.is_control()
                    || matches!(c, '/' | '\\' | '\u{2028}'..='\u{202e}' | '\u{2066}'..='\u{2069}')
            })
            || !name.chars().any(|c| c.is_alphanumeric())
        {
            return Err(
                "use a name of 1–40 characters with letters or numbers and no slashes".into(),
            );
        }
        let lower = name.to_lowercase();
        if profile::layout(&lower)
            || entries[..index]
                .iter()
                .any(|e| e.name.to_lowercase() == lower)
        {
            return Err("that name is already in use".into());
        }
    }
    Ok(())
}

impl Store {
    pub fn library() -> Result<Self> {
        Self::directory("profiles")
    }

    fn entries(&self, name: &str) -> Result<Vec<Entry>> {
        let path = self.0.join(name);
        match path.symlink_metadata() {
            Err(e) if e.kind() == ErrorKind::NotFound && name == ACTIVE => return Ok(Vec::new()),
            Ok(m) if m.is_file() && m.len() <= LIMIT => (),
            _ => return Err("cannot read the profile library".into()),
        }
        let entries: Vec<_> =
            serde_json::from_reader::<_, Vec<StoredEntry>>(profile::open(&path)?.take(LIMIT))?
                .into_iter()
                .map(|entry| entry.0)
                .collect();
        check(&entries)?;
        Ok(entries)
    }

    pub fn names(&self) -> Result<Vec<String>> {
        Ok(self.entries(ACTIVE)?.into_iter().map(|e| e.name).collect())
    }

    pub fn named(&self, name: &str) -> Result<Value> {
        self.entries(ACTIVE)?
            .into_iter()
            .find(|e| e.name == name)
            .map(|e| e.data)
            .ok_or_else(|| "unknown profile; see `korsi profile list`".into())
    }

    // Both files are replaced by rename. Keep the file identities with the
    // editor snapshot so stale confirmations cannot remove a newer copy or
    // restore a different backup. No need to pass other design names in argv.
    fn revision(&self) -> String {
        let stamp = |name| match self.0.join(name).symlink_metadata() {
            Ok(m) => format!("{}:{}:{}:{}", m.dev(), m.ino(), m.ctime(), m.ctime_nsec()),
            Err(e) if e.kind() == ErrorKind::NotFound => "absent".into(),
            Err(_) => "unreadable".into(),
        };
        format!("{}/{}", stamp(ACTIVE), stamp(BACKUP))
    }

    pub fn library_state(&self) -> Value {
        let revision = self.revision();
        json!({"revision": revision, "copies": self.entries(ACTIVE).ok(), "canRestore": self.entries(BACKUP).is_ok()})
    }

    pub fn edit_current(&self, expected: &str, args: &[&str]) -> Result<Value> {
        let dir = self.lock()?;
        if self.revision() != expected {
            return Ok(json!({"conflict": self.library_state()}));
        }
        self.edit_locked(&dir, args)?;
        Ok(self.library_state())
    }

    pub fn edit_library(&self, args: &[&str]) -> Result<()> {
        self.edit_locked(&self.lock()?, args)
    }

    fn edit_locked(&self, dir: &File, args: &[&str]) -> Result<()> {
        if args == ["restore"] {
            return self.recover(dir, |name| Ok(serde_json::to_value(self.entries(name)?)?));
        }
        let mut entries = self.entries(ACTIVE)?;
        let old = serde_json::to_value(&entries)?;
        match args {
            ["copy", name, data] => entries.insert(
                0,
                Entry {
                    name: (*name).to_owned(),
                    data: profile::decode(data.as_bytes())?,
                },
            ),
            [command, name, rest @ ..] => {
                let i = entries
                    .iter()
                    .position(|entry| entry.name == *name)
                    .ok_or("unknown design")?;
                match (*command, rest) {
                    ("rename", [new]) => entries[i].name = (*new).to_owned(),
                    ("replace", [data]) => entries[i].data = profile::decode(data.as_bytes())?,
                    ("remove", []) => {
                        entries.remove(i);
                    }
                    _ => return Err("unknown library action".into()),
                }
            }
            _ => return Err("expected a library action".into()),
        }
        check(&entries)?;
        self.commit(dir, Some(&old), &serde_json::to_value(entries)?)
    }
}
