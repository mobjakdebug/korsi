# [![Korsi Linux — Make it yours. Open the full Lahaf Studio screenshot.](docs/images/korsi.webp)](docs/images/lahaf.webp)

<p align="center">
  <a href="#start-here"><strong>Start here</strong></a> ·
  <a href="#try-it-in-lahaf-studio">Lahaf Studio</a> ·
  <a href="#run-the-wayland-shell">Wayland shell</a> ·
  <a href="#four-layouts">Screenshots</a> ·
  <a href="docs/design.md#wallpapers">Wallpapers</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/roadmap.md">Roadmap</a>
</p>

**Korsi Linux 0.3 · Lahaf** lets you build a Wayland desktop around the way you work. Open **Lahaf Studio**, move the dock, rearrange the bar and drag a clock into place. Compare the result with your last design, undo a change or save a named copy for later.

Try it in a window, or run your installed apps inside a nested [Niri](https://github.com/niri-wm/niri) session. Both modes run offline without accounts, telemetry, advertising or bundled AI. Your current desktop and login options stay in place. **Aurora**, the planned 1.0 release, targets Fedora 45 on x86-64 UEFI. There’s no installer or bootable ISO yet.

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
| `./korsi safe-mode` / `./korsi session --safe-mode` | Preview / nested shell with temporary defaults and no profile or dock writes |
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

The standalone Qt preview keeps your design in memory. You can copy a design as JSON and paste it back later. For automatic local storage when you choose **Apply** or **Save a copy**, see [Saving a design](#saving-a-design).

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

Niri uses <kbd>Alt</kbd> as its modifier when nested. These are the defaults. Your host desktop may reserve some combinations. Click the folded K for the launcher or right-click the wallpaper for Studio.

| Shortcut | Action |
| --- | --- |
| `Alt+Space` | Search installed apps and desktop actions, or calculate `(14 + 7) × 2` |
| `Ctrl+P` / `Ctrl+R` | Pin or unpin the selected app / toggle Recent in the launcher |
| `Alt+,` | Open Lahaf Studio or return from View desktop |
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

Start with `./korsi`. The center of Studio is an interactive desktop. On smaller screens, use the monitor button beside the page title to open it.

1. Choose **Flow**. Drag the dock to the left and the bar to the bottom. Open **Bar** and drag a module into a different position. You can also focus a tile and use **←** or **→**.
2. In **Appearance**, try **Tide** with **Depth**, choose an accent, then adjust the font or interface scale. Switch to **Canvas**. Drag the clock and Notes in the preview. Drag a corner to resize a widget, or use the controls in **Widgets**.
3. Select **Compare** to see the last applied design in the miniature. Choose **Show draft** to keep editing. **View desktop** hides the preview windows; **Esc** brings Studio back. In Niri, use **Alt+,** to return.
4. Choose **Profiles → Save a copy**, name it `Evening`, then try **Porcelain** with **Mist**. Open **History** to revisit an edit or select `Evening` in **Profiles**. **Apply** accepts the draft. **Done** closes Studio.

| Arrange the bar | Move and resize widgets |
| :---: | :---: |
| [![Bar module tiles in Lahaf Studio with a live desktop preview](docs/images/bar.webp)](docs/images/bar.webp) | [![Canvas with a resized clock and repositioned Notes widget](docs/images/widgets.webp)](docs/images/widgets.webp) |
| **Keep named designs** | **Review the edits** |
| [![Workday, Morning and Evening in the profile library](docs/images/profiles.webp)](docs/images/profiles.webp) | [![Studio history with undoable edits and a live preview](docs/images/history.webp)](docs/images/history.webp) |

**[Shortcuts](docs/images/live-shortcuts.webp)** lets you choose the launcher and Studio keys and turn on horizontal workspace swipes along the bar. The preview uses **Ctrl** and nested Niri uses **Alt**. Right-click the wallpaper to get back to Studio if you forget a shortcut.

**[Performance](docs/images/live-performance.webp)** can show how much CPU and proportional memory the whole Quickshell process is using. Set a baseline, change one setting and wait for five new samples. **Test transition** measures the interval between Qt frame swaps. These readings stay in memory and depend on your machine and activity. See [what the measurements cover](docs/architecture.md#performance-readings).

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

These defaults work while the preview has focus. Your desktop may reserve some combinations.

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

| Action | What happens |
| --- | --- |
| **Apply** | Saves the active design shared by the Quickshell preview and nested session. Starts a fresh edit history. |
| **Save a copy** | Adds your draft to a library of up to 12 named designs. Select a copy to preview it. Renaming or removing a copy leaves the desktop alone. |
| **Import / Export** | Preview a local `.json` design or export the draft to a **new** file. Enter a full path or one starting with `~/`. Standalone Qt and safe mode exchange plain JSON text. |
| **History** | Step through up to 64 edits. A single drag is one edit. **Revert all edits** can itself be undone. |
| **Previous design** | Preview the recovery point before applying it. **Restore library** recovers the previous set of named designs separately. |

The helper stores private files under `$XDG_CONFIG_HOME/korsi/` (usually `~/.config/korsi/`). It reads older 0.1 and 0.2 designs without rewriting them. A new save uses schema 2. Notes, device settings, favorites and measurements stay out of exports. Open editors don’t automatically follow external saves. If another editor saves first, Studio loads that version and keeps your draft in **Redo**.

<details>
<summary>Export, validate or restore a profile</summary>

The CLI reads and changes the saved design directly. Close other editors before making changes from a terminal. The subshell below refuses to overwrite an existing export.

```sh
./korsi profile list                         # four layouts and your named copies
./korsi profile copy "My desk"               # snapshot the active design
(set -C; ./korsi profile export "My desk" > my-design.json)
./korsi profile validate < my-design.json    # check without saving
./korsi profile apply canvas                 # change layout, keep theme
./korsi profile apply "My desk"              # load a complete design
./korsi profile rename "My desk" "Studio"
./korsi profile import < my-design.json      # save a validated file directly
```

`./korsi profile remove "Studio"` removes the named copy. `./korsi profile restore`, `./korsi profile restore-copies` and `./korsi apps restore-pins` recover the active design, library and dock respectively.

</details>

**Trouble loading a design?** Run `./korsi doctor` to check local recovery points. An unreadable active profile opens with temporary defaults. Go to [Profiles → Recover previous design](docs/images/live-recovery.webp) to confirm recovery if a valid backup is available. For other cases see [storage and recovery](docs/architecture.md#profile-storage-and-recovery).

## Development

The [Wayland shell](session.qml), [preview](shell/Desktop.qml) and [Lahaf Studio](lahaf/Studio.qml) share [Forma’s Qt Quick controls](forma/). QML and the [Rust helper](core/) use the same [theme and profile definitions](themes/aurora.json).

```sh
./tools/check.sh           # catalog, scripts, Rust and Qt Quick tests
./tools/check.sh qml       # UI and assets only
./tools/check.sh rust      # backend only
./tools/session-check.sh   # disposable Niri session; see test dependencies
./tools/build.sh --source  # build/korsi-0.3.0.tar.gz
```

[Architecture and profiles](docs/architecture.md) · [Forma and artwork](docs/design.md) · [Testing and screenshots](docs/testing.md) · [Roadmap](docs/roadmap.md)

If something looks wrong, [open an issue](https://github.com/mobjakdebug/korsi/issues) with the steps, host, Qt version, screen size and scale. Please remove personal details from screenshots and logs.

**Licensing:** A project-wide license for the original Korsi work is still undecided. Bundled fonts and icons retain their [upstream licenses](THIRD_PARTY.md).
