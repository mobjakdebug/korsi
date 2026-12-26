//! On-demand measurements of the Quickshell process that started this helper.
//! No persistent sampler, system-wide scan, window titles or process list.
use crate::Result;
use serde_json::json;
use std::fs;
use std::io::{self, Write};
use std::time::{Duration, Instant};

fn ticks(stat: &str) -> Option<u64> {
    // Fields 14 and 15, measured across all threads. A command can contain
    // spaces and parentheses, so count from the final ')' before field 3.
    let mut tail = stat.rsplit_once(')')?.1.split_ascii_whitespace().skip(11);
    let user = tail.next()?.parse::<u64>().ok()?;
    user.checked_add(tail.next()?.parse().ok()?)
}

fn pss(rollup: &str) -> Option<u64> {
    let mut fields = rollup
        .lines()
        .find_map(|l| l.strip_prefix("Pss:"))?
        .split_ascii_whitespace();
    let kib = fields.next()?.parse().ok()?;
    (fields.next()? == "kB").then_some(kib)
}

fn parent() -> libc::pid_t {
    // SAFETY: getppid takes no arguments, has no preconditions and cannot fail.
    unsafe { libc::getppid() }
}

pub fn watch() -> Result<()> {
    let pid = parent();
    // SAFETY: _SC_CLK_TCK is a valid sysconf query with no pointer arguments.
    let hz = unsafe { libc::sysconf(libc::_SC_CLK_TCK) };
    if pid <= 1 || hz <= 0 {
        return Err("process statistics unavailable".into());
    }
    let mut previous: Option<(Instant, u64)> = None;
    let mut out = io::stdout().lock();
    while parent() == pid {
        let now = Instant::now();
        let used =
            ticks(&fs::read_to_string(format!("/proc/{pid}/stat"))?).ok_or("missing CPU time")?;
        let memory = fs::read_to_string(format!("/proc/{pid}/smaps_rollup"))
            .ok()
            .and_then(|s| pss(&s));
        let cpu = previous.map(|(start, before)| {
            100.0 * used.saturating_sub(before) as f64 / hz as f64 / (now - start).as_secs_f64()
        });
        previous = Some((now, used));
        writeln!(out, "{}", json!({"pssKiB":memory, "cpu":cpu}))?;
        out.flush()?;
        std::thread::sleep(Duration::from_secs(1));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_process_totals_and_only_proportional_memory() {
        assert_eq!(
            ticks("51 (foo ) bar) S 1 0 0 0 0 0 0 0 0 0 211 24 1 1"),
            Some(235)
        );
        assert_eq!(ticks("51 (short) S 1"), None);
        assert_eq!(
            pss("Rss: 1024 kB\nPss:    541 kB\nPss_Anon: 17 kB"),
            Some(541)
        );
        assert_eq!(pss("Rss: 512 kB\nPss_Anon: 310 kB"), None);
        assert_eq!(pss("Pss: 17 MB"), None);
    }
}
