# [![Korsi Linux — Make it yours. Open the full Lahaf Studio screenshot.](docs/images/korsi.webp)](docs/images/lahaf.webp)

<p align="center">
  <a href="#start-here"><strong>Start here</strong></a> ·
  <a href="#korsi-software">Software</a> ·
  <a href="#korsi-essentials">Essentials</a> ·
  <a href="docs/essentials-fa.md" lang="fa">راهنمای فارسی</a> ·
  <a href="#try-it-in-lahaf-studio">Lahaf Studio</a> ·
  <a href="#run-the-wayland-shell">Wayland shell</a> ·
  <a href="#clipboard-and-emoji">Clipboard</a> ·
  <a href="#korsi-settings">Settings</a> ·
  <a href="#session-and-displays">Session &amp; displays</a> ·
  <a href="iso/README.md">Offline installer</a> ·
  <a href="#four-layouts">Screenshots</a> ·
  <a href="docs/design.md#wallpapers">Wallpapers</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/roadmap.md">Roadmap</a>
</p>

**Korsi Linux** is a customizable Wayland desktop for Fedora. Shape it in **Lahaf Studio**. Move the dock, rearrange the bar and drag a clock into place. Use **Korsi Essentials** to choose a download mirror, find apps and review updates in English or Persian.

Try it in a window, or run your installed apps inside a nested [Niri](https://github.com/niri-wm/niri) session. Both modes work offline without accounts, telemetry, advertising or bundled AI. Your current desktop and login options stay in place.

**New in `0.6.0-dev.3`: [Clipboard and emoji](#clipboard-and-emoji).** Press **Super+V** in the Korsi session to reuse text and images or find an emoji. The [Software catalog](docs/software.md#browse-fedora) also works offline with **67,222 Fedora package names**. [See the development plan](docs/roadmap.md#06--software-catalog). **Aurora**, the planned 1.0 release, targets Fedora 45 on x86-64 UEFI. [Workstation testing](docs/roadmap.md#04--daily-use) is still open.

**In development: [0.7 · Installation](docs/roadmap.md#07--installation).** The [first offline installation](docs/testing.md#offline-installation-result) completed in a disposable UEFI VM. The text installer verified all 494 packages, including Korsi 0.6.0-dev.3, and left the other disk unchanged. All [four normal-clock starts under software emulation](docs/testing.md#device-startup-after-switching-root) required manual recovery. A [boot with a different guest clock](docs/testing.md#instruction-counted-disk-boot) reached both login prompts without input. ISO and [RPM files](packaging/README.md) stay local during the [distribution review](THIRD_PARTY.md#local-installer-image).

**Try the [new installer preview](iso/README.md#preview-the-storage-planner).** From this checkout with [PySide6](#run-the-preview), run `.venv/bin/python -IB iso/review.py --planner`. Choose English or فارسی, test typing and explore the proposed layout on two sample disks. Press **F11** for full screen. The preview runs offline and never inspects your disks.

| Welcome · English | [انتخاب دیسک · فارسی](iso/README.md#راهنمای-نصب-آزمایشی) |
| :---: | :---: |
| [![Korsi welcome with language choices and Fold artwork](docs/images/planner-welcome-en.webp)](docs/images/planner-welcome-en.webp) | [![پیش‌نمایش فورما با دیسک آزمایشی و دیسک قفل‌شده](docs/images/planner-disk-fa.webp)](docs/images/planner-disk-fa.webp) |

In the [installer VM](iso/README.md#review-disks-inside-the-guest), Forma reviews the disks. **Anaconda still handles installation.** Earlier tests verified [cancellation](docs/testing.md#cancelling-in-the-installer-vm) and [return to the unanswered summary](docs/testing.md#finishing-the-review-in-the-installer-vm) with both disks unchanged. The [full trial after Forma](docs/installation-plan.md#5g18-verify-installation-after-forma) stopped during configuration after all 494 package records matched. The second disk retained its original hash. A fresh installation still needs verification.

[UEFI menu](iso/README.md#preview-the-boot-menu) · [Manual disk choices](iso/README.md#full-install-guide) · [Installation progress](iso/README.md#follow-installation-progress) · [First login](iso/README.md#first-login-guide) · [Boot report](docs/testing.md#boot-report-in-forma) · [Work log and distribution comparisons](docs/installation-plan.md)

## Four layouts

Pair any layout with any theme. These screenshots come from the Fedora 45 Wayland test session, with a test terminal and virtual devices. Select one to see it at full size.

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
| `./korsi software` | [Korsi Software](#korsi-software) opens the Fedora catalog |
| `./korsi install` | Review a local installer |
| `./korsi essentials` | [Welcome](#korsi-essentials) on first use, then Apps after finishing setup |
| `./korsi desktop` | [Windowed preview](docs/images/quick.webp) with demo apps and simulated controls |
| `./korsi settings` | Settings in the windowed preview, with simulated devices |
| `./korsi session` | [Nested Wayland desktop](#run-the-wayland-shell) with installed apps and device controls off |
| `./korsi safe-mode` / `./korsi session --safe-mode` | Preview / nested shell with temporary defaults and no profile or dock writes |
| `./korsi info` | A summary of your saved design, after building the helper |

### Run the preview

**Already have [Quickshell](https://quickshell.org/) 0.3.2+ or the Qt 6.8+ `qml` tool?** The launcher prefers a compatible Quickshell. Run:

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

The Qt runtime needs Qt Quick, Controls Basic, Templates, Layouts, SVG, WebP and a Wayland or X11 platform plugin. Korsi loads its own fonts, icons and artwork. The optional development runtime in `build/qt/` is excluded from Git. We tested Quickshell 0.3.2 with Qt 6.9.3 and Fedora 45’s Qt 6.11.2. Quickshell 0.3.1 can run the preview but may expose an empty accessibility tree. For screen readers, use Quickshell **0.3.2+** or `KORSI_HOST=qt`. The Quickshell 0.2.1 RPM in Fedora 45 does not support Korsi’s application IDs. You can use the Qt preview or build the [private Fedora runtime](packaging/README.md#offline-rpm-builds).

On X11, PySide6 supplies Qt’s XCB plugin, which depends on native libraries. If `KORSI_HOST=qt ./korsi doctor` reports a missing library on Debian or Ubuntu, check for `libxcb-cursor0`, `libxcb-icccm4`, `libxcb-image0`, `libxcb-keysyms1`, `libxcb-render-util0`, `libxcb-shape0`, `libxcb-util1` and `libxkbcommon-x11-0`. Package names vary by distribution.

On a machine without a display, use `./tools/check.sh qml` for the [headless tests](docs/testing.md).

</details>

## Korsi Software

Run `./korsi software` as your regular user with **Quickshell 0.3.2+ and Python 3.10+**. Pick an app, open [Development](docs/images/catalog-en-development.webp) for Python, Rust, Go, C++ and more, or press **Ctrl+F** to search. You can start without a link, file or network connection.

| Discover · English | پیشنهادها · فارسی |
| :---: | :---: |
| [![Software showing the language collection and nine everyday apps](docs/images/catalog-en.webp)](docs/images/catalog-en.webp) | [![The same catalog in Persian with low-data mode on](docs/images/catalog-fa.webp)](docs/images/catalog-fa.webp) |

**All packages** includes libraries and command-line tools. On Fedora 45, **Refresh** reads `fedora` and `updates` through [Mirrors](docs/images/essentials-mirrors.webp). Our [test snapshot](docs/testing.md#fedora-software-catalog) contained 68,642 distinct names. Searches stay local. Refresh and package reviews can use significant data. **Connection → Low-data mode** restricts them to cached metadata.

Select an app to [review its version](docs/images/catalog-en-rust.webp). DNF5 resolves required dependencies together. You can [estimate the total](docs/software.md#estimate-total) before deciding. Software adds no background service and needs no extra package manager for Fedora apps.

**Already have a file?** Choose [Install](docs/images/catalog-install.webp), [drop one installer](docs/images/software-drop.webp) or press **Ctrl+O**. Choose **Review file** to check it or **Esc** to cancel. [Review setup](docs/software.md#finding-a-missing-tool) offers any missing compatibility packages. The file stays selected for a fresh review.

| File | How Korsi handles it |
| --- | --- |
| `.rpm` | Verify a trusted signature and compare installed versions. [Older packages](docs/images/software-rollback.webp) are review-only. DNF5 shows the final transaction. |
| `.AppImage` | Add an x86-64 Type 2 copy to your menu. Launch or remove it in [My apps](docs/images/software-library.webp). |
| `.deb` | Use APT inside Ubuntu 24.04 with optional Distrobox and Podman. |
| `.exe`, `.msi` | Use optional Wine with a separate environment for each distinct installer. [7-Zip test results](docs/testing.md#windows-installers) |
| `.flatpakref` | Review [HTTPS sources](docs/images/software-flatpak.webp) and continue to Flatpak for a per-user install. Check for [remaining sources](docs/software.md#flatpak) after cancellation. |

Only run software you trust. Wine, Distrobox and AppImages can access your files. Compatibility depends on the app, hardware and runtime. See the [format guide and limits](docs/software.md), [Persian instructions](docs/essentials-fa.md) and [what we tested](docs/testing.md#software-validation).

## Korsi Essentials

Run `./korsi essentials` as your regular user with **Quickshell 0.3.2+ and Python 3.10+**. The [local Fedora package](packaging/README.md) supplies a private Quickshell runtime and a **Korsi Essentials** menu entry. In a source checkout, run `./tools/build.sh` once to enable Storage and load your applied Lahaf design. The standalone Qt preview covers Studio and the simulated desktop.

| Welcome · `./korsi setup` | Apps · `./korsi apps` |
| :---: | :---: |
| [![English Welcome checklist with a Persian date, language choices and low-data switch](docs/images/essentials-welcome.webp)](docs/images/essentials-welcome.webp) | [![Persian Apps page with right-to-left navigation and the offline catalog](docs/images/essentials-apps-fa.webp)](docs/images/essentials-apps-fa.webp) |

- **Welcome:** choose a language with **Ctrl+L**. Software and Essentials share this choice. Every step is optional. **Finish setup** opens Apps. Run `./korsi setup` to return. [راهنمای فارسی](docs/essentials-fa.md)
- **Connection** (`./korsi network`): read NetworkManager’s last status or turn on **Low-data mode**. This limits package queries to cached metadata and pauses mirror tests and online installs. You can still verify a [signed local RPM](docs/images/essentials-local.webp).
- **[Mirrors](docs/images/essentials-mirrors.webp)** (`./korsi mirrors`): compare Isfahan University of Technology, 23M, kernel.org and Princeton. Korsi checks the base release and updates separately, with Fedora defaults for any unverified repository. **Use Fedora default** resets your choice. Your system repository files stay untouched.
- **Apps:** press **Ctrl+F** to search the [same catalog as Software](docs/software.md#browse-fedora). Selecting a package requests [version and size details](docs/images/essentials-review.webp) and can download a large index. **Local RPM** checks a signed file against the system trust store, with all repositories disabled for installation.
- **Updates** (`./korsi updates`): check on demand and choose one version to review. DNF5 shows any related changes, dependencies and totals before you decide.
- **[Storage](docs/images/essentials-storage.webp)** (`./korsi storage`): scan disk usage and review cached PNG thumbnails at least 30 days old. Move up to 128 into recovery, then [restore or delete them separately](storage/README.md). Moving files frees no space. Originals and downloads stay in place.

**Before installing:** package checks require Fedora 45 x86-64 and DNF5. Installation affects the whole system. **Continue to DNF5** opens Foot on Wayland for `sudo` authorization and DNF5’s final prompt. Read the full transaction and answer **N** to cancel. Korsi never asks for a password. Use a disposable Fedora environment to test installation. The default nested session disables package installation and Storage changes. `./korsi essentials --safe-mode` skips saved preferences, blocks downloads and disables changes.

Open a page directly with **Ctrl+1** through **Ctrl+6**, or use **↑** and **↓** in the sidebar. Press **→** to enter a page (**←** in Persian) and **F6** to return. **Esc** stops a slow check or cancels a review. See the [six-step plan and usage guide](docs/essentials.md) and [test results](docs/testing.md#essentials-validation).

## Run the Wayland shell

Use a regular user account inside your existing graphical session. A source checkout needs **Rust 1.89+** with Cargo. The session needs **Niri**, **Quickshell 0.3.2+** with Wayland and Notifications support, Qt’s Wayland plugin, `setsid`, `dbus-run-session`, `dbus-update-activation-environment` and `gio`. The [integration checks](docs/testing.md#nested-niri-session) use Niri 26.04. For X11 apps inside Niri, add Xwayland and [Xwayland Satellite](https://github.com/Supreeeme/xwayland-satellite).

For clipboard history, install [the Qt and Wayland development packages](docs/clipboard.md#building-from-source) before building. The script detects them automatically. Emoji and symbols also work without the history helper.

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

### Clipboard and emoji

Press **Super+V** in `./korsi session`. If your other desktop takes the shortcut, use **Alt+Shift+V** or search for `clipboard` in **Alt+Space**. Choose **Turn on history** once, copy something in a nested app, then return with **Super+V**. Click a row or press **Enter** to put it on the clipboard. Press **Ctrl+V** in your app to paste.

| History · text and images | Emoji · English and Persian search |
| :---: | :---: |
| [![Five recent copies including Persian text and a picture](docs/images/live-clipboard-history.webp)](docs/images/live-clipboard-history.webp) | [![Offline emoji grid in the Persian clipboard panel](docs/images/live-clipboard-fa.webp)](docs/images/live-clipboard-fa.webp) |

The menu keeps up to **32 items** in memory. **Ctrl+P** pins a copy across restarts. Pinned content is **unencrypted**. Use **Pause** before copying secrets. All **128 emoji** and **32 symbols**, including the Persian half-space, work offline with history off. [Shortcuts, limits and privacy](docs/clipboard.md) · [راهنمای فارسی](docs/clipboard-fa.md)

### Korsi Settings

Press **Alt+P**, use the gear in **Quick settings** (`Alt+S`) or right-click the wallpaper. To jump to a page, open the launcher with **Alt+Space**, type `reduce motion` or `headphones` and select **Korsi Settings**.

| System | Sound |
| :---: | :---: |
| [![System page with Displays, Session, Do not disturb, battery, brightness and power saver](docs/images/live-preferences.webp)](docs/images/live-preferences.webp) | [![Sound page showing the test headphones as the preferred and current output](docs/images/live-preferred-sound.webp)](docs/images/live-preferred-sound.webp) |
| Open Displays or Session, or silence notification banners. | Check which output is in use before adjusting the volume. |

- **[Keyboard](docs/images/live-preferences-keyboard.webp):** choose English (US) or Persian for nested apps. The check follows Niri’s response. **Alt+Shift+Space** cycles layouts.
- **[Accessibility](docs/images/live-preferences-access.webp):** try high contrast, reduced motion or a larger interface. Settings and Studio share one draft. **Ctrl+Z** undoes a design edit and **Ctrl+S** applies the entire draft. **Keep editing** returns to the page you were using.
- **Desktop:** jump to the matching Studio page to edit the bar, dock, widgets or profiles. Both editors use **↑** and **↓** for pages, **→** to enter the controls and **F6** to switch back.

**Host controls are opt-in.** `./korsi session --devices` connects Settings and Quick settings to available [host services](docs/architecture.md#notifications-and-quick-settings). It also enables Essentials package and Storage changes after review. Wi-Fi, Bluetooth, volume, preferred output, brightness and power mode can affect your whole computer and persist after you leave. These changes are separate from design history. Use your host desktop for pairing or joining a network.

In **Sound**, a check marks your preference. **In use** follows the actual default output reported by PipeWire. If they differ, your audio service may be keeping another output active. **Clear preference** lets the service choose again. The screenshots use two virtual outputs.

### Session and Displays

| Session · `Alt+Shift+S` | Displays · `Alt+D` |
| :---: | :---: |
| [![Korsi session showing Niri status, open windows, profile storage and restart options](docs/images/live-session.webp)](docs/images/live-session.webp) | [![A 125% scale trial with 15 seconds remaining and Revert focused](docs/images/live-try-scale.webp)](docs/images/live-try-scale.webp) |
| Review unsaved edits and restart the shell while apps stay open. | Try a different size for every app on the [selected display](docs/images/live-displays.webp). |

- **Scale:** press **Esc** to revert or wait 15 seconds. **Keep scale** lasts for the nested session. Lahaf’s interface scale and saved designs stay unchanged. Nested Niri normally presents one virtual display. See [how we test two outputs](docs/testing.md#mixed-scale-hotplug).
- **Restart:** save any Notes you want to keep. A restart clears Notes, notifications and temporary designs. Apply or discard a pending design first.
- **Leave:** save work in your apps, choose **Leave session** and confirm in Niri. **Alt+Shift+E** opens Niri’s exit prompt directly, even if the shell is unavailable.

**Locking:** use your host desktop’s lock shortcut. With `--devices`, Python 3, PyGObject and a supported local logind session, **Ask host to lock** can send that desktop a request. Korsi checks the host’s lock hint, warns if it gets no confirmation and never asks for your password. Verify the host lock screen before walking away. [Locking and sleep details](docs/architecture.md#host-locking-and-sleep).

**Screen readers:** start `./korsi session --accessibility` to share the host’s AT-SPI bus with the shell and nested apps. Use Quickshell 0.3.2+, Python 3 and PyGObject. This option works with `--safe-mode` or `--devices`. Korsi checks that the host registry responds before opening Niri. The [accessibility tests](docs/testing.md#input-accessibility-and-desktop-services) check what assistive tools can read and activate. Testing with a screen reader on a workstation is still pending.

<details>
<summary>Wayland shortcuts and controls</summary>

Niri uses <kbd>Alt</kbd> as its modifier when nested. These are the defaults. Your host desktop may reserve some combinations. Click the folded K for the launcher or right-click the wallpaper for Studio.

| Shortcut | Action |
| --- | --- |
| `Alt+Space` | Search installed apps and desktop actions, or calculate `(14 + 7) × 2` |
| `Super+V` / `Alt+Shift+V` | Clipboard history, pinned copies, emoji and symbols |
| `Ctrl+P` / `Ctrl+R` | Pin or unpin the selected app / toggle Recent in the launcher |
| `Alt+,` | Open Lahaf Studio or return from View desktop |
| `Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+S` | Undo, redo or apply the design in Studio or Settings |
| `Alt+P` | Korsi Settings |
| `Alt+N` / `Alt+S` / `Alt+T` | Notifications / Quick settings / system tray, where available |
| `Alt+Shift+S` / `Alt+D` | Session menu / Displays |
| `Alt+Shift+Space` | Switch between English (US) and Persian |
| `Alt+O` / `Alt+←` / `Alt+→` | Overview / focus the previous or next column |
| `Alt+1` … `Alt+4` | Focus a workspace. Add `Shift` to move the active window there. |
| `Alt+↑` / `Alt+↓` | Move between workspaces |
| `Alt+V` / `Alt+F` / `Alt+Shift+F` | Toggle floating, maximize the column or toggle full screen |
| `Esc` / `Alt+Q` | Dismiss a shell panel / close the active app window |
| `Alt+Shift+/` | Show [Niri’s bindings](session/niri.kdl) |

Right-click a dock icon to change its pin. Click repeatedly to cycle through an app’s windows. **Recent** reads up to 12 local documents from the desktop’s XBEL history on demand. Clearing a notification removes it from Korsi’s in-memory history.

**Quick settings** and **Notifications** open on **Do not disturb**. Press **Space** to toggle it, or **Tab** to move on. New notifications leave focus on the message you’re reading. In **Displays**, use **←** and **→** to select a monitor, then **Tab** to reach its controls.

In the **system tray**, use **↑** and **↓** to move, **Home** and **End** to jump, or **Enter** to activate an item. **→** opens a menu. **←** or **Backspace** returns to your previous selection.

</details>

### Files, photos and the launcher

Click the **folded K** or press **Alt+Space**. The launcher opens centered horizontally, with room for your bar. Type `Korsi Apps`, `Storage` or `آینه` to open an Essentials page directly. Use **↑** and **↓** to select a result. Your selection stays put when an unchanged app list finishes loading. [See how the two menus open](docs/testing.md#application-menus).

| Drag from Thunar to Ristretto | Browse all six wallpapers |
| :---: | :---: |
| [![Two tiled windows with the dropped green picture open in Ristretto](docs/images/trial-drop.webp)](docs/images/trial-drop.webp) | [![Depth with six wallpaper thumbnails in the sidebar](docs/images/trial-wallpapers.webp)](docs/images/trial-wallpapers.webp) |

Thunar, Ristretto and Tumbler are [optional apps we tested](docs/testing.md#files-and-images). Korsi leaves your defaults in place. In Thunar, **use Ctrl+C and Ctrl+V to copy**. Ctrl-drag moved the file in our tests. In Ristretto, click a thumbnail or press **→** to go to the next image.

## Try it in Lahaf Studio

Start with `./korsi`. The center of Studio is an interactive desktop. On smaller screens, use the monitor button beside the page title to open it.

**Using the keyboard:** Studio opens on its selected page. Use **↑** and **↓** to change pages, **Home** or **End** to jump to the first or last page, and **→** to enter the controls. **F6** moves between the page list and its controls. Use **Tab** to move and **Space** to choose. Closing a changed design focuses **Keep editing** first. Removing, replacing or restoring a design starts on **Cancel**.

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
| `Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+S` | Undo, redo or apply the design in Studio or Settings |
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

If you close the preview window with a draft, temporary design, open design form or Notes, **Preview session** asks before exiting. **Cancel** returns to your workspace. **Review in Lahaf Studio** brings back the editor, even on another workspace. Wait for any save or transfer to finish before choosing **Exit preview**.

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
| **Import / Export** | Preview a local `.json` design or export the draft to a **new** file. Browse for a file or enter a full path or one starting with `~/`. Confirm the path in Studio. Standalone Qt and safe mode exchange plain JSON text. |
| **History** | Step through up to 64 edits. A single drag is one edit. **Revert all edits** can itself be undone. |
| **Previous design** | Preview the recovery point before applying it. **Restore library** recovers the previous set of named designs separately. |

The optional file chooser uses Python 3 with PyGObject and a working XDG FileChooser portal on the current session bus. Canceling the chooser keeps your typed path. If the dialog is unavailable, type the path instead. In nested Niri, use the Studio shortcut again to cancel a stuck chooser. In the windowed preview, raising Studio with **Ctrl+,** brings you back to an open form with your text and cursor in place.

The helper stores private files under `$XDG_CONFIG_HOME/korsi/` (usually `~/.config/korsi/`). It reads older designs without rewriting them. A new save uses schema 2. Notes, device settings, favorites and measurements stay out of exports. Open editors don’t automatically follow external saves. If another editor saves first, Studio loads that version and keeps your draft in **Redo**.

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

The [Wayland shell](session.qml), [preview](shell/Desktop.qml), [Essentials](essentials.qml) and [Lahaf Studio](lahaf/Studio.qml) share [Forma’s Qt Quick controls](forma/). QML and the [Rust helper](core/) use the same [theme and profile definitions](themes/aurora.json).

```sh
./tools/check.sh           # catalog, scripts, Rust and Qt Quick tests
./tools/check.sh qml       # UI and assets only
./tools/check.sh rust      # backend only
./tools/session-check.sh   # disposable Niri session; see test dependencies
./tools/hotplug-check.sh   # two headless Wayland outputs
./tools/services-check.sh  # private login and portal fixtures
./tools/clipboard.sh --test  # native history and storage, no display needed
./tools/session-check.sh --clipboard  # copy and paste on a private display
./tools/build.sh --source  # build/korsi-0.6.0-dev.3.tar.gz
```

[Architecture and profiles](docs/architecture.md) · [Forma and artwork](docs/design.md) · [Testing and screenshots](docs/testing.md) · [Fedora packaging](packaging/README.md) · [Roadmap](docs/roadmap.md)

If something looks wrong, [open an issue](https://github.com/mobjakdebug/korsi/issues) with the steps, host, Qt version, screen size and scale. Please remove personal details from screenshots and logs.

**Licensing:** A project-wide license for the original Korsi work is still undecided. Bundled fonts and icons retain their [upstream licenses](THIRD_PARTY.md).
