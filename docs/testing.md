# Testing and rebuilding Korsi 0.4

Run these commands from the repository root. The checks use disposable configuration paths. There is no requirement to replace your session or change real device settings.

## Routine checks

```sh
./tools/check.sh
./tools/build.sh
```

- `check.sh` compares the generated QML catalog with the JSON and terminal art, checks Bash syntax and runs ShellCheck when installed. The Rust checks require Cargo, rustfmt and Clippy. The Qt checks default to the `offscreen` platform and software renderer. For just one side, run `./tools/check.sh qml` or `./tools/check.sh rust`.
- For Qt Quick tests use Qt 6.8+ with Qt Test, Quick Test, Quick Controls Basic, Templates, Layouts, SVG and WebP. The script looks for `qmltestrunner` on the path, in the optional local prefix and in common Linux Qt 6 directories. It can also run via PySide6 Essentials installed in `.venv` as described in the [quick start](../README.md#start-here).
- `qmllint` runs with a zero-warning limit when available. For `shell.qml` and `session.qml` it also needs Quickshell type metadata. Set `QS_QML_IMPORT_PATH` to the directory **containing** `Quickshell/qmldir` if the metadata lives outside `build/qt/qml`. The script detects each optional service module separately. `Process.onExited` handlers and `PanelWindow` declarations have local suppressions for Quickshell 0.3.1’s incomplete type metadata. The integration checks exercise these types at runtime.
- `build.sh` checks the catalog and builds the Rust helper with the locked dependencies. It is required for the Wayland shell and optional for the preview. Cargo can download the crates on first build. Set `CARGO_NET_OFFLINE=true` when they are cached. The launcher uses the installed helper if present. In a source checkout it selects the most recently built matching helper under `CARGO_TARGET_DIR` or `target/`.

| Suite | Coverage |
| --- | --- |
| [`tst_assets.qml`](../tests/tst_assets.qml) | Identity and app imagery, all 24 wallpaper files and sizes, palette and accent contrast |
| [`tst_forma.qml`](../tests/tst_forma.qml) | Font loading and pointer/keyboard control interaction |
| [`tst_models.qml`](../tests/tst_models.qml) | Catalog, strict JSON, schema migration, grouped edits, bounded history, widget fitting, library limits, rollback, measurement lifecycle, notifications, tasks and calculator grammar |
| [`tst_desktop.qml`](../tests/tst_desktop.qml) | Preview comparison, dragging, keyboard alternatives, returning to open profile editors, Settings search and conflicts, history, measurement, modal focus, launcher, apps, notes, workspaces, dock positions and compact Studio |
| [`tst_live.qml`](../tests/tst_live.qml) | Compositor state, gestures, bar and dock, recent documents, notification and device focus, Settings and Studio confirmations, audio preference and hotplug, portal handoff, session actions, lock hints, interrupted scale changes, keyboard navigation and screen removal |
| [`core/tests/profiles.rs`](../core/tests/profiles.rs) | CLI round trips, version 1 migration, invalid JSON, size limits, permissions, no-overwrite exports, concurrent writers, stale confirmations, staging failures and recovery diagnostics |
| [`core/tests/session.rs`](../core/tests/session.rs) | XDG app discovery, GIO arguments, dock recovery, XBEL privacy filters, Niri event stream, actions, large IDs, output filtering, scale guard isolation and rollback, accent and shortcut KDL generation |
| [`core/src/performance.rs`](../core/src/performance.rs) | Linux CPU tick and proportional memory parsing, including missing fields |
| [`tests/launcher.py`](../tests/launcher.py) | Symlinked installs, private runtime precedence, fallback to Qt, incompatible helpers and Quickshell version checks |

For a scaling check, try `QT_SCALE_FACTOR=1.5 ./tools/check.sh qml`. To run Qt’s graphics path under X11, use `xvfb-run -a -s '-screen 0 1536x1000x24 -nolisten tcp' qmltestrunner -input tests` with the Qt 6 tools on `PATH`. A virtual display may use software OpenGL. These are functional checks, not hardware performance measurements.

## Input, accessibility and desktop services

```sh
.venv/bin/python -I tests/input.py
./tools/services-check.sh
./tools/services-check.sh --gtk
./tools/services-check.sh --atspi
KORSI_HOST=qs ./tools/services-check.sh --atspi
```

- [Input](../tests/input.py) uses PySide6 Essentials offscreen. It sends Qt input method events to both launchers, checks Persian preedit and commit, verifies arrow and Escape handling even after a cursor-only update, and queries the editable role, accessible name and changing result description. It requests a native close with an editor on another workspace, a draft and a temporary applied design. It checks cancellation, the preserved cursor and explicit exit. To exercise a real input method, use the [nested test](#nested-niri-session) with `--ime`.
- [Service checks](../tests/services.py) use a private D-Bus session in place of both host buses. The base check needs Python 3 with PyGObject, `dbus-run-session`, `gdbus` and dbus-python for the [fixtures](../tests/desktop_bus.py). `KORSI_DBUS_PYTHON` may specify a separate interpreter for fixtures. The production helper runs with `python3 -I` and must be able to import `gi.repository.Gio` and `GLib` in isolated mode.
- The logind fixture verifies the calling PID, user, local graphical session, inactive and locked states, denied requests, separate lock hints, sleep and service replacement. FileChooser cases include a response before the method returns, mismatched requests, cancellation, service loss, remote paths, invalid encoding and multiple selections. A separate fixture checks AT-SPI bus discovery, explicit addresses, stalled sockets and missing registries. They run without contacting a real login manager or choosing a file on the host.
- `--gtk` uses a separate Xvfb display, `xdotool`, `xauth`, `xdg-desktop-portal`, its GTK backend and `xdg-permission-store`. It selects an existing input and a new output path through real dialogs and tests Escape cancellation, then checks the files were untouched. Set `KORSI_TEST_PORTAL_DIR` if the binaries live outside `/usr/libexec`.
- `--atspi` requires the same virtual display and input tools, `dbus-daemon`, AT-SPI’s registry and its `Atspi-2.0` GObject introspection data. Override `KORSI_TEST_ATSPI` for another `at-spi2-registryd` path. It uses the standalone Qt preview by default. Set `KORSI_HOST=qs` for Quickshell **0.3.2+**; see the [0.3.1 limitation](architecture.md#keyboard-and-assistive-technology). Both preview runs use temporary in-memory designs.

The [AT-SPI client](../tests/accessibility.py) checks the search role, result counts, clear button and actual announcement events. It toggles Do not disturb and verifies its state in the other panel. In Settings it navigates the page list, changes contrast and checks the interface scale buttons. In Studio it checks announcements for a reserved design name and a saved copy, initial **Cancel** focus before removing a copy, keyboard navigation, the JSON editor, **Press** on a page tab, **Toggle** on a theme and the consequences read from all three draft confirmation buttons. It changes the window gap by setting an exact value and by invoking **Increase**, then checks that Undo reverses each edit. In both preview hosts it tries to change the theme through retained controls behind a confirmation in each editor. In Niri it verifies that the bar’s **Overview** button respects a pending Settings draft and cannot interrupt a restart confirmation.

## Quickshell preview

```sh
./tools/host-check.sh x11
./tools/host-check.sh wayland
```

These tests require Linux, Cargo, Quickshell, Python 3, `dbus-run-session`, Xvfb, `xvfb-run`, `xauth` and `xdotool`. Wayland additionally needs Weston with the X11 backend, Pixman renderer and kiosk shell (tested with Weston 13) and Qt’s Wayland plugin. Each run creates a private X server and D-Bus session. The Wayland test starts a nested compositor on that display. Use the wrapper so synthetic events stay on the private display.

The test waits for Quickshell to load, then drives the preview at 1440 × 900. It saves a draft and a named copy, exports to a new file and imports the file as a preview. It changes the library and active design from another process, checks the stale confirmations, obstructs a staging file, retries with Redo and checks safe mode. It also damages the desktop and library separately, changes a backup during confirmation and verifies recovery of each store. Finally it starts directly in Settings, attempts to save against a newer design and recovers the original draft with Redo. Its coordinates assume the default font metrics and scale. Review them if the Studio layout changes.

## Nested Niri session

```sh
./tools/session-check.sh
./tools/session-check.sh --wayland
./tools/session-check.sh --audio
./tools/session-check.sh --ime
./tools/session-check.sh --gtk --atspi --wayland
./tools/session-check.sh --services --xwayland --wayland --ime --gtk --atspi --capture build/session
KORSI_TEST_RENDERER=opengl ./tools/session-check.sh --services --xwayland --wayland
```

Run the [wrapper](../tools/session-check.sh) as a regular user. It builds the backend and creates a disposable home, XDG directories, X server and session bus. [The test](../tests/session.py) starts the same `./korsi session` entry point as a user. Niri creates the inner Wayland display. The shell gets its own notification bus; the disposable outer bus stands in for the system bus. Input stays on the test display. The wrapper removes the working directories on exit. A capture directory is kept only when requested.

The base test needs the X11 preview tools above, Niri with a nested backend, Quickshell with Wayland and Notifications support, Qt Wayland, `setsid`, `dbus-update-activation-environment`, GIO (`gio` and `gdbus`), shared MIME data, Foot, Grim and a recent `notify-send` with actions and replacement IDs. It assumes the default 1280 × 800 Niri `winit` output and US keyboard at startup. Dev.3 passed with Niri 26.04, Quickshell 0.3.2 and Qt 6.11.2 on Fedora 45 x86-64. The full nested test also passed using the private Quickshell extracted from its RPM. The 0.3.1 fallback is covered separately and does not support the nested `--atspi` check.

Development machines can supply local tools under `build/qt/bin/` and `build/wayland/bin/`. For `session`, `doctor` and `apps`, the launcher appends an existing `build/wayland/bin/` to `PATH` and includes that prefix’s application directory in the XDG search when present. Installed programs and desktop IDs take precedence. These local runtimes are excluded from Git and the source archive.

| Option | Additional dependencies and coverage |
| --- | --- |
| `--wayland` | Weston 13 with its X11 backend, kiosk shell and Pixman. Niri runs as a Wayland client inside Weston. The default direct X11 host also tests resizing. |
| `--ime` | Fcitx 5 with its Wayland, D-Bus, keyboard, m17n and Unicode modules, `fcitx5-remote` and the m17n database with `fa-isiri`. The test creates a separate input method profile, types `کرسی۱`, verifies the saved name with the CLI, then cancels and commits preedit in the launcher. Tested with Fcitx 5.1.7. |
| `--gtk` | PyGObject and the GTK portal tools [above](#input-accessibility-and-desktop-services), with GTK Wayland. Checks activation on the inner bus, transfer of keyboard focus, Escape with a typed path, explicit export, import preview, Undo and preservation of the source file. |
| `--atspi` | Quickshell 0.3.2+, PyGObject, dbus-python and the AT-SPI tools above. Starts `./korsi session --accessibility` against a private host fixture and a separate registry. Tests launcher announcements, notification focus, tray controls where available, restart warnings, monitor selection, scale rollback, Studio actions and saved-design controls. |
| `--audio` | PipeWire, `pw-metadata`, `wpctl` and the Quickshell PipeWire module. A private server provides two null sinks for speakers and headphones. Temporary stand-ins record brightness and power requests, deny changes, return malformed data and simulate a stalled utility. |
| `--services` | Includes `--audio`. Add the Networking, Bluetooth, UPower and SystemTray modules, Python D-Bus, PyGObject and python-dbusmock. `KORSI_DBUS_PYTHON` selects the fixture interpreter. Tests private activation, login and portal integration, radio changes, battery state and service loss. A [StatusNotifier client](../tests/tray.py) exercises the tray and its nested menu. |
| `--xwayland` | Xwayland, Xwayland Satellite (tested with 0.8.3) and `xmessage`. Checks that the X11 window appears inside Niri. |
| `--capture DIR` | Save PNGs from the nested Wayland output, including the last visible state on failure. Choose a directory under `build/`. |

The default Qt Quick renderer for this test is software. `KORSI_TEST_RENDERER=opengl` selects the OpenGL path using Mesa software rendering. Neither mode measures graphics hardware performance.

Use `--services --atspi` together to verify the tray and device controls by keyboard and AT-SPI. The test moves through submenus, skips disabled items and separators, checks a selected option and returns to the previous row. It switches a simulated radio, removes a capability while its switch has focus, then checks a denied and a successful backlight write. It verifies that a lock timeout warning is announced after closing the Session menu. App banners announce the app and title, except during Do not disturb, sleep or review in Notifications. Waking up leaves those messages in history without replaying them.

In **Sound** the test selects the virtual headphones while the speakers remain active. It waits for the preference warning, changes the default through the private policy fixture and verifies that the slider follows each output’s volume. It clears the preference, withdraws a second request before a switch and tries an accessible action during simulated sleep. It also checks the live Bluetooth and English/Persian controls through AT-SPI. These checks inspect PipeWire state; physical playback still needs workstation testing.

### What the session test verifies

Before testing the live interface, the wrapper checks conflicting flags, simulates a failed activation environment update and makes the shell exit repeatedly. It verifies the restart limit, confirms Niri’s exit prompt with Enter and checks for leftover sockets and session files. It also verifies that an inherited host accessibility address stays out of a default safe-mode launch.

1. Query Niri’s layer and workspace state. Click the bar, switch English/Persian layouts and enter and leave overview. Open Settings from its shortcut, Quick settings and launcher queries. Choose each layout, check live contrast and motion in generated KDL, undo the draft, apply it, introduce a concurrent CLI edit and recover through Redo. Verify the original exported design is restored. Wait for keyboard focus and the opening transition before interacting with each panel.
2. Open Session by keyboard and enter Displays. Try 125%, revert with Escape and then keep the scale with Tab and Space. With `--services`, also let the 15-second deadline expire and interrupt a separate trial with a simulated sleep event. Check the compositor’s actual scale throughout.
3. With `--services`, inspect the display environment of a D-Bus activated process, simulate an ignored lock request and a host lock hint, resume with an unsaved draft and check keyboard handoff during portal cancellation and export. Verify the output file appears only after Studio confirmation.
4. Open Studio from the wallpaper. Change the focus-ring accent, adjust interface scale independently of the output and edit both shortcuts. Swipe between workspaces, invoke the new shortcuts and undo the draft. Run the frame test while animations are enabled.
5. Open an XBEL document via a private MIME association and launch Foot through a desktop entry. Pin, unpin, switch workspaces and cycle between two windows in a group. Reveal the dock on three edges. Confirm **Restart shell** and verify the same terminal regains focus.
6. Check notification grouping, unread state, Do not disturb, expiration, replacement IDs, banner and center actions, and transient messages. Verify missing controls stay disabled. With `--services`, stop the private PipeWire server during a pending output switch, check keyboard recovery and verify reconnection without a new preference write. Replace the simulated NetworkManager, BlueZ and UPower processes and check explicit recovery from Quick settings. Confirm the new service state and surviving terminal.
7. Exercise the four layouts and generated KDL. Drag a widget, undo the drag, save a named copy and compare it with the active profile. Collect a measurement baseline, hide Notes, wait for five new samples and undo the change. Leave Studio and verify that sampling stops. Test Apply and Discard, clock and Notes. Obstruct a staging file and verify rollback.
8. Stop only the test shell during an unconfirmed scale trial. Verify rollback, the new process, saved design, pins and terminal keyboard input. Compare a wallpaper sample at 100% and 125%, change scale halfway through a launcher search and verify that Escape releases the keyboard grab.
9. Start with `--safe-mode` and check that edits, copies and pins leave the normal stores untouched. Damage a disposable profile, boot with defaults and confirm recovery. Signal only the test launcher and check the compositor and temporary directory go away. Verify a separate manually maintained Niri configuration survives.

## Mixed-scale hotplug

```sh
./tools/hotplug-check.sh
```

Nested Niri’s `winit` backend supplies a single output. Both modes of the [hotplug test](../tests/hotplug.py) use two private Wayland outputs: 1280 × 800 at 100% and 1600 × 1000 at 125%. Run as a regular user with Cargo, Quickshell with Wayland and Notifications, Python 3, `dbus-run-session` and `wtype`.

**Sway and pixel checks.** The default mode uses Sway, `swaymsg`, Pixman and Grim. A read-only fixture translates Sway geometry into Niri IPC snapshots. The test compares pixels on each output, removes the launcher’s screen during a search and reconnects it. Completing the query opens Notes. It then disconnects the other screen with Displays open, checks the map count and dismisses the panel with Escape. It types a design name across an unplug, verifies the reserved name is rejected, reconnects the display and finishes saving an in-memory copy by keyboard. In Settings, it disconnects the active screen with **Reduce motion** focused and reconnects it during confirmation. It checks the surviving screen, draft, control and page after each change.

**Niri and window actions.** The optional [Niri test binary](../tests/niri-headless.rs) uses Niri 26.04’s internal headless backend. Build it alongside Niri in a disposable checkout with [Niri’s build dependencies](https://github.com/niri-wm/niri/wiki/Building), then use the matching `niri` command and Foot. This example assumes Cargo’s default target directory:

```sh
git clone --depth 1 --branch v26.04 https://github.com/niri-wm/niri.git build/niri-test
mkdir -p build/niri-test/src/bin
cp tests/niri-headless.rs build/niri-test/src/bin/korsi-headless.rs
cargo build --locked --release --manifest-path build/niri-test/Cargo.toml \
  --no-default-features --features dbus,xdp-gnome-screencast --bin niri --bin korsi-headless
PATH="$PWD/build/niri-test/target/release:$PATH" ./tools/hotplug-check.sh --niri korsi-headless
```

This mode drives **Focus display**, **Move window here** and the scale controls by keyboard and checks the result through Niri’s IPC. It disconnects the second output during a trial and verifies that its previous scale returns after a quick reconnection. The test binary accepts output changes over a private pipe. It creates no login session and the backend does not render screenshots. Use both modes for coverage of the compositor’s state and the visible results. [Rust IPC fixtures](../core/tests/session.rs) cover additional failures, including replaced displays and lost replies.

## Workstation validation

The following checks are **pending**. Use a spare machine or approved test account. Save work, keep an independent route back to the host desktop and record the initial settings. Do not disable the network that provides your only administrative access. Use a local keyboard for Bluetooth tests and avoid sharing serial numbers, network names or private text in logs.

| Check | Expected result |
| --- | --- |
| Host lock | With `--devices`, try **Ask host to lock** on a supported desktop. Check the actual host login screen, all outputs and authentication on return. A lock hint alone is insufficient. Record unavailable or ignored requests separately. |
| Suspend | Use the host’s sleep action with Studio open, then repeat during a scale trial. Check focused input, time, expired banners, draft recovery and display scale after wake. |
| Monitor changes | Test on a Niri hardware backend when available. Try mixed scale, rotated and negative-coordinate displays, move an app by ID, unplug the selected screen mid-trial and verify the next connection. Check the host configuration is unchanged. |
| Input and accessibility | Try a host screen reader in the preview and with `./korsi session --accessibility`. Navigate both launchers, edit a Persian design name with an input method, read each confirmation, cancel a chooser and return to an app. Repeat at high contrast and fractional scale. |
| Controls | With explicit approval, exercise real hardware controls individually, verify the host state, then restore original values. Check behavior when permissions are unavailable and after hotplug. |
| Sound | Record the original preference, default, mute and volume. At a safe listening level, try two outputs, check actual playback separately from the displayed preference, unplug and reconnect a headset, then restore the original settings. |

For each result include the Korsi revision, distribution, desktop, Qt, Quickshell and Niri versions, relevant device class, display scale, steps, expected and observed behavior and any recovery needed. Keep untested combinations marked as such.

## Manual checks and screenshots

1. Launch `./korsi safe-mode`. Try each theme, layout and wallpaper variant. Drag a bar module and repeat with arrow keys. Compare designs, view the desktop, return, undo and redo, then close Studio and try both Discard and Apply.
2. Save a named copy, rename it using Persian text, replace it and restore the library. Select another layout, import the copied JSON, undo the import and check that a malformed paste leaves the draft alone.
3. Maximize a window with the dock on the bottom, left or right. Move to the corresponding edge, hover an icon and then move away. Try the bottom bar as well.
4. Open the launcher, use keyboard search and try an arithmetic expression. Move a window between workspaces. Type in Canvas Notes and switch to Text Editor. Check that the text survives switching tasks.
5. Test both interface fonts, reduced motion, high contrast and keyboard navigation at 720 × 500 and at a larger size. Check focus rings, text clipping, tooltips, the compact preview button and the date panel. Check the host console for QML diagnostics.

With PySide6 Essentials installed, the commands below regenerate ten [preview screenshots](images/) from the offscreen window and convert eighteen images from the full nested session captured above. Use a fresh capture directory and include `--services --atspi` for the preferred output screenshot. Use `.venv/bin/python` if using the local virtual environment. The clock and calendar show local time. The Performance screenshot shows one test process during a disposable session. See the [measurement limits](architecture.md#performance-readings).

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

`./tools/build.sh --source` creates `build/korsi-0.4.0-dev.3.tar.gz` using Bash, GNU tar and gzip. It packages both QML hosts, session scripts and Niri configuration, the Rust workspace, Fedora packaging, documentation, tests, tools, notices and artwork. The source list excludes development binaries, the vendored Cargo archive, caches, the Git directory and local user profiles. Run the preview directly from an extracted tree or build the helper for the nested session. The archive uses a fixed timestamp by default; set `SOURCE_DATE_EPOCH` to select another timestamp. See [Fedora packaging](../packaging/README.md) for the offline builders, local test signatures and the UEFI lifecycle fixture.

```sh
./tools/build.sh --source
sha256sum build/korsi-0.4.0-dev.3.tar.gz > build/source.sha256
./tools/build.sh --source
sha256sum --check build/source.sha256
```
