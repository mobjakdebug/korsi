# Korsi Desktop 0.6 architecture

This describes the `0.6.0-dev.3` development build. The [roadmap](roadmap.md) lists the remaining workstation checks.

## Entry points

[`korsi`](../korsi) opens Lahaf Studio in the preview by default. Starting the working shell requires an explicit `session` command. Both paths share Forma, Lahaf Studio, the appearance catalog and profile validation. Window ownership, device access and notification handling depend on the selected host.

| Command | UI and window management | Data and services |
| --- | --- | --- |
| `KORSI_HOST=qt ./korsi` | Qt Quick preview in one window | In-memory designs, JSON text exchange and bundled demo apps |
| `KORSI_HOST=qs ./korsi` | Quickshell preview in one floating window | Optional Rust profile storage, library and file exchange; bundled demo apps |
| `./korsi essentials` | A separate Quickshell window with six pages | Per-user preferences; short-lived helpers for mirrors, packages and storage |
| `./korsi software [FILE]` | Separate installer, catalog and app library window | The same preferences and package bridge; optional per-user compatibility tools |
| `./korsi essentials --safe-mode` | The same window with temporary defaults | Skips saved preferences and design; cache-only package reads, no changes |
| `./korsi session` | Quickshell layers on nested Niri | Stored design, library and dock, real apps, private notification bus, optional [clipboard history](#clipboard-history) |
| `./korsi session --devices` | Same Niri session | Adds supported host controls and optional logind integration |
| `./korsi session --accessibility` | Same Niri session | Connects the shell and nested applications to the local host AT-SPI bus |
| `./korsi safe-mode` / `./korsi session --safe-mode` | Windowed preview / nested shell | Temporary defaults, in-memory copies, JSON text exchange and temporary dock pins in Niri; clipboard history stays off |

Safe mode skips the Korsi stores and process sampler. The nested shell still uses the Rust helper for compositor IPC, temporary KDL, application discovery and launching. Safe mode and `--devices` are mutually exclusive. Applications you start still have their usual permissions and can save their own data.

Korsi disables Quickshell’s automatic source file watcher in the [preview](../shell.qml), [utility windows](../UtilityHost.qml) and [nested shell](../session.qml). Replacing a QML file used to reset in-memory edits and could interrupt an active review. Save your work and reopen the affected app after an update. In a nested desktop you can use the confirmed shell restart. This setting applies only to Korsi’s own Quickshell processes. Manual Quickshell configurations keep their own reload policy.

### Fedora package layout

The local [Korsi RPM](../packaging/README.md) installs `/usr/bin/korsi` as a symlink to its launcher in `/usr/libexec/korsi/`. The launcher resolves that path before looking for the packaged Rust helper, the QML and the private Quickshell under `/usr/libexec/korsi/quickshell/`. A source checkout looks under `CARGO_TARGET_DIR`, resolved relative to the checkout, or the local `target/`. The helper must report the launcher’s version. Essentials and `session --accessibility` require Quickshell 0.3.2 or newer. The preview and regular nested shell also support 0.3.1 as a fallback.

The RPM adds **Lahaf Studio**, the localized [Korsi Essentials entry](../packaging/fedora/org.korsi.Essentials.desktop) with six desktop actions and [Korsi Software](../packaging/fedora/org.korsi.Software.desktop) with a single local file argument. It installs no login entry, service, display-manager configuration or package scriptlets. Fedora’s separate, optional Niri package can add its own session entry. The private runtime leaves `/usr/bin/qs` and system Quickshell configuration in place. Qt private APIs tie it to the pinned Qt build; see the [update procedure](../packaging/README.md#qt-and-quickshell-updates).

### Korsi Software

[`software.qml`](../software.qml) and [`essentials.qml`](../essentials.qml) select separate application IDs and share [UtilityHost](../UtilityHost.qml), the Forma controls, preferences and worker. The [installer](../essentials/software.py) reads file headers and a SHA-256 before offering actions. A checksum identifies the reviewed content; only the local RPM path verifies a publisher against the system trust store. On approval the bridge copies and checks the file again. The original path never becomes a shell command. Programs start under the current account. For [runtime requirements, installation paths and recovery](software.md), see the user guide.

`korsi software` opens [Catalog](../essentials/CatalogPage.qml). `korsi install` and file arguments open Install. The Software window accepts a [single local file](testing.md#dragging-from-thunar) with `Qt.CopyAction`. A drop fills the path without reading or running the installer. A move-only offer, a remote URL or more than one file leaves the selection unchanged. Direction marks keep Persian names and version strings readable in static labels. The original path goes to the worker.

**Review setup** discards the previous installer approval and keeps the path. The Fedora review allows two explicit targets only for a missing Distrobox and Podman pair. The bridge verifies both repository records and installed versions before estimating or requesting that transaction. It checks the resulting inventory and detects available tools again when the terminal closes. Only a fresh review and approval can run the file.

### Local catalog and mirror refresh

- [Apps.js](../essentials/Apps.js) supplies bilingual cards and categories immediately. The [name index](../essentials/fedora45.txt.gz) comes from the pinned release’s primary metadata. The [generator](../tools/fedora_catalog.py) checks the input, limits architectures to `x86_64` and `noarch`, removes duplicate names and sorts by lowercase name, then original case. The shipped list contains no version or executable data.
- An explicit **Refresh** runs `dnf5 repoquery --available --latest-limit=1` through the same mirror routing as reviews. [catalog.py](../essentials/catalog.py) validates the output and stores a header with date, routes and count plus one row per name in `$XDG_CACHE_HOME/korsi/fedora45-v1.tsv.gz` (normally under `~/.cache`). It syncs a private file, checks preferences again, then replaces the index atomically. **Read cache** runs the same operation with `--cacheonly`. Safe mode uses only the bundled names. Missing or unreadable data falls back to the release list.
- DNF5 applies its limit separately to `x86_64` and `noarch`. When both appear, [packages.py](../essentials/packages.py) compares epoch, version and release using RPM in batches of up to 64 comparisons. The newest build supplies the complete row. Ties retain the previous architecture and repository ordering. Refresh, package details, updates, estimates and the final review use the same selection rule. The search reader never calls RPM or DNF5.
- The UI waits 85 ms after typing, starts a local reader on demand and sends one query at a time over a pipe. This reader reuses one expanded snapshot, detects file replacement and exits after six idle seconds. It ranks exact names, prefixes, other name matches and summaries, skips duplicate cards and sends at most 24 rows. The UI ignores replies for a different query, offset, card list or refresh. Neither the text nor the stored package metadata authorizes an installation.

After approval for a DEB, the bridge checks that Podman is local and rootless. It refuses explicit remote connections and separate Distrobox home settings. It creates `korsi-ubuntu` only if absent. Before entering the box it checks the Ubuntu 24.04 image name, the Distrobox manager label and the container’s `HOME`, then rechecks the copy’s SHA-256. These checks help avoid changing an unrelated container. Image names and labels do not authenticate the image. Distrobox shares user files and can access host resources.

### Korsi Essentials

The shared host loads the applied design once and binds Forma’s palette, accent, font and motion controls. The [window](../essentials/Hub.qml) creates the selected page on demand. Persian mode mirrors the navigation and uses Vazirmatn. The [UI model](../essentials/Tools.qml) tracks the current request, gates changes and keeps a snapshot for review. A new request cannot replace a pending one. **Cancel** receives focus on review. A native close during a transaction or Storage change keeps the window alive.

**Esc** stops a read-only check. While reading metadata, the bridge responds to termination by stopping its subprocess and removing temporary Metalinks. The window discards a late reply and waits for the helper to exit before accepting another request. Closing the window during a check uses the same cleanup path. The file chooser uses the portal’s own cancellation protocol.

- **Preferences.** The [Python bridge](../essentials/bridge.py) runs without elevated privileges. It reads `$XDG_CONFIG_HOME/korsi/essentials/settings.json` (default `~/.config/korsi/essentials/settings.json`). The only fields are `language` (`en`/`fa`), `mirror` (`auto`/`iut`/`23m`/`kernel`/`princeton`), `offline` and `finished`. Locale supplies the initial language. Saving locks the directory, compares the expected values, syncs a private file and renames it atomically. Conflicting changes require a reload. A damaged file stays in place; use `./korsi essentials --safe-mode` while reviewing it. There is no first-login service.
- **Connection and sources.** `nmcli` reads NetworkManager’s current state on request. [Mirror checks](../essentials/mirrors.py) fetch bounded HTTPS metadata, with an 18-second deadline for the probe worker. They compare base `repomd.xml` with the Fedora 45 release pin and updates with the current SHA-256 in Fedora’s HTTPS Metalink. A missing or different digest leaves that repository on the installed Fedora configuration. When a preferred source matches, Korsi creates a temporary Metalink carrying the digest and HTTPS alternatives. A lock protects its stable URI under `$XDG_RUNTIME_DIR/korsi-mirrors/`. Success and normal errors remove the XML files. No repository files are edited.
- **Package reads.** A selection from the [local catalog](#local-catalog-and-mirror-refresh), an exact name check or an update request calls [DNF5](../essentials/packages.py). Queries use `fedora` and `updates`, x86-64 and noarch, with plugins, weak dependencies and `countme` disabled. DNF5 separates caches by Metalink URI. Low-data mode tries the cached URI combinations for the saved source and Fedora defaults with `--cacheonly`, without a probe or refresh. Cached results can be stale. Updates read installed versions in a single RPM database query.
- **Optional estimates.** The unprivileged worker rechecks the reviewed version, repository, architecture and installed versions from local data. It asks DNF5 for an exact `install` or `upgrade` with `--cacheonly --assumeno`. DNF5 5.4.6.0 has no JSON transaction output. The parser requires the known C-locale summary, sizes, expected cancellation and exit code together. A cache error alone can also exit 1. The total includes all incoming RPMs before cache savings; the count excludes replaced versions. After resolution the bridge checks installed versions and preferences again. Only the separate approval path can open a terminal.
- **Version ordering.** For a catalog or local package, the bridge reads installed `x86_64` and `noarch` builds of the same name and asks RPM to compare epoch, version and release. It passes only bounded, validated version strings to RPM’s version expressions, grouping up to 64 comparisons per process. An equal or older candidate is review-only. The bridge repeats the check before **every** package handoff, including a selected update, and stops on stale or unreadable results. This matters because [DNF5 accepted a local downgrade](testing.md#signed-upgrades-and-rollback) even with `install --no-allow-downgrade`.
- **Transactions.** The bridge checks current preferences, routes, installed versions and the exact package record against the review. It requests `install` for an absent target and `upgrade` for a newer version. A local RPM must be a regular file up to 1 GiB signed by a key already trusted by RPM. Korsi makes a private copy, rechecks its digest, signature and header and disables all repositories. Foot runs `sudo` and DNF5 with automatic agreement disabled. Korsi receives no password. Other system transactions may intervene after the check, and DNF5 may propose additional changes. Read the final transaction. After Foot exits, Korsi checks for the exact version and architecture. The default nested session and safe mode disable installation and Storage mutations. Independently launched programs keep their usual permissions.
- **Storage.** A separate [Rust command](../core/src/storage.rs) measures the root and home filesystems and restricts changes to reviewed thumbnail batches. [Recovery and deletion](../storage/README.md) are separate operations. No maintenance runs in the background.

### Windowed preview

[`shell.qml`](../shell.qml) creates a `FloatingWindow` with optional profile I/O. The standalone entry point, [`Preview.qml`](../Preview.qml), creates a Qt Quick `Window`. Either the Qt `qml` executable or [`tools/qt_preview.py`](../tools/qt_preview.py) can run it. Both instantiate [`shell/Desktop.qml`](../shell/Desktop.qml).

The minimum preview size is 720 × 500 logical pixels. Full screen expands that same window. The preview takes no exclusive layer, global shortcut, system tray, background service or compositor role. Its shortcuts work while the host window is active, subject to shortcuts reserved by the host desktop.

`Session` owns the bundled app registry and one task per open demo app. Switching workspaces preserves content, cursor and scroll position. Closing a task releases its loader. The preview retains up to 20 notifications, 50 terminal commands and 8,192 transcript characters. The simulated terminal accepts a fixed list of commands.

Both preview hosts handle a window-manager close through `Desktop`. A draft, a failed save, a temporary design, Notes or an open design form brings up **Preview session** with **Cancel** focused. Forms on other workspaces also trigger the warning. **Review in Lahaf Studio** restores the editor and cursor. A second close request leaves the decision open. **Exit preview** is unavailable while a save, transfer or file chooser is pending. Closing a preview discards its in-memory data. Forced process termination can bypass the warning.

### Nested Wayland session

1. The launcher requires a regular user, a parent display, a user-owned runtime directory, Quickshell, the matching `korsi-core`, Niri and D-Bus/GIO tools. [`session/run.sh`](../session/run.sh) creates a temporary directory under `$XDG_RUNTIME_DIR`, copies [`niri.kdl`](../session/niri.kdl), generates the initial appearance include and validates the combined configuration. `setsid` gives `dbus-run-session` and Niri a separate process group. The launcher forwards termination to that group on `INT`, `TERM` or `HUP` and removes its temporary directory on exit.
2. The private D-Bus daemon starts with the temporary directory as its runtime. Its [document portal](testing.md#nested-document-portals) mounts `doc/` there. Niri and the programs it launches keep the original runtime for the parent display, compositor sockets and Quickshell IPC. Once Niri publishes its sockets, [`session/start.sh`](../session/start.sh) supplies the private bus with the absolute Wayland socket path, inner display variables and the existing PipeWire and PulseAudio socket directories. Failure to update this environment triggers Niri’s exit prompt. The launcher omits Niri’s `--session` mode and leaves the host’s service manager and configuration alone. Installed Xwayland Satellite and Xwayland let Niri run X11 clients on demand.
3. [`Output.qml`](../session/host/Output.qml) provides a wallpaper per output, input regions for the bar and dock, a temporary interactive overlay and a separate banner. The bar reserves its height; an automatically hiding dock reserves no workspace. Only an open panel requests exclusive keyboard input. Canvas Notes requests on-demand input after the wallpaper first maps, so a restart preserves application focus.
4. [`Backend.qml`](../session/host/Backend.qml) connects Qt Quick models to Quickshell processes and services. Niri bindings invoke [`korsi-panel`](../session/bin/korsi-panel) on the nested display. The `korsi` IPC target accepts panel names and returns diagnostic state without window titles, messages, device names or document paths.
5. [Session](../session/SessionPanel.qml) (`Alt+Shift+S`) offers a confirmed shell restart. A dirty draft redirects to Studio. The supervisor restarts Quickshell after a crash or a clean exit and limits consecutive quick restarts to three before asking Niri to show its exit prompt. A run longer than 30 seconds resets the count. Applications belong to the compositor session and can survive a shell restart. The shell reloads the stored design, named copies and pins. Notes, temporary copies, unsaved drafts, measurement baselines and notification history are lost. Leaving Niri closes the nested display; save application work first. `Alt+Shift+E` remains a direct way to reach Niri’s exit prompt if the shell is unavailable.

**Trust boundary.** The nested compositor and bus separate desktop services. Applications still run with your normal account, files, network and device permissions. Persistent portal permissions use the same data directory. An app may reuse an existing instance outside the nested display. Portal and service activation can differ from a full login session. Korsi provides no lock screen, login entry or privilege helper.

### Keyboard and assistive technology

The preview uses the current desktop’s accessibility setup. Nested startup clears an inherited `AT_SPI_BUS_ADDRESS` by default. With `--accessibility`, [the GIO helper](../session/services.py) looks up `org.a11y.Bus.GetAddress` on the host before starting the private session, or uses an explicit `AT_SPI_BUS_ADDRESS`. It expects one local Unix socket and sends a bounded `Peer.Ping` to `org.a11y.atspi.Registry`. This can activate the registry on demand. If lookup, connection or the registry check fails, startup stops with a diagnostic. Applications in this session inherit the accessibility address, allowing host tools to inspect interface text and interact with controls. Notifications and other session services still use the private D-Bus session. This flag is independent of `--devices` and works in safe mode.

Use Quickshell 0.3.2 or later for AT-SPI. Quickshell 0.3.1 can publish an empty application tree; 0.3.2 includes the [upstream fix](https://github.com/quickshell-mirror/quickshell/commit/916a0dd90cf2e349116381e0abbbfcf94387eb77). `./korsi doctor` prints the selected Quickshell version. The [AT-SPI checks](testing.md#input-accessibility-and-desktop-services) exercise a real registry and events on private buses. Screen reader speech, magnification and host-specific accessibility settings still need workstation tests.

[Lahaf Studio](../lahaf/Studio.qml) and [Korsi Settings](../settings/Settings.qml) use the same [page list](../forma/PageList.qml) with one stop in the Tab order. Up, Down, Home and End select a page, Right moves to its first available control and F6 switches between the list and controls. An open design form keeps F6 from moving focus. Ending the form returns focus to its invoking action or a surviving control. Both hosts use the same [draft confirmation](../shell/panels/Confirm.qml), with the storage consequences on each button and initial focus on **Keep editing**.

In the windowed preview, raising an existing Studio window preserves its page and reactivates the editor that held focus. Opening the launcher, switching workspaces, showing the desktop and switching back from Settings all preserve the editor’s text and cursor. If a file chooser, import or save finishes during a launcher search, typing still goes to the search field. A Studio link from another window restores an unfinished form before allowing navigation. In nested Niri, another panel would destroy Studio, so the shell asks you to finish or cancel an open form first.

Draft and exit confirmations disable the controls behind them, including buttons and sliders that an assistive client already has a reference to. In Niri, the bar, dock and widgets on each screen also pause input during a scale trial, the Session menu, a file chooser and host sleep or lock. In both hosts, **Cancel** has initial focus for removal, replacement and recovery in Profiles. Tab moves to the action, and both buttons describe its consequences.

Forma binds the Qt button’s `checked` property to the model so a newly connected accessibility client sees the current state. The accessible **Toggle** action uses the same handler as Space. On a slider, **Increase**, **Decrease** and setting an exact value through AT-SPI follow the same edit path as keyboard or pointer input. The slider compares the new level with the value from the draft or device so Undo and device refreshes never send a new request. Launcher results, Studio tabs and tray entries expose **Press** actions.

Studio announces validation errors and completed design operations through Qt’s accessibility API. In the nested session, an unconfirmed lock request can still raise an alert after you close Session. For an app notification, the visible banner announces the app and title. Open Notifications for the message body and actions. Do not disturb suppresses app banners and their announcements.

### Host locking and sleep

With `--devices` and Python 3 with PyGObject, [`SessionBridge.qml`](../session/host/SessionBridge.qml) launches an isolated [GIO helper](../session/services.py) on the system bus. It resolves its own PID through logind and checks the owner, session class, remote flag, graphical type and lock hint. **Ask host to lock** rechecks these properties and requires an active, unlocked local session. It calls `Session.Lock` for that session alone. Korsi never enumerates seats, accepts a password or changes login settings.

An accepted request can still leave the host unlocked. The watcher looks for a separate `LockedHint` update. Rejection, losing the service or six seconds without confirmation raises a warning. The hint reports the host’s view of the session and cannot prove that authentication is enforced. **Check the host’s lock screen yourself.** Use the host shortcut when the action is unavailable or unconfirmed.

On a lock hint or `PrepareForSleep(true)`, the shell releases its keyboard overlay, hides banners, cancels an open chooser, requests rollback of a scale trial and pauses sampling. It preserves the design draft and disables the hidden controls, including actions from assistive tools. When both states clear it refreshes the clock and available command-based controls, expires overdue notifications and restores Settings, Studio or the draft confirmation if open. These events come from the host; Korsi does not initiate suspend. The watcher follows logind name changes and retries with backoff if the helper exits.

## Live shell

### Compositor and appearance

[`korsi-core niri watch`](../core/src/niri.rs) subscribes to Niri’s line-delimited event stream. It translates workspace, window and keyboard snapshots and changes into small JSON updates, retaining 64-bit IDs as decimal strings. Geometry-only events stay out of QML. [`Live.qml`](../shell/models/Live.qml) accepts the compositor’s focus state and requests changes by ID. The action interface covers workspace, window and monitor focus, moving a window between monitors, the next keyboard layout, overview and confirmed exit. On disconnect the UI drops stale state and retries with a delay capped at eight seconds.

Studio edits change the shell immediately. After 150 ms without a new edit, the helper validates the draft and generates `appearance.kdl` in the private session directory. It uses catalog colors, bounded numbers and fixed keywords for gaps, focus rings, shadows, corner radii and reduced motion. The launcher and Studio shortcuts come from separate lists of three keys each. Only the two fixed `korsi-panel` actions can be generated. If the saved profile is damaged, startup generates defaults so both shortcuts remain available. The helper leaves the host’s Niri configuration untouched.

Niri watches the include. Identical output is skipped. Apply writes the requested style before committing a nested design. Discard, rollback and loading a concurrent edit regenerate the appropriate appearance. Duration and easing tune the Qt Quick controls. Third-party applications keep their own style preferences.

Korsi interface scale and compositor output scale are independent. `Session.scaleFor` bounds the interface scale to keep a 720 × 500 logical workspace usable on small screens. The preview scales its root item. Wayland layers convert bar and dock reservations and input regions back to compositor coordinates. On a fractional output-scale change the software renderer varies the height of full-screen buffers just beyond the visible edge. This keeps the launcher and its keyboard focus alive while Qt Wayland reallocates the raster buffer.

### Displays and focus

[`Displays`](../session/DisplayPanel.qml) (`Alt+D`) queries Niri’s active outputs on opening, refresh and reported screen changes. It maps logical positions, sizes, refresh rates and scale. On multiple outputs, selecting a thumbnail lets you focus the monitor or move the active app window by ID. The active workspace’s window ID remains available while the overlay holds keyboard focus. The nested `winit` backend normally exposes only one output. [Mixed-scale testing](testing.md#mixed-scale-hotplug) uses a separate headless compositor.

The [scale guard](../core/src/displays.rs) accepts 100–250% in 25-point steps when at least 720 × 500 logical pixels would remain. It takes an exclusive lock on the private session directory, rechecks the connector and original scale, changes the running compositor through IPC and waits for the updated layout. Monitor identifiers never enter a profile. No output rules are written to disk.

**Revert** has initial focus. After the new scale appears, a separate Rust process waits up to 15 seconds for **Keep scale**. Escape, a closed input pipe, loss of the shell or no decision trigger a rollback attempt. The guard rechecks the current scale and available monitor identity before changing anything again. If the display briefly disappears, the guard retries for two seconds and cancels the trial on reconnection. A longer disconnection, a replacement, another adjustment or an IPC failure may prevent restoration. Niri can retain a temporary scale for a disconnected connector. Check the display after reconnecting and reopen the nested session if needed. Keeping a scale changes only this compositor session.

The [session](../session.qml) owns a single panel scene. If its screen disappears, the scene moves to another screen and stays there on reconnection. The launcher and Studio keep their editors and committed text. Settings retains its selected page, draft and keyboard focus. An overlay that lost focus can reassert its keyboard request once after a change to the attached displays. The shell reports the panel as interactive only after the window and a control have focus and the opening animation has finished.

Both launchers use a [shared search field](../forma/SearchField.qml) with an accessible name, selected result and count. Shortcuts and search navigation defer to the editor while it has preedit text. On Qt Wayland a cursor attribute can keep `inputMethodComposing` set after Fcitx has committed the text, so controls check `preeditText` directly. Vazirmatn is selected for Persian text, including preedit.

### Applications and favorites

[`applications.rs`](../core/src/applications.rs) uses `freedesktop-desktop-entry` to find installed apps under the XDG application directories. It considers user overrides, hidden entries, desktop visibility, `TryExec` and language preferences. The launcher refreshes the catalog on opening. When the entries and their order are unchanged, [the live model](../shell/models/Live.qml) keeps the existing rows so a late reply preserves keyboard selection.

Search ranks exact names first, followed by name prefixes and then other matches across names, generic names, keywords and desktop IDs. The live menu appears without an entrance animation. It builds lowercase search strings on the first query, discards them on catalog changes and reuses rows for result lists of the same length. Recent document searches stay outside this cache. Six built-in actions open Essentials pages through the Korsi launcher. The 128-character calculator uses a limited arithmetic parser. The helper resolves the selected ID again and passes the desktop file to `gio launch` as one argument. Korsi never evaluates a search query as a shell command.

The dock matches running apps by desktop ID, startup class or ID suffix. Separate unidentified windows remain accessible. Clicking a group cycles through its windows across workspaces. Installed browsers, file managers, terminals, text editors and image viewers can populate the initial dock. Right-click a dock icon or press `Ctrl+P` in the launcher to change favorites immediately. The helper stores at most 12 distinct desktop IDs under `$XDG_CONFIG_HOME/korsi/dock/`, using the same write and backup strategy as the appearance store. Missing apps disappear from the dock and are pruned on the next pin change. `./korsi apps pins` inspects the list; `./korsi apps restore-pins` restores its previous version. Restart the shell to pick up an external restore.

When the Quickshell SystemTray module is available, [`Tray.qml`](../session/host/Tray.qml) watches StatusNotifier items on the private bus. The tray button appears when an app registers. `Alt+T` opens the tray even when empty. Click a row or press Enter to activate it. Right-click or press Right to open a menu, then Left or Backspace to return to the previous selection. Each page remembers its own row and keeps its menu open while a submenu is visible. Up, Down, Home and End skip separators and disabled entries. Host tray apps stay with their original session.

[`recent.rs`](../core/src/recent.rs) reads `$XDG_DATA_HOME/recently-used.xbel` (usually `~/.local/share/recently-used.xbel`) only when **Recent** is selected. It limits input to 4 MiB, skips private bookmarks, remote URIs, executables, `.desktop` files and symlink entries, and shows up to 12 distinct existing files. It checks membership again before `gio open`. Leaving Recent clears the QML list; Korsi keeps no separate document history.

### Clipboard history

`Super+V`, `Alt+Shift+V` and the launcher open [one panel](../session/ClipboardPanel.qml). It uses Forma, toggles English and Persian locally and searches [offline characters](../shell/models/Characters.js) and short plain-text previews. Selecting a result sets the active clipboard and returns focus. The destination application handles Paste.

1. [ClipboardBridge](../session/host/ClipboardBridge.qml) starts `korsi-clipboard` on first opening, or at shell startup when a state file exists. Safe mode and builds without the helper keep just the character picker via Quickshell’s clipboard setter. There is no system service. The menu works without `--devices`.
2. The [C++17 helper](../clipboard/main.cpp) uses Qt Core and Gui with a private Wayland connection on the nested display. `ext_data_control_manager_v1` supplies text and image offers on the first seat even when the panel is closed. It ignores primary selection, the initial selection, recognized sensitive hints, Korsi’s own offers and new copies while disabled. A reported lock or sleep cancels the reader and hides the menu. These signals require [host integration](#host-locking-and-sleep).
3. A new selection supersedes any unfinished read. Nonblocking pipes have a five-second deadline and at most eight concurrent outgoing transfers. The helper prefers PNG, JPEG or WebP to a text alternative. It checks dimensions before decoding, retains PNG or converts a still to PNG and creates a thumbnail no larger than 96 × 72. Text is validated as UTF-8 and retained byte for byte. [Limits and supported types](clipboard.md#memory-and-privacy) apply to retained payloads; decode buffers, previews and the active clipboard can use additional memory.
4. [History](../clipboard/history.h) deduplicates by content and dimensions, keeps stable IDs and evicts old unpinned items first. The private JSON pipes carry actions, IDs and selected characters. Only an open menu receives rows, with a thumbnail or a simplified text preview of up to 512 UTF-16 code units. [Clips](../shell/models/Clips.qml) clears them on close and rejects late replies from earlier openings. Clipboard values stay out of launcher arguments, diagnostics and the shell’s public IPC state.
5. A single writer owns `$XDG_STATE_HOME/korsi/clipboard/state.json` (default `~/.local/state/korsi/clipboard/state.json`). Version 1 records `enabled` and pins with type, timestamp and base64 payload. **This is unencrypted.** The helper verifies private ownership, permissions, size and structure, uses a writer lock, checks for file changes and commits with `QSaveFile`. A failed save leaves the previous pins intact. A failed pause still stops capture in memory and reports that the preference could not be saved.

### Korsi Settings

[Settings](../settings/Settings.qml) is a task in the preview and a centered panel in nested Niri. [`Session.settingsPages`](../shell/models/Session.qml) supplies the page order, labels, icons and launcher keywords. A query matching a single page goes there directly. A general search for Korsi Settings preserves the current page. `Alt+P` opens the nested panel; `Ctrl+Shift+S` opens the preview window.

| Page | Nested Wayland session | Windowed preview |
| --- | --- | --- |
| [System](images/live-preferences.webp) | Displays, Session, Do not disturb, battery, backlight and power | Simulated volume, brightness, power saver and local interruptions |
| Desktop | Links to the relevant Studio page | Same, with protection for a hidden profile editor |
| [Sound](images/live-preferred-sound.webp) | PipeWire volume, mute, actual default and preferred output | Simulated volume and mute under System |
| Connectivity | Wi-Fi and Bluetooth radio controls and connection state | Simulated switches |
| [Keyboard](images/live-preferences-keyboard.webp) | Niri layout selection and a link to Studio shortcuts | Uses the host’s current layout |
| [Accessibility](images/live-preferences-access.webp) | Contrast, motion, Korsi interface scale and AT-SPI connection status | The same design controls |
| About | Session type, profile storage and a link to Keyboard | Runtime, profile storage and offline shortcut guide |

Studio and Settings share the [design model](#shared-design-state). Switching editors in the nested session keeps the draft. Closing either editor with changes asks for a decision. **Keep editing** returns to the same page. **Apply** saves the entire design; a successful `Ctrl+S` leaves the editor open. The preview remembers which task to close after confirmation. A failed or stale save keeps the attempt in Redo. The nested shell opens Studio for recovery.

The keyboard page sends a validated index as Niri’s `SwitchLayout` action through the [Rust bridge](../core/src/niri.rs). The bar and Quick settings can also request the next layout. Only the compositor’s event stream changes the selection. Switching layouts affects this compositor session and never changes a design, the host’s keyboard configuration or a user-maintained KDL file.

### Notifications and quick settings

Quickshell owns `org.freedesktop.Notifications` on the nested bus. [`Alerts.qml`](../shell/models/Alerts.qml) keeps up to 32 plain-text entries grouped by app. Replacements update the same ID. Expiration drops actions and retains ordinary entries; transient notifications disappear. A default timeout lasts 5.2 seconds, except for critical messages. An explicit timeout of zero keeps the notification active until closed or evicted. The banner has its own display timer. Do not disturb suppresses banners while retaining history. The center supports per-message, group and global dismissal.

Both Notifications and Quick settings open on **Do not disturb**. The live [notification center](../session/AlertCenter.qml) tracks the focused action by notification ID and action identifier as groups change. If the action disappears, focus returns to Do not disturb. Quick settings keeps focus through a temporary button disable during a request. If a device disappears, it moves focus off the unavailable control. Later service updates leave a new selection alone.

Without `--devices`, the shell leaves hardware integrations unloaded. Do not disturb, keyboard switching and customization still work. With the flag, [`Devices.qml`](../session/host/Devices.qml) loads the optional plugins independently:

| Control | Source or action |
| --- | --- |
| Volume and mute | Quickshell PipeWire default audio sink |
| Preferred output | Quickshell PipeWire preferred default sink, with a separate check for the actual default |
| Wi-Fi | Quickshell Networking, NetworkManager radio state and connected network name; `gdbus` for writes |
| Bluetooth | Quickshell Bluetooth, the default BlueZ adapter and connected device count; `gdbus` for writes |
| Battery | UPower display device percentage and charging state, when present |
| Brightness | `brightnessctl` backlight class, writes limited to 1–100% |
| Power saver | `powerprofilesctl` switches between power-saver and balanced |

Settings and Quick settings share [level controls](../session/DeviceLevel.qml) and [switches](../session/DeviceSwitch.qml). Opening either panel or using its refresh button rereads brightness and power. Utilities have a four-second deadline. After a backlight write the slider returns to the level reported by the device, including when a rejected request leaves that level unchanged. Radio requests use the system bus; the switches follow service updates and warn if a change is rejected or unconfirmed after five seconds. Controls with missing capabilities are disabled. Radio toggles affect the whole host, as do audio, brightness and power changes. They are separate from the appearance profile and can outlast the nested session. Pairing and network configuration remain with the host tools.

The [Sound page](../settings/Sound.qml) lists named audio sinks, filtering out streams, microphones and video nodes. Its [routing model](../session/AudioOutputs.qml) requests `Pipewire.preferredDefaultAudioSink` only after an explicit selection or **Clear preference**. The check follows that preference. **In use**, mute and volume follow `Pipewire.defaultAudioSink`. Host policy can keep a different output active or route individual streams elsewhere. After five seconds the shell distinguishes an unconfirmed preference from a confirmed preference with a different active output.

The list tracks node objects across reordering, ignoring changes that only affect app streams. Removing the requested output cancels the wait. Losing the server clears the rows. Focus follows a surviving node or returns to the Sound tab, and reconnecting sends no automatic write. The shell stores no output IDs or device names in a profile.

The optional GIO watcher tracks the owners of NetworkManager, BlueZ and UPower. A vanished service disables its controls. Quickshell 0.3.1 can retain stale objects after a daemon is replaced, even at the same D-Bus path. Affected controls stay unavailable until the user restarts the shell from **Session**. Unaffected controls remain usable. Quickshell can reconnect to a returning default PipeWire socket. Custom audio remotes and setups without the watcher may require a manual restart.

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
| [`essentials/`](../essentials/) | Bilingual utilities, local catalog, preferences, mirror probes and DNF5 requests |
| [`core/`](../core/) | Rust CLI, strict JSON storage, thumbnail recovery, Niri IPC, KDL, desktop entries and local recent files |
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
| Frame interval | **Test transition** moves a marker through three round trips and reports the median of 5–512 positive intervals between Qt `frameSwapped` events, timed in milliseconds. It repeats up to twice if it gets fewer than five intervals, excluding gaps between runs. It also works in standalone Qt. Reduced motion or power saver pauses transitions. |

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

Studio imports into the draft. With storage connected, enter an absolute `.json` path or one starting with `~/` separately from the design. Export stages the draft in the destination directory and creates a new file using a hard link. Choose a writable directory outside the Korsi settings tree on a filesystem that supports hard links. Existing files are never overwritten. The standalone and safe-mode editors exchange plain JSON through a text area. The CLI reads from standard input and writes to standard output; `profile import` commits directly.

With PyGObject, **Browse** asks `org.freedesktop.portal.FileChooser` on the current session bus. The helper uses a unique request path, checks the response sender and accepts one local UTF-8 `file:///` URI ending in `.json`. A successful choice only fills in the editable path. **Preview** or **Export** in Studio still runs the same Rust validation and file operation. While the chooser is open the nested shell releases its keyboard grab. The Studio shortcut cancels an outstanding request; the helper also closes it on a two-minute timeout or loss of its input pipe. Manual path entry works when no portal is available.

Cancellation keeps the typed path and returns focus to the editor. The helper recognizes response `1` and the GTK backend’s Escape response `2` with an explicit empty `uris` list. Other unsuccessful replies, including response `2` without `uris`, show a file-selection error and preserve the path.
