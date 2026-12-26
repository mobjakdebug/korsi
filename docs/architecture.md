# Korsi Desktop 0.2 architecture

## Entry points

[`korsi`](../korsi) opens the preview by default. Starting the working shell requires an explicit `session` command. Both paths share Forma, Lahaf Studio, the appearance catalog and profile validation. Window ownership, device access and notification handling depend on the selected host.

| Command | UI and window management | Data and services |
| --- | --- | --- |
| `KORSI_HOST=qt ./korsi` | Qt Quick preview in one window | In memory; bundled demo apps |
| `KORSI_HOST=qs ./korsi` | Quickshell preview in one floating window | Optional Rust profile storage; bundled demo apps |
| `./korsi session` | Quickshell layers on nested Niri | Stored profile and dock, real apps, private notification bus |
| `./korsi session --devices` | Same Niri session | Also connects supported hardware controls to host services |

### Windowed preview

[`shell.qml`](../shell.qml) creates a `FloatingWindow` with optional profile I/O. The standalone entry point, [`Preview.qml`](../Preview.qml), creates a Qt Quick `Window`. Either the Qt `qml` executable or [`tools/qt_preview.py`](../tools/qt_preview.py) can run it. Both instantiate [`shell/Desktop.qml`](../shell/Desktop.qml).

The minimum preview size is 720 × 500 logical pixels. Full screen expands that same window. The preview takes no exclusive layer, global shortcut, system tray, background service or compositor role. Its shortcuts work while the host window is active, subject to shortcuts reserved by the host desktop.

`Session` owns the bundled app registry and one task per open demo app. Switching workspaces preserves content, cursor and scroll position. Closing a task releases its loader. The preview retains up to 20 notifications, 50 terminal commands and 8,192 transcript characters. The simulated terminal accepts a fixed list of commands.

### Nested Wayland session

1. The launcher checks for a parent display, a user-owned runtime directory, Quickshell, the matching `korsi-core`, Niri and D-Bus/GIO tools. `dbus-run-session` starts a private session bus. [`session/run.sh`](../session/run.sh) creates a temporary directory under `$XDG_RUNTIME_DIR`, copies [`niri.kdl`](../session/niri.kdl), generates the initial appearance include, validates the combined configuration and starts Niri. It removes the directory on normal exit.
2. Niri publishes its Wayland display and IPC socket. [`session/start.sh`](../session/start.sh) updates activation variables on the private bus and starts [`session.qml`](../session.qml). It leaves the host’s service manager and Niri configuration alone. Installed Xwayland Satellite and Xwayland let Niri run X11 clients on demand.
3. [`Output.qml`](../session/host/Output.qml) provides a wallpaper per output, input regions for the bar and dock, a temporary interactive overlay and a separate banner. The bar reserves its height; an automatically hiding dock reserves no workspace. Only an open panel requests exclusive keyboard input. Canvas Notes requests on-demand input after the wallpaper first maps, so a restart preserves application focus.
4. [`Backend.qml`](../session/host/Backend.qml) connects Qt Quick models to Quickshell processes and services. Niri bindings invoke [`korsi-panel`](../session/bin/korsi-panel) on the nested display. The `korsi` IPC target accepts panel names and returns diagnostic state without window titles, messages, device names or document paths.
5. A failed Quickshell process gets up to three restarts before the supervisor asks Niri to show its exit prompt. A run longer than 30 seconds resets the failure count. Applications belong to the compositor session and can survive a shell restart. Notes, in-memory copies, unsaved drafts and notification history are lost. Leaving Niri closes the nested display; save application work first.

**Trust boundary.** The nested compositor and bus separate desktop services. Applications still run with your normal account, files, network and device permissions. An app may reuse an existing instance outside the nested display. Portal and service activation can differ from a full login session. Use your host’s screen lock. Korsi 0.2 provides no lock screen, login entry or privilege helper.

## Live shell

### Compositor and appearance

[`korsi-core niri watch`](../core/src/niri.rs) subscribes to Niri’s line-delimited event stream. It translates workspace, window and keyboard snapshots and changes into small JSON updates, retaining 64-bit IDs as decimal strings. Geometry-only events stay out of QML. [`Live.qml`](../shell/models/Live.qml) accepts the compositor’s focus state and requests changes by ID. The action interface covers workspace focus, window focus, the next keyboard layout, overview and confirmed exit. On disconnect the UI drops stale state and retries with a delay capped at eight seconds.

Studio edits change the shell immediately. After a short delay the helper validates the draft and generates `appearance.kdl` in the private session directory. It uses catalog colors, bounded numbers and fixed keywords for gaps, focus rings, shadows, corner radii and reduced motion. Identical output is skipped. Niri watches the include; discarding an edit regenerates the previous appearance. Duration and easing tune the Qt Quick controls. Third-party applications keep their own style preferences.

### Applications and favorites

[`applications.rs`](../core/src/applications.rs) uses `freedesktop-desktop-entry` to find installed apps under the XDG application directories. It considers user overrides, hidden entries, desktop visibility, `TryExec` and language preferences. The launcher refreshes the catalog on opening. Search ranks exact names first, followed by name prefixes and then other matches across names, generic names, keywords and desktop IDs. The 128-character calculator uses a limited arithmetic parser. The helper resolves the selected ID again and passes the desktop file to `gio launch` as one argument. Korsi never evaluates a search query as a shell command.

The dock matches running apps by desktop ID, startup class or ID suffix. Separate unidentified windows remain accessible. Clicking a group cycles through its windows across workspaces. Installed browsers, file managers, terminals, text editors and image viewers can populate the initial dock. Right-click a dock icon or press `Ctrl+P` in the launcher to change favorites immediately. The helper stores at most 12 distinct desktop IDs under `$XDG_CONFIG_HOME/korsi/dock/`, using the same write and backup strategy as the appearance store. Missing apps disappear from the dock and are pruned on the next pin change. `./korsi apps pins` inspects the list; `./korsi apps restore-pins` restores its previous version. Restart the shell to pick up an external restore.

When the Quickshell SystemTray module is available, [`Tray.qml`](../session/host/Tray.qml) watches StatusNotifier items on the private bus. The tray button appears when an app registers. Click a row to activate it or open its menu with the arrow or right-click. `Backspace` returns from submenus. `Alt+T` opens the tray even when empty. Host tray apps stay with their original session.

[`recent.rs`](../core/src/recent.rs) reads `$XDG_DATA_HOME/recently-used.xbel` (usually `~/.local/share/recently-used.xbel`) only when **Recent** is selected. It limits input to 4 MiB, skips private bookmarks, remote URIs, executables, `.desktop` files and symlink entries, and shows up to 12 distinct existing files. It checks membership again before `gio open`. Leaving Recent clears the QML list; Korsi keeps no separate document history.

### Notifications and quick settings

Quickshell owns `org.freedesktop.Notifications` on the nested bus. [`Alerts.qml`](../shell/models/Alerts.qml) keeps up to 32 plain-text entries grouped by app. Replacements update the same ID. Expiration drops actions and retains ordinary entries; transient notifications disappear. A default timeout lasts 5.2 seconds, except for critical messages. An explicit timeout of zero keeps the notification active until closed or evicted. The banner has its own display timer. Do not disturb suppresses banners while retaining history. The center supports per-message, group and global dismissal.

Without `--devices`, the shell leaves hardware integrations unloaded. Do not disturb, keyboard switching and customization still work. With the flag, [`Devices.qml`](../session/host/Devices.qml) loads the optional plugins independently:

| Control | Source or action |
| --- | --- |
| Volume and mute | Quickshell PipeWire default audio sink |
| Wi-Fi | Quickshell Networking, NetworkManager radio state and connected network name |
| Bluetooth | Quickshell Bluetooth, the default BlueZ adapter and connected device count |
| Battery | UPower display device percentage and charging state, when present |
| Brightness | `brightnessctl` backlight class, writes limited to 1–100% |
| Power saver | `powerprofilesctl` switches between power-saver and balanced |

Opening Quick settings refreshes the command-based readings. Controls with missing capabilities are disabled. Radio toggles affect the whole host, as do audio, brightness and power changes. They are separate from the appearance profile and can outlast the nested session. Pairing, network configuration and output selection remain with the host tools.

## Source map

| Directory | Responsibility |
| --- | --- |
| [`forma/`](../forma/) | Host-independent Qt Quick controls, typography, color and motion |
| [`themes/`](../themes/) | Palette, layout, wallpaper and profile definitions shared by QML and Rust |
| [`assets/`](../assets/) | Local fonts, logos, icons, shadows, wallpaper originals and previews |
| [`shell/components/`](../shell/components/) | Bar, dock, simulated app frames, widgets and level controls |
| [`shell/panels/`](../shell/panels/) | One transient panel at a time, including launcher, overview and dialogs |
| [`shell/models/`](../shell/models/) | Preview state, live compositor and notification models, profiles and calculator |
| [`session/`](../session/) | Live bar, dock, launcher, settings, notifications and interactive panels |
| [`session/host/`](../session/host/) | Wayland layers, backend, IPC and optional device connections |
| [`lahaf/`](../lahaf/) | Live editing and review of the appearance draft |
| [`settings/`](../settings/), [`apps/`](../apps/) | Settings and the local app previews |
| [`core/`](../core/) | Rust CLI, strict JSON storage, Niri IPC, KDL, desktop entries and local recent files |
| [`tests/`](../tests/), [`tools/`](../tools/) | Qt Quick and host tests, build checks, artwork and screenshot tools |

## Shared design state

`Profiles.draft` drives the desktop, settings and Forma style bindings. A change replaces the draft object only after validation. A continuous slider drag counts as one edit. Undo and redo share a 64-step history; editing after undo clears the redo branch. Applying or discarding clears this history. **Save a copy** retains at most 12 independent design snapshots in memory.

When persistence is available, Apply freezes edits and requests a single backend write through [`ProfileBridge.qml`](../shell/host/ProfileBridge.qml). A successful exit promotes the draft to `saved`. Failure restores the previous in-memory profile and shows an error. Without persistence, Apply updates `saved` in memory. There is no profile daemon or watcher: a second instance can overwrite changes made since the first instance started. Use one editor at a time. The shared clock schedules its next update near the next minute boundary.

## Profile storage and recovery

`korsi-core` resolves an absolute `$XDG_CONFIG_HOME`, falling back to `$HOME/.config`. Both hosts keep the original `korsi/preview/` path for compatibility with 0.1. `./korsi info` shows the stored design; `./korsi profile export` prints the complete JSON.

| File | Contents |
| --- | --- |
| `current.json` | Active design. If absent, reads return the shipped defaults without creating it. |
| `previous.json` | One validated recovery point. The first save backs up the defaults. |
| `.current.json.tmp`, `.previous.json.tmp` | Same-directory staging files. A subsequent writer can replace an interrupted stage. |

Writers hold an advisory lock on the directory during read, modify and commit. New directories request `0700`; new files request `0600`. The proposed active file is staged and synced before the recovery point is rotated. Each rename is atomic and followed by a directory sync. The two renames are separate operations. Saving an unchanged existing design preserves the previous recovery point. The helper expects a user-owned local configuration directory and regular profile files.

If the active file is malformed, startup uses temporary defaults and disables persistent saves for that session. To recover:

1. Save your work and close the preview and nested session. Run `./korsi doctor` to check the selected runtime and active profile. `./korsi safe-mode` opens a preview independently of the profile files.
2. If you want to inspect damaged data, copy it to a separate location first. Run `./korsi profile restore` from the repository. This requires a valid `previous.json`.
3. Run `./korsi doctor` and reopen Korsi. If both files were valid, restore exchanged the two designs. If the active file was missing or malformed, restore retained the valid backup.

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
