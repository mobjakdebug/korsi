# [![Korsi Linux — Make it yours. Open the full Lahaf Studio screenshot.](docs/images/korsi.webp)](docs/images/lahaf.webp)

<p align="center">
  <a href="#start-here"><strong>Start here</strong></a> ·
  <a href="#run-the-wayland-shell">Wayland shell</a> ·
  <a href="#four-layouts">Screenshots</a> ·
  <a href="docs/design.md#wallpapers">Wallpapers</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/roadmap.md">Roadmap</a>
</p>

**Korsi Linux 0.2** is a customizable Wayland desktop that runs in a nested [Niri](https://github.com/niri-wm/niri) session. Launch your installed apps, move them between workspaces and pin favorites to the dock. Open **Lahaf Studio** to change the layout, colors and window geometry while your apps keep running.

You can also explore the design in a windowed preview. Both modes work offline, without an account or telemetry. **Aurora**, the planned 1.0 release, targets Fedora 45 on x86-64 UEFI. This milestone runs inside your current desktop. There’s no installer or bootable ISO yet.

## Four layouts

Pair any layout with any theme. These screenshots come from the running Wayland shell with a test terminal and virtual devices. Select one to see it at full size.

| Flow · Eclipse | Edge · Porcelain |
| :---: | :---: |
| [![Foot running korsi info with Quick settings open over Fold](docs/images/live-settings.webp)](docs/images/live-settings.webp) | [![Lahaf Studio above a single bottom taskbar on the Mist mountain wallpaper](docs/images/live-edge.webp)](docs/images/live-edge.webp) |
| Floating bar and a dock that hides automatically | One bottom taskbar with pinned apps |
| **Focus · Contrast** | **Canvas · Tide** |
| [![A compact bar and the keyboard launcher in black and yellow over Prism](docs/images/live-focus.webp)](docs/images/live-focus.webp) | [![Clock and Notes widgets below split corner controls on the underwater Depth wallpaper](docs/images/live-canvas.webp)](docs/images/live-canvas.webp) |
| Compact bar and keyboard launcher | Floating controls, clock and notes |

[See the shell at 125% scale](docs/images/live-fractional.webp) · [Explore the windowed preview](docs/images/flow.webp) · [Open Lahaf Studio at full size](docs/images/lahaf.webp)

## Start here

On **Linux with Wayland or X11**, clone the repository in your usual terminal:

```sh
git clone https://github.com/mobjakdebug/korsi.git
cd korsi
```

| Command | What opens |
| --- | --- |
| `./korsi` | [Lahaf Studio](docs/images/lahaf.webp) in a window |
| `./korsi desktop` | [Windowed preview](docs/images/quick.webp) with demo apps and simulated controls |
| `./korsi session` | [Nested Wayland desktop](#run-the-wayland-shell) with installed apps and device controls off |
| `./korsi info` | A summary of your saved design, after building the helper |

### Run the preview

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

## Run the Wayland shell

Use a regular user account inside your existing graphical session. You’ll need **Rust 1.89+** with Cargo, **Niri**, **Quickshell** with Wayland and Notifications support, Qt’s Wayland plugin, `dbus-run-session`, `dbus-update-activation-environment` and `gio`. The [integration checks](docs/testing.md#nested-niri-session) use Niri 26.04 and Quickshell 0.3.1 with Qt 6.9.3. For X11 apps inside Niri, add Xwayland and [Xwayland Satellite](https://github.com/Supreeeme/xwayland-satellite).

```sh
./tools/build.sh          # Cargo downloads dependencies on first use
./korsi doctor
./korsi session
```

Press **Alt+Space**, type the name of an installed app and press **Enter**. Move it to workspace 2 with **Alt+Shift+2**. Return to workspace 1 and click the app’s dock icon to jump back. If a tiled window hides the dock, move the pointer to its edge. Press **Alt+,** to change the design.

| Applications | Notifications |
| :---: | :---: |
| [![Korsi launcher showing Foot, desktop actions and the Recent tab](docs/images/live-launcher.webp)](docs/images/live-launcher.webp) | [![Notification center showing messages grouped by app and a Do not disturb switch](docs/images/live-notifications.webp)](docs/images/live-notifications.webp) |
| Pin with `Ctrl+P`. Open local recent documents with `Ctrl+R`. | Review [banners](docs/images/live-banner.webp), use actions or mute interruptions. |

**What changes on your machine?** Korsi uses a temporary Niri config and its own session bus. Applications run as your user with normal access to your files and may reuse an existing window. **Apply** saves the design shared with the Quickshell preview. Pinning saves favorites separately. Notes and notification history last until the shell closes.

**Device controls are opt-in.** `./korsi session --devices` connects Quick settings to available host services. Changing Wi-Fi, Bluetooth, volume, brightness or power mode can affect your whole machine and persist after you exit. The [device table](docs/architecture.md#notifications-and-quick-settings) lists the optional dependencies. Physical hardware testing is still ahead.

**Leaving:** save any work in open apps, then use the power menu or **Alt+Shift+E** and confirm in Niri. Use your host desktop to lock the screen.

<details>
<summary>Wayland shortcuts and controls</summary>

Niri uses <kbd>Alt</kbd> as its modifier when nested. Your host desktop may reserve some combinations. Click the folded K for the launcher or right-click the wallpaper for Studio.

| Shortcut | Action |
| --- | --- |
| `Alt+Space` | Search installed apps and desktop actions, or calculate `(14 + 7) × 2` |
| `Ctrl+P` / `Ctrl+R` | Pin or unpin the selected app / toggle Recent in the launcher |
| `Alt+,` | Open Lahaf Studio or return from Preview desktop |
| `Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+S` | Undo, redo or apply in Studio |
| `Alt+N` / `Alt+S` / `Alt+T` | Notifications / Quick settings / system tray, where available |
| `Alt+Shift+Space` | Switch between English (US) and Persian |
| `Alt+O` / `Alt+←` / `Alt+→` | Overview / focus the previous or next column |
| `Alt+1` … `Alt+4` | Focus a workspace. Add `Shift` to move the active window there. |
| `Alt+↑` / `Alt+↓` | Move between workspaces |
| `Alt+V` / `Alt+F` / `Alt+Shift+F` | Toggle floating, maximize the column or toggle full screen |
| `Esc` / `Alt+Q` | Dismiss a shell panel / close the active app window |
| `Alt+Shift+/` | Show [Niri’s bindings](session/niri.kdl) |

Right-click a dock icon to change its pin. Click repeatedly to cycle through an app’s windows. **Recent** reads up to 12 local documents from the desktop’s XBEL history on demand. Clearing a notification removes it from Korsi’s in-memory history.

</details>

## Try it in Lahaf Studio

For this walkthrough, start the **windowed preview** with `./korsi`.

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
<summary>Windowed preview shortcuts and other ways to start</summary>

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

### What runs inside the preview?

The windows, four workspaces and hardware controls are simulations. **Files** shows the bundled artwork, the **Firefox** tile opens an offline guide and **Terminal** accepts only demo commands. Adjusting volume, brightness or Wi-Fi here leaves your machine unchanged. Copy any notes you want to keep before closing the preview.

## Saving a design

The Wayland shell already uses `korsi-core`. To enable saving in the **Quickshell preview**, build the same helper using **Rust 1.89+** and Cargo:

```sh
./tools/build.sh
./korsi doctor
KORSI_HOST=qs ./korsi
```

**Apply** saves a validated JSON profile under `$XDG_CONFIG_HOME/korsi/preview/` (usually `~/.config/korsi/preview/`). The helper keeps one previous design for recovery. Studio also holds up to 12 temporary copies for comparison. Edit in one instance at a time. Reopen the other to load your saved design.

<details>
<summary>Export, validate or restore a profile</summary>

Close the preview and nested session before changing the saved profile from your host terminal. Choose a new filename for exports.

```sh
./korsi profile list                       # flow, edge, focus, canvas
./korsi profile export > my-design.json
./korsi profile validate < my-design.json  # check without saving
./korsi profile apply canvas               # change layout, keep theme
./korsi profile restore                    # recover the previous design
./korsi profile import < my-design.json
./korsi apps pins                          # list saved desktop IDs
./korsi apps restore-pins                  # recover the previous dock
```

If the active profile is unreadable, Korsi opens with temporary defaults and leaves the file alone. See [storage and recovery](docs/architecture.md#profile-storage-and-recovery).

</details>

## Development

The [Wayland shell](session.qml), [preview](shell/Desktop.qml) and [Lahaf Studio](lahaf/Studio.qml) share [Forma’s Qt Quick controls](forma/). QML and the [Rust helper](core/) use the same [theme and profile definitions](themes/aurora.json).

```sh
./tools/check.sh           # catalog, scripts, Rust and Qt Quick tests
./tools/check.sh qml       # UI and assets only
./tools/check.sh rust      # backend only
./tools/session-check.sh   # disposable Niri session; see test dependencies
./tools/build.sh --source  # build/korsi-0.2.0.tar.gz
```

[Architecture and profiles](docs/architecture.md) · [Forma and artwork](docs/design.md) · [Testing and screenshots](docs/testing.md) · [Roadmap](docs/roadmap.md)

If something looks wrong, [open an issue](https://github.com/mobjakdebug/korsi/issues) with the steps, host, Qt version, screen size and scale. Please remove personal details from screenshots and logs.

**Licensing:** A project-wide license for the original Korsi work is still undecided. Bundled fonts and icons retain their [upstream licenses](THIRD_PARTY.md).
