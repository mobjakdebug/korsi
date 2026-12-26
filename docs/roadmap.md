# Korsi Linux roadmap

**Aurora** is the codename for Korsi Linux 1.0. The current milestone, **0.3 · Lahaf**, brings the same visual editor to the windowed preview and the nested Wayland desktop. You can try either while keeping your existing desktop and login choices. Fedora 45 on x86-64 UEFI remains the distribution target.

## 0.3 · Lahaf

| Step | What you can do | How to verify it |
| --- | --- | --- |
| 1. Live editing | Open [Lahaf Studio](images/lahaf.webp) beside a miniature of the draft. Change theme, accent, wallpaper, font, scale, effects, shortcuts and gestures. | Change the draft, select **Compare**, then **Show draft**. In Niri, try the new launcher shortcut before applying. |
| 2. Arrangement | Drag the bar and dock, reorder six [bar modules](images/bar.webp) and move or resize [widgets](images/widgets.webp). | Choose Canvas. Place both widgets near the same corner, resize the window and check that both stay reachable. Try the sliders and keyboard controls too. |
| 3. Profiles | Save up to twelve [named copies](images/profiles.webp) and exchange validated designs. | Make a copy, edit the original and reopen the copy. Import a version 1 design and check that the source is unchanged. |
| 4. Undo and recovery | Jump through [edit history](images/history.webp), recover a failed draft in Redo and start with temporary defaults. | Run the [host checks](testing.md#quickshell-preview) for stale saves, interrupted writes, safe mode and confirmed repair. |
| 5. Measurement | Compare local CPU and memory readings or time a transition. | Set a baseline, change one option and wait for fresh samples. See the [measurement limits](architecture.md#performance-readings). |
| 6. Integration | Use both preview hosts and nested Niri, with a portable source archive. | Run the [test matrix](testing.md) with software and OpenGL rendering, virtual services and Xwayland. Build twice and compare the archives. |

## Next: 0.4 · Daily use

The next milestone needs workstation testing. Priorities are session startup and shutdown, secure locking, portals, mixed-scale displays, hotplug, suspend and resume. Exercise input methods, keyboard navigation, assistive technology and real device controls, including permission failures and service loss. Keep existing login sessions available throughout.

## Earlier milestones

### 0.1 · Design foundation

- [x] Original Korsi identity, bundled typography, application artwork and six wallpaper pairs.
- [x] Forma controls and the Eclipse, Porcelain, Tide and Contrast palettes.
- [x] Flow, Edge, Focus and Canvas in a windowed QML desktop, with live editing in Lahaf Studio.
- [x] Keyboard navigation, simulated workspaces and applications, in-memory drafts and optional local Rust profile storage.
- [x] Automated asset, control, interaction and recovery checks; screenshots from the running preview.

### 0.2 · Working shell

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

1. **Personalization and settings.** Extend the settings available in a full session. Keep designs data-only and versioned, with migration, conflict and rollback tests for every schema change.
2. **Distribution and hardware.** Validate package availability on Fedora 45. Establish provenance, upgrade and rollback tests, and a repeatable x86-64 UEFI image build. Boot and install on disposable virtual disks before any physical machine work.
3. **Release readiness.** Resolve project-wide licensing, review upstream notices, complete keyboard and assistive-technology testing and document supported hardware. Measure startup, idle resource use, power and interaction latency under recorded conditions before publishing comparisons.

Keep the desktop usable offline, without telemetry, advertising, mandatory accounts or bundled AI. Require explicit user action for system changes. No milestone should silently install software, replace another desktop or perform disk maintenance.
