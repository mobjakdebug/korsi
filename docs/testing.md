# Testing and rebuilding Korsi 0.1

Run these commands from the repository root. The checks use disposable configuration paths. There is no requirement to replace your session or change real device settings.

## Routine checks

```sh
./tools/check.sh
./tools/build.sh
```

- `check.sh` compares the generated QML catalog with the JSON and terminal art, checks Bash syntax and runs ShellCheck when installed. The Rust checks require Cargo, rustfmt and Clippy. The Qt checks default to the `offscreen` platform and software renderer. For just one side, run `./tools/check.sh qml` or `./tools/check.sh rust`.
- For Qt Quick tests use Qt 6.8+ with Qt Test, Quick Test, Quick Controls Basic, Templates, Layouts, SVG and WebP. The script looks for `qmltestrunner` on the path, in the optional local prefix and in common Linux Qt 6 directories. It can also run via PySide6 Essentials installed in `.venv` as described in the [quick start](../README.md#start-here).
- `qmllint` runs with a zero-warning limit when available. For `shell.qml` it also needs Quickshell type metadata. Set `QS_QML_IMPORT_PATH` to the directory **containing** `Quickshell/qmldir` if the metadata lives outside `build/qt/qml`. The two `Process.onExited` handlers have line-local suppressions for Quickshell 0.3.1’s missing `QProcess::ExitStatus` metadata. Live host tests exercise both handlers.
- `build.sh` checks the catalog and builds the optional release helper with the locked dependencies. Cargo can download the crates on first build. Set `CARGO_NET_OFFLINE=true` when they are already cached. The launcher looks under `CARGO_TARGET_DIR` or `target/` and selects the more recently built debug or release helper.

| Suite | Coverage |
| --- | --- |
| [`tst_assets.qml`](../tests/tst_assets.qml) | Identity and app imagery, all 24 wallpaper files and sizes, palette contrast |
| [`tst_forma.qml`](../tests/tst_forma.qml) | Font loading and pointer/keyboard control interaction |
| [`tst_models.qml`](../tests/tst_models.qml) | Catalog, validation, bounded history and copies, rollback, notifications, tasks and calculator grammar |
| [`tst_desktop.qml`](../tests/tst_desktop.qml) | Live edits, modal focus, launcher, apps, notes, workspaces, window geometry, dock positions, quick controls and a compact viewport |
| [`core/tests/profiles.rs`](../core/tests/profiles.rs) | Real CLI round trips, invalid JSON, size limit, permissions, concurrent writers, staging failures and recovery |

For a scaling check, try `QT_SCALE_FACTOR=1.5 ./tools/check.sh qml`. To run Qt’s graphics path under X11, use `xvfb-run -a -s '-screen 0 1536x1000x24 -nolisten tcp' qmltestrunner -input tests` with the Qt 6 tools on `PATH`. A virtual display may use software OpenGL. These are functional checks, not hardware performance measurements.

## Quickshell integration

```sh
./tools/host-check.sh x11
./tools/host-check.sh wayland
```

These tests require Linux, Cargo, Quickshell, Python 3, `dbus-run-session`, Xvfb, `xvfb-run`, `xauth` and `xdotool`. Wayland additionally needs Weston with the X11 backend, Pixman renderer and kiosk shell (tested with Weston 13) and Qt’s Wayland plugin. Each run creates a private X server and D-Bus session. The Wayland test starts a nested compositor on that display. Use the wrapper so synthetic events stay on the private display.

The test drives the preview at 1440 × 900, checks the profile through the CLI, reopens the host, obstructs a temporary file to check rollback, verifies safe mode, and corrupts a disposable profile to check recovery. Its coordinates assume the default font metrics and scale. Review them if the Studio layout changes. No real Niri session, physical monitor, power device or Fedora install is involved.

## Manual checks and screenshots

1. Launch `./korsi safe-mode`. Try each theme, layout and wallpaper variant. Preview the desktop, return, undo and redo, then close Studio and try both Discard and Apply.
2. Maximize a window with the dock on the bottom, left or right. Move to the corresponding edge, hover an icon and then move away. Try the bottom bar as well.
3. Open the launcher, use keyboard search and try an arithmetic expression. Move a window between workspaces. Type in Canvas Notes and switch to Text Editor. Check that the text survives switching tasks.
4. Test reduced motion, high contrast and keyboard navigation at 720 × 500 and at a larger size. Check focus rings, text clipping, tooltips and the date panel. Check the host console for QML diagnostics.

With PySide6 Essentials installed, `python3 tools/screenshots.py` regenerates the six [desktop screenshots](images/) from the standalone offscreen window. Use `.venv/bin/python` if using the local virtual environment. The script manipulates QML controls and captures only the preview. The displayed clock and calendar use local time.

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

`./tools/build.sh --source` creates `build/korsi-0.1.0.tar.gz` using Bash, GNU tar and gzip. It packages the QML, Rust workspace, documentation, tests, tools, notices and artwork. The source list excludes development binaries, caches, the Git directory and local user profiles. Run from an extracted tree with any of the documented Qt hosts. The archive uses a fixed timestamp by default; set `SOURCE_DATE_EPOCH` to select another timestamp.
