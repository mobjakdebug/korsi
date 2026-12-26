//! Read the user's local XBEL list only when the Recent view is requested.
use crate::{Result, applications};
use percent_encoding::percent_decode_str;
use quick_xml::{Reader, XmlVersion, events::Event};
use serde_json::{Value, json};
use std::collections::HashSet;
use std::env;
use std::fs::{self, File};
use std::io::{ErrorKind, Read};
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};

const LIMIT: u64 = 4 * 1024 * 1024;

fn document(uri: &str) -> Option<String> {
    let encoded = uri.strip_prefix("file://")?;
    if !encoded.starts_with('/') || encoded.starts_with("//") || encoded.contains(['?', '#']) {
        return None;
    }
    let path = percent_decode_str(encoded).decode_utf8().ok()?;
    let file = Path::new(path.as_ref());
    if path.starts_with("//")
        || path.contains(char::is_control)
        || path.to_ascii_lowercase().ends_with(".desktop")
    {
        return None;
    }
    let meta = file.symlink_metadata().ok()?;
    (meta.is_file() && meta.permissions().mode() & 0o111 == 0).then(|| path.into_owned())
}

fn files() -> Result<Vec<String>> {
    let home = env::var_os("XDG_DATA_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| {
            env::var_os("HOME")
                .map(PathBuf::from)
                .filter(|p| p.is_absolute())
                .map(|p| p.join(".local/share"))
        })
        .ok_or("no user data directory")?;
    let path = home.join("recently-used.xbel");
    match fs::symlink_metadata(&path) {
        Err(e) if e.kind() == ErrorKind::NotFound => return Ok(Vec::new()),
        Ok(m) if m.is_file() && m.len() <= LIMIT => (),
        _ => return Err("cannot read recent documents".into()),
    }
    let mut data = String::new();
    File::open(path)?
        .take(LIMIT + 1)
        .read_to_string(&mut data)?;
    if data.len() as u64 > LIMIT {
        return Err("recent documents file exceeds 4 MiB".into());
    }
    let mut reader = Reader::from_str(&data);
    // Empty bookmarks and self-closing privacy markers are both valid XBEL.
    reader.config_mut().expand_empty_elements = true;
    let mut items = Vec::new();
    let mut current = None;
    loop {
        match reader.read_event()? {
            Event::Start(e) if e.name().as_ref() == b"bookmark" => {
                let attr = |name: &str| -> Result<String> {
                    Ok(match e.try_get_attribute(name)? {
                        Some(a) => a.normalized_value(XmlVersion::Implicit1_0)?.into_owned(),
                        None => String::new(),
                    })
                };
                current = Some((attr("modified")?, attr("href")?));
            }
            Event::Start(e) if e.local_name().as_ref() == b"private" => current = None,
            Event::End(e) if e.name().as_ref() == b"bookmark" => {
                if let Some(entry) = current.take() {
                    items.push(entry);
                }
            }
            Event::Eof => break,
            _ => (),
        }
    }
    items.sort_by(|a, b| b.0.cmp(&a.0));
    let mut seen = HashSet::new();
    Ok(items
        .into_iter()
        .filter_map(|(_, uri)| document(&uri))
        .filter(|p| seen.insert(p.clone()))
        .take(12)
        .collect())
}

pub fn list() -> Result<Value> {
    let docs = files()?.into_iter().map(|path| {
        json!({"path":path, "name":Path::new(&path).file_name().and_then(|s|s.to_str())})
    }).collect();
    Ok(Value::Array(docs))
}

pub fn open(path: &str) -> Result<()> {
    if !files()?.iter().any(|p| p == path) {
        return Err("recent document is unavailable".into());
    }
    applications::gio("open", Path::new(path))
}
