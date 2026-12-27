//! Temporary output changes belong to Niri. Never write monitor identifiers to
//! the design or generate output rules in the user's compositor configuration.
use crate::{Result, niri};
use serde_json::{Value, json};
use std::fs::File;
use std::io::{self, Read, Write};
use std::process::Command;
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

pub fn connector(name: &str) -> bool {
    !name.is_empty()
        && name.len() <= 96
        && name
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"-_.".contains(&b))
}

fn outputs() -> Result<Value> {
    let mut reply = niri::query(json!("Outputs"))?;
    if !reply["Outputs"].is_object() {
        return Err("expected Niri outputs".into());
    }
    Ok(reply["Outputs"].take())
}

fn logical(output: &Value) -> Option<(u64, u64, f64)> {
    let l = &output["logical"];
    let scale = l["scale"].as_f64()?;
    let (w, h) = (l["width"].as_u64()?, l["height"].as_u64()?);
    (w > 0 && h > 0 && (0.1..=10.0).contains(&scale)).then_some((w, h, scale))
}

pub fn list() -> Result<Value> {
    let data = outputs()?;
    let mut displays: Vec<_> = data
        .as_object()
        .unwrap()
        .iter()
        .filter_map(|(name, output)| {
            let (width, height, scale) = logical(output)?;
            if !connector(name) || output["name"] != *name {
                return None;
            }
            let l = &output["logical"];
            let mode = output["current_mode"]
                .as_u64()
                .and_then(|i| output["modes"].get(i as usize));
            Some(json!({
                "name":name, "width":width, "height":height, "scale":scale,
                "x":l["x"].as_i64()?, "y":l["y"].as_i64()?,
                "refresh":mode.and_then(|m| m["refresh_rate"].as_u64()).unwrap_or(0)
            }))
        })
        .collect();
    displays.sort_by_key(|d| (d["x"].as_i64(), d["y"].as_i64()));
    Ok(Value::Array(displays))
}

fn change(name: &str, scale: f64) -> Result<()> {
    let reply = niri::query(json!({"Output":{"output":name,
        "action":{"Scale":{"scale":{"Specific":scale}}}}}))?;
    if reply["OutputConfigChanged"] != "Applied" {
        return Err("display is no longer connected".into());
    }
    Ok(())
}

// Quickshell kills its immediate child on a config reload. The guard inherits
// the input pipe and can still undo the trial when that pipe closes.
pub fn preview(name: &str, before: &str, percent: &str) -> Result<()> {
    let result = Command::new(std::env::current_exe()?)
        .args(["niri", "guard-scale", name, before, percent])
        .status()?;
    if !result.success() {
        return Err("could not finish the display preview".into());
    }
    Ok(())
}

fn keep() -> bool {
    let (tx, rx) = mpsc::channel();
    thread::spawn(move || {
        let mut reply = [0; 5];
        let keep = io::stdin().read_exact(&mut reply).is_ok() && reply == *b"keep\n";
        let _ = tx.send(keep);
    });
    writeln!(io::stdout(), "ready").is_ok()
        && io::stdout().flush().is_ok()
        && rx.recv_timeout(Duration::from_secs(15)).unwrap_or(false)
}

pub fn guard(name: &str, before: &str, percent: &str) -> Result<()> {
    let percent: u16 = percent.parse()?;
    if !connector(name) || !(100..=250).contains(&percent) || !percent.is_multiple_of(25) {
        return Err("unsupported display or scale".into());
    }
    let trial = f64::from(percent) / 100.0;
    // The old guard may still be restoring a trial when the shell restarts.
    // Serialize trials in this private session, without a persistent lockfile.
    let session = File::open(niri::session_dir()?)?;
    session.try_lock()?;
    let original = outputs()?;
    let original = &original[name];
    let (w, h, old) = logical(original).ok_or("missing display")?;
    if original["name"] != name
        || old != before.parse::<f64>()?
        || trial == old
        || w as f64 * old / trial < 720.0
        || h as f64 * old / trial < 500.0
    {
        return Err("display changed or would be too small".into());
    }
    let current = || -> Result<Option<f64>> {
        let Ok(all) = outputs() else {
            return Ok(None);
        };
        let now = &all[name];
        if now.is_null() {
            return Ok(None);
        }
        // Leave a replacement display or a newer independent adjustment alone.
        if ["name", "make", "model", "serial", "physical_size"]
            .iter()
            .any(|&k| now[k] != original[k])
        {
            return Err("display was replaced".into());
        }
        Ok(logical(now).map(|(_, _, scale)| scale))
    };
    // An IPC acknowledgement precedes the next layout pass. A short unplug
    // can also leave a transient rule active on reconnection. Wait briefly
    // for the same display, but never keep a trial across a gap in visibility.
    let wait_for = |from, to| -> Result<bool> {
        let deadline = Instant::now() + Duration::from_secs(2);
        let mut continuous = true;
        loop {
            match current()? {
                Some(actual) if actual == to => return Ok(continuous),
                Some(actual) if actual != from => return Err("display scale changed".into()),
                None => continuous = false,
                _ => (),
            }
            if Instant::now() >= deadline {
                return Err("could not confirm display scale".into());
            }
            thread::sleep(Duration::from_millis(50));
        }
    };
    // Even with a lost reply Niri may apply the request one frame later.
    // Only an acknowledged, observed trial is eligible for confirmation.
    let acknowledged = change(name, trial).is_ok();
    let visible = wait_for(old, trial)?;
    let accepted = acknowledged && visible && keep();
    let continuous = wait_for(trial, trial)?;
    let confirmed = accepted && continuous;
    if !confirmed {
        change(name, old)?;
        wait_for(trial, old)?;
    }
    // During recovery the shell may have closed its end of the pipe.
    let _ = writeln!(
        io::stdout(),
        "{}",
        if confirmed { "kept" } else { "restored" }
    );
    Ok(())
}
