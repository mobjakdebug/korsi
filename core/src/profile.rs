//! Data-only desktop profiles. No commands, user-selected paths or QML can be
//! supplied by a profile. The allowlist is shared with the Forma controls.
use crate::Result;
use serde::de::{Deserializer, Error, MapAccess, Visitor};
use serde_json::{Map, Value};
use std::fs::{self, File, OpenOptions};
use std::io::{self, IsTerminal, Read, Write};
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::{env, fmt, sync::LazyLock};

pub const LIMIT: u64 = 16 * 1024;

pub fn catalog() -> &'static Value {
    static CATALOG: LazyLock<Value> = LazyLock::new(|| {
        serde_json::from_str(include_str!("../../themes/aurora.json"))
            .expect("invalid shipped catalog")
    });
    &CATALOG
}

pub fn layout(name: &str) -> bool {
    catalog()["layouts"]
        .as_array()
        .unwrap()
        .iter()
        .any(|item| item["id"] == name)
}

pub fn open(path: &Path) -> Result<File> {
    let file = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK | libc::O_NOCTTY)
        .open(path)?;
    if !file.metadata()?.is_file() {
        return Err("expected a regular JSON file".into());
    }
    Ok(file)
}

pub fn read(path: &Path) -> Result<Value> {
    decode(open(path)?)
}

// File transfer paths come from a separate explicit UI action. They are
// never read from imported data. No shell, URI or environment expansion.
pub fn transfer_path(name: &str) -> Result<PathBuf> {
    let path = match name.strip_prefix("~/") {
        Some(rest) => PathBuf::from(env::var_os("HOME").ok_or("no home directory")?)
            .join(rest.trim_start_matches('/')),
        None => PathBuf::from(name),
    };
    if !path.is_absolute() || path.extension().is_none_or(|ext| ext != "json") {
        return Err("choose an absolute .json path or start with ~/".into());
    }
    Ok(path)
}

pub fn write_new(path: &Path, profile: &Value) -> Result<()> {
    validate(profile)?;
    let parent = path.parent().ok_or("no parent directory")?.canonicalize()?;
    let store = crate::Store::user()?.0;
    if let Ok(config) = store.parent().unwrap().canonicalize()
        && parent.starts_with(config)
    {
        return Err("choose a location outside the Korsi settings directory".into());
    }
    let temp = parent.join(format!(".korsi-export-{}.tmp", std::process::id()));
    let mut file = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(&temp)?;
    let result = (|| -> Result<()> {
        serde_json::to_writer_pretty(&mut file, profile)?;
        writeln!(file)?;
        file.sync_all()?;
        // Atomic no-replace: an existing file or symlink is never overwritten.
        fs::hard_link(&temp, path)?;
        Ok(())
    })();
    let _ = fs::remove_file(temp);
    result?;
    File::open(parent)?.sync_all()?;
    Ok(())
}

// A plain Value would silently keep the last occurrence of a repeated key.
// The schema accepts only scalar values, so only the top-level map needs this.
struct ProfileFields;

impl<'de> Visitor<'de> for ProfileFields {
    type Value = Value;

    fn expecting(&self, fmt: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt.write_str("a profile object")
    }

    fn visit_map<M: MapAccess<'de>>(self, mut input: M) -> std::result::Result<Value, M::Error> {
        let mut fields = Map::new();
        while let Some((name, value)) = input.next_entry::<String, Value>()? {
            if fields.insert(name, value).is_some() {
                return Err(M::Error::custom("duplicate profile field"));
            }
        }
        Ok(Value::Object(fields))
    }
}

pub fn decode(reader: impl Read) -> Result<Value> {
    let mut bytes = Vec::new();
    reader.take(LIMIT + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > LIMIT {
        return Err("profile exceeds 16 KiB".into());
    }
    let mut json = serde_json::Deserializer::from_slice(&bytes);
    let profile = deserialize(&mut json)?;
    json.end()?;
    Ok(profile)
}

// Reuse the exact same decoder for stand-alone designs and library entries.
// A v1 design must contain every original field and no v2 fields. Upgrading
// happens in memory; merely viewing a design never rewrites a file.
pub fn deserialize<'de, D: Deserializer<'de>>(input: D) -> std::result::Result<Value, D::Error> {
    let mut p = input.deserialize_map(ProfileFields)?;
    if p["version"].as_u64() == Some(1) {
        let spec = catalog();
        for field in spec["addedInV2"].as_array().unwrap() {
            let key = field.as_str().unwrap();
            if p.get(key).is_some() {
                return Err(D::Error::custom("unexpected field in version 1 profile"));
            }
            p[key] = spec["defaults"][key].clone();
        }
        p["version"] = spec["defaults"]["version"].clone();
    }
    validate(&p).map_err(D::Error::custom)?;
    Ok(p)
}

pub fn validate(profile: &Value) -> Result<()> {
    let spec = catalog();
    let fields = profile.as_object().ok_or("expected a JSON object")?;
    let defaults = spec["defaults"].as_object().unwrap();
    if fields.len() != defaults.len() {
        return Err("missing or unknown profile fields".into());
    }
    for (name, default) in defaults {
        let value = fields.get(name).ok_or_else(|| format!("missing {name}"))?;
        let allowed = match name.as_str() {
            "barOrder" => value.as_str().is_some_and(|order| {
                let mut modules: Vec<_> = order.split(',').collect();
                let mut expected: Vec<_> = default.as_str().unwrap().split(',').collect();
                modules.sort_unstable();
                expected.sort_unstable();
                modules == expected
            }),
            "theme" | "layout" => spec[format!("{name}s")]
                .as_array()
                .unwrap()
                .iter()
                .any(|item| item["id"] == *value),
            "wallpaper" => spec["wallpapers"]
                .as_array()
                .unwrap()
                .iter()
                .any(|w| w.as_str().unwrap().to_ascii_lowercase() == *value),
            _ if default.is_boolean() => value.is_boolean(),
            _ if spec["choices"][name].is_array() => {
                spec["choices"][name].as_array().unwrap().contains(value)
            }
            _ if spec["ranges"][name].is_array() => {
                let limits = &spec["ranges"][name];
                value.as_u64().is_some_and(|n| {
                    (limits[0].as_u64().unwrap()..=limits[1].as_u64().unwrap()).contains(&n)
                })
            }
            _ => value == default,
        };
        if !allowed {
            return Err(format!("unsupported {name}").into());
        }
    }
    Ok(())
}

pub fn preset(mut profile: Value, id: &str) -> Result<Value> {
    let spec = catalog();
    let layout = spec["layouts"]
        .as_array()
        .unwrap()
        .iter()
        .find(|item| item["id"] == id)
        .ok_or("unknown layout; see `korsi profile list`")?;
    profile["layout"] = layout["id"].clone();
    for name in ["bar", "dock", "clock", "notes"] {
        profile[name] = layout[name].clone();
    }
    validate(&profile)?;
    Ok(profile)
}

/// Show only the saved appearance, without disclosing home paths or device data.
pub fn show(profile: &Value) {
    let name = |key: &str| {
        let mut value = profile[key].as_str().unwrap().to_owned();
        value[..1].make_ascii_uppercase(); // validated ASCII catalog IDs and enums
        value
    };
    let details = [
        format!("Korsi Desktop {}", env!("CARGO_PKG_VERSION")),
        "───────────────────".into(),
        "Edition     Aurora".into(),
        format!("Theme       {}", name("theme")),
        format!("Layout      {}", name("layout")),
        format!("Wallpaper   {}", name("wallpaper")),
        format!("Bar         {}", name("bar")),
        format!("Dock        {}", name("dock")),
    ];
    if !io::stdout().is_terminal() || env::var("TERM").as_deref() == Ok("dumb") {
        println!("{}", details.join("\n"));
        return;
    }
    let (ink, reset) = if env::var_os("NO_COLOR").is_some() {
        ("", "")
    } else {
        ("\x1b[38;2;180;172;255m", "\x1b[0m")
    };
    let mark = include_str!("../../assets/brand/terminal.txt");
    for (line, detail) in mark.lines().zip(details) {
        println!("{ink}{line:<22}{reset}{detail}");
    }
}
