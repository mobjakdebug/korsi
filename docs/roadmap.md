# Korsi Linux roadmap

**Aurora** is the codename for Korsi Linux 1.0. **0.2** brings the shell to a nested Niri session. You can try it while keeping your existing desktop and login choices. Fedora 45 on x86-64 UEFI remains the distribution target.

## 0.1 · Design foundation

- [x] Original Korsi identity, bundled typography, application artwork and six wallpaper pairs.
- [x] Forma controls and the Eclipse, Porcelain, Tide and Contrast palettes.
- [x] Flow, Edge, Focus and Canvas in a windowed QML desktop, with live editing in Lahaf Studio.
- [x] Keyboard navigation, simulated workspaces and applications, in-memory drafts and optional local Rust profile storage.
- [x] Automated asset, control, interaction and recovery checks; screenshots from the running preview.

## 0.2 · Working shell

| Step | Goal | How to verify it |
| --- | --- | --- |
| 1. Session | Start Niri with its own configuration and D-Bus session. Keep applications alive across a shell crash. | `./korsi session` starts a nested desktop. The [session test](../tests/session.py) restarts Quickshell and types into the surviving terminal. |
| 2. Bar | Follow real workspaces, window focus, keyboard layouts, the clock and system tray. | Change workspaces from the bar and Niri, switch between English and Persian and activate a tray menu item. |
| 3. Launcher and dock | Discover installed apps, open local recent documents on demand and persist favorites separately. | Launch Foot, move it to another workspace, pin it and focus it from the dock. Check an X11 window with `--xwayland`. |
| 4. Notifications | Accept D-Bus messages, group by app and support actions, replacements, expiration and Do not disturb. | The session test sends real notifications and verifies the action returned to the sender. |
| 5. Quick settings | Keep device access opt-in. Reflect actual service state and disable missing capabilities. | `--services` checks a private audio sink, simulated radios and battery, and backlight and power command fixtures. |
| 6. Integration | Share a validated design with the preview. Document reproducible checks and a portable source archive. | Exercise Studio, recovery, scaling and the [test matrix](testing.md). Compare two source builds with the same timestamp. |

The nested shell is a development environment. Device tests use virtual services. The [architecture](architecture.md) describes the host boundaries and which changes persist.

## Remaining gates toward 1.0

1. **Daily use.** Verify physical displays, mixed scales, hotplug, sleep and resume, input methods, accessibility and secure locking. Exercise native and Xwayland apps, portals and session startup on a real workstation. Preserve existing login sessions.
2. **Personalization and settings.** Expand Studio and Settings beyond the current controls. Keep profiles data-only and versioned, with migration and rollback tests. Verify hardware controls, permission failures and service loss on representative machines.
3. **Distribution and hardware.** Validate package availability on Fedora 45. Establish provenance, upgrade and rollback tests, and a repeatable x86-64 UEFI image build. Boot and install on disposable virtual disks before any physical machine work.
4. **Release readiness.** Resolve project-wide licensing, review upstream notices, complete keyboard and assistive-technology testing and document supported hardware. Measure startup, idle resource use, power and interaction latency under recorded conditions before publishing comparisons.

Keep the desktop usable offline, without telemetry, advertising, mandatory accounts or bundled AI. Require explicit user action for system changes. No milestone should silently install software, replace another desktop or perform disk maintenance.
