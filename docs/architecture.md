# Korsi Desktop 0.3 architecture

## Entry points

[`korsi`](../korsi) opens the preview by default. Starting the working shell requires an explicit `session` command. Both paths share Forma, Lahaf Studio, the appearance catalog and profile validation. Window ownership, device access and notification handling depend on the selected host.

| Command | UI and window management | Data and services |
| --- | --- | --- |
| `KORSI_HOST=qt ./korsi` | Qt Quick preview in one window | In-memory designs, JSON text exchange and bundled demo apps |
| `KORSI_HOST=qs ./korsi` | Quickshell preview in one floating window | Optional Rust profile storage, library and file exchange; bundled demo apps |
| `./korsi session` | Quickshell layers on nested Niri | Stored design, library and dock, real apps, private notification bus |
| `./korsi session --devices` | Same Niri session | Also connects supported hardware controls to host services |
| `./korsi safe-mode` / `./korsi session --safe-mode` | Windowed preview / nested shell | Temporary defaults, in-memory copies, JSON text exchange and temporary pins in Niri |

Safe mode skips the Korsi stores and process sampler. The nested shell still uses the Rust helper for compositor IPC, temporary KDL, application discovery and launching. Safe mode and `--devices` are mutually exclusive. Applications you start still have their usual permissions and can save their own data.

### Windowed preview

[`shell.qml`](../shell.qml) creates a `FloatingWindow` with optional profile I/O. The standalone entry point, [`Preview.qml`](../Preview.qml), creates a Qt Quick `Window`. Either the Qt `qml` executable or [`tools/qt_preview.py`](../tools/qt_preview.py) can run it. Both instantiate [`shell/Desktop.qml`](../shell/Desktop.qml).

The minimum preview size is 720 × 500 logical pixels. Full screen expands that same window. The preview takes no exclusive layer, global shortcut, system tray, background service or compositor role. Its shortcuts work while the host window is active, subject to shortcuts reserved by the host desktop.

`Session` owns the bundled app registry and one task per open demo app. Switching workspaces preserves content, cursor and scroll position. Closing a task releases its loader. The preview retains up to 20 notifications, 50 terminal commands and 8,192 transcript characters. The simulated terminal accepts a fixed list of commands.

### Nested Wayland session

1. The launcher checks for a parent display, a user-owned runtime directory, Quickshell, the matching `korsi-core`, Niri and D-Bus/GIO tools. `dbus-run-session` starts a private session bus. [`session/run.sh`](../session/run.sh) creates a temporary directory under `$XDG_RUNTIME_DIR`, copies [`niri.kdl`](../session/niri.kdl), generates the initial appearance include, validates the combined configuration and starts Niri. It removes the directory on normal exit.
2. Niri publishes its Wayland display and IPC socket. [`session/start.sh`](../session/start.sh) updates activation variables on the private bus and starts [`session.qml`](../session.qml). It leaves the host’s service manager and Niri configuration alone. Installed Xwayland Satellite and Xwayland let Niri run X11 clients on demand.
3. [`Output.qml`](../session/host/Output.qml) provides a wallpaper per output, input regions for the bar and dock, a temporary interactive overlay and a separate banner. The bar reserves its height; an automatically hiding dock reserves no workspace. Only an open panel requests exclusive keyboard input. Canvas Notes requests on-demand input after the wallpaper first maps, so a restart preserves application focus.
4. [`Backend.qml`](../session/host/Backend.qml) connects Qt Quick models to Quickshell processes and services. Niri bindings invoke [`korsi-panel`](../session/bin/korsi-panel) on the nested display. The `korsi` IPC target accepts panel names and returns diagnostic state without window titles, messages, device names or document paths.
5. A failed Quickshell process gets up to three restarts before the supervisor asks Niri to show its exit prompt. A run longer than 30 seconds resets the failure count. Applications belong to the compositor session and can survive a shell restart. The shell reloads the stored design, named copies and pins. Notes, temporary copies, unsaved drafts, measurement baselines and notification history are lost. Leaving Niri closes the nested display; save application work first.

**Trust boundary.** The nested compositor and bus separate desktop services. Applications still run with your normal account, files, network and device permissions. An app may reuse an existing instance outside the nested display. Portal and service activation can differ from a full login session. Use your host’s screen lock. Korsi 0.3 provides no lock screen, login entry or privilege helper.

## Live shell

### Compositor and appearance

[`korsi-core niri watch`](../core/src/niri.rs) subscribes to Niri’s line-delimited event stream. It translates workspace, window and keyboard snapshots and changes into small JSON updates, retaining 64-bit IDs as decimal strings. Geometry-only events stay out of QML. [`Live.qml`](../shell/models/Live.qml) accepts the compositor’s focus state and requests changes by ID. The action interface covers workspace focus, window focus, the next keyboard layout, overview and confirmed exit. On disconnect the UI drops stale state and retries with a delay capped at eight seconds.

Studio edits change the shell immediately. After 150 ms without a new edit, the helper validates the draft and generates `appearance.kdl` in the private session directory. It uses catalog colors, bounded numbers and fixed keywords for gaps, focus rings, shadows, corner radii and reduced motion. The launcher and Studio shortcuts come from separate lists of three keys each. Only the two fixed `korsi-panel` actions can be generated. If the saved profile is damaged, startup generates defaults so both shortcuts remain available. The helper leaves the host’s Niri configuration untouched.

Niri watches the include. Identical output is skipped. Apply writes the requested style before committing a nested design. Discard, rollback and loading a concurrent edit regenerate the appropriate appearance. Duration and easing tune the Qt Quick controls. Third-party applications keep their own style preferences.

Korsi interface scale and compositor output scale are independent. `Session.scaleFor` bounds the interface scale to keep a 720 × 500 logical workspace usable on small screens. The preview scales its root item. Wayland layers convert bar and dock reservations and input regions back to compositor coordinates. On a fractional output-scale change the software renderer varies the height of full-screen buffers just beyond the visible edge. This keeps the launcher and its keyboard focus alive while Qt Wayland reallocates the raster buffer.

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
| [`shell/models/`](../shell/models/) | Preview and compositor state, notifications, active design, library, geometry, performance and calculator |
| [`session/`](../session/) | Live bar, dock, launcher, settings, notifications and interactive panels |
| [`session/host/`](../session/host/) | Wayland layers, backend, IPC and optional device connections |
| [`lahaf/`](../lahaf/) | Interactive miniature, editing controls, profile management, history and measurements |
| [`settings/`](../settings/), [`apps/`](../apps/) | Settings and the local app previews |
| [`core/`](../core/) | Rust CLI, strict JSON storage, Niri IPC, KDL, desktop entries and local recent files |
| [`tests/`](../tests/), [`tools/`](../tools/) | Qt Quick and host tests, build checks, artwork and screenshot tools |

## Shared design state

[`Profiles.qml`](../shell/models/Profiles.qml) keeps `draft`, `saved` and `previous` separate. The draft drives the desktop, Settings and Forma. The [Studio miniature](../lahaf/MiniDesktop.qml) can display the saved snapshot without modifying the draft. It uses representative windows and placeholder note lines. It never starts another shell or copies personal text. The miniature and both desktops share [bar and widget geometry](../shell/models/Geometry.js).

Each accepted edit replaces the draft with a validated object. Dragging, importing a file, resetting a page and selecting a preset each create a single edit. Dragging back to the starting value preserves the entire undo and redo history. Undo and Redo share a limit of 64 edits. [History](../lahaf/History.qml) can jump directly to any retained step and lists the settings changed since Apply. An edit after undo replaces the redo steps. **Revert all edits** adds an undoable step. **Discard** and a successful **Apply** clear history.

With persistence, Apply freezes edits and sends the draft and its saved base to [`ProfileBridge.qml`](../shell/host/ProfileBridge.qml). The helper compares the base with the current design under the writer lock. If another editor has saved a different design, Studio loads it and puts the attempted draft in Redo. A failed write returns the editor to the last saved snapshot and also retains the attempt in Redo. Without persistence, Apply updates the in-memory snapshot. There is no watcher: reopen Studio’s host to pick up external changes before editing.

[`Designs.qml`](../shell/models/Designs.qml) manages a separate library. **Save a copy** snapshots the draft immediately. Selecting a copy changes only the draft. Rename, replace, remove and restore operate on the library independently of Apply. The editor sends the revision of both the library and its backup with each mutation. The [helper](../core/src/library.rs) checks file identities and change times under lock. A stale confirmation reloads the library and leaves the draft alone. The CLI acts directly on the latest stored data.

## Performance readings

**Measure the shell** is off by default. When enabled in a visible Studio with the Quickshell bridge, [a helper](../core/src/performance.rs) samples its parent process about once per second. It stops when Studio is hidden, minimized or closed. The [model](../shell/models/Performance.qml) keeps the last five usable samples and an optional baseline in memory. A design change clears the window and skips the interval spanning the edit. The baseline stays available for comparison while editing.

| Reading | How to interpret it |
| --- | --- |
| CPU | Change in user and kernel CPU ticks from `/proc/<pid>/stat` divided by clock ticks per second and elapsed monotonic time. 100% corresponds to one logical CPU. Several busy threads can exceed it. Differences are percentage points. |
| Memory | Proportional set size from `Pss:` in `/proc/<pid>/smaps_rollup`, displayed in MiB. Shared resident pages count in proportion to their use. Unavailable readings show a dash. |
| Frame interval | **Test transition** moves a marker through three round trips and reports the median of 5–512 positive intervals between Qt `frameSwapped` events, timed in milliseconds. It also works in standalone Qt. Reduced motion or power saver pauses transitions. |

For a local comparison, wait for five samples, set a baseline, change one option, then return to the same page and wait for five fresh samples. The baseline shows the layout, theme and number of settings that now differ. To include frame timing, run **Test transition** before setting the baseline and again after the edit. Closing Studio clears the baseline.

Keep other activity comparable. CPU and memory cover the whole Quickshell process, including the editor; Niri, client apps and helper processes are separate. The frame interval depends on refresh rate, Qt, scheduling and rendering mode. These readings cannot isolate a widget’s cost, measure input latency or establish a hardware benchmark. Korsi keeps no measurement log and sends no readings elsewhere.

## Profile storage and recovery

`korsi-core` resolves an absolute `$XDG_CONFIG_HOME`, falling back to `$HOME/.config`. The Quickshell preview and nested shell share these private stores. Each directory has its own `current.json` and at most one `previous.json` recovery point.

| Directory | Contents and defaults |
| --- | --- |
| `korsi/preview/` | Active design. Keeps the original path for 0.1 and 0.2 compatibility. Defaults to Flow with Eclipse and Fold. |
| `korsi/profiles/` | Up to 12 `{name, data}` entries in a 64 KiB library. Starts empty. |
| `korsi/dock/` | Up to 12 unique desktop IDs. Starts with favorites chosen from installed apps. |

Reading a missing active file returns defaults without creating a directory. Writers hold an advisory lock on the directory during read, modify and commit. New directories request `0700`; new files request `0600`. The helper stages `.current.json.tmp` and syncs it before rotating the recovery point through `.previous.json.tmp`. Each rename is atomic and followed by a directory sync. The two renames are separate operations. The first save backs up the defaults. Saving an unchanged existing design preserves the previous recovery point. The helper expects user-owned local directories and regular files.

Names are labels, never paths. Use a letter or number, keep the label within 40 UTF-16 code units and avoid slashes, controls and leading or trailing whitespace. Names must be unique after lowercasing and cannot match built-in layouts. For CLI operations use the spelling shown by `./korsi profile list`.

### Recovering a design

1. Run `./korsi doctor` with the helper installed. It checks the three stores and reports valid recovery points without changing them. Preserve damaged files separately before restoring. To try the shipped defaults without reading the stores, use `./korsi safe-mode` or `./korsi session --safe-mode`.
2. With a valid desktop, **Profiles → Previous design** previews the backup. Apply to commit it. An unreadable active design opens with temporary defaults. If a valid backup exists, [**Recover previous design**](images/live-recovery.webp) asks for confirmation. Under the writer lock, the helper verifies that the current file is still damaged and the backup design still matches the one loaded at startup. If either check fails, reopen Korsi to review the latest files. After recovery, a different temporary draft remains in Redo. A damaged library can be recovered separately with **Restore library**.
3. To recover from a terminal, save your work and close both hosts. Run **only** the command for the affected store: `./korsi profile restore`, `./korsi profile restore-copies` or `./korsi apps restore-pins`. A valid active file and backup exchange places. If the active file is missing or malformed, the valid backup is retained. Run `./korsi doctor` again before reopening.

If neither file is usable, preserve the affected directory by moving it to a fresh name before starting over. Check a known-good export with `./korsi profile validate < design.json` and load it with `./korsi profile import < design.json`. Never redirect `profile export` into the store’s own files: the shell would truncate them first.

## JSON contract

[`themes/aurora.json`](../themes/aurora.json) is the source of truth. `defaults` is a complete valid example. The Rust CLI embeds this catalog at compile time. [`tools/catalog.sh`](../tools/catalog.sh) embeds the same JSON and the terminal mark in `themes/Catalog.js` for QML. After edits, run `./tools/catalog.sh`, rebuild the Rust helper and run `./tools/check.sh`.

Schema 2 is a flat JSON object of at most 16 KiB. All 38 fields are required. Both decoders reject extra and duplicate keys, trailing values, unsupported identifiers, non-integer numbers and out-of-range settings. A complete schema 1 design has exactly the original 24 fields. The decoders fill only the fields listed in `addedInV2` and advance the version in memory. Reading or validating a legacy file leaves it untouched. Changed designs and exports use schema 2.

| Type | Fields |
| --- | --- |
| Fixed integer | `version` = `2` |
| Catalog identifiers | `theme`, `layout`, `wallpaper` (lowercase) |
| Enumerations | `variant`, `bar`, `dock`, `easing`, `accent`, `font`, `launcherKey`, `studioKey` |
| Module order | `barOrder` is a comma-separated permutation of `launcher,workspaces,clock,notifications,settings,session` |
| Ranged integers | `barHeight`, `barPadding`, `dockSize`, `panelRadius`, `opacity`, `windowRadius`, `gap`, `duration`, `uiScale`, `clockSize`, `clockX`, `clockY`, `notesSize`, `notesX`, `notesY` |
| Booleans | `autoHide`, `showDate`, `clock24`, `workspaces`, `clock`, `notes`, `shadows`, `borders`, `reduceMotion`, `barSwipe` |

`notes` is a visibility flag. Note text, device toggles, favorites, window state, measurements and command history stay out of the design. A profile cannot supply a script, URL, path, plugin or executable. `profile apply NAME` sets the layout and its `bar`, `dock`, `clock` and `notes` defaults for a built-in preset. A named copy replaces the whole design.

Studio imports into the draft. With storage connected, users enter an absolute `.json` path or one starting with `~/` separately from the design. Export stages the draft in the destination directory and creates a new file using a hard link. Choose a writable directory outside the Korsi settings tree on a filesystem that supports hard links. Existing files are never overwritten. The standalone and safe-mode editors exchange plain JSON through a text area. The CLI reads from standard input and writes to standard output; `profile import` commits directly.
