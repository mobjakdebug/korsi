# How the 0.1 prototype works

## One desktop scene, two hosts

[`korsi`](../korsi) locates the host and passes an initial view. The Quickshell entry point, [`shell.qml`](../shell.qml), creates a `FloatingWindow` and handles optional profile I/O. The standalone entry point, [`Preview.qml`](../Preview.qml), creates a Qt Quick `Window`. Either the Qt `qml` executable or [`tools/qt_preview.py`](../tools/qt_preview.py) can run it. Both hosts instantiate [`shell/Desktop.qml`](../shell/Desktop.qml).

The minimum preview size is 720 × 500 logical pixels. Full screen expands that same window. The preview takes no exclusive layer, global shortcut, system tray, background service or compositor role. Its shortcuts work while the host window is active, subject to shortcuts reserved by the host desktop.

| Directory | Responsibility |
| --- | --- |
| [`forma/`](../forma/) | Host-independent Qt Quick controls, typography, color and motion |
| [`themes/`](../themes/) | Palette, layout, wallpaper and profile definitions shared by QML and Rust |
| [`assets/`](../assets/) | Local fonts, logos, icons, shadows, wallpaper originals and previews |
| [`shell/components/`](../shell/components/) | Bar, dock, simulated app frames, widgets and level controls |
| [`shell/panels/`](../shell/panels/) | One transient panel at a time, including launcher, overview and dialogs |
| [`shell/models/`](../shell/models/) | Session and profile singletons and a limited arithmetic parser |
| [`lahaf/`](../lahaf/) | Live editing and review of the appearance draft |
| [`settings/`](../settings/), [`apps/`](../apps/) | Settings and the local app previews |
| [`core/`](../core/) | Rust CLI, strict JSON parsing and file storage |
| [`tests/`](../tests/), [`tools/`](../tools/) | Qt Quick and host tests, build checks, artwork and screenshot tools |

## State and rendering

`Session` owns a registry of bundled applications, their fixed QML URLs, and one task per open app. Each task records a workspace, stacking order, and minimized and maximized states. Switching workspaces preserves a window’s content, cursor and scroll position. Closing a task releases its loader. Show desktop and Studio preview hide windows without changing which ones were minimized. The bar, dock and window frames use the same calculated work areas.

`Profiles.draft` drives the desktop, settings and Forma style bindings. A change replaces the draft object only after validation. A continuous slider drag counts as one edit. Undo and redo share a 64-step history; editing after undo clears the redo branch. Applying or discarding clears this history. **Save a copy** retains at most 12 independent design snapshots in memory.

When persistence is available, Apply freezes edits and requests a single backend write. A successful exit promotes the draft to `saved`. Failure restores the previous in-memory profile and shows an error. Without persistence, Apply updates `saved` in memory. The helper runs only for individual operations. There is no running profile daemon or file watcher: a second instance can overwrite changes made since the first instance started.

The clock schedules its next update near the next minute boundary. Notifications are limited to 20 entries. Terminal keeps at most 50 command lines and 8,192 transcript characters. Terminal input goes through a fixed command switch. The launcher calculator parses numbers, parentheses and basic operators, with a 128-character limit. User input is never evaluated as JavaScript or a system command.

## Profile storage and recovery

`korsi-core` resolves an absolute `$XDG_CONFIG_HOME`, falling back to `$HOME/.config`. Within `korsi/preview/`:

| File | Contents |
| --- | --- |
| `current.json` | Active design. If absent, reads return the shipped defaults without creating it. |
| `previous.json` | One validated recovery point. The first save backs up the defaults. |
| `.current.json.tmp`, `.previous.json.tmp` | Same-directory staging files. A subsequent writer can replace an interrupted stage. |

Writers hold an advisory lock on the directory during read, modify and commit. New directories request `0700`; new files request `0600`. The proposed active file is staged and synced before the recovery point is rotated. Each rename is atomic and followed by a directory sync. The two renames are separate operations. Saving an unchanged existing design preserves the previous recovery point. The helper expects a user-owned local configuration directory and regular profile files.

If the active file is malformed, startup uses temporary defaults and disables persistent saves for that session. To recover:

1. Close the preview. Run `./korsi doctor` to check the selected runtime and active profile. `./korsi safe-mode` works independently of the profile files.
2. If you want to inspect damaged data, copy it to a separate location first. Run `./korsi profile restore` from the repository. This requires a valid `previous.json`.
3. Run `./korsi doctor` and reopen the preview. If both files were valid, restore exchanged the two designs. If the active file was missing or malformed, restore retained the valid backup.

If neither file is usable, preserve the existing directory by moving it to a fresh name before starting over. A known-good exported profile can then be checked with `./korsi profile validate < design.json` and loaded with `./korsi profile import < design.json`. Never redirect `profile export` into one of the store’s own files: the shell would truncate it first.

## JSON contract

[`themes/aurora.json`](../themes/aurora.json) is the source of truth. `defaults` is a complete valid example. The Rust CLI embeds this catalog at compile time. [`tools/catalog.sh`](../tools/catalog.sh) embeds the same JSON and the terminal mark in `themes/Catalog.js` for QML. After edits, run `./tools/catalog.sh`, rebuild the Rust helper and run `./tools/check.sh`.

Version 1 is a flat JSON object of at most 16 KiB. Every field is required. The CLI rejects extra and duplicate keys, trailing values, unsupported identifiers, non-integer numbers and out-of-range settings. The supported fields are:

| Type | Fields |
| --- | --- |
| Fixed integer | `version` = `1` |
| Catalog identifiers | `theme`, `layout`, `wallpaper` (lowercase) |
| Enumerations | `variant`, `bar`, `dock`, `easing` |
| Ranged integers | `barHeight`, `dockSize`, `panelRadius`, `opacity`, `windowRadius`, `gap`, `duration` |
| Booleans | `autoHide`, `showDate`, `clock24`, `workspaces`, `clock`, `notes`, `shadows`, `borders`, `reduceMotion` |

`notes` is a visibility flag. Note text, device toggles, window state and command history never enter a profile. A profile cannot supply a script, URL, path, plugin or executable. `profile apply NAME` sets the selected layout and its `bar`, `dock`, `clock` and `notes` defaults. Other fields survive. Users can then customize any of these settings in Studio.
