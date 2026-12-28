//! User-owned thumbnail cache only. Keep an undoable batch on the same filesystem.
//! No paths, globs or deletion lists are accepted from the UI.
use crate::Result;
use serde_json::{Value, json};
use std::collections::hash_map::DefaultHasher;
use std::ffi::CString;
use std::fs::{self, File, Metadata, OpenOptions};
use std::hash::{Hash, Hasher};
use std::io::{self, Read};
use std::os::fd::{AsRawFd, FromRawFd};
use std::os::unix::fs::{MetadataExt, OpenOptionsExt};
use std::path::{Component, Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};
use std::{env, mem};

const SIZES: [&str; 4] = ["normal", "large", "x-large", "xx-large"];
const BATCH: usize = 128;
const AGE: i64 = 30 * 86400;
const HOLD: &str = "korsi-thumbnails-v1";
const PNG: &[u8] = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR";

fn uid() -> u32 {
    // SAFETY: geteuid has no preconditions.
    unsafe { libc::geteuid() }
}

fn disk(dir: &File) -> io::Result<Value> {
    let mut buf = mem::MaybeUninit::<libc::statvfs>::uninit();
    // SAFETY: buf is writable and the descriptor is borrowed for the call.
    if unsafe { libc::fstatvfs(dir.as_raw_fd(), buf.as_mut_ptr()) } != 0 {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: fstatvfs initialized buf on success.
    let fs = unsafe { buf.assume_init() };
    Ok(json!({"total":fs.f_blocks.saturating_mul(fs.f_frsize),
              "available":fs.f_bavail.saturating_mul(fs.f_frsize),
              "used":fs.f_blocks.saturating_sub(fs.f_bfree).saturating_mul(fs.f_frsize)}))
}

fn owned(dir: &File) -> Result<()> {
    let meta = dir.metadata()?;
    if meta.uid() != uid() || meta.mode() & 0o022 != 0 {
        return Err("unsafe directory permissions".into());
    }
    Ok(())
}

// Hold the parent open for each lookup. A directory replaced by a symbolic
// link after a scan must not redirect a later operation.
fn child(parent: &File, name: &str, create: bool) -> Result<Option<File>> {
    if name.is_empty() || [".", ".."].contains(&name) || name.contains('/') {
        return Err("invalid cache component".into());
    }
    let name = CString::new(name)?;
    let fd = parent.as_raw_fd();
    if create {
        // SAFETY: the directory is open and name is one NUL-terminated component.
        if unsafe { libc::mkdirat(fd, name.as_ptr(), 0o700) } != 0 {
            let err = io::Error::last_os_error();
            if err.kind() != io::ErrorKind::AlreadyExists {
                return Err(err.into());
            }
        }
    }
    let flags = libc::O_DIRECTORY | libc::O_CLOEXEC | libc::O_NOFOLLOW;
    // SAFETY: no creation flags, valid parent and NUL-terminated name.
    let child = unsafe { libc::openat(fd, name.as_ptr(), flags) };
    if child < 0 {
        let err = io::Error::last_os_error();
        if err.kind() == io::ErrorKind::NotFound {
            return Ok(None);
        }
        return Err(err.into());
    }
    // SAFETY: this is the sole owner of the new descriptor.
    Ok(Some(unsafe { File::from_raw_fd(child) }))
}

fn absolute(path: &Path) -> Result<Option<File>> {
    if !path.is_absolute() {
        return Err("expected an absolute path".into());
    }
    let mut dir = File::open("/")?;
    for part in path.components().skip(1) {
        let Component::Normal(name) = part else {
            return Err("invalid cache path".into());
        };
        let Some(next) = child(&dir, name.to_str().ok_or("invalid cache path")?, false)? else {
            return Ok(None);
        };
        dir = next;
    }
    Ok(Some(dir))
}

fn bucket(cache: &File, held: bool, size: &str, create: bool) -> Result<Option<File>> {
    let base = if held { HOLD } else { "thumbnails" };
    let Some(parent) = child(cache, base, create)? else {
        return Ok(None);
    };
    owned(&parent)?;
    let dir = child(&parent, size, create)?;
    if let Some(ref dir) = dir {
        owned(dir)?;
        if dir.metadata()?.dev() != cache.metadata()?.dev() {
            return Err("cache spans devices".into());
        }
    }
    Ok(dir)
}

fn by_fd(dir: &File) -> PathBuf {
    PathBuf::from(format!("/proc/self/fd/{}", dir.as_raw_fd()))
}

fn thumbnail(name: &str) -> bool {
    name.len() == 36
        && name.ends_with(".png")
        && name.as_bytes()[..32]
            .iter()
            .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
}

fn stamp(meta: &Metadata) -> String {
    format!(
        "{}-{}-{}-{}-{}",
        meta.dev(),
        meta.ino(),
        meta.len(),
        meta.mtime(),
        meta.mtime_nsec()
    )
}

#[derive(Hash, PartialEq, Eq, Ord, PartialOrd)]
struct Entry {
    size: &'static str,
    name: String,
    stamp: String,
    changed: (i64, i64),
    bytes: u64,
}

impl Entry {
    fn filename(&self, held: bool) -> String {
        if held {
            format!("{}.{}", self.name, self.stamp)
        } else {
            self.name.clone()
        }
    }
}

fn inspect(
    dir: &File,
    size: &'static str,
    file: &str,
    held: bool,
    cutoff: i64,
) -> Result<Option<Entry>> {
    let name = if held {
        file.get(..36).unwrap_or("")
    } else {
        file
    };
    if !thumbnail(name) {
        return Ok(None);
    }
    let path = by_fd(dir).join(file);
    let meta = fs::symlink_metadata(&path)?;
    if !meta.is_file()
        || meta.nlink() != 1
        || meta.uid() != uid()
        || meta.mtime() > cutoff
        || meta.dev() != dir.metadata()?.dev()
    {
        return Ok(None);
    }
    let row = Entry {
        size,
        name: name.to_owned(),
        stamp: stamp(&meta),
        changed: (meta.ctime(), meta.ctime_nsec()),
        bytes: meta.blocks().saturating_mul(512),
    };
    if row.filename(held) != file {
        return Ok(None);
    }
    let mut input = OpenOptions::new()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(path)?;
    let mut header = [0u8; PNG.len()];
    if stamp(&input.metadata()?) != row.stamp
        || input.read_exact(&mut header).is_err()
        || header != PNG
    {
        return Ok(None);
    }
    Ok(Some(row))
}

#[derive(Default)]
struct Batch {
    entries: Vec<Entry>,
    more: bool,
    skipped: usize,
}

impl Batch {
    fn scan(cache: &File, held: bool, cutoff: i64) -> Result<Self> {
        let mut batch = Self::default();
        for size in SIZES {
            let Some(dir) = bucket(cache, held, size, false)? else {
                continue;
            };
            for item in fs::read_dir(by_fd(&dir))? {
                let file = item?.file_name();
                let Some(name) = file.to_str() else { continue };
                match inspect(&dir, size, name, held, cutoff) {
                    Ok(Some(row)) => {
                        if batch.entries.len() == BATCH {
                            batch.more = true;
                            break;
                        }
                        batch.entries.push(row);
                    }
                    Ok(None) if !held => (),
                    _ => batch.skipped += 1,
                }
            }
            if batch.more {
                break;
            }
        }
        batch.entries.sort();
        Ok(batch)
    }

    // A stale-view check only. All file identities are read again at use time.
    fn revision(&self) -> String {
        let mut hash = DefaultHasher::new();
        self.entries.hash(&mut hash);
        format!("{:016x}", hash.finish())
    }

    fn view(&self, held: bool) -> Value {
        let files: Vec<_> = self
            .entries
            .iter()
            .map(|r| format!("{}/{}", r.size, r.filename(held)))
            .collect();
        let bytes: u64 = self.entries.iter().map(|r| r.bytes).sum();
        json!({"revision":self.revision(),"files":files,"bytes":bytes,"more":self.more,"skipped":self.skipped})
    }
}

fn move_new(from: &File, name: &str, to: &File, dest: &str) -> Result<()> {
    let (name, dest) = (CString::new(name)?, CString::new(dest)?);
    // SAFETY: valid directory descriptors, both names are single components.
    if unsafe {
        libc::renameat2(
            from.as_raw_fd(),
            name.as_ptr(),
            to.as_raw_fd(),
            dest.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        return Err(io::Error::last_os_error().into());
    }
    Ok(())
}

fn change(cache: &File, row: &Entry, action: &str, cutoff: i64) -> Result<()> {
    let held = action != "hold";
    let from = bucket(cache, held, row.size, false)?.ok_or("source missing")?;
    let name = row.filename(held);
    if inspect(&from, row.size, &name, held, cutoff)?.as_ref() != Some(row) {
        return Err("cache changed".into());
    }
    if action == "purge" {
        fs::remove_file(by_fd(&from).join(name))?;
    } else {
        let to = bucket(cache, !held, row.size, true)?.ok_or("destination missing")?;
        let dest = row.filename(!held);
        move_new(&from, &name, &to, &dest)?;
        if fs::symlink_metadata(by_fd(&to).join(&dest)).is_ok_and(|m| stamp(&m) == row.stamp) {
            return Ok(());
        }
        move_new(&to, &dest, &from, &name)?;
        return Err("cache changed".into());
    }
    Ok(())
}

pub fn run(args: &[&str]) -> Result<Value> {
    if uid() == 0 {
        return Err("run Storage as your regular user".into());
    }
    if args != ["scan"]
        && (env::var("KORSI_SAFE").as_deref() == Ok("1")
            || (env::var_os("KORSI_SESSION_DIR").is_some()
                && env::var("KORSI_DEVICES").as_deref() != Ok("1")))
    {
        return Err("Storage is read-only in this session".into());
    }
    let home = PathBuf::from(env::var_os("HOME").ok_or("missing HOME")?);
    let path = env::var_os("XDG_CACHE_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .unwrap_or_else(|| home.join(".cache"));
    let home_dir = absolute(&home)?.ok_or("missing home")?;
    let cache = absolute(&path)?;
    let cutoff = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs() as i64 - AGE;
    let mut result = json!({"system":disk(&File::open("/")?)?,"home":disk(&home_dir)?,
        "cachePath":path.to_string_lossy().escape_debug().to_string(),"completed":0,"failed":0});
    let Some(cache) = cache else {
        if args != ["scan"] {
            return Err("cache disappeared".into());
        }
        result["ready"] = Batch::default().view(false);
        result["held"] = Batch::default().view(true);
        return Ok(result);
    };
    owned(&cache)?;
    cache.try_lock()?;
    match args {
        ["scan"] => (),
        [action @ ("hold" | "restore" | "purge"), revision, "confirm"] => {
            let batch = Batch::scan(&cache, *action != "hold", cutoff)?;
            if batch.entries.is_empty() || batch.revision() != *revision {
                return Err("cache changed; review a fresh scan".into());
            }
            if *action == "hold" && !Batch::scan(&cache, true, cutoff)?.entries.is_empty() {
                return Err("finish the previous batch first".into());
            }
            let count = batch
                .entries
                .iter()
                .filter(|row| change(&cache, row, action, cutoff).is_ok())
                .count();
            result["completed"] = json!(count);
            result["failed"] = json!(batch.entries.len() - count);
        }
        _ => return Err("preview and confirm a storage action".into()),
    }
    result["cache"] = disk(&cache)?;
    result["ready"] = Batch::scan(&cache, false, cutoff)?.view(false);
    result["held"] = Batch::scan(&cache, true, cutoff)?.view(true);
    if args != ["scan"] {
        result["system"] = disk(&File::open("/")?)?;
        result["home"] = disk(&home_dir)?;
    }
    Ok(result)
}
