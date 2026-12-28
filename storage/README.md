# Korsi Storage

Run `./tools/build.sh` once in a source checkout, then open `./korsi storage`. **Scan storage** measures used, total and available bytes for `/` and your home filesystem. Both may share the same storage. `./korsi storage scan` prints the same read-only report as JSON without opening a window.

## Reclaim space

1. [**Review cleanup**](../docs/images/essentials-recovery.webp) lists the first batch of up to 128 eligible cached thumbnails. Select **Show all files** for the full list. Use **Page Down** and **Page Up** to read it. **Cancel** is initially focused.
2. **Move to recovery** keeps the files on the same filesystem. This step frees no space. Reopen Storage and scan again to find held files after closing the window.
3. Choose **Review restore** to put the files back. A new thumbnail at the original path stays intact and the older one stays in recovery. Alternatively, **Review deletion** opens a separate warning. **Delete permanently** removes the reviewed held files and cannot be undone.

The amount shown for each batch is allocated space, calculated from file block counts. Actual free space can change independently, and applications can regenerate thumbnails. Rescan after a changed or skipped batch. Finish the held batch before reviewing the next one. The default nested session and safe mode restrict this utility to read-only use.

## Scope and recovery

The [Rust helper](../core/src/storage.rs) looks only under `$XDG_CACHE_HOME/thumbnails/` (default `~/.cache/thumbnails/`) in `normal`, `large`, `x-large` and `xx-large`. A candidate must be a user-owned regular file with a single link, a 32-character lowercase hexadecimal name ending in `.png`, a PNG signature and IHDR header, and a modification time at least 30 days old. Korsi leaves downloads, original photos, other caches, the package manager and partitions alone.

The recovery directory is `$XDG_CACHE_HOME/korsi-thumbnails-v1/`, with the same size subdirectories and an identity suffix on held filenames. Other cache cleaners may clear this directory. Keep important originals outside the cache. Korsi refuses symlinked cache paths, group- or world-writable cache directories and cross-device moves. It locks the cache, rescans the reviewed batch and rechecks each file before acting. The UI cannot pass paths or patterns to delete. See the [disposable cache tests](../core/tests/storage.rs).

The Rust helper manages the active design, named profiles and dock favorites in [separate stores](../docs/architecture.md#profile-storage-and-recovery).
