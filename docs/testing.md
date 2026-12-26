# Testing and rebuilding Korsi 0.3

Run these commands from the repository root. The checks use disposable configuration paths. There is no requirement to replace your session or change real device settings.

## Routine checks

```sh
./tools/check.sh
./tools/build.sh
```

- `check.sh` compares the generated QML catalog with the JSON and terminal art, checks Bash syntax and runs ShellCheck when installed. The Rust checks require Cargo, rustfmt and Clippy. The Qt checks default to the `offscreen` platform and software renderer. For just one side, run `./tools/check.sh qml` or `./tools/check.sh rust`.
- For Qt Quick tests use Qt 6.8+ with Qt Test, Quick Test, Quick Controls Basic, Templates, Layouts, SVG and WebP. The script looks for `qmltestrunner` on the path, in the optional local prefix and in common Linux Qt 6 directories. It can also run via PySide6 Essentials installed in `.venv` as described in the [quick start](../README.md#start-here).
- `qmllint` runs with a zero-warning limit when available. For `shell.qml` and `session.qml` it also needs Quickshell type metadata. Set `QS_QML_IMPORT_PATH` to the directory **containing** `Quickshell/qmldir` if the metadata lives outside `build/qt/qml`. The script detects each optional service module separately. `Process.onExited` handlers and `PanelWindow` declarations have local suppressions for Quickshell 0.3.1’s incomplete type metadata. The integration checks exercise these types at runtime.
- `build.sh` checks the catalog and builds the Rust helper with the locked dependencies. It is required for the Wayland shell and optional for the preview. Cargo can download the crates on first build. Set `CARGO_NET_OFFLINE=true` when they are cached. The launcher looks under `CARGO_TARGET_DIR` or `target/` and selects the more recently built debug or release helper.

| Suite | Coverage |
| --- | --- |
| [`tst_assets.qml`](../tests/tst_assets.qml) | Identity and app imagery, all 24 wallpaper files and sizes, palette and accent contrast |
| [`tst_forma.qml`](../tests/tst_forma.qml) | Font loading and pointer/keyboard control interaction |
| [`tst_models.qml`](../tests/tst_models.qml) | Catalog, strict JSON, schema migration, grouped edits, bounded history, widget fitting, library limits, rollback, measurement lifecycle, notifications, tasks and calculator grammar |
| [`tst_desktop.qml`](../tests/tst_desktop.qml) | Preview comparison, dragging, keyboard alternatives, profile dialogs, history, measurement, modal focus, launcher, apps, notes, workspaces, dock positions and compact Studio |
| [`tst_live.qml`](../tests/tst_live.qml) | Compositor state, reordered modules with a full set of indicators, gestures, context menu, window grouping, dock overflow, recent documents, alerts, missing devices and Studio confirmation |
| [`core/tests/profiles.rs`](../core/tests/profiles.rs) | CLI round trips, version 1 migration, invalid JSON, size limits, permissions, no-overwrite exports, concurrent writers, stale confirmations, staging failures and recovery diagnostics |
| [`core/tests/session.rs`](../core/tests/session.rs) | XDG app discovery, GIO arguments, dock recovery, XBEL privacy filters, Niri event stream, actions, large IDs, accent and shortcut KDL generation |
| [`core/src/performance.rs`](../core/src/performance.rs) | Linux CPU tick and proportional memory parsing, including missing fields |

For a scaling check, try `QT_SCALE_FACTOR=1.5 ./tools/check.sh qml`. To run Qt’s graphics path under X11, use `xvfb-run -a -s '-screen 0 1536x1000x24 -nolisten tcp' qmltestrunner -input tests` with the Qt 6 tools on `PATH`. A virtual display may use software OpenGL. These are functional checks, not hardware performance measurements.

## Quickshell preview

```sh
./tools/host-check.sh x11
./tools/host-check.sh wayland
```

These tests require Linux, Cargo, Quickshell, Python 3, `dbus-run-session`, Xvfb, `xvfb-run`, `xauth` and `xdotool`. Wayland additionally needs Weston with the X11 backend, Pixman renderer and kiosk shell (tested with Weston 13) and Qt’s Wayland plugin. Each run creates a private X server and D-Bus session. The Wayland test starts a nested compositor on that display. Use the wrapper so synthetic events stay on the private display.

The test waits for Quickshell to load, then drives the preview at 1440 × 900. It saves a draft and a named copy, exports to a new file and imports the file as a preview. It changes the library and active design from another process, checks the stale confirmations, obstructs a staging file, retries with Redo and checks safe mode. It also damages the desktop and library separately, changes a backup during confirmation and verifies recovery of each store. Its coordinates assume the default font metrics and scale. Review them if the Studio layout changes.

## Nested Niri session

```sh
./tools/session-check.sh
./tools/session-check.sh --wayland
./tools/session-check.sh --audio
./tools/session-check.sh --services --xwayland --wayland --capture build/session
KORSI_TEST_RENDERER=opengl ./tools/session-check.sh --services --xwayland --wayland
```

Run the [wrapper](../tools/session-check.sh) as a regular user. It builds the backend and creates a disposable home, XDG directories, X server and session bus. [The test](../tests/session.py) starts the same `./korsi session` entry point as a user. Niri creates the inner Wayland display. The shell gets its own notification bus; the disposable outer bus stands in for the system bus. Input stays on the test display. The wrapper removes the working directories on exit. A capture directory is kept only when requested.

The base test needs the X11 preview tools above, Niri with a nested backend, Quickshell with Wayland and Notifications support, Qt Wayland, `dbus-update-activation-environment`, GIO (`gio` and `gdbus`), shared MIME data, Foot, Grim and a recent `notify-send` with actions and replacement IDs. It assumes the default 1280 × 800 Niri `winit` output and US keyboard at startup. The tested versions include Niri 26.04, Quickshell 0.3.1 and Qt 6.9.3 on x86-64 Linux.

Development machines can supply local tools under `build/qt/bin/` and `build/wayland/bin/`. For `session`, `doctor` and `apps`, the launcher appends an existing `build/wayland/bin/` to `PATH` and includes that prefix’s application directory in the XDG search when present. Installed programs and desktop IDs take precedence. These local runtimes are excluded from Git and the source archive.

| Option | Additional dependencies and coverage |
| --- | --- |
| `--wayland` | Weston 13 with its X11 backend, kiosk shell and Pixman. Niri runs as a Wayland client inside Weston. The default direct X11 host also tests resizing. |
| `--audio` | PipeWire, `pw-metadata`, `wpctl` and the Quickshell PipeWire module. A private server provides one null sink. Temporary stand-ins record brightness and power requests. |
| `--services` | Includes `--audio`. Add the Networking, Bluetooth, UPower and SystemTray modules, Python D-Bus, PyGObject and python-dbusmock. `KORSI_DBUS_PYTHON` selects an interpreter with those modules. Simulate connected radios, radio switches, device loss and battery charging. A [StatusNotifier client](../tests/tray.py) exercises the tray and its nested menu. |
| `--xwayland` | Xwayland, Xwayland Satellite (tested with 0.8.3) and `xmessage`. Checks that the X11 window appears inside Niri. |
| `--capture DIR` | Save PNGs from the nested Wayland output, including the last visible state on failure. Choose a directory under `build/`. |

The default Qt Quick renderer for this test is software. `KORSI_TEST_RENDERER=opengl` selects the OpenGL path using Mesa software rendering. Neither mode measures graphics hardware performance.

### What the session test verifies

1. Query Niri’s layer and workspace state. Click the bar, switch English/Persian layouts and enter and leave overview. Wait for keyboard focus and the opening transition before interacting with each panel.
2. Open Studio from the wallpaper. Change the focus-ring accent, adjust interface scale independently of the output and edit both shortcuts. Swipe between workspaces, invoke the new shortcuts and undo the draft. Run the frame test while animations are enabled.
3. Open an XBEL document via a private MIME association and launch Foot through a desktop entry. Pin, unpin, focus a window on another workspace and cycle between two windows in a group. Reveal the dock at the left, right and bottom edges, including when it shares the bottom edge with the bar.
4. Send D-Bus notifications. Check grouping, unread state, Do not disturb, expiration, replacement IDs, actions in the banner and center, and transient messages. Test optional services or verify that controls are disabled.
5. Exercise the four layouts and generated KDL. Drag a widget, undo the drag, save a named copy and compare it with the active profile. Collect a measurement baseline, hide Notes, wait for five new samples and undo the change. Leave Studio and verify that sampling stops. Test Apply and Discard, clock and Notes. Obstruct a staging file and verify rollback.
6. Stop only the test shell and verify a new process loads the saved design, restores the dock and leaves the terminal open with keyboard focus. Compare a wallpaper sample at 100% and 125%, change scale halfway through a launcher search and verify that Escape releases the keyboard grab.
7. Start with `--safe-mode` and check that editing, saving copies and pinning leave the normal stores untouched. Damage a disposable profile, boot with defaults, confirm recovery and check that a separately maintained Niri configuration survives.

The fixtures exercise real protocols with disposable clients and virtual devices. Physical radios, backlights, multi-monitor hotplug, suspend, secure locking, login integration and Fedora deployment require separate validation.

## Manual checks and screenshots

1. Launch `./korsi safe-mode`. Try each theme, layout and wallpaper variant. Drag a bar module and repeat with arrow keys. Compare designs, view the desktop, return, undo and redo, then close Studio and try both Discard and Apply.
2. Save a named copy, rename it using Persian text, replace it and restore the library. Select another layout, import the copied JSON, undo the import and check that a malformed paste leaves the draft alone.
3. Maximize a window with the dock on the bottom, left or right. Move to the corresponding edge, hover an icon and then move away. Try the bottom bar as well.
4. Open the launcher, use keyboard search and try an arithmetic expression. Move a window between workspaces. Type in Canvas Notes and switch to Text Editor. Check that the text survives switching tasks.
5. Test both interface fonts, reduced motion, high contrast and keyboard navigation at 720 × 500 and at a larger size. Check focus rings, text clipping, tooltips, the compact preview button and the date panel. Check the host console for QML diagnostics.

With PySide6 Essentials installed, the commands below regenerate ten [preview screenshots](images/) from the offscreen window and convert eleven images from the nested session captured above. Use `.venv/bin/python` if using the local virtual environment. The clock and calendar show local time. The Performance screenshot shows one test process during a disposable session. See the [measurement limits](architecture.md#performance-readings).

```sh
python3 tools/screenshots.py
python3 tools/screenshots.py --session build/session
```

## Rebuilding the artwork

The artwork is already included. To regenerate it with Python 3.12 and a system Cairo library:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements-art.txt
.venv/bin/python tools/brand.py
.venv/bin/python tools/wallpapers.py
.venv/bin/python tools/readme_art.py
./tools/catalog.sh
```

`brand.py` derives the identity variants, outlined lockups, favicon and shadow from `assets/brand/korsi.svg` and Inter. The app icons and terminal mark are maintained directly. `wallpapers.py` renders all twelve originals and twelve thumbnails. `--previews-only` resizes existing originals. To try a single pair without touching the originals, run `.venv/bin/python tools/wallpapers.py mist --width 1280 --out build/studies`. Encoding may vary with library versions.

`readme_art.py` builds the README banner from the folded K, Inter, the Fold wallpaper and the Studio window in `docs/images/lahaf.webp`. It also builds the two wallpaper strips for light and dark color schemes. Run it again after refreshing the screenshots or artwork. If Studio’s default size or position changes, adjust the crop in `banner()`.

## Source archive

`./tools/build.sh --source` creates `build/korsi-0.3.0.tar.gz` using Bash, GNU tar and gzip. It packages both QML hosts, session scripts and Niri configuration, the Rust workspace, documentation, tests, tools, notices and artwork. The source list excludes development binaries, caches, the Git directory and local user profiles. Run the preview directly from an extracted tree or build the helper for the nested session. The archive uses a fixed timestamp by default; set `SOURCE_DATE_EPOCH` to select another timestamp.

```sh
./tools/build.sh --source
sha256sum build/korsi-0.3.0.tar.gz > build/source.sha256
./tools/build.sh --source
sha256sum --check build/source.sha256
```
