# [![Korsi Linux — Make it yours. Open the full Lahaf Studio screenshot.](docs/images/korsi.webp)](docs/images/lahaf.webp)

<p align="center">
  <a href="#start-here"><strong>Run the preview</strong></a> ·
  <a href="#four-layouts">Screenshots</a> ·
  <a href="docs/design.md#wallpapers">Wallpapers</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/roadmap.md">Roadmap</a>
</p>

**Korsi Linux 0.1** is a prototype of a customizable Linux desktop. In **Lahaf Studio**, you can move the dock, swap the taskbar for floating controls or put a scratchpad on the wallpaper. The desktop updates as you edit, and you can undo changes before applying them.

The preview runs in a regular window and leaves your login session and device settings alone. It works offline, with no account or telemetry. **Aurora**, the planned 1.0 release, targets Fedora 45 and Niri. There’s no bootable ISO yet.

## Four layouts

Pair any layout with any theme. Select a screenshot from the running preview to see it at full size.

| Flow · Eclipse | Edge · Porcelain |
| :---: | :---: |
| [![A floating top bar and bottom dock with Terminal and Quick settings open over Fold](docs/images/quick.webp)](docs/images/quick.webp) | [![Lahaf Studio above a single bottom taskbar on the Mist mountain wallpaper](docs/images/edge.webp)](docs/images/edge.webp) |
| Floating bar and a dock that hides automatically | One bottom taskbar with pinned apps |
| **Focus · Contrast** | **Canvas · Tide** |
| [![A compact bar and the keyboard launcher in black and yellow over Prism](docs/images/focus.webp)](docs/images/focus.webp) | [![Clock and Notes widgets below split corner controls on the underwater Depth wallpaper](docs/images/canvas.webp)](docs/images/canvas.webp) |
| Compact bar and keyboard launcher | Floating controls, clock and notes |

[See the empty Flow desktop](docs/images/flow.webp) · [Open Lahaf Studio at full size](docs/images/lahaf.webp)

## Start here

On **Linux with Wayland or X11**, clone the repository in your usual terminal:

```sh
git clone https://github.com/mobjakdebug/korsi.git
cd korsi
```

**Already have [Quickshell](https://quickshell.org/) or the Qt 6.8+ `qml` tool?** The launcher prefers Quickshell. Run:

```sh
./korsi doctor
./korsi
```

**Starting with Python?** Use Python 3.9–3.13 with `venv` to run the same interface locally:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install \
  'PySide6-Essentials==6.9.3'
KORSI_HOST=qt ./korsi doctor
KORSI_HOST=qt ./korsi
```

The standalone Qt preview keeps your design in memory. For changes that survive a restart, see [Saving a design](#saving-a-design).

<details>
<summary>Runtime requirements and X11 troubleshooting</summary>

The Qt runtime needs Qt Quick, Controls Basic, Templates, Layouts, SVG, WebP and a Wayland or X11 platform plugin. Korsi loads its own fonts, icons and artwork. The optional development runtime in `build/qt/` is excluded from Git. We tested Quickshell 0.3.1 with Qt 6.9.3 and ran the Qt Quick tests on 6.8.3, 6.9.3 and 6.12.1.

On X11, PySide6 supplies Qt’s XCB plugin, which depends on native libraries. If `KORSI_HOST=qt ./korsi doctor` reports a missing library on Debian or Ubuntu, check for `libxcb-cursor0`, `libxcb-icccm4`, `libxcb-image0`, `libxcb-keysyms1`, `libxcb-render-util0`, `libxcb-shape0`, `libxcb-util1` and `libxkbcommon-x11-0`. Package names vary by distribution.

On a machine without a display, use `./tools/check.sh qml` for the [headless tests](docs/testing.md).

</details>

## Try it in Lahaf Studio

1. In **Appearance**, choose **Porcelain** and **Mist**. With **Auto** selected, the mountain wallpaper switches to its light version. Pick **Dark** to keep the light interface over a sunset.
2. Choose **Layout → Edge**. The dock and top bar become one taskbar. Select **Preview desktop** to hide the windows, then press **Esc** to return.
3. Choose **Profiles → Save a copy**. Switch to **Layout → Canvas**, minimize Studio and type in **Notes**. Press **Ctrl+Space**, search for `editor` and press **Enter**. Text Editor and Notes share the same text for this session.
4. Press `Ctrl+,` to reopen Studio. Return to **Profiles** to compare designs. **Apply** accepts the current design. **Done** closes Studio. You can also right-click the wallpaper to customize it again.

<p align="center">
  <a href="docs/design.md#wallpapers">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/images/wallpapers-dark.webp">
      <img src="docs/images/wallpapers-light.webp" alt="Open the wallpaper gallery: Fold, Orbit, Mist, Dune, Depth and Prism">
    </picture>
  </a>
</p>

All six wallpapers come in [light and dark versions at 2560 × 1440](docs/design.md#wallpapers).

<details>
<summary>Keyboard shortcuts and other ways to start</summary>

The shortcuts work while the preview has focus. Your desktop may reserve some combinations.

| Shortcut | Action |
| --- | --- |
| `Ctrl+Space` | Search for an app, `calendar`, `Mist` or a calculation such as `(14 + 7) × 2` |
| `Ctrl+,` | Open Lahaf Studio |
| `Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+S` | Undo, redo or apply in Studio |
| `Ctrl+Tab` / `Ctrl+D` | Open Overview or show and restore the desktop |
| `Ctrl+1` … `Ctrl+4` | Switch workspace |
| `Ctrl+Shift+1` … `Ctrl+Shift+4` | Move the active window and follow it |
| `Ctrl+Shift+S` / `Ctrl+Shift+Q` | Open Settings or Quick settings |
| `Esc` / `Ctrl+W` | Dismiss a panel, return from preview or close the active app |
| `F11` | Toggle full screen |

Run `./korsi welcome` for a tour, `./korsi desktop` for the empty desktop, or `./korsi settings` for Settings. `./korsi safe-mode` starts from the defaults without reading or saving a profile.

</details>

### What runs inside the window?

The windows, four workspaces and hardware controls are simulations. **Files** shows the bundled artwork, the **Firefox** tile opens an offline guide and **Terminal** accepts only demo commands. Adjusting volume, brightness or Wi-Fi here leaves your machine unchanged. Copy any notes you want to keep before closing the preview.

## Saving a design

With **Quickshell**, build the optional `korsi-core` helper using **Rust 1.89+** and Cargo:

```sh
./tools/build.sh
./korsi doctor
KORSI_HOST=qs ./korsi
```

**Apply** now saves a validated JSON profile under `$XDG_CONFIG_HOME/korsi/preview/` (usually `~/.config/korsi/preview/`). The helper keeps one previous design for recovery. You can compare up to 12 copies in Studio. Those copies, your notes and open apps last only until you close the preview.

<details>
<summary>Export, validate or restore a profile</summary>

Close the preview before changing its profile from your host terminal. Choose a new filename for exports.

```sh
./korsi profile list                       # flow, edge, focus, canvas
./korsi profile export > my-design.json
./korsi profile validate < my-design.json  # check without saving
./korsi profile apply canvas               # change layout, keep theme
./korsi profile restore                    # recover the previous design
./korsi profile import < my-design.json
```

If the active profile is unreadable, Korsi opens with temporary defaults and leaves the file alone. See [storage and recovery](docs/architecture.md#profile-storage-and-recovery).

</details>

## Development

The [desktop](shell/Desktop.qml) and [Lahaf Studio](lahaf/Studio.qml) share [Forma’s Qt Quick controls](forma/). Both QML and the [Rust helper](core/) use the same [theme and profile definitions](themes/aurora.json).

```sh
./tools/check.sh           # catalog, scripts, Rust and Qt Quick tests
./tools/check.sh qml       # UI and assets only
./tools/check.sh rust      # profile backend only
./tools/build.sh --source  # build/korsi-0.1.0.tar.gz
```

[Architecture and profiles](docs/architecture.md) · [Forma and artwork](docs/design.md) · [Testing and screenshots](docs/testing.md) · [Roadmap](docs/roadmap.md)

If something looks wrong, [open an issue](https://github.com/mobjakdebug/korsi/issues) with the steps, host, Qt version, screen size and scale. Please remove personal details from screenshots and logs.

**Licensing:** A project-wide license for the original Korsi work is still undecided. Bundled fonts and icons retain their [upstream licenses](THIRD_PARTY.md).
